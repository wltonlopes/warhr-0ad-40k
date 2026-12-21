"""Paraquedas dos reforços da Valkyrie (poder "Chamar Reforços" do Lord
General, tools/dow/mechanics.py; carga special/imperial/paratroopers).

Três velames (cúpulas achatadas com as cordas descendo até o soldado), em
triângulo, e um ponto de encaixe "prop-trooperN" embaixo de cada um: o actor
props/special/imperial_paratroopers.xml pendura ali um guarda Cadiano.

Grava art/meshes/props/imperial/paratroop_chutes.dae (textura do paraquedas
do contêiner: props/parachute.png). Z para cima, origem no chão do grupo
(os pés dos soldados em z = 0).

Uso (na pasta do mod):
  blender -b --python tools/dow/paratroop_mesh.py
"""
import math
import os
import re
import sys

import bmesh
import bpy
from mathutils import Vector

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(MOD, "art", "meshes", "props", "imperial", "paratroop_chutes.dae")
SPOTS = [(0.0, 2.6), (-2.6, -1.6), (2.6, -1.6)]   # soldados (x, y), metros
CANOPY_R = 2.4      # raio do velame
CANOPY_Z = 7.2      # altura da borda do velame acima dos pés
HARNESS_Z = 2.6     # onde as cordas se juntam (ombros do soldado)


def canopy(bm, cx, cy):
	"""Cúpula achatada (meia esfera de 16 x 6) e oito cordas até o arnês."""
	rings, segs = 6, 16
	verts = []
	for i in range(rings + 1):
		a = (i / rings) * (math.pi / 2)
		r, z = CANOPY_R * math.cos(a), CANOPY_Z + 1.3 * math.sin(a)
		ring = [bm.verts.new((cx + r * math.cos(2 * math.pi * j / segs), cy + r * math.sin(2 * math.pi * j / segs), z)) for j in range(segs)]
		verts.append(ring)
	for i in range(rings):
		for j in range(segs):
			k = (j + 1) % segs
			bm.faces.new((verts[i][j], verts[i][k], verts[i + 1][k], verts[i + 1][j]))
	# cordas: tiras finas da borda ao arnês (duas faces, visíveis dos dois lados)
	hub = Vector((cx, cy, HARNESS_Z))
	for j in range(0, segs, 2):
		top = verts[0][j].co
		side = (top - hub).cross(Vector((0, 0, 1))).normalized() * 0.03
		a = bm.verts.new(top - side)
		b = bm.verts.new(top + side)
		c = bm.verts.new(hub + side)
		d = bm.verts.new(hub - side)
		bm.faces.new((a, b, c, d))
		# verso com vértices próprios (o bmesh não aceita a mesma face ao contrário)
		bm.faces.new([bm.verts.new(v.co) for v in (d, c, b, a)])


def main():
	bpy.ops.wm.read_factory_settings(use_empty=True)
	bm = bmesh.new()
	for x, y in SPOTS:
		canopy(bm, x, y)
	bmesh.ops.triangulate(bm, faces=bm.faces[:])
	me = bpy.data.meshes.new("paratroop_chutes")
	bm.to_mesh(me)
	bm.free()
	obj = bpy.data.objects.new("paratroop_chutes", me)
	bpy.context.scene.collection.objects.link(obj)
	bpy.context.view_layer.objects.active = obj
	obj.select_set(True)
	bpy.ops.object.mode_set(mode="EDIT")
	bpy.ops.mesh.select_all(action="SELECT")
	bpy.ops.uv.cube_project(cube_size=2.5)
	bpy.ops.object.mode_set(mode="OBJECT")
	me.materials.append(bpy.data.materials.new("parachute"))
	# pontos de encaixe dos soldados, filhos da malha (o conversor do jogo lê
	# os nós "prop-<nome>" de malhas estáticas)
	empties = []
	for n, (x, y) in enumerate(SPOTS, 1):
		e = bpy.data.objects.new("prop-trooper%d" % n, None)
		e.location = (x, y, 0.0)
		e.parent = obj
		bpy.context.scene.collection.objects.link(e)
		empties.append(e)
	for o in bpy.context.scene.objects:
		o.select_set(True)
	os.makedirs(os.path.dirname(OUT), exist_ok=True)
	bpy.ops.wm.collada_export(filepath=OUT, selected=True, apply_modifiers=True, triangulate=True,
		use_texture_copies=False, include_animations=False)
	text = open(OUT, encoding="utf-8").read()
	text = re.sub(r"<init_from>(?:file://)?/[^<]*/([^/<]+)</init_from>", r"<init_from>\1</init_from>", text)
	open(OUT, "w", encoding="utf-8").write(text)
	if text.count("<triangles") != 1:
		sys.exit("%s: esperava um bloco <triangles>" % OUT)
	print("gravado", OUT, len(me.polygons), "triângulos,", text.count("prop-trooper") // 2, "pontos de encaixe")


main()
