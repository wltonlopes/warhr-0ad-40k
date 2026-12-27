"""Confere os modelos exportados: reimporta os .dae de art/meshes, monta as
torres nos cascos (export_report.json + MOUNTS) e grava duas imagens por
modelo: <nome>_a.png (3/4, vista do lado da frente) e <nome>_t.png (de cima,
frente para baixo).

Uso (na pasta do mod):
  blender -b --python tools/models/preview_models.py -- <pasta de saída> [modelo ...]
"""
import json
import os
import sys

import bpy
from mathutils import Vector

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if not ARGS:
	sys.exit(__doc__)
OUT = os.path.abspath(ARGS[0])
ONLY = ARGS[1:]
REPORT = json.load(open(os.path.join(MOD, "tools", "models", "export_report.json"), encoding="utf-8"))

# casco -> torres montadas nele. Sem "at", a torre fica onde estava no
# modelo original ("mount"); com "at", no ponto medido no casco ("probe").
MOUNTS = {
	"leman_russ": [("leman_russ_turret", None)],
	"chimera": [("chimera_turret", None)],
}
# Montagens que usam o casco de outro modelo.
HULLS = {}


def load(part, offset=(0, 0, 0)):
	entry = REPORT[part]
	before = set(bpy.context.scene.objects)
	bpy.ops.wm.collada_import(filepath=os.path.join(MOD, "art", "meshes", entry["mesh"]))
	new = [o for o in bpy.context.scene.objects if o not in before]
	image = bpy.data.images.load(os.path.join(MOD, "art", "textures", "skins", entry["texture"]), check_existing=True)
	mat = bpy.data.materials.new(part)
	mat.use_nodes = True
	tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
	tex.image = image
	shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
	mat.node_tree.links.new(tex.outputs[0], shader.inputs["Base Color"])
	for o in new:
		if o.type == "MESH":
			o.data.materials.clear()
			o.data.materials.append(mat)
		if not o.parent:
			o.location = Vector(offset)
		if o.type == "EMPTY":
			o.empty_display_type = "SPHERE"
	return new


def render(name):
	scene = bpy.context.scene
	bpy.context.view_layer.update()
	lo, hi = Vector((1e18,) * 3), Vector((-1e18,) * 3)
	for o in scene.objects:
		if o.type != "MESH":
			continue
		for c in o.bound_box:
			w = o.matrix_world @ Vector(c)
			for i in range(3):
				lo[i] = min(lo[i], w[i])
				hi[i] = max(hi[i], w[i])
	centre, radius = (lo + hi) / 2, (hi - lo).length / 2
	scene.render.engine = "BLENDER_WORKBENCH"
	scene.display.shading.light = "STUDIO"
	scene.display.shading.color_type = "TEXTURE"
	# sem brilho especular: nas faces planas ele risca a imagem de branco
	scene.display.shading.show_specular_highlight = False
	# Como o jogo: o lado de trás das faces não é desenhado.
	scene.display.shading.show_backface_culling = True
	scene.render.resolution_x, scene.render.resolution_y = 640, 480
	scene.world = bpy.data.worlds.new("w")
	cam = bpy.data.cameras.new("c")
	cam.type = "ORTHO"
	cam.ortho_scale = radius * 2.1
	cam.clip_start, cam.clip_end = radius * 0.01, radius * 20 + 100
	obj = bpy.data.objects.new("c", cam)
	scene.collection.objects.link(obj)
	scene.camera = obj
	for tag, direction in (("a", Vector((0.7, -1, 0.6))), ("t", Vector((0, -0.001, 1)))):
		obj.location = centre + direction.normalized() * radius * 5
		obj.rotation_euler = (centre - obj.location).to_track_quat("-Z", "Y").to_euler()
		scene.render.filepath = os.path.join(OUT, "%s_%s.png" % (name, tag))
		bpy.ops.render.render(write_still=True)


def main():
	turrets = {t for parts in MOUNTS.values() for t, _ in parts}
	names = list(MOUNTS) + [p for p in sorted(REPORT) if p not in MOUNTS and p not in turrets]
	for name in names:
		if ONLY and name not in ONLY:
			continue
		hull = HULLS.get(name, name)
		if hull not in REPORT or any(t not in REPORT for t, _ in MOUNTS.get(name, [])):
			continue
		bpy.ops.wm.read_factory_settings(use_empty=True)
		load(hull)
		for turret, probe in MOUNTS.get(name, []):
			load(turret, REPORT[hull]["probe"][probe] if probe else REPORT[turret]["mount"])
		render(name)
		print("@@", name, flush=True)


main()
