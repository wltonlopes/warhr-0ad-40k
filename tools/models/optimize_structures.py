"""Otimiza prédios já exportados (malhas do Tripo, poucos milhares de triângulos)
sem trocar o modelo nem a textura: limpeza de geometria e mapas no padrão dos
prédios das Sororitas (tools/models/lowpoly_bake.py, modo "direct").

Para cada modelo do relatório (tools/models/export_report.json):
  1. vértices repetidos juntados, faces degeneradas, soltas e duplicadas fora;
  2. visibilidade como a câmera do jogo (fix_faces.visibility): faces que
     nenhuma vista alcança (miolo escondido) saem, as vistas só pelo verso são
     invertidas e as vistas pelos dois lados ganham verso;
  3. faces coplanares juntadas (sem atravessar costuras de UV nem quinas) e
     retrianguladas: paredes e pisos planos com menos triângulos;
  4. normais: smooth por ângulo + Weighted Normal (quinas retas, faces planas
     lisas);
  5. UV da cor (o do modelo) mantido; UV do AO refeito e AO recalculado
     (tools/models/mesh_ao.py) na malha nova;
  6. relevo: só o da geometria, que a malha já tem; o normal map vira plano
     (o relevo tirado do brilho da pintura punha vitrais, letreiros e
     estandartes em alto-relevo) com altura plana (o parallax não entorta a
     textura); brilho (especular) em no máximo 1024.

Uso (Blender 2.80, na pasta do mod):
  env -u PYTHONPATH blender -b --python tools/models/optimize_structures.py -- <modelo do relatório> ...
"""
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tripo_structures as TS  # noqa: E402
import mesh_ao  # noqa: E402

# fix_faces roda main() ao ser importado: só as funções de visibilidade.
_src = open(os.path.join(HERE, "fix_faces.py"), encoding="utf-8").read()
FF = {"__file__": os.path.join(HERE, "fix_faces.py")}
exec(compile(_src[:_src.index("\nmain()")], "fix_faces.py", "exec"), FF)

MOD = TS.MOD
SKINS = os.path.join(MOD, "art/textures/skins")
PLANAR_ANGLE = 1.0     # graus: faces mais planas que isso viram uma só
SMOOTH_ANGLE = 35.0
NORM_FLAT = 64         # normal map plano: o tamanho não importa
FLAT_NORM = "structural/common/flat_norm.png"
REPORT_NOW = {}
SPEC_MAX = 1024


def log(*a):
	print("  ", *a, flush=True)


def tris_of(me):
	return sum(len(p.vertices) - 2 for p in me.polygons)


def oriented_key(f):
	ids = [v.index for v in f.verts]
	i = ids.index(min(ids))
	return tuple(ids[i:] + ids[:i])


def reversed_key(f):
	ids = [v.index for v in reversed(f.verts)]
	i = ids.index(min(ids))
	return tuple(ids[i:] + ids[:i])


def clean(bm):
	bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=TS.MERGE_DIST)
	bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=TS.MERGE_DIST * 0.5)
	bm.verts.ensure_lookup_table()
	bm.verts.index_update()
	seen, dup = set(), []
	for f in bm.faces:
		k = oriented_key(f)
		if k in seen:
			dup.append(f)
		seen.add(k)
	bmesh.ops.delete(bm, geom=dup, context="FACES_ONLY")
	bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context="EDGES")
	bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
	return len(dup)


def fix_visibility(bm):
	bmesh.ops.triangulate(bm, faces=bm.faces[:])
	bm.faces.ensure_lookup_table()
	bm.verts.index_update()
	P = np.array([[tuple(l.vert.co) for l in f.loops] for f in bm.faces])
	front, back = FF["visibility"](P)
	m = FF["MIN_PIXELS"]
	faces = list(bm.faces)
	keys = {oriented_key(f) for f in faces}
	hidden = [faces[i] for i in np.where(front + back == 0)[0]]
	flip = [faces[i] for i in np.where((back >= m) & (front < m))[0]]
	both = [faces[i] for i in np.where((back >= m) & (front >= m))[0]]
	# verso só onde ainda não há a face gêmea invertida
	both = [f for f in both if reversed_key(f) not in keys]
	bmesh.ops.delete(bm, geom=hidden, context="FACES_ONLY")
	bmesh.ops.reverse_faces(bm, faces=flip)
	dup = bmesh.ops.duplicate(bm, geom=both)
	bmesh.ops.reverse_faces(bm, faces=[g for g in dup["geom"] if isinstance(g, bmesh.types.BMFace)])
	bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
	return len(hidden), len(flip), len(both)


def planar(bm):
	bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(PLANAR_ANGLE), use_dissolve_boundaries=False,
		verts=bm.verts[:], edges=bm.edges[:], delimit={"NORMAL", "UV"})
	bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
	bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=TS.MERGE_DIST * 0.5)
	# arestas soltas viram <lines> no .dae, que o jogo recusa
	bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context="EDGES")
	bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")


def ao_uv(o):
	me = o.data
	while len(me.uv_layers) > 1:
		me.uv_layers.remove(me.uv_layers[-1])
	me.uv_layers[0].name = "uv"
	me.uv_layers.new(name="ao")
	me.uv_layers.active = me.uv_layers["ao"]
	bpy.ops.object.mode_set(mode="EDIT")
	bpy.ops.mesh.select_all(action="SELECT")
	bpy.ops.uv.smart_project(angle_limit=60, island_margin=0.01, user_area_weight=0.0, stretch_to_bounds=True)
	bpy.ops.object.mode_set(mode="OBJECT")
	me.uv_layers.active = me.uv_layers["uv"]
	me.uv_layers["uv"].active_render = True


def flat_normal(path):
	n = np.zeros((NORM_FLAT, NORM_FLAT, 4))
	n[..., :] = (0.5, 0.5, 1.0, 1.0)
	TS.write_png(path, n)


def shrink_spec(path):
	img = bpy.data.images.load(path, check_existing=False)
	w = img.size[0]
	if w > SPEC_MAX:
		img.colorspace_settings.name = "Non-Color"
		a = np.array(img.pixels[:], dtype=np.float32).reshape(w, w, 4)[..., :3]
		f = w // SPEC_MAX
		TS.write_png(path, a.reshape(SPEC_MAX, f, SPEC_MAX, f, 3).mean(axis=(1, 3)))
	bpy.data.images.remove(img)


def optimize(key, entry):
	dae = os.path.join(MOD, "art/meshes", entry["mesh"])
	bpy.ops.wm.read_factory_settings(use_empty=True)
	bpy.ops.wm.collada_import(filepath=dae)
	o = next(x for x in bpy.context.scene.objects if x.type == "MESH")
	for x in list(bpy.context.scene.objects):
		if x != o:
			bpy.data.objects.remove(x)
	bpy.context.view_layer.objects.active = o
	o.select_set(True)
	bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
	before = tris_of(o.data)
	bm = bmesh.new()
	bm.from_mesh(o.data)
	dups = clean(bm)
	hidden, flipped, sided = fix_visibility(bm)
	planar(bm)
	bm.to_mesh(o.data)
	bm.free()
	o.data.update()
	if o.data.has_custom_normals:
		bpy.ops.mesh.customdata_custom_splitnormals_clear()
	bpy.ops.object.shade_smooth()
	o.data.use_auto_smooth = True
	o.data.auto_smooth_angle = math.radians(SMOOTH_ANGLE)
	ao_uv(o)
	TS.weighted_normals(o)
	after = tris_of(o.data)
	bpy.ops.wm.collada_export(filepath=dae, selected=True, apply_modifiers=True, triangulate=True, use_texture_copies=False)
	text = open(dae, encoding="utf-8").read()
	if text.count("<triangles") != 1 or 'set="1"' not in text or "<lines" in text:
		sys.exit("%s: exportou mal (um bloco <triangles> e o UV do AO)" % dae)
	# AO na malha nova, do tamanho do antigo
	ao_png = os.path.join(SKINS, entry["ao"])
	old = bpy.data.images.load(ao_png, check_existing=False)
	side = old.size[0]
	bpy.data.images.remove(old)
	size = max(o.dimensions)
	ao = mesh_ao.bake(dae, side, max(2.5, size * 0.12), True)
	TS.write_png(ao_png, np.repeat(ao[..., None], 3, axis=2))
	# um normal map plano comum a todos (no lugar do próprio, que sai)
	own = os.path.join(SKINS, entry["norm"])
	if entry["norm"] != FLAT_NORM and os.path.isfile(own) and not any(
			e.get("norm") == entry["norm"] for k, e in REPORT_NOW.items() if k != key and not e.get("optimized")):
		os.remove(own)
	entry["norm"] = FLAT_NORM
	if not os.path.isfile(os.path.join(SKINS, FLAT_NORM)):
		flat_normal(os.path.join(SKINS, FLAT_NORM))
	shrink_spec(os.path.join(SKINS, entry["spec"]))
	pts = [v.co for v in o.data.vertices]
	entry["min"] = [round(min(p[i] for p in pts), 3) for i in range(3)]
	entry["max"] = [round(max(p[i] for p in pts), 3) for i in range(3)]
	entry["tris"] = after
	entry["optimized"] = True
	log("@@ %s: %d -> %d triângulos (%d duplicadas, %d escondidas, %d invertidas, %d com verso novo)"
		% (key, before, after, dups, hidden, flipped, sided))
	return entry


def main():
	keys = sys.argv[sys.argv.index("--") + 1:]
	import fcntl
	for key in keys:
		REPORT_NOW.clear()
		REPORT_NOW.update(json.load(open(TS.REPORT, encoding="utf-8")))
		entry = optimize(key, dict(REPORT_NOW[key]))
		# trava: vários Blenders em paralelo gravam o mesmo relatório
		with open(TS.REPORT + ".lock", "w") as lock:
			fcntl.flock(lock, fcntl.LOCK_EX)
			report = json.load(open(TS.REPORT, encoding="utf-8"))
			report[key] = entry
			with open(TS.REPORT, "w", encoding="utf-8") as f:
				json.dump(report, f, indent="\t", sort_keys=True)


main()
