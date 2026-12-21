"""Arte dos Tirânidas para o seletor de facções (tools/dow/keyart/tyranids.png,
que tools/dow/gen_ui.py compõe nos cartões): as criaturas rigadas por
tools/fps/rig/rig_creature.py em formação, com luz de recorte roxa e fundo
transparente. Feito para o Blender 2.80 do snap (o render_keyart.py usa o
EEVEE Next do Blender novo e a pose de bípede, que as criaturas não têm).

Uso (na pasta do mod):
  blender -b --python tools/models/tyranid_keyart.py
"""
import math
import os

import bpy
from mathutils import Vector

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(MOD, "tools", "dow", "keyart", "tyranids.png")
# (criatura, x, y, giro em graus): o primeiro fica atrás.
LINEUP = [("tyranid_prime", 0.0, 3.0, 0), ("tyranid_ravener", -3.4, 1.8, 20), ("tyranid_warrior", 3.4, 1.8, -20),
	("tyranid_genestealer", 0.0, -0.6, 0), ("tyranid_hormagaunt", -2.0, -1.4, 18), ("tyranid_termagant", 2.0, -1.4, -18)]
RIM = (0.75, 0.25, 1.0)


def place(name, x, y, rot):
	before = set(bpy.context.scene.objects)
	bpy.ops.wm.collada_import(filepath=os.path.join(MOD, "art", "meshes", "skeletal", "tyranids", name + ".dae"))
	new = [o for o in bpy.context.scene.objects if o not in before]
	mat = bpy.data.materials.new(name)
	mat.use_nodes = True
	shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
	shader.inputs["Roughness"].default_value = 0.45
	shader.inputs["Specular"].default_value = 0.6
	node = mat.node_tree.nodes.new("ShaderNodeTexImage")
	node.image = bpy.data.images.load(os.path.join(MOD, "art", "textures", "skins", "skeletal", "tyranids", name + ".png"))
	mat.node_tree.links.new(node.outputs["Color"], shader.inputs["Base Color"])
	root = bpy.data.objects.new(name + "_root", None)
	bpy.context.scene.collection.objects.link(root)
	for o in new:
		if o.type == "MESH":
			o.data.materials.clear()
			o.data.materials.append(mat)
		if not o.parent:
			o.parent = root
	# Frente das criaturas (-Y) virada para a câmera.
	root.rotation_euler = (0, 0, math.radians(rot))
	root.location = (x, y, 0)


def light(name, energy, color, rot):
	data = bpy.data.lights.new(name, "SUN")
	data.energy, data.color = energy, color
	obj = bpy.data.objects.new(name, data)
	obj.rotation_euler = tuple(math.radians(a) for a in rot)
	bpy.context.scene.collection.objects.link(obj)


def main():
	bpy.ops.wm.read_factory_settings(use_empty=True)
	for item in LINEUP:
		place(*item)
	scene = bpy.context.scene
	scene.render.engine = "BLENDER_EEVEE"
	scene.render.film_transparent = True
	scene.render.resolution_x = scene.render.resolution_y = 900
	scene.render.image_settings.color_mode = "RGBA"
	scene.view_settings.view_transform = "Filmic"
	world = bpy.data.worlds.new("w")
	world.use_nodes = True
	world.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.04, 0.06, 1)
	world.node_tree.nodes["Background"].inputs[1].default_value = 1.2
	scene.world = world
	light("chave", 3.5, (1.0, 0.92, 0.85), (55, 0, -35))
	light("recorte_e", 5.0, RIM, (70, 0, 150))
	light("recorte_d", 4.0, RIM, (70, 0, -150))
	light("baixo", 0.5, (0.9, 0.5, 0.6), (-60, 0, 0))
	cam = bpy.data.cameras.new("c")
	cam.lens = 50
	obj = bpy.data.objects.new("c", cam)
	scene.collection.objects.link(obj)
	scene.camera = obj
	height, width = 5.2, 10.0
	span = max(height, width) * 1.08
	distance = span / (2 * math.tan(cam.angle / 2))
	target = Vector((0, 0, height * 0.42))
	obj.location = target + Vector((0, -1, 0.14)).normalized() * distance
	obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()
	cam.clip_start, cam.clip_end = 0.05, distance * 10
	os.makedirs(os.path.dirname(OUT), exist_ok=True)
	scene.render.filepath = OUT
	bpy.ops.render.render(write_still=True)
	print("@@ ->", OUT, flush=True)


main()
