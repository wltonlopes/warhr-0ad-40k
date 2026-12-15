"""Pedaços de sucata Ork para a "Chuva de Sucata" (poder especial dos Orks,
tools/dow/gen_powers.py): chapas tortas, vigas e canos juntados em um bloco
de uns 3,5 m, com a textura enferrujada do Trukk (vehicle/orks/trukk.png).

Grava art/meshes/props/orks/scrap_chunk_<n>.dae (n = 1..3, formas
diferentes a cada semente). Uma malha, um material, só triângulos, Z para
cima, origem no centro (o projétil gira em volta dele).

Uso (na pasta do mod):
  blender -b --python tools/dow/scrap_mesh.py
"""
import math
import os
import random
import re
import sys

import bmesh
import bpy
from mathutils import Euler, Vector

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(MOD, "art", "meshes", "props", "orks")
SIZE = 3.5   # metros, maior lado do bloco


def piece(bm, kind, rng):
	"""Uma peça no bmesh: chapa, viga ou cano, girada e deslocada."""
	if kind == "plate":
		geom = bmesh.ops.create_cube(bm, size=1.0)["verts"]
		scale = Vector((rng.uniform(1.2, 2.2), rng.uniform(0.9, 1.8), rng.uniform(0.06, 0.14)))
	elif kind == "beam":
		geom = bmesh.ops.create_cube(bm, size=1.0)["verts"]
		scale = Vector((rng.uniform(0.18, 0.3), rng.uniform(0.18, 0.3), rng.uniform(1.6, 2.6)))
	else:
		geom = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.5, radius2=0.5, depth=1.0)["verts"]
		r = rng.uniform(0.22, 0.4)
		scale = Vector((r, r, rng.uniform(1.2, 2.2)))
	for v in geom:
		v.co = Vector((v.co.x * scale.x, v.co.y * scale.y, v.co.z * scale.z))
	# chapas tortas: dobra a ponta
	if kind == "plate":
		bend = rng.uniform(-0.6, 0.6)
		for v in geom:
			if v.co.x > 0:
				v.co.z += bend * v.co.x
	rot = Euler((rng.uniform(0, math.pi), rng.uniform(0, math.pi), rng.uniform(0, math.pi)))
	off = Vector((rng.uniform(-0.7, 0.7), rng.uniform(-0.7, 0.7), rng.uniform(-0.6, 0.6)))
	for v in geom:
		v.co.rotate(rot)
		v.co += off


def chunk(seed):
	rng = random.Random(seed)
	bm = bmesh.new()
	kinds = ["plate"] * 5 + ["beam"] * 3 + ["pipe"] * 3
	for kind in kinds:
		piece(bm, kind, rng)
	bmesh.ops.triangulate(bm, faces=bm.faces[:])
	mesh = bpy.data.meshes.new("scrap_%d" % seed)
	bm.to_mesh(mesh)
	bm.free()
	obj = bpy.data.objects.new("scrap_chunk_%d" % seed, mesh)
	bpy.context.scene.collection.objects.link(obj)
	# tamanho e centro
	pts = [v.co for v in mesh.vertices]
	lo = Vector([min(p[i] for p in pts) for i in range(3)])
	hi = Vector([max(p[i] for p in pts) for i in range(3)])
	k = SIZE / max(hi - lo)
	c = (lo + hi) / 2
	for v in mesh.vertices:
		v.co = (v.co - c) * k
	# UV: projeção de cubo (a textura de chapa enferrujada repete bem)
	bpy.context.view_layer.objects.active = obj
	for o in bpy.context.scene.objects:
		o.select_set(o == obj)
	bpy.ops.object.mode_set(mode="EDIT")
	bpy.ops.mesh.select_all(action="SELECT")
	bpy.ops.uv.cube_project(cube_size=1.5)
	bpy.ops.object.mode_set(mode="OBJECT")
	mat = bpy.data.materials.new("scrap")
	mesh.materials.append(mat)
	for p in mesh.polygons:
		p.use_smooth = False
	return obj


def export(obj, path):
	os.makedirs(os.path.dirname(path), exist_ok=True)
	for o in bpy.context.scene.objects:
		o.select_set(o == obj)
	bpy.ops.wm.collada_export(filepath=path, selected=True, apply_modifiers=True, triangulate=True,
		use_texture_copies=False, include_animations=False)
	text = open(path, encoding="utf-8").read()
	text = re.sub(r"<init_from>(?:file://)?/[^<]*/([^/<]+)</init_from>", r"<init_from>\1</init_from>", text)
	open(path, "w", encoding="utf-8").write(text)
	if text.count("<triangles") != 1:
		sys.exit("%s: esperava um bloco <triangles>" % path)


def main():
	bpy.ops.wm.read_factory_settings(use_empty=True)
	for n in (1, 2, 3):
		obj = chunk(n * 7919)
		path = os.path.join(OUT, "scrap_chunk_%d.dae" % n)
		export(obj, path)
		print("gravado", path, len(obj.data.polygons), "triângulos")


main()
