"""Arte das facções para o seletor (gui/dow_civs): monta cada facção em
formação com os modelos do jogo (os actors de art/actors/units/w40k, com a
arma na mão e a pose de prontidão), ilumina de forma dramática (luz de recorte
na cor da facção) e grava uma imagem com fundo transparente em
tools/dow/keyart/<civ>.png. gen_dow.py compõe os cartões a partir dela.

Uso (na pasta do mod):
  script -q -c "blender -b --python tools/dow/render_keyart.py [-- civ ...]" /dev/null
"""
import math
import os
import re
import sys
import xml.etree.ElementTree as ET

import bpy
from mathutils import Matrix, Vector

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.join(MOD, "tools", "dow", "keyart")
SIZE = (900, 900)

# (actor, x, y, rotação em graus): o primeiro fica atrás (o grande), o herói no meio.
LINEUP = {
	"imperial": [("imperial/knight", 0, 3.0, 0), ("imperial/commissar", 0, -1.2, 0), ("imperial/cadian", -1.9, 0, 18), ("imperial/guardsman", 1.9, 0, -18)],
	"marines": [("marines/dreadnought", 0, 3.5, 0), ("marines/captain", 0, -1.2, 0), ("marines/tactical", -2.2, 0, 18), ("marines/assault", 2.2, 0, -18)],
	"orks": [("orks/deff_dread", 0, 4.0, 0), ("orks/warboss", 0, -1.2, 0), ("orks/boy", -2.2, 0, 18), ("orks/shoota", 2.2, 0, -18)],
	"eldar": [("eldar/wraithlord", 0, 3.8, 0), ("eldar/autarch", 0, -1.2, 0), ("eldar/dire_avenger", -1.9, 0, 18), ("eldar/banshee", 1.9, 0, -18)],
	"dark_eldar": [("dark_eldar/archon", 0, -1.2, 0), ("dark_eldar/incubus", 0, 1.6, 0), ("dark_eldar/kabalite", -1.9, 0, 18), ("dark_eldar/wych", 1.9, 0, -18)],
	"chaos": [("chaos/daemon_prince", 0, 4.0, 0), ("chaos/chaos_terminator", 0, -1.2, 0), ("chaos/chaos_marine", -2.2, 0, 18), ("chaos/berserker", 2.2, 0, -18)],
	"necron": [("necron/monolith", 0, 3.5, 25), ("necron/lord", 0, -1.2, 0), ("necron/warrior", -1.9, 0, 18), ("necron/immortal", 1.9, 0, -18)],
	"tau": [("tau/battlesuit", 0, 4.0, 0), ("tau/commander", 0, -1.2, 0), ("tau/fire_warrior", -1.9, 0, 18), ("tau/pathfinder", 1.9, 0, -18)],
}
# Unidade grande de fundo: altura em relação ao herói.
BIG = {"imperial": 2.3, "marines": 1.7, "orks": 1.8, "eldar": 2.1, "chaos": 1.9, "necron": 2.0, "tau": 1.8}
RIM = {
	"imperial": (0.9, 0.75, 0.3), "marines": (0.2, 0.45, 1.0), "orks": (0.4, 0.9, 0.2), "eldar": (0.2, 0.8, 1.0),
	"dark_eldar": (0.7, 0.2, 1.0), "chaos": (1.0, 0.15, 0.1), "necron": (0.2, 1.0, 0.4), "tau": (1.0, 0.6, 0.2),
}
# Esqueletos maiores que o do jogo (tools/animation/scale_anims.py).
SCALES = {"astartes": 1.25, "terminator": 1.4, "dreadnought": 2.0, "mech_heavy": 2.4, "mech": 2.6}
POSE = os.path.join(MOD, "art", "animation", "biped", "assault_rifle", "ready", "idle_1.dae")
if not os.path.isfile(POSE):
	POSE = os.path.join(MOD, "..", "mars_wars", "art", "animation", "biped", "assault_rifle", "ready", "idle_1.dae")


def read_actor(path):
	"""Malha, textura, props (arma e torre) e escala do esqueleto do actor."""
	root = ET.parse(os.path.join(MOD, "art", "actors", path)).getroot()
	mesh = tex = None
	props, scale = [], 1.0
	for group in root.iter("group"):
		for variant in group.iter("variant"):
			f = variant.get("file") or ""
			m = re.match(r"biped/([a-z_]+)/", f)
			if m and m.group(1) in SCALES:
				scale = SCALES[m.group(1)]
			if mesh is None and variant.find("mesh") is not None:
				mesh = variant.find("mesh").text.strip()
				t = variant.find("textures/texture[@name='baseTex']")
				tex = t.get("file") if t is not None else None
			for prop in variant.iter("prop"):
				a, point = prop.get("actor"), prop.get("attachpoint")
				if a.startswith(("props/units/weapons/", "vehicle/")) and not any(p[1] == point for p in props):
					props.append((a, point))
	if root.find("mesh") is not None:  # actor simples (armas)
		mesh = root.find("mesh").text.strip()
		t = root.find("textures/texture[@name='baseTex']")
		tex = t.get("file") if t is not None else None
	return mesh, tex, props, scale


def import_mesh(mesh, tex):
	before = set(bpy.context.scene.objects)
	bpy.ops.wm.collada_import(filepath=os.path.join(MOD, "art", "meshes", mesh))
	new = [o for o in bpy.context.scene.objects if o not in before]
	mat = bpy.data.materials.new(mesh)
	mat.use_nodes = True
	shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
	shader.inputs["Roughness"].default_value = 0.55
	shader.inputs["Metallic"].default_value = 0.25
	if tex and os.path.isfile(os.path.join(MOD, "art", "textures", "skins", tex)):
		node = mat.node_tree.nodes.new("ShaderNodeTexImage")
		node.image = bpy.data.images.load(os.path.join(MOD, "art", "textures", "skins", tex), check_existing=True)
		mat.node_tree.links.new(node.outputs[0], shader.inputs["Base Color"])
	for o in new:
		if o.type == "MESH":
			o.data.materials.clear()
			o.data.materials.append(mat)
		if o.type == "EMPTY":
			o.hide_render = True
	return new


def pose(arm, scale):
	"""Pose absoluta da animação, osso a osso (como o jogo faz)."""
	before = set(bpy.context.scene.objects)
	bpy.ops.wm.collada_import(filepath=POSE)
	new = [o for o in bpy.context.scene.objects if o not in before]
	anim = next(o for o in new if o.type == "ARMATURE")
	anim.matrix_world = arm.matrix_world @ Matrix.Scale(scale, 4)
	bpy.context.view_layer.update()
	to_mesh = arm.matrix_world.inverted() @ anim.matrix_world
	for pb in sorted(arm.pose.bones, key=lambda b: len(b.parent_recursive)):
		src = anim.pose.bones.get(pb.name)
		if src:
			pb.matrix = to_mesh @ src.matrix
			bpy.context.view_layer.update()
	for o in new:
		bpy.data.objects.remove(o, do_unlink=True)


def place(actor, x, y, rot):
	mesh, tex, props, scale = read_actor("units/w40k/%s.xml" % actor)
	objs = import_mesh(mesh, tex)
	root = bpy.data.objects.new(actor, None)
	bpy.context.scene.collection.objects.link(root)
	for o in objs:
		if not o.parent:
			o.parent = root
	arm = next((o for o in objs if o.type == "ARMATURE"), None)
	if arm is not None:
		pose(arm, scale)
	for prop_actor, point in props:
		pmesh, ptex, _, _ = read_actor(prop_actor)
		if not pmesh:
			continue
		pobjs = import_mesh(pmesh, ptex)
		holder = None
		if arm is not None:
			bone = arm.pose.bones.get("prop-" + point) or arm.pose.bones.get(point)
			if bone is not None:
				holder = (arm, bone.name)
		for o in pobjs:
			if o.parent:
				continue
			if holder:
				o.parent = holder[0]
				o.parent_type = "BONE"
				o.parent_bone = holder[1]
				# A arma fica na origem do osso, com os eixos dele (Y do Blender = eixo do osso).
				bone = holder[0].pose.bones[holder[1]]
				o.matrix_world = holder[0].matrix_world @ bone.matrix @ Matrix.Rotation(math.radians(-90), 4, "X")
			else:
				o.parent = root
	# Frente do jogo (+Z do modelo) virada para a câmera (-Y do Blender).
	root.rotation_euler = (0, 0, math.radians(rot))
	root.location = (x, y, 0)
	bpy.context.view_layer.update()
	return root


def subtree(root):
	out, todo = [], [root]
	while todo:
		o = todo.pop()
		out.append(o)
		todo.extend(o.children)
	return out


def fit_height(root, height):
	"""Escala a unidade (e as armas) para a altura dada, com os pés no chão."""
	lo, hi = bounds(subtree(root))
	if hi.z - lo.z <= 0:
		return
	k = height / (hi.z - lo.z)
	root.scale = (k, k, k)
	bpy.context.view_layer.update()
	lo, hi = bounds(subtree(root))
	root.location.z -= lo.z
	bpy.context.view_layer.update()


def bounds(objects=None):
	lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
	dg = bpy.context.evaluated_depsgraph_get()
	for o in objects if objects is not None else bpy.context.scene.objects:
		if o.type != "MESH" or o.hide_render:
			continue
		m = o.evaluated_get(dg).to_mesh()
		for v in m.vertices:
			w = o.matrix_world @ v.co
			for i in range(3):
				lo[i], hi[i] = min(lo[i], w[i]), max(hi[i], w[i])
		o.evaluated_get(dg).to_mesh_clear()
	return lo, hi


def light(name, kind, energy, color, rot, loc=(0, 0, 0), size=1.0):
	data = bpy.data.lights.new(name, kind)
	data.energy, data.color = energy, color
	if kind == "AREA":
		data.size = size
	obj = bpy.data.objects.new(name, data)
	obj.rotation_euler = tuple(math.radians(a) for a in rot)
	obj.location = loc
	bpy.context.scene.collection.objects.link(obj)


FRAME = {}


def render(civ):
	scene = bpy.context.scene
	# Enquadramento pela formação (não pelos limites das malhas, que uma arma solta estraga).
	h, big = FRAME[civ]
	height = h * max(big, 1.15) * 1.05
	width = 2 * 0.72 * h + 0.8 * h
	lo = Vector((-width / 2, 0, 0))
	hi = Vector((width / 2, 0, height))
	centre = (lo + hi) / 2
	scene.render.engine = "BLENDER_EEVEE_NEXT"
	scene.render.film_transparent = True
	scene.render.resolution_x, scene.render.resolution_y = SIZE
	scene.render.image_settings.color_mode = "RGBA"
	scene.view_settings.view_transform = "Filmic" if "Filmic" in [v.identifier for v in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "AgX"
	scene.view_settings.look = "None"
	world = bpy.data.worlds.new("w")
	world.use_nodes = True
	world.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.05, 0.06, 1)
	world.node_tree.nodes["Background"].inputs[1].default_value = 1.4
	scene.world = world
	rim = RIM[civ]
	light("chave", "SUN", 4.5, (1.0, 0.92, 0.8), (55, 0, -35))
	light("recorte_e", "SUN", 6.0, rim, (70, 0, 150))
	light("recorte_d", "SUN", 5.0, rim, (70, 0, -150))
	light("baixo", "SUN", 0.6, (0.9, 0.5, 0.3), (-60, 0, 0))
	cam = bpy.data.cameras.new("c")
	cam.lens = 50
	obj = bpy.data.objects.new("c", cam)
	scene.collection.objects.link(obj)
	scene.camera = obj
	# Câmera baixa (heroica), de frente; distância para caber a formação.
	span = max(height, width) * 1.16
	distance = span / (2 * math.tan(cam.angle / 2))
	target = Vector((0, 0, height * 0.44))
	obj.location = target + Vector((0, -1, 0.12)).normalized() * distance
	obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()
	cam.clip_start, cam.clip_end = 0.05, distance * 10
	os.makedirs(OUT, exist_ok=True)
	scene.render.filepath = os.path.join(OUT, civ + ".png")
	bpy.ops.render.render(write_still=True)
	print("@@", civ, "->", scene.render.filepath, flush=True)


for civ, lineup in LINEUP.items():
	if ONLY and civ not in ONLY:
		continue
	bpy.ops.wm.read_factory_settings(use_empty=True)
	roots = []
	for actor, x, y, rot in lineup:
		try:
			roots.append((actor, place(actor, x, y, rot)))
		except Exception as e:
			print("@@ falhou", civ, actor, e, flush=True)
	# Altura de referência: o herói (segundo da lista, ou o primeiro sem unidade grande).
	big = civ in BIG
	hero = roots[1][1] if big else roots[0][1]
	lo, hi = bounds(subtree(hero))
	h = hi.z - lo.z
	for actor, root in roots:
		if root is not hero and not (big and root is roots[0][1]):
			lo2, hi2 = bounds(subtree(root))
			if hi2.z - lo2.z > h * 1.15:
				fit_height(root, h * 1.1)
	if big:
		fit_height(roots[0][1], h * BIG[civ])
	# Formação proporcional ao herói: flancos ao lado, a unidade grande atrás.
	for actor, root in roots:
		x, y = root.location.x, root.location.y
		if root is hero:
			root.location.y = -0.45 * h
		elif big and root is roots[0][1]:
			root.location.y = 1.5 * h
		else:
			root.location.x = math.copysign(0.72 * h, x) if x else 0.36 * h
			root.location.y = 0.25 * h if x else 0.9 * h
	bpy.context.view_layer.update()
	FRAME[civ] = (h, BIG.get(civ, 1.0))
	render(civ)
