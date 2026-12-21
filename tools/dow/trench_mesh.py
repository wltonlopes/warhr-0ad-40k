"""Trincheira da Guarda Imperial (estrutura structures/imperial/trench,
liberada pela pesquisa "Trenches and Defence Lines"; a infantaria dentro dela
tem cobertura de trincheira, simulation/helpers/Cover.js).

Uma vala rasa de 16 x 7 m: chão de terra escura e as duas paredes compridas
de sacos de areia em três camadas desencontradas, mais meia parede em cada
ponta (com a entrada no meio). Uma malha, uma textura:
art/textures/skins/structural/imperial/trench.png (estopa dos sacos na metade
esquerda, terra na direita).

Grava art/meshes/structural/imperial/trench.dae (Z para cima, centro na origem,
comprimento no X: a pegada do template é 16 x 7).

Uso (na pasta do mod):
  python3 tools/dow/trench_mesh.py --texture     (numpy e PIL)
  blender -b --python tools/dow/trench_mesh.py   (a malha)
"""
import math
import os
import random
import re
import sys

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MESH = os.path.join(MOD, "art", "meshes", "structural", "imperial", "trench.dae")
TEXTURE = os.path.join(MOD, "art", "textures", "skins", "structural", "imperial", "trench.png")
LENGTH, WIDTH = 16.0, 7.0
BAG = (1.8, 1.0, 0.62)   # comprimento, largura, altura de um saco (escala do jogo: guarda ~4,6 m)


def texture():
	import numpy as np
	from PIL import Image
	n = 512
	rng = np.random.default_rng(7)

	def octave(cells, w, h):
		g = rng.random((cells + 1, cells + 1))
		return np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), float) / 255
	# estopa: trama em xadrez fino, manchas e sujeira
	yy, xx = np.mgrid[0:n, 0:n // 2]
	weave = 0.85 + 0.15 * ((np.sin(xx * 1.4) > 0) ^ (np.sin(yy * 1.4) > 0))
	burlap = np.array((0.56, 0.48, 0.33))[None, None] * weave[..., None]
	burlap *= (0.75 + 0.4 * (octave(6, n // 2, n) * 0.6 + octave(30, n // 2, n) * 0.4))[..., None]
	# terra: marrom escuro com pedrinhas
	dirt = np.array((0.24, 0.19, 0.14))[None, None] * (0.6 + 0.7 * (octave(8, n // 2, n) * 0.5 + octave(60, n // 2, n) * 0.5))[..., None]
	stones = octave(90, n // 2, n) > 0.8
	dirt[stones] = dirt[stones] * 1.6
	out = np.concatenate((np.clip(burlap, 0, 1), np.clip(dirt, 0, 1)), 1)
	os.makedirs(os.path.dirname(TEXTURE), exist_ok=True)
	Image.fromarray((out * 255 + 0.5).astype(np.uint8)).save(TEXTURE)
	print("gravado", TEXTURE)


def mesh():
	import bmesh
	import bpy
	from mathutils import Vector

	bpy.ops.wm.read_factory_settings(use_empty=True)
	rng = random.Random(5)
	bm = bmesh.new()
	bag_faces = []

	def bag(x, y, z, yaw):
		before = set(bm.faces)
		geom = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=5, diameter=1.0)["verts"]
		lx, ly, lz = BAG[0] * rng.uniform(0.92, 1.05), BAG[1] * rng.uniform(0.92, 1.05), BAG[2]
		c, s = math.cos(yaw), math.sin(yaw)
		for v in geom:
			# almofada: achatada em cima e embaixo
			px, py, pz = v.co.x * lx, v.co.y * ly, max(-0.38, min(0.38, v.co.z)) * lz * 1.3
			v.co = Vector((x + px * c - py * s, y + px * s + py * c, z + pz))
		bag_faces.extend(f for f in bm.faces if f not in before)

	def wall(x0, x1, y, layers=3, gap=None):
		for layer in range(layers):
			z = BAG[2] * (0.5 + layer * 0.85)
			off = (BAG[0] * 0.5) * (layer % 2)
			x = x0 + off
			while x <= x1 - BAG[0] * 0.4:
				if not (gap and gap[0] < x < gap[1]):
					bag(x, y + rng.uniform(-0.04, 0.04), z, rng.uniform(-0.08, 0.08))
				x += BAG[0] * 0.95

	hl, hw = LENGTH / 2, WIDTH / 2
	for y in (-hw + BAG[1] / 2, hw - BAG[1] / 2):
		wall(-hl + BAG[0] / 2, hl - BAG[0] / 2, y)
	# pontas: sacos girados 90°, com a entrada no meio
	for x in (-hl + BAG[1] / 2, hl - BAG[1] / 2):
		for layer in range(3):
			z = BAG[2] * (0.5 + layer * 0.85)
			for y in (-hw + BAG[1] + 0.9, hw - BAG[1] - 0.9):
				bag(x, y, z, math.pi / 2)
	# chão de terra (um pouco acima do terreno)
	floor = [bm.verts.new((sx * (hl - 0.1), sy * (hw - 0.1), 0.04)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
	bm.faces.new(floor)
	bmesh.ops.triangulate(bm, faces=bm.faces[:])
	me = bpy.data.meshes.new("trench")
	bm.to_mesh(me)
	bm.free()
	obj = bpy.data.objects.new("trench", me)
	bpy.context.scene.collection.objects.link(obj)
	bpy.context.view_layer.objects.active = obj
	obj.select_set(True)
	bpy.ops.object.mode_set(mode="EDIT")
	bpy.ops.mesh.select_all(action="SELECT")
	bpy.ops.uv.cube_project(cube_size=1.2)
	bpy.ops.object.mode_set(mode="OBJECT")
	uv = me.uv_layers.active.data
	for p in me.polygons:
		is_floor = all(abs(me.vertices[i].co.z - 0.04) < 1e-4 for i in p.vertices)
		for li in p.loop_indices:
			u, w = uv[li].uv
			if is_floor:
				# chão: a terra esticada sobre a vala inteira, repetida 3x
				co = me.vertices[me.loops[li].vertex_index].co
				u, w = (co.x / LENGTH + 0.5) * 3, (co.y / WIDTH + 0.5)
			u, w = u - math.floor(u), w - math.floor(w)
			uv[li].uv = (u * 0.5 + (0.5 if is_floor else 0), w)
		p.use_smooth = not is_floor
	me.materials.append(bpy.data.materials.new("trench"))
	os.makedirs(os.path.dirname(MESH), exist_ok=True)
	bpy.ops.wm.collada_export(filepath=MESH, selected=True, apply_modifiers=True, triangulate=True,
		use_texture_copies=False, include_animations=False)
	text = open(MESH, encoding="utf-8").read()
	text = re.sub(r"<init_from>(?:file://)?/[^<]*/([^/<]+)</init_from>", r"<init_from>\1</init_from>", text)
	open(MESH, "w", encoding="utf-8").write(text)
	if text.count("<triangles") != 1:
		sys.exit("%s: esperava um bloco <triangles>" % MESH)
	print("gravado", MESH, len(me.polygons), "triângulos")


if "--texture" in sys.argv:
	texture()
else:
	mesh()
