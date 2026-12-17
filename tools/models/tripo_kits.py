"""Kits do Tripo3D (vários objetos num OBJ só, empilhados na vertical com um
vão entre eles): separa as peças e grava cada uma como modelo do jogo.

Para cada kit de KITS (uma subpasta da pasta de trabalho com o tripo_convert_*.obj
e o *_basecolor.jpg do zip):
  - separa a malha em pedaços soltos e junta os que se sobrepõem na altura
    (cada faixa de altura é uma peça; o kit tem de dar exatamente as peças
    listadas, de baixo para cima);
  - põe cada peça na escala do jogo: ("h", m) altura em metros, ("l", m) o
    maior lado da planta; centra a planta na origem, chão em z = 0 (frente em -Y);
  - grava art/meshes/props/hive/<peça>.dae, todas com a mesma textura do kit
    (art/textures/skins/props/hive/<kit>.png);
  - registra a peça em tools/models/export_report.json (tools/dow/gen_hive.py
    usa as medidas para a planta, a obstrução e o actor).

Os zips originais ficam em refs/props/hive/.

Uso (na pasta do mod):
  blender -b --python tools/models/tripo_kits.py -- <pasta de trabalho> [kit ...]
"""
import glob
import json
import os
import sys

import bpy
import bmesh
from mathutils import Vector

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
REPORT = os.path.join(MOD, "tools", "models", "export_report.json")
CAT = "props/hive"

# kit (subpasta): peças de baixo para cima, (nome, ("h"|"l", metros)).
# Escala: guarda imperial ~4,6 m no jogo, porta ~6 m, tanque ~10 m.
KITS = {
	# gothic ruins 3d model.zip
	"gothic_ruins": [
		("hive_rubble", ("l", 11.0)),        # monte de entulho com janela gótica
		("hive_sandbags", ("l", 9.0)),       # barricada de sacos de areia com placa imperial
		("hive_gate", ("l", 34.0)),          # portal com arco e estátuas (atravessa a avenida)
		("hive_wall", ("l", 18.0)),          # trecho de muralha com contrafortes
		("hive_townhouse", ("h", 26.0)),     # sobrado gótico com estandarte
		("hive_chapel_ruin", ("l", 30.0)),   # capela em ruínas
	],
	# grimdark industrial props 3d model.zip
	"industrial_props": [
		("hive_barrier", ("l", 4.5)),        # barreira listrada baixa
		("hive_cogitator", ("h", 4.2)),      # terminal cogitador com antena
		("hive_barrel", ("h", 1.8)),         # barril de promethium
		("hive_crate", ("l", 2.8)),          # caixa de munição
		("hive_lantern", ("h", 3.0)),        # lanterna de parede (placa atrás, em +Y)
		("hive_streetlamp", ("h", 9.5)),     # poste de luz
	],
	# hivecity_prop.zip
	"hivecity_props": [
		("hive_flatcar", ("l", 10.0)),       # vagonete (comprimento no eixo Y)
		("hive_boxcar", ("h", 7.5)),         # vagão de carga de teto curvo (sem rodas)
		("hive_pipe_bridge", ("l", 26.0)),   # ponte de canos (passa-se por baixo)
		("hive_statue", ("h", 17.0)),        # estátua encapuzada da praça
		("hive_kiosk", ("l", 7.5)),          # guarita gótica
		("hive_pump", ("h", 3.4)),           # estação de bombas com válvulas (45% do tamanho original, a pedido)
	],
}


def islands(obj):
	"""Faixas de altura [(zmin, zmax, [faces])] dos pedaços soltos, juntando as que se sobrepõem."""
	bm = bmesh.new()
	bm.from_mesh(obj.data)
	bm.faces.ensure_lookup_table()
	seen, parts = set(), []
	for f in bm.faces:
		if f.index in seen:
			continue
		stack, faces = [f], []
		seen.add(f.index)
		while stack:
			g = stack.pop()
			faces.append(g.index)
			for e in g.edges:
				for h in e.link_faces:
					if h.index not in seen:
						seen.add(h.index)
						stack.append(h)
		zs = [v.co.z for i in faces for v in bm.faces[i].verts]
		parts.append([min(zs), max(zs), faces])
	bm.free()
	parts.sort(key=lambda p: p[0])
	bands = []
	for lo, hi, faces in parts:
		if bands and lo <= bands[-1][1] + 1e-4:
			bands[-1][1] = max(bands[-1][1], hi)
			bands[-1][2] += faces
		else:
			bands.append([lo, hi, list(faces)])
	return bands


def save_texture(src, kit):
	rel = "%s/%s.png" % (CAT, kit)
	out = os.path.join(MOD, "art/textures/skins", rel)
	os.makedirs(os.path.dirname(out), exist_ok=True)
	img = bpy.data.images.load(src, check_existing=True)
	scene = bpy.context.scene
	scene.render.image_settings.file_format = "PNG"
	scene.render.image_settings.color_mode = "RGB"
	scene.view_settings.view_transform = "Standard"
	img.save_render(out, scene=scene)
	img.filepath = out  # o .dae aponta para a cópia do mod
	return rel, out


def build(kit, folder):
	spec = KITS[kit]
	obj_path = glob.glob(os.path.join(folder, "*.obj"))[0]
	tex_path = glob.glob(os.path.join(folder, "*basecolor*"))[0]
	bpy.ops.wm.read_factory_settings(use_empty=True)
	bpy.ops.wm.obj_import(filepath=obj_path)
	objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
	if len(objs) != 1:
		sys.exit("%s: esperava uma malha, achei %d" % (kit, len(objs)))
	src = objs[0]
	bpy.context.view_layer.objects.active = src
	src.select_set(True)
	bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
	bands = islands(src)
	if len(bands) != len(spec):
		sys.exit("%s: achei %d peças na altura, a tabela tem %d: %s" % (
			kit, len(bands), len(spec), [(round(a, 3), round(b, 3)) for a, b, _ in bands]))
	tex_rel, tex_abs = save_texture(tex_path, kit)
	out = {}
	for (name, (mode, size)), (_, _, faces) in zip(spec, bands):
		# cópia só com as faces da peça
		piece = src.copy()
		piece.data = src.data.copy()
		piece.name = name
		bpy.context.scene.collection.objects.link(piece)
		bm = bmesh.new()
		bm.from_mesh(piece.data)
		bm.faces.ensure_lookup_table()
		keep = set(faces)
		bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep], context="FACES")
		bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
		bm.to_mesh(piece.data)
		bm.free()
		pts = [v.co for v in piece.data.vertices]
		lo = Vector([min(p[k] for p in pts) for k in range(3)])
		hi = Vector([max(p[k] for p in pts) for k in range(3)])
		k = size / (hi.z - lo.z) if mode == "h" else size / max(hi.x - lo.x, hi.y - lo.y)
		shift = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
		for v in piece.data.vertices:
			v.co = (v.co - shift) * k
		piece.data.update()
		for o in bpy.context.scene.objects:
			o.select_set(o == piece)
		bpy.context.view_layer.objects.active = piece
		mesh_rel = "%s/%s.dae" % (CAT, name)
		mesh_abs = os.path.join(MOD, "art/meshes", mesh_rel)
		os.makedirs(os.path.dirname(mesh_abs), exist_ok=True)
		bpy.ops.wm.collada_export(filepath=mesh_abs, selected=True, apply_modifiers=True, triangulate=True,
			use_texture_copies=False)
		text = open(mesh_abs, encoding="utf-8", errors="surrogateescape").read()
		text = text.replace(tex_abs, os.path.relpath(tex_abs, os.path.dirname(mesh_abs)))
		open(mesh_abs, "w", encoding="utf-8", errors="surrogateescape").write(text)
		if text.count("<triangles") != 1:
			sys.exit("%s: o jogo só aceita um bloco <triangles>" % mesh_abs)
		pts = [v.co for v in piece.data.vertices]
		lo = [round(min(p[i] for p in pts), 3) for i in range(3)]
		hi = [round(max(p[i] for p in pts), 3) for i in range(3)]
		tris = sum(len(p.vertices) - 2 for p in piece.data.polygons)
		print("  %s: %s x %s x %s, %d tris" % (name, *(round(b - a, 1) for a, b in zip(lo, hi)), tris), flush=True)
		out[name] = {"mesh": mesh_rel, "texture": tex_rel, "min": lo, "max": hi, "tris": tris, "tris_original": tris, "kit": kit}
		bpy.data.objects.remove(piece, do_unlink=True)
	return out


def main():
	args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
	if not args:
		sys.exit(__doc__)
	work, only = os.path.abspath(args[0]), args[1:] or list(KITS)
	report = json.load(open(REPORT, encoding="utf-8"))
	for kit in only:
		print("==", kit, flush=True)
		report.update(build(kit, os.path.join(work, kit)))
	with open(REPORT, "w", encoding="utf-8") as f:
		json.dump(report, f, indent="\t", sort_keys=True)
	print("relatório:", REPORT)


main()
