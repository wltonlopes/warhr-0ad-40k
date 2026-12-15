"""Cenário: transforma as peças de refs/cenario_cache/ (scenery_import.py) nos
modelos do jogo listados em tools/dow/scenery.py (SCENERY).

Para cada modelo:
  - junta as peças pedidas (posição do arquivo de impressão ou "at"), gira,
    põe na escala do jogo (k = unidades do jogo por milímetro), centraliza e
    apoia no chão (z = 0), frente em -Y;
  - "alto": a malha original, reduzida a até 400 mil triângulos (fonte do bake);
  - "baixo": reduzida ao limite do modelo ("tris"), com UV refeito (Smart UV);
  - pinta o alto com um material procedural do tema (cor, manchas, sujeira nas
    frestas por oclusão de ambiente, bordas gastas pela curvatura, poeira
    perto do chão) e assa a emissão no UV do baixo (Cycles, selected-to-active);
  - grava art/meshes/props/scenery/<nome>.dae e
    art/textures/skins/props/scenery/<nome>.png.

Os modelos de impressão não têm textura: tudo vem do bake. As medidas vão
para refs/cenario_cache/report.json (gen_scenery.py monta os templates).

Uso (na pasta do mod):
  blender -b --python tools/dow/scenery_mesh.py -- [nome ...] [--preview]
"""
import json
import math
import os
import re
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scenery import SCENERY, THEMES  # noqa: E402

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CACHE = os.path.join(MOD, "refs", "cenario_cache")
REPORT = os.path.join(CACHE, "report.json")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PREVIEW = "--preview" in ARGS
ONLY = [a for a in ARGS if not a.startswith("--")]
HIGH = 400000


def log(*a):
	print("@@", *a, flush=True)


def select(objs):
	for o in bpy.context.view_layer.objects:
		o.select_set(False)
	for o in objs:
		o.select_set(True)
	bpy.context.view_layer.objects.active = objs[0]


def tris(o):
	return sum(len(p.vertices) - 2 for p in o.data.polygons)


def decimate(o, limit):
	n = tris(o)
	if n <= limit:
		return
	m = o.modifiers.new("dec", "DECIMATE")
	m.ratio = limit / n
	m.use_collapse_triangulate = True
	select([o])
	bpy.ops.object.modifier_apply(modifier=m.name)


def assemble(spec):
	inv = json.load(open(os.path.join(CACHE, "inventory.json")))
	src = spec["src"]
	names = spec.get("pieces") or [p["piece"] for p in inv[src]["pieces"]]
	objs = []
	for i, name in enumerate(names):
		bpy.ops.wm.ply_import(filepath=os.path.join(CACHE, src, name + ".ply"))
		o = bpy.context.selected_objects[0]
		at = (spec.get("at") or {}).get(name)
		if at:
			# (x, y, z, giro em Z, inclinação em X) em mm, relativo à origem
			lo = Vector(min(v.co[i] for v in o.data.vertices) for i in range(3))
			hi = Vector(max(v.co[i] for v in o.data.vertices) for i in range(3))
			c = (lo + hi) / 2
			o.data.transform(Matrix.Translation((-c.x, -c.y, -lo.z)))
			if len(at) > 4 and at[4]:
				o.data.transform(Matrix.Rotation(math.radians(at[4]), 4, "X"))
			o.data.transform(Matrix.Rotation(math.radians(at[3] if len(at) > 3 else 0), 4, "Z"))
			o.data.transform(Matrix.Translation(Vector(at[:3])))
		objs.append(o)
	select(objs)
	if len(objs) > 1:
		bpy.ops.object.join()
	o = bpy.context.view_layer.objects.active
	o.name = spec["name"]
	if spec.get("tilt"):
		o.data.transform(Matrix.Rotation(math.radians(spec["tilt"]), 4, "X"))
	o.data.transform(Matrix.Rotation(math.radians(spec.get("rot", 0)), 4, "Z"))
	o.data.transform(Matrix.Scale(spec["k"], 4))
	lo = Vector(min(v.co[i] for v in o.data.vertices) for i in range(3))
	hi = Vector(max(v.co[i] for v in o.data.vertices) for i in range(3))
	o.data.transform(Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z - spec.get("sink", 0))))
	return o


def clean(o):
	select([o])
	bpy.ops.object.mode_set(mode="EDIT")
	bpy.ops.mesh.select_all(action="SELECT")
	bpy.ops.mesh.remove_doubles(threshold=0.002)
	bpy.ops.mesh.delete_loose()
	bpy.ops.object.mode_set(mode="OBJECT")


def theme_material(theme, size):
	t = THEMES[theme]
	mat = bpy.data.materials.new("tema_" + theme)
	mat.use_nodes = True
	nt = mat.node_tree
	n, l = nt.nodes, nt.links
	n.clear()
	out = n.new("ShaderNodeOutputMaterial")
	emit = n.new("ShaderNodeEmission")
	l.new(emit.outputs[0], out.inputs[0])
	coord = n.new("ShaderNodeTexCoord")

	def noise(scale, detail=6, rough=0.6):
		nz = n.new("ShaderNodeTexNoise")
		nz.inputs["Scale"].default_value = scale
		nz.inputs["Detail"].default_value = detail
		nz.inputs["Roughness"].default_value = rough
		l.new(coord.outputs["Object"], nz.inputs["Vector"])
		return nz.outputs["Fac"]

	def mix(a, b, fac, blend="MIX"):
		m = n.new("ShaderNodeMix")
		m.data_type = "RGBA"
		m.blend_type = blend
		for sock, val in ((m.inputs[6], a), (m.inputs[7], b)):
			if isinstance(val, tuple):
				sock.default_value = val + (1,)
			else:
				l.new(val, sock)
		if isinstance(fac, float):
			m.inputs[0].default_value = fac
		else:
			l.new(fac, m.inputs[0])
		return m.outputs[2]

	def ramp(src, a, b):
		r = n.new("ShaderNodeMapRange")
		r.inputs["From Min"].default_value = a
		r.inputs["From Max"].default_value = b
		l.new(src, r.inputs["Value"])
		return r.outputs[0]

	# cor base com manchas grandes e variação fina
	color = mix(t["base"], t["alt"], ramp(noise(0.08 / size * 40), 0.42, 0.62))
	color = mix(color, t["stain"], ramp(noise(0.25 / size * 40, 8, 0.7), 0.58, 0.72))
	# bordas gastas (curvatura do alto)
	geo = n.new("ShaderNodeNewGeometry")
	edge = ramp(geo.outputs["Pointiness"], 0.52, 0.62)
	m = n.new("ShaderNodeMath")
	m.operation = "MULTIPLY"
	m.inputs[1].default_value = t.get("wear", 0.7)
	l.new(edge, m.inputs[0])
	color = mix(color, t["edge"], m.outputs[0])
	# poeira perto do chão
	sep = n.new("ShaderNodeSeparateXYZ")
	l.new(coord.outputs["Object"], sep.inputs[0])
	low = n.new("ShaderNodeMapRange")
	low.inputs["From Min"].default_value = size * 0.12
	low.inputs["From Max"].default_value = 0.0
	low.inputs["To Max"].default_value = t.get("dust", 0.55)
	l.new(sep.outputs["Z"], low.inputs["Value"])
	color = mix(color, t["dust_color"], low.outputs[0])
	# sujeira nas frestas
	ao = n.new("ShaderNodeAmbientOcclusion")
	ao.samples = 12
	ao.inputs["Distance"].default_value = max(0.4, size * 0.05)
	cav = n.new("ShaderNodeMapRange")
	cav.inputs["From Min"].default_value = 0.0
	cav.inputs["From Max"].default_value = 1.0
	cav.inputs["To Min"].default_value = t.get("ao_floor", 0.28)
	l.new(ao.outputs["AO"], cav.inputs["Value"])
	shade = n.new("ShaderNodeCombineColor")
	for i in range(3):
		l.new(cav.outputs[0], shade.inputs[i])
	color = mix(color, shade.outputs[0], 1.0, "MULTIPLY")
	l.new(color, emit.inputs["Color"])
	return mat


def bake(spec, hi, lo, path, size):
	res = spec.get("tex", 1024)
	img = bpy.data.images.new(spec["name"], res, res)
	img.generated_color = (0.2, 0.2, 0.2, 1)
	target = bpy.data.materials.new("destino")
	target.use_nodes = True
	node = target.node_tree.nodes.new("ShaderNodeTexImage")
	node.image = img
	target.node_tree.nodes.active = node
	lo.data.materials.clear()
	lo.data.materials.append(target)
	hi.data.materials.clear()
	hi.data.materials.append(theme_material(spec["theme"], size))
	sc = bpy.context.scene
	sc.render.engine = "CYCLES"
	sc.cycles.device = "CPU"
	sc.cycles.samples = 12
	sc.render.bake.use_selected_to_active = True
	sc.render.bake.cage_extrusion = max(0.05, size * 0.01)
	sc.render.bake.max_ray_distance = max(0.3, size * 0.04)
	sc.render.bake.margin = 6
	select([hi, lo])
	bpy.context.view_layer.objects.active = lo
	bpy.ops.object.bake(type="EMIT")
	img.filepath_raw = path
	img.file_format = "PNG"
	img.save()


def export(o, path):
	os.makedirs(os.path.dirname(path), exist_ok=True)
	select([o])
	bpy.ops.wm.collada_export(filepath=path, selected=True, apply_modifiers=True, triangulate=True, use_texture_copies=False)
	text = open(path, encoding="utf-8").read()
	text = re.sub(r"<library_images>.*?</library_images>", "<library_images/>", text, flags=re.S)
	open(path, "w", encoding="utf-8").write(text)
	if text.count("<triangles") != 1:
		sys.exit("%s: esperava um bloco <triangles>" % path)


def preview(o, spec):
	sc = bpy.context.scene
	sc.render.engine = "BLENDER_WORKBENCH"
	sc.display.shading.show_cavity = True
	sc.render.resolution_x = sc.render.resolution_y = 360
	cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
	sc.collection.objects.link(cam)
	sc.camera = cam
	cam.data.type = "ORTHO"
	lo = Vector(min(v.co[i] for v in o.data.vertices) for i in range(3))
	hi = Vector(max(v.co[i] for v in o.data.vertices) for i in range(3))
	c, s = (lo + hi) / 2, (hi - lo).length
	d = Vector((0.8, -1, 0.9)).normalized()
	cam.location = c + d * s * 2
	cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
	cam.data.ortho_scale = s * 1.05
	cam.data.clip_end = s * 10
	sc.render.filepath = os.path.join(CACHE, "preview", spec["name"] + ".png")
	bpy.ops.render.render(write_still=True)


def build(spec):
	bpy.ops.wm.read_factory_settings(use_empty=True)
	hi = assemble(spec)
	decimate(hi, HIGH if not PREVIEW else 150000)
	if PREVIEW:
		preview(hi, spec)
		return None
	clean(hi)
	lo = hi.copy()
	lo.data = hi.data.copy()
	bpy.context.scene.collection.objects.link(lo)
	lo.name = spec["name"] + "_lo"
	limit = spec.get("tris", 4000)
	decimate(lo, limit)
	if tris(lo) > limit * 1.5:
		# peças soltas e sobrepostas (impressão) travam o Decimate: refaz a
		# casca do baixo em voxels e reduz de novo; o bake vem do alto.
		vlo = Vector(min(v.co[i] for v in lo.data.vertices) for i in range(3))
		vhi = Vector(max(v.co[i] for v in lo.data.vertices) for i in range(3))
		m = lo.modifiers.new("remesh", "REMESH")
		m.mode = "VOXEL"
		m.voxel_size = max((vhi - vlo)) / 220
		select([lo])
		bpy.ops.object.modifier_apply(modifier=m.name)
		decimate(lo, limit)
		# o remesh pode perder a base fina: apoia o baixo no chão de novo
		# (o alto desce junto, para o bake continuar alinhado)
		dz = min(v.co.z for v in lo.data.vertices)
		for o in (hi, lo):
			o.data.transform(Matrix.Translation((0, 0, -dz)))
		log("remesh", spec["name"], tris(lo))
	select([lo])
	bpy.ops.object.mode_set(mode="EDIT")
	bpy.ops.mesh.select_all(action="SELECT")
	bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004, scale_to_bounds=True)
	bpy.ops.uv.pack_islands(margin=0.004, rotate=True)
	bpy.ops.object.mode_set(mode="OBJECT")
	# suaviza as faces da malha reduzida, mantendo as arestas vivas (> 40 graus)
	bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
	vlo = Vector(min(v.co[i] for v in lo.data.vertices) for i in range(3))
	vhi = Vector(max(v.co[i] for v in lo.data.vertices) for i in range(3))
	size = (vhi - vlo).length
	name = spec["name"]
	bake(spec, hi, lo, os.path.join(MOD, "art/textures/skins/props/scenery/%s.png" % name), size)
	lo.name = name
	export(lo, os.path.join(MOD, "art/meshes/props/scenery/%s.dae" % name))
	return {"min": list(vlo), "max": list(vhi), "tris": tris(lo)}


def main():
	report = json.load(open(REPORT)) if os.path.exists(REPORT) else {}
	for spec in SCENERY:
		if ONLY and spec["name"] not in ONLY:
			continue
		log("modelo", spec["name"])
		r = build(spec)
		if r:
			report[spec["name"]] = r
			log(spec["name"], r)
			json.dump(report, open(REPORT, "w"), indent=1)


main()
