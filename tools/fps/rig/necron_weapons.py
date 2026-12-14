"""Armas dos Necrons como props (weapon_R), feitas aqui, sem modelo de origem:
fuzil gauss (Guerreiro) e cajado de luz (Senhor Supremo).

Padrão dos props de arma do mod: cano para -Y, origem na empunhadura, Z para
cima; pontos prop_projectile e prop_shoot na boca. A textura tem duas cores:
metal escuro (metade esquerda) e verde gauss (metade direita); cada peça usa
o UV de uma delas.

Grava art/meshes/props/necron/<nome>.dae, art/textures/skins/props/necron/<nome>.png
e art/actors/props/units/weapons/necron_<nome>.xml.

Uso (na pasta do mod):  blender -b --python tools/fps/rig/necron_weapons.py
"""
import os

import bpy
from mathutils import Vector

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
METAL, GLOW = (0.25, 0.5), (0.75, 0.5)


def reset():
	bpy.ops.wm.read_factory_settings(use_empty=True)


def box(name, size, loc, uv):
	bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
	o = bpy.context.object
	o.name = name
	o.scale = size
	bpy.ops.object.transform_apply(scale=True)
	paint(o, uv)
	return o


def cyl(name, radius, depth, loc, uv, axis="Y", verts=10):
	rot = {"Y": (1.5708, 0, 0), "Z": (0, 0, 0), "X": (0, 1.5708, 0)}[axis]
	bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
	o = bpy.context.object
	o.name = name
	bpy.ops.object.transform_apply(rotation=True)
	paint(o, uv)
	return o


def paint(o, uv):
	me = o.data
	layer = me.uv_layers.new(name="UVMap")
	for loop in me.loops:
		layer.data[loop.index].uv = uv


def finish(name, muzzle):
	objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
	bpy.ops.object.select_all(action="DESELECT")
	for o in objs:
		o.select_set(True)
	bpy.context.view_layer.objects.active = objs[0]
	bpy.ops.object.join()
	body = bpy.context.object
	body.name = name
	for point in ("prop_projectile", "prop_shoot"):
		e = bpy.data.objects.new(point, None)
		bpy.context.scene.collection.objects.link(e)
		e.location = muzzle
		e.parent = body
	mat = bpy.data.materials.new(name)
	body.data.materials.append(mat)
	path = os.path.join(MOD, "art/meshes/props/necron", name + ".dae")
	os.makedirs(os.path.dirname(path), exist_ok=True)
	bpy.ops.object.select_all(action="SELECT")
	bpy.ops.wm.collada_export(filepath=path, selected=True, apply_modifiers=True, triangulate=True)
	print("@@", name, "->", path, flush=True)


def write_texture(name):
	img = bpy.data.images.new(name, 64, 64)
	px = []
	for y in range(64):
		for x in range(64):
			if x < 32:
				v = 0.16 + 0.05 * ((x * 7 + y * 3) % 5) / 4
				px += [v, v * 1.02, v * 1.05, 1.0]
			else:
				g = 0.75 + 0.25 * (1 - abs(y - 32) / 32)
				px += [0.25 * g, 1.0 * g, 0.35 * g, 1.0]
	img.pixels = px
	path = os.path.join(MOD, "art/textures/skins/props/necron", name + ".png")
	os.makedirs(os.path.dirname(path), exist_ok=True)
	img.filepath_raw = path
	img.file_format = "PNG"
	img.save()


ACTOR = '''<?xml version="1.0" encoding="utf-8"?>
<!-- %s (tools/fps/rig/necron_weapons.py). Cano para -Y, origem na empunhadura
     (attachpoint weapon_R); prop_shoot e prop_projectile na ponta. -->
<actor version="1">
	<castshadow/>
	<group>
		<variant frequency="1" name="Base">
			<mesh>props/necron/%s.dae</mesh>
			<textures>
				<texture file="props/necron/%s.png" name="baseTex"/>
			</textures>
		</variant>
	</group>
	<material>basic_trans.xml</material>
</actor>
'''


def actor(name, label):
	path = os.path.join(MOD, "art/actors/props/units/weapons/necron_%s.xml" % name)
	open(path, "w", encoding="utf-8").write(ACTOR % (label, name, name))


# Fuzil gauss: corpo anguloso, coronha, cano duplo e trilhos verdes por cima.
reset()
box("body", (0.16, 1.5, 0.28), (0, -0.35, 0.12), METAL)
box("stock", (0.12, 0.9, 0.2), (0, 0.75, 0.02), METAL)
box("grip", (0.1, 0.16, 0.34), (0, 0.05, -0.12), METAL)
box("blade", (0.05, 0.9, 0.12), (0, -1.45, -0.06), METAL)  # lâmina sob o cano
cyl("barrel_a", 0.045, 1.4, (0.05, -1.5, 0.2), METAL)
cyl("barrel_b", 0.045, 1.4, (-0.05, -1.5, 0.2), METAL)
cyl("rail_a", 0.03, 1.3, (0.06, -0.7, 0.32), GLOW, verts=6)
cyl("rail_b", 0.03, 1.3, (-0.06, -0.7, 0.32), GLOW, verts=6)
box("core", (0.18, 0.3, 0.1), (0, -0.2, 0.3), GLOW)
finish("gauss_flayer", Vector((0, -2.2, 0.2)))
write_texture("gauss_flayer")
actor("gauss_flayer", "Fuzil gauss dos Guerreiros Necron")

# Cajado de luz: haste longa, cabeça em meia-lua com a gema verde na ponta.
reset()
cyl("shaft", 0.06, 4.6, (0, -0.8, 0), METAL, verts=8)
cyl("cap", 0.09, 0.2, (0, 1.5, 0), METAL, verts=8)
box("crescent_l", (0.08, 0.5, 0.12), (0.22, -3.15, 0.05), METAL)
box("crescent_r", (0.08, 0.5, 0.12), (-0.22, -3.15, 0.05), METAL)
box("crown", (0.56, 0.12, 0.14), (0, -2.95, 0.05), METAL)
cyl("gem", 0.12, 0.5, (0, -3.35, 0.05), GLOW, verts=8)
cyl("ring", 0.1, 0.12, (0, -2.4, 0), GLOW, verts=8)
finish("staff_of_light", Vector((0, -3.6, 0.05)))
write_texture("staff_of_light")
actor("staff_of_light", "Cajado de luz do Senhor Supremo Necron")
