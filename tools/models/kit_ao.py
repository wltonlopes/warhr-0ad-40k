"""AO da malha inteira na textura de cor das peças de tools/models/legion_kits.py.

Os rigs (tools/fps/rig/rig_infantry.py e rig_creature.py) reduzem a malha
(50 mil triângulos dos GLB triverse.ai) para alguns milhares e mantêm o UV e a
textura originais; o material das unidades (player_trans) não tem mapa de AO.
Então a sombra das dobras, juntas e reentrâncias vai para a própria cor, antes
do rig, calculada na malha ALTA (raios de tools/models/mesh_ao.py contra a BVH
do Blender) e pintada pelo UV do OBJ (mesh_ao.raster).

  cor *= 1 - força * (1 - ao / ao_p95)

A basecolor original fica ao lado como <peça>_basecolor_noao.jpg (e é dela que
sai a nova a cada rodada: rodar de novo não escurece duas vezes).

Uso (Blender 2.80, na pasta do mod):
  env -u PYTHONPATH blender -b --python tools/models/kit_ao.py -- <trabalho> peça[=força] ...
  (<trabalho>/dl_legion/<peça>/; força padrão 0,55; peça~ sem chão: voadores)
"""
import os
import shutil
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mesh_ao  # noqa: E402

STRENGTH = 0.55


def log(*a):
	print("@@", *a, flush=True)


def ao_for(folder, piece, strength, ground):
	bpy.ops.wm.read_factory_settings(use_empty=True)
	bpy.ops.import_scene.obj(filepath=os.path.join(folder, piece + ".obj"), split_mode="OFF")
	o = [x for x in bpy.context.scene.objects if x.type == "MESH"][0]
	o.data.transform(o.matrix_world)
	o.matrix_world.identity()
	me = o.data
	zmin = min(v.co.z for v in me.vertices)
	for v in me.vertices:
		v.co.z -= zmin
	me.update()
	me.calc_loop_triangles()
	tris = me.loop_triangles
	pos = np.array([[me.vertices[v].co[:] for v in t.vertices] for t in tris])
	nor = np.array([[me.vertices[v].normal[:] for v in t.vertices] for t in tris])
	uv_layer = me.uv_layers.active.data
	uv = np.array([[uv_layer[l].uv[:] for l in t.loops] for t in tris])
	flat = pos.reshape(-1, 3)
	extent = float((flat.max(0) - flat.min(0)).max())
	ao = mesh_ao.corner_ao(pos, nor, extent * 0.12, ground)
	src = os.path.join(folder, piece + "_basecolor.jpg")
	keep = os.path.join(folder, piece + "_basecolor_noao.jpg")
	if not os.path.isfile(keep):
		shutil.copyfile(src, keep)
	img = bpy.data.images.load(keep)
	w, h = img.size
	col = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
	a = mesh_ao.raster(uv, ao, w)
	ref = np.percentile(ao, 95)
	f = np.clip(a / max(ref, 1e-3), 0, 1)
	f = 1 - strength * (1 - f)
	col[..., :3] *= f[..., None]
	out = bpy.data.images.new(piece + "_ao", w, h)
	out.pixels[:] = col.ravel()
	out.filepath_raw = src
	out.file_format = "JPEG"
	bpy.context.scene.render.image_settings.quality = 95
	out.save()
	log("%s: %d triângulos, AO médio %.2f (p95 %.2f), força %.2f -> %s" % (piece, len(tris), float(ao.mean()), ref, strength,
		os.path.basename(src)))


def main():
	args = sys.argv[sys.argv.index("--") + 1:]
	work = os.path.join(os.path.abspath(args[0]), "dl_legion")
	for arg in args[1:]:
		name, _, k = arg.partition("=")
		ground = not name.endswith("~")
		name = name.rstrip("~")
		ao_for(os.path.join(work, name), name, float(k) if k else STRENGTH, ground)


main()
