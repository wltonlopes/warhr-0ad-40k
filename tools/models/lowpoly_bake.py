"""Prédio low poly com os detalhes assados: malha baixa e limpa feita da
original do Tripo/triverse, com a cor, o relevo e o AO da malha alta
passados para a textura (bake "selected to active" do Cycles).

O caminho antigo (tools/models/tripo_structures.py) decimava a malha original
(100 mil triângulos nas pranchas da Adepta Sororitas) até 12 mil e mantinha o
UV do atlas do kit: sobravam lascas, faces do avesso e furos, e cada prédio
ficava com uma fração pequena da textura (borrada de perto). Aqui:
  1. a malha alta é posta no tamanho do jogo (como no tripo_structures);
  2. a baixa sai de um remesh (octree, "sharp": casca fechada, sem faces do
     avesso nem furos) decimado até TARGET triângulos;
  3. UV próprio para o prédio (projeção inteligente) e três bakes da alta
     para a baixa: cor (emissão da textura), relevo (normal em espaço
     tangente, verde invertido como o do jogo) e AO (raios contra a malha
     ALTA, tools/models/mesh_ao.py, guardados como cor de vértice);
  4. o relevo fino da pintura (surface_maps) entra por cima do assado e o
     especular sai da cor nova;
  5. grava o .dae, as texturas próprias do prédio e a entrada do relatório.

Uso (Blender 2.80, na pasta do mod; <trabalho> como no tripo_structures):
  env -u PYTHONPATH blender -b --python tools/models/lowpoly_bake.py -- <trabalho> nome[:gun] ...
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tripo_structures as TS  # noqa: E402
import mesh_ao  # noqa: E402

MOD = TS.MOD
# Triângulos da malha baixa e lado da textura de cor por prédio.
# Um terceiro campo "direct" decima a própria malha alta (fechada e sem faces
# repetidas, como as do triverse) em vez do remesh: as quinas ficam retas.
TARGET = {
	# Sororitas, prédios novos de 2026-12-23 (um GLB cada, 50 mil triângulos):
	# paredes e colunas planas juntadas, o resto decimado; até 25 mil.
	"ecclesiarchal_chapel": (16000, 2048, "direct"), "sororitas_convent": (16000, 2048, "direct"),
	"manufactorum": (14000, 2048, "direct"), "living_saint_shrine": (15000, 2048, "direct"),
	"pristine_sanctuary": (15000, 2048, "direct"), "holy_reliquary": (12000, 2048, "direct"),
	"sacred_plasma_generator": (9000, 2048, "direct"), "thermo_plasma_shrine": (9000, 2048, "direct"),
	"sororitas_listening_post": (7000, 2048, "direct"),
	# Adeptus Mechanicus (2026-12-23, três prédios por atlas 4096): "repack"
	# decima como o "direct", mas reempacota só as ilhas de UV do prédio numa
	# textura própria e assa a cor do atlas nela (ilhas inteiras, sem picotar).
	"dominus_forge_temple": (12000, 2048, "repack"), "skitarii_war_foundry": (11000, 2048, "repack"),
	"forge_manufactorum": (11000, 2048, "repack"), "cybernetica_control_nexus": (11000, 2048, "repack"),
	"mechanicus_armoury": (10000, 2048, "repack"), "void_shield_generator": (12000, 2048, "repack"),
	"thermic_plasma_reactor": (10000, 2048, "repack"), "mars_plasma_generator": (8000, 2048, "repack"),
	"noosphere_relay": (8000, 1024, "repack"), "cognis_defence_platform": (5000, 1024, "repack"),
	"cognis_defence_platform_gun": (4000, 1024, "repack"),
	"cult_mechanicus_sanctum": (11000, 2048, "repack"), "archaeotech_archive": (11000, 2048, "repack"),
	"sororitas_turret": (1500, 1024), "sororitas_turret_gun": (1000, 512),
	# Necrons (peças de becron_structures.glb e necron_strutures01.glb)
	"dormant_monolith": (4500, 2048), "greater_summoning_core": (4500, 2048), "forbidden_archive": (4000, 2048),
	"summoning_core": (3500, 2048), "energy_core": (3500, 2048), "thermo_plasma": (3500, 1024),
	"plasma_generator": (3000, 1024), "gauss_pylon": (2500, 1024), "obelisk": (2000, 1024),
	"gauss_turret": (1500, 1024), "gauss_turret_gun": (1000, 512),
}
NORM_SIZE = 1024       # relevo assado (o detalhe da pintura entra junto)
AO_SIZE = 1024
SPEC_SIZE = 1024       # brilho
CAGE = 0.25            # metros: os raios do bake saem até aqui fora da malha baixa
MARGIN = 8


def log(*a):
	print("  ", *a, flush=True)


def load_high(name, folder):
	"""Malha alta no tamanho do jogo (as mesmas contas do tripo_structures.build)."""
	import glob
	civ, size, sink = TS.STRUCTURES[name][:3]
	bpy.ops.wm.read_factory_settings(use_empty=True)
	bpy.ops.import_scene.obj(filepath=glob.glob(os.path.join(folder, "*.obj"))[0], split_mode="OFF")
	o = [x for x in bpy.context.scene.objects if x.type == "MESH"][0]
	bpy.context.view_layer.objects.active = o
	o.select_set(True)
	bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
	pts = [v.co for v in o.data.vertices]
	lo = Vector([min(p[k] for p in pts) for k in range(3)])
	hi = Vector([max(p[k] for p in pts) for k in range(3)])
	k = size / max(hi.x - lo.x, hi.y - lo.y)
	shift = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
	for v in o.data.vertices:
		v.co = (v.co - shift) * k - Vector((0, 0, sink))
	o.data.update()
	if o.data.has_custom_normals:
		bpy.ops.mesh.customdata_custom_splitnormals_clear()
	TS.clean_mesh(o)
	return o, civ, size


def make_low(high, target, size):
	"""Casca fechada (remesh octree) decimada até target triângulos."""
	low = high.copy()
	low.data = high.data.copy()
	bpy.context.scene.collection.objects.link(low)
	for layer in list(low.data.uv_layers):
		low.data.uv_layers.remove(layer)
	low.data.materials.clear()
	dims = [max(v.co[k] for v in high.data.vertices) - min(v.co[k] for v in high.data.vertices) for k in range(3)]
	depth = int(min(8, max(6, round(math.log2(max(dims) / 0.12)))))
	rem = low.modifiers.new("remesh", "REMESH")
	rem.mode = "SHARP"
	rem.octree_depth = depth
	rem.scale = 0.9
	rem.sharpness = 1.0
	rem.use_remove_disconnected = False
	bpy.context.view_layer.objects.active = low
	bpy.ops.object.modifier_apply(modifier=rem.name)
	mid = sum(len(p.vertices) - 2 for p in low.data.polygons)
	dec = low.modifiers.new("decimate", "DECIMATE")
	dec.ratio = min(1.0, target / max(mid, 1))
	dec.use_collapse_triangulate = True
	bpy.ops.object.modifier_apply(modifier=dec.name)
	TS.clean_mesh(low)
	tris = sum(len(p.vertices) - 2 for p in low.data.polygons)
	log("remesh profundidade %d: %d -> %d triângulos" % (depth, mid, tris))
	low.data.use_auto_smooth = True
	low.data.auto_smooth_angle = math.radians(35)
	for p in low.data.polygons:
		p.use_smooth = True
	return low


def make_low_direct(high, target):
	"""Malha baixa da própria alta: faces quase planas (paredes, colunas, telhados)
	juntadas numa só, depois decimação por colapso até target triângulos. Fica com o
	UV do modelo (o triverse não sobrepõe ilhas): a cor é a textura original, nítida,
	em vez de um bake num UV novo picado em milhares de ilhas."""
	low = high.copy()
	low.data = high.data.copy()
	bpy.context.scene.collection.objects.link(low)
	# o UV original fica: a decimação o interpola e a textura do modelo serve direto
	while len(low.data.uv_layers) > 1:
		low.data.uv_layers.remove(low.data.uv_layers[-1])
	low.data.materials.clear()
	bpy.context.view_layer.objects.active = low
	start = sum(len(p.vertices) - 2 for p in low.data.polygons)
	pl = low.modifiers.new("planar", "DECIMATE")
	pl.decimate_type = "DISSOLVE"
	pl.angle_limit = math.radians(2.0)
	pl.use_dissolve_boundaries = False
	pl.delimit = {"UV", "SEAM"}
	bpy.ops.object.modifier_apply(modifier=pl.name)
	tri = low.modifiers.new("tri", "TRIANGULATE")
	bpy.ops.object.modifier_apply(modifier=tri.name)
	mid = sum(len(p.vertices) - 2 for p in low.data.polygons)
	if mid > target:
		dec = low.modifiers.new("decimate", "DECIMATE")
		dec.ratio = target / mid
		dec.use_collapse_triangulate = True
		bpy.ops.object.modifier_apply(modifier=dec.name)
	TS.clean_mesh(low)
	tris = sum(len(p.vertices) - 2 for p in low.data.polygons)
	log("planas juntadas e decimação: %d -> %d -> %d triângulos" % (start, mid, tris))
	low.data.use_auto_smooth = True
	low.data.auto_smooth_angle = math.radians(35)
	for p in low.data.polygons:
		p.use_smooth = True
	return low


def pack_islands(o):
	"""As ilhas de UV do modelo (só as deste prédio) reempacotadas no quadrado
	inteiro, na mesma proporção entre si: a cor é assada do atlas para elas."""
	bpy.ops.object.select_all(action="DESELECT")
	o.select_set(True)
	bpy.context.view_layer.objects.active = o
	bpy.context.scene.tool_settings.use_uv_select_sync = True
	bpy.ops.object.mode_set(mode="EDIT")
	bpy.ops.mesh.select_all(action="SELECT")
	bpy.ops.uv.select_all(action="SELECT")
	bpy.ops.uv.pack_islands(rotate=True, margin=0.004)
	bpy.ops.object.mode_set(mode="OBJECT")


def unwrap(o):
	o.data.uv_layers.new(name="uv")
	bpy.ops.object.select_all(action="DESELECT")
	o.select_set(True)
	bpy.context.view_layer.objects.active = o
	bpy.ops.object.mode_set(mode="EDIT")
	bpy.ops.mesh.select_all(action="SELECT")
	bpy.ops.uv.smart_project(angle_limit=60, island_margin=0.01, user_area_weight=0.0, stretch_to_bounds=True)
	bpy.ops.object.mode_set(mode="OBJECT")


def high_ao(high):
	"""AO por vértice da malha alta (raios contra ela mesma e o chão), em cor de vértice."""
	me = high.data
	me.calc_normals_split()
	me.calc_loop_triangles()
	tris = me.loop_triangles
	pos = np.array([[me.vertices[v].co[:] for v in t.vertices] for t in tris])
	nor = np.array([[me.vertices[v].normal[:] for v in t.vertices] for t in tris])
	size = max(np.ptp(pos.reshape(-1, 3)[:, 0]), np.ptp(pos.reshape(-1, 3)[:, 1]))
	ao = mesh_ao.corner_ao(pos, nor, max(2.5, size * 0.12), True)
	ao = np.clip(0.18 + 0.82 * ao, 0, 1)
	vc = me.vertex_colors.new(name="ao")
	for t, a in zip(tris, ao):
		for li, val in zip(t.loops, a):
			vc.data[li].color = (val, val, val, 1.0)
	log("AO da malha alta: %d triângulos" % len(tris))


def emission_material(high, image, use_ao):
	"""Material da malha alta para o bake: emite a cor da textura ou o AO."""
	mat = bpy.data.materials.new("bake_src")
	mat.use_nodes = True
	nt = mat.node_tree
	for nd in list(nt.nodes):
		nt.nodes.remove(nd)
	outn = nt.nodes.new("ShaderNodeOutputMaterial")
	em = nt.nodes.new("ShaderNodeEmission")
	if use_ao:
		src = nt.nodes.new("ShaderNodeAttribute")
		src.attribute_name = "ao"
	else:
		src = nt.nodes.new("ShaderNodeTexImage")
		src.image = image
	nt.links.new(src.outputs["Color"], em.inputs["Color"])
	nt.links.new(em.outputs["Emission"], outn.inputs["Surface"])
	high.data.materials.clear()
	high.data.materials.append(mat)


def bake(high, low, kind, side, color=True):
	img = bpy.data.images.new("bake_" + kind, side, side, alpha=False, float_buffer=False)
	img.colorspace_settings.name = "sRGB" if color else "Non-Color"
	mat = low.data.materials[0] if low.data.materials else None
	if mat is None:
		mat = bpy.data.materials.new("low")
		mat.use_nodes = True
		low.data.materials.append(mat)
	node = mat.node_tree.nodes.new("ShaderNodeTexImage")
	node.image = img
	mat.node_tree.nodes.active = node
	scene = bpy.context.scene
	scene.render.engine = "CYCLES"
	scene.cycles.device = "CPU"
	scene.cycles.samples = 4
	bpy.ops.object.select_all(action="DESELECT")
	high.select_set(True)
	low.select_set(True)
	bpy.context.view_layer.objects.active = low
	if kind == "normal":
		bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT", normal_r="POS_X", normal_g="NEG_Y", normal_b="POS_Z",
			use_selected_to_active=True, cage_extrusion=CAGE, margin=MARGIN, use_clear=True)
	else:
		bpy.ops.object.bake(type="EMIT", use_selected_to_active=True, cage_extrusion=CAGE, margin=MARGIN, use_clear=True)
	mat.node_tree.nodes.remove(node)
	return img


def arr(img):
	w, h = img.size
	return np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)


def resize(a, side):
	"""Média de blocos (reduz) ou repetição (amplia) até side x side."""
	h = a.shape[0]
	if h == side:
		return a
	if h > side:
		f = h // side
		return a.reshape(side, f, side, f, a.shape[2]).mean(axis=(1, 3))
	f = side // h
	return a.repeat(f, axis=0).repeat(f, axis=1)


def combine_normals(geo, detail_png, out_png):
	"""Relevo assado (geometria da malha alta) + relevo da pintura (surface_maps), mistura "whiteout"."""
	img = bpy.data.images.load(detail_png, check_existing=False)
	img.colorspace_settings.name = "Non-Color"
	d = arr(img)
	bpy.data.images.remove(img)
	d = resize(d, NORM_SIZE)
	g = resize(geo, NORM_SIZE)
	ng = g[..., :3] * 2 - 1
	nd = d[..., :3] * 2 - 1
	n = np.dstack((ng[..., 0] + nd[..., 0], ng[..., 1] + nd[..., 1], ng[..., 2] * nd[..., 2]))
	n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
	TS.write_png(out_png, np.dstack((n * 0.5 + 0.5, d[..., 3])))


def build(name, folder, part=None):
	high, civ, size = load_high(name, folder)
	mount = None
	out = name
	if name in TS.GUNS:
		part = part or "base"
		mount = TS.split_gun(high, TS.GUNS[name], part)
		if part == "gun":
			out += "_gun"
	target, side, *mode = TARGET[out]
	import glob
	tex_img = bpy.data.images.load(glob.glob(os.path.join(folder, "*basecolor*"))[0])
	direct = mode == ["direct"]
	repack = mode == ["repack"]
	low = make_low_direct(high, target) if direct or repack else make_low(high, target, size)
	TS.fix_inside_out(low)
	if repack:
		pack_islands(low)
	elif not direct:
		unwrap(low)
	skins = os.path.join(MOD, "art/textures/skins")
	rel = "structural/%s/%s" % (civ, out)
	# 1. cor: a textura do modelo (direct) ou assada da alta no UV novo
	if direct:
		tex_img.scale(side, side)
		tex_img.filepath_raw = os.path.join(skins, rel + ".png")
		tex_img.file_format = "PNG"
		tex_img.save()
		tex_img = bpy.data.images.load(os.path.join(skins, rel + ".png"))
	else:
		emission_material(high, tex_img, False)
		color = bake(high, low, "color", side)
		color.filepath_raw = os.path.join(skins, rel + ".png")
		color.file_format = "PNG"
		color.save()
	# 2. relevo (geometria); especular da cor
	geo = arr(bake(high, low, "normal", side, color=False))
	detail = os.path.join(skins, rel + "_detail_tmp.png")
	TS.NORM_SIZE = NORM_SIZE
	TS.MAPS_SIZE = side
	TS.surface_maps(os.path.join(skins, rel + ".png"), detail, os.path.join(skins, rel + "_spec.png"), TS.SPEC_GAIN.get(civ, 1.0))
	# Só o relevo da geometria (o da pintura punha relevo em vitrais e
	# estandartes lisos) e altura plana: o parallax do material não entorta a
	# textura. combine_normals fica para quem quiser o relevo da pintura.
	g = resize(geo, NORM_SIZE)
	n = g[..., :3] * 2 - 1
	n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
	TS.write_png(os.path.join(skins, rel + "_norm.png"), np.dstack((n * 0.5 + 0.5, np.ones(n.shape[:2]))))
	# o brilho é suave: no máximo 1024 (um quarto do arquivo)
	if side > SPEC_SIZE:
		spec = os.path.join(skins, rel + "_spec.png")
		img = bpy.data.images.load(spec, check_existing=False)
		img.colorspace_settings.name = "Non-Color"
		TS.write_png(spec, resize(arr(img), SPEC_SIZE)[..., :3])
		bpy.data.images.remove(img)
	os.remove(detail)
	# 3. AO da malha alta
	high_ao(high)
	emission_material(high, None, True)
	ao = arr(bake(high, low, "ao", AO_SIZE, color=False))
	TS.write_png(os.path.join(skins, "structural/%s/ao/%s.png" % (civ, out)), np.repeat(ao[..., :1], 3, axis=2))
	# Malha final: o material aponta para a textura do prédio; o UV do AO é o mesmo.
	bpy.data.objects.remove(high)
	low.data.uv_layers.new(name="ao")
	low.data.uv_layers[0].active_render = True
	low.data.materials.clear()
	mat = bpy.data.materials.new(out)
	mat.use_nodes = True
	node = mat.node_tree.nodes.new("ShaderNodeTexImage")
	node.image = bpy.data.images.load(os.path.join(skins, rel + ".png"))
	mat.node_tree.links.new(node.outputs["Color"], mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
	low.data.materials.append(mat)
	low.name = out
	bpy.ops.object.select_all(action="DESELECT")
	low.select_set(True)
	bpy.context.view_layer.objects.active = low
	mesh_rel = "structural/%s/%s.dae" % (civ, out)
	mesh_abs = os.path.join(MOD, "art/meshes", mesh_rel)
	bpy.ops.wm.collada_export(filepath=mesh_abs, selected=True, apply_modifiers=True, triangulate=True, use_texture_copies=False)
	tex_abs = os.path.join(skins, rel + ".png")
	text = open(mesh_abs, encoding="utf-8").read().replace(tex_abs, os.path.relpath(tex_abs, os.path.dirname(mesh_abs)))
	open(mesh_abs, "w", encoding="utf-8").write(text)
	if text.count("<triangles") != 1 or 'set="1"' not in text:
		sys.exit("%s: precisa de um bloco <triangles> e de dois UVs" % mesh_abs)
	pts = [v.co for v in low.data.vertices]
	lo = [round(min(p[i] for p in pts), 3) for i in range(3)]
	hi = [round(max(p[i] for p in pts), 3) for i in range(3)]
	tris = sum(len(p.vertices) - 2 for p in low.data.polygons)
	log("%s: %s x %s x %s, %d triângulos, textura %d" % (out, *(round(b - a, 1) for a, b in zip(lo, hi)), tris, side))
	key = "%s_%s" % (civ, out)
	entry = {"mesh": mesh_rel, "texture": rel + ".png", "norm": rel + "_norm.png", "spec": rel + "_spec.png",
		"ao": "structural/%s/ao/%s.png" % (civ, out), "min": lo, "max": hi, "tris": tris, "baked": True}
	if part == "gun":
		entry["mount"] = mount
	return key, entry


def main():
	args = sys.argv[sys.argv.index("--") + 1:]
	work = os.path.abspath(args[0])
	for arg in args[1:]:
		name, _, part = arg.partition(":")
		key, entry = build(name, os.path.join(work, name), part or None)
		import fcntl
		with open(TS.REPORT + ".lock", "w") as lock:  # outros Blenders gravam o mesmo relatório
			fcntl.flock(lock, fcntl.LOCK_EX)
			report = json.load(open(TS.REPORT, encoding="utf-8"))
			old = report.get(key, {})
			entry["tris_original"] = old.get("tris_original", entry["tris"])
			report[key] = entry
			with open(TS.REPORT, "w", encoding="utf-8") as f:
				json.dump(report, f, indent="\t", sort_keys=True)


if __name__ == "__main__":
	main()
