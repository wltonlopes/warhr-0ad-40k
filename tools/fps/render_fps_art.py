"""Renderiza a arte 2D da interface a partir dos modelos 3D do mod:
- armas em primeira pessoa (art/textures/ui/fps/vm_<nome>.png), como se
  seguradas à direita, apontando para o centro da tela;
- retratos das classes (art/textures/ui/fps/portraits/<raça>_<classe>.png).

Uso (na pasta do mod; o Blender do snap precisa de terminal):
  script -q -c "blender -b --python tools/fps/render_fps_art.py" /dev/null   (depois: python3 tools/fps/pot_textures.py)
  script -q -c "blender -b --python tools/render_fps_art.py -- vm" /dev/null   (só armas)
  script -q -c "blender -b --python tools/render_fps_art.py -- vm lasgun pulse" /dev/null   (só essas)
"""
import math
import os
import sys

import bpy
from mathutils import Euler, Matrix, Vector

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(MOD, "art", "textures", "ui", "fps")
ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

# nome: (malha, textura, rotação (graus) que põe o cano para +Y e o topo para +Z, tamanho na tela, deslocamento, tinta)
# Armas do usuário (props/tripo, tools/fps/rig/tripo_weapons.py) têm prioridade.
# tinta None = textura original; (r, g, b) = dessatura e multiplica (metal necron, lâminas...).
NECRON = (0.55, 0.85, 0.6)
WEAPONS = {
	"bolter": ("props/tripo/marines_bolter.dae", "props/tripo/armas.png", (0, 0, 180), 1.0, (0, 0, 0), None),
	"pistol": ("props/tripo/marines_bolt_pistol.dae", "props/tripo/armas.png", (0, 0, 180), 0.65, (0.0, 0.35, 0.06), None),
	"flamer": ("props/marines/heavy_flamer.dae", "props/marines/heavy_flamer.png", (0, 0, 180), 1.05, (0.02, 0.05, -0.02), None),
	"chainsword": ("props/tripo/marines_chainsword.dae", "props/tripo/armas.png", (55, 0, -8), 0.95, (0.06, 0.05, -0.08), None),
	"lasgun": ("props/tripo/imperial_lasgun.dae", "props/tripo/armas.png", (0, 0, 180), 1.3, (0.03, 0.08, -0.03), None),
	"multilaser": ("props/marines/heavy_flamer.dae", "props/marines/heavy_flamer.png", (0, 0, 180), 1.15, (0.02, 0.05, -0.04), (0.55, 0.6, 0.5)),
	"pulse": ("props/tripo/tau_pulse_rifle.dae", "props/tripo/armas.png", (0, 0, 180), 1.0, (0, 0, 0), None),
	"rail": ("props/tripo/tau_rail_rifle.dae", "props/tripo/armas.png", (0, 0, 180), 1.1, (0, 0.05, 0), None),
	"splinter": ("props/dark_eldar/splinter_rifle.dae", "props/dark_eldar/splinter_rifle.png", (0, 0, 180), 1.0, (0, 0, 0), None),
	"klaive": ("props/dark_eldar/klaive.dae", "props/dark_eldar/klaive.png", (55, 0, -8), 0.95, (0.06, 0.05, -0.08), None),
	"gauss": ("props/tripo/necron_gauss_flayer.dae", "props/tripo/armas.png", (0, 0, 180), 1.15, (0.03, 0.08, -0.03), None),
	"staff": ("props/tripo/necron_staff_of_light.dae", "props/tripo/armas.png", (0, 0, 180), 1.2, (0.03, 0.12, -0.03), None),
	"claws": ("props/marines/chainsword.dae", "props/marines/chainsword.png", (55, 0, -8), 0.8, (0.08, 0.02, -0.1), (0.5, 0.55, 0.5)),
}

# Retratos das classes: tools/portraits.json (gerado por gen_content.py).
import json
PORTRAITS = {p["id"]: (p["mesh"], p["texture"]) for p in json.load(open(os.path.join(MOD, "tools", "fps", "portraits.json")))}
# Fundo de cada raça.
RACE_BG = {"marines": (0.05, 0.07, 0.14), "imperial": (0.08, 0.08, 0.05), "tau": (0.06, 0.09, 0.11),
	"necron": (0.03, 0.08, 0.04), "dark_eldar": (0.08, 0.03, 0.08), "chaos": (0.12, 0.03, 0.02)}


def reset():
	bpy.ops.wm.read_factory_settings(use_empty=True)
	scene = bpy.context.scene
	scene.render.engine = "CYCLES"
	scene.cycles.samples = 48
	scene.cycles.use_denoising = True
	scene.render.film_transparent = True
	scene.render.image_settings.file_format = "PNG"
	scene.render.image_settings.color_mode = "RGBA"
	scene.view_settings.view_transform = "Standard"
	world = bpy.data.worlds.new("w")
	world.use_nodes = True
	world.node_tree.nodes["Background"].inputs[0].default_value = (0.18, 0.14, 0.11, 1)
	world.node_tree.nodes["Background"].inputs[1].default_value = 0.6
	scene.world = world
	return scene


def import_mesh(mesh, texture, tint=None):
	before = set(bpy.context.scene.objects)
	bpy.ops.wm.collada_import(filepath=os.path.join(MOD, "art", "meshes", mesh))
	new = [o for o in bpy.context.scene.objects if o not in before]
	image = bpy.data.images.load(os.path.join(MOD, "art", "textures", "skins", texture), check_existing=True)
	mat = bpy.data.materials.new("m")
	mat.use_nodes = True
	tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
	tex.image = image
	shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
	if tint:
		hsv = mat.node_tree.nodes.new("ShaderNodeHueSaturation")
		hsv.inputs["Saturation"].default_value = 0.12
		hsv.inputs["Value"].default_value = 0.95
		mix = mat.node_tree.nodes.new("ShaderNodeMixRGB")
		mix.blend_type = "MULTIPLY"
		mix.inputs["Fac"].default_value = 1.0
		mix.inputs["Color2"].default_value = (*tint, 1)
		mat.node_tree.links.new(tex.outputs[0], hsv.inputs["Color"])
		mat.node_tree.links.new(hsv.outputs[0], mix.inputs["Color1"])
		mat.node_tree.links.new(mix.outputs[0], shader.inputs["Base Color"])
	else:
		mat.node_tree.links.new(tex.outputs[0], shader.inputs["Base Color"])
	shader.inputs["Roughness"].default_value = 0.45
	shader.inputs["Metallic"].default_value = 0.55
	for o in new:
		if o.type == "MESH":
			o.data.materials.clear()
			o.data.materials.append(mat)
		if o.type == "EMPTY":
			o.hide_render = True
	return new


def bounds(objs):
	"""Limites da malha já deformada pelo esqueleto (pose)."""
	bpy.context.view_layer.update()
	depsgraph = bpy.context.evaluated_depsgraph_get()
	lo, hi = Vector((1e18,) * 3), Vector((-1e18,) * 3)
	for o in objs:
		if o.type != "MESH":
			continue
		ev = o.evaluated_get(depsgraph)
		mesh = ev.to_mesh()
		for v in mesh.vertices:
			w = ev.matrix_world @ v.co
			lo = Vector(map(min, lo, w))
			hi = Vector(map(max, hi, w))
		ev.to_mesh_clear()
	return lo, hi


def light(name, kind, energy, loc, rot, color=(1, 1, 1), size=None):
	data = bpy.data.lights.new(name, kind)
	data.energy = energy
	data.color = color
	if size is not None and kind == "AREA":
		data.size = size
	obj = bpy.data.objects.new(name, data)
	obj.location = loc
	obj.rotation_euler = Euler([math.radians(a) for a in rot])
	bpy.context.scene.collection.objects.link(obj)
	return obj


def camera(loc, rot, lens=35):
	data = bpy.data.cameras.new("cam")
	data.lens = lens
	cam = bpy.data.objects.new("cam", data)
	cam.location = loc
	cam.rotation_euler = Euler([math.radians(a) for a in rot])
	bpy.context.scene.collection.objects.link(cam)
	bpy.context.scene.camera = cam
	return cam


def render_weapon(name, spec):
	mesh, texture, rot, scale, offset, tint = spec
	scene = reset()
	objs = import_mesh(mesh, texture, tint=tint)
	root = bpy.data.objects.new("root", None)
	scene.collection.objects.link(root)
	for o in objs:
		if not o.parent:
			o.parent = root
	lo, hi = bounds(objs)
	center = (lo + hi) / 2
	size = hi - lo
	# Eixo mais comprido = cano (ou lâmina): leva para +Y.
	axis = max(range(3), key=lambda i: size[i])
	align = Matrix.Identity(4)
	if axis == 0:
		align = Matrix.Rotation(math.radians(90), 4, "Z")
	elif axis == 2:
		align = Matrix.Rotation(math.radians(-90), 4, "X")
	extra = Euler([math.radians(a) for a in rot]).to_matrix().to_4x4()
	length = max(size)
	k = 1.0 / length
	root.matrix_world = extra @ align @ Matrix.Scale(k, 4) @ Matrix.Translation(-center)
	bpy.context.view_layer.update()
	# Posição de quem segura: à direita e abaixo, apontando para o centro da tela.
	holder = bpy.data.objects.new("holder", None)
	scene.collection.objects.link(holder)
	root.parent = holder
	holder.location = Vector((0.34, 0.86, -0.30)) + Vector(offset)
	holder.rotation_euler = Euler((math.radians(4), math.radians(-14), math.radians(9)))
	holder.scale = (scale, scale, scale)
	camera((0, 0, 0), (90, 0, 0), lens=24)
	scene.render.resolution_x = 1280
	scene.render.resolution_y = 800
	light("key", "AREA", 120, (1.2, -0.4, 1.4), (40, 30, 30), (1.0, 0.82, 0.62), size=1.5)
	light("rim", "AREA", 60, (-1.0, 1.5, 0.8), (-60, -30, 0), (0.6, 0.7, 1.0), size=1.0)
	light("fill", "SUN", 1.2, (0, 0, 2), (60, 0, -30), (1.0, 0.7, 0.5))
	scene.render.filepath = os.path.join(OUT, "vm_" + name + ".png")
	bpy.ops.render.render(write_still=True)
	print("render", scene.render.filepath)


POSE = os.path.join(MOD, "..", "mars_wars", "art", "animation", "biped", "assault_rifle", "ready", "idle_1.dae")


def pose_like_game():
	arm = next((o for o in bpy.context.scene.objects if o.type == "ARMATURE"), None)
	if not arm or not os.path.isfile(POSE):
		return
	before = set(bpy.context.scene.objects)
	bpy.ops.wm.collada_import(filepath=POSE)
	new = [o for o in bpy.context.scene.objects if o not in before]
	anim = next((o for o in new if o.type == "ARMATURE"), None)
	if anim:
		bpy.context.scene.frame_set(0)
		bpy.context.view_layer.update()
		to_mesh = arm.matrix_world.inverted() @ anim.matrix_world
		for pb in sorted(arm.pose.bones, key=lambda b: len(b.parent_recursive)):
			src = anim.pose.bones.get(pb.name)
			if src:
				pb.matrix = to_mesh @ src.matrix
				bpy.context.view_layer.update()
	for o in new:
		bpy.data.objects.remove(o, do_unlink=True)


# Retratos de corpo inteiro (andadores, trajes e monstros).
WIDE = {"imperial_sentinel", "tau_battlesuit", "chaos_daemon"}


def head_center(objs):
	"""Topo do tronco/cabeça (vértices ligados a head/neck/chest/spine/helmet), sem armas nem asas nas mãos."""
	depsgraph = bpy.context.evaluated_depsgraph_get()
	pts = []
	for o in objs:
		if o.type != "MESH":
			continue
		body = {g.index for g in o.vertex_groups if any(k in g.name.lower() for k in ("head", "neck", "chest", "spine", "helmet"))}
		if not body:
			continue
		ev = o.evaluated_get(depsgraph)
		mesh = ev.to_mesh()
		for v in o.data.vertices:
			if any(g.group in body and g.weight > 0.3 for g in v.groups):
				pts.append(ev.matrix_world @ mesh.vertices[v.index].co)
		ev.to_mesh_clear()
	if len(pts) < 20:
		return None
	zs = sorted(p.z for p in pts)
	top = zs[int(len(zs) * 0.995)]
	upper = [p for p in pts if p.z > top - (top - zs[0]) * 0.35]
	cx = sum(p.x for p in upper) / len(upper)
	cy = sum(p.y for p in upper) / len(upper)
	return Vector((cx, cy, top))


def render_portrait(name, spec):
	mesh, texture = spec
	scene = reset()
	objs = import_mesh(mesh, texture)
	lo, hi = bounds(objs)
	h = hi.z - lo.z
	target = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z + h * 0.84))
	# Mira na cabeça (vértices do grupo "head"): armas compridas e asas aumentam a caixa da malha.
	head = None if name in WIDE else head_center(objs)
	if name in WIDE:
		target = (lo + hi) / 2 + Vector((0, 0, h * 0.12))
		h *= 0.95
	if head:
		h = head.z - lo.z
		target = Vector((head.x, head.y, head.z - 0.16 * h))
		print("head", tuple(target))
	# Do peito para cima, de 3/4.
	dist = h * (1.25 if name in WIDE else 0.62)
	ang = math.radians(-25)
	loc = target + Vector((math.sin(ang) * dist, -math.cos(ang) * dist, h * 0.04))
	cam = camera(loc, (0, 0, 0), lens=50)
	direction = target - loc
	cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
	scene.render.resolution_x = 256
	scene.render.resolution_y = 256
	light("key", "AREA", 400 * h / 2.5, target + Vector((-1.5, -2.5, 1.5)) * h / 2.5, (55, 0, -30), (1.0, 0.85, 0.65), size=2)
	light("rim", "AREA", 300 * h / 2.5, target + Vector((2, 2, 1)) * h / 2.5, (-60, 0, 135), (0.6, 0.7, 1.0), size=2)
	scene.render.film_transparent = False
	race = next((r for r in RACE_BG if name.startswith(r + "_")), None)
	scene.world.node_tree.nodes["Background"].inputs[0].default_value = (*RACE_BG.get(race, (0.09, 0.07, 0.06)), 1)
	scene.render.filepath = os.path.join(OUT, "portraits", name + ".png")
	bpy.ops.render.render(write_still=True)
	print("render", scene.render.filepath)


if not ONLY or "vm" in ONLY:
	for n, s in WEAPONS.items():
		if len(ONLY) < 2 or n in ONLY:
			render_weapon(n, s)
if not ONLY or "portrait" in ONLY:
	for n, s in PORTRAITS.items():
		if len(ONLY) < 2 or n in ONLY:
			render_portrait(n, s)
