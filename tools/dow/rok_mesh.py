"""Rok Ork: asteroide adaptado que os Orks jogam no campo de batalha cheio de
garotos (poder "Lançar Rok" do Mek Shop, tools/dow/factions.py; entrega
special/orks/rok, ReinforcementDelivery).

Uma rocha irregular e pontuda (icosfera deformada por ruído e esticada para a
ponta da frente) com chapas, vigas e canos de sucata pregados por cima (as
mesmas peças da Chuva de Sucata, tools/dow/scrap_mesh.py). Uma malha só, uma
textura: art/textures/skins/props/orks/rok.png, rocha na metade esquerda e a
chapa enferrujada do Trukk na direita.

Grava art/meshes/props/orks/rok.dae: ~20 m de comprimento, Z para cima,
origem no ponto de impacto (a ponta enterrada uns 4 m no chão).

Uso (na pasta do mod):
  python3 tools/dow/rok_mesh.py --texture        (numpy e PIL: a textura)
  blender -b --python tools/dow/rok_mesh.py      (a malha)
"""
import math
import os
import random
import re
import sys

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MESH = os.path.join(MOD, "art", "meshes", "props", "orks", "rok.dae")
TEXTURE = os.path.join(MOD, "art", "textures", "skins", "props", "orks", "rok.png")
LENGTH = 20.0   # metros, da ponta à traseira
SINK = 4.0      # metros enterrados no impacto


def texture():
	"""Rocha (ruído em várias escalas, rachaduras escuras) | chapa do Trukk."""
	import numpy as np
	from PIL import Image
	n = 1024
	rng = np.random.default_rng(41)

	def octave(cells):
		g = rng.random((cells + 1, cells + 1))
		img = Image.fromarray((g * 255).astype(np.uint8)).resize((n // 2, n), Image.BICUBIC)
		return np.asarray(img, float) / 255
	rock = sum(octave(c) * w for c, w in ((4, 0.35), (12, 0.3), (40, 0.2), (130, 0.15)))
	cracks = np.abs(octave(18) - 0.5) < 0.025
	base = np.array((0.36, 0.31, 0.27))
	col = base[None, None] * (0.6 + 0.8 * rock[..., None])
	col[cracks] *= 0.45
	# veios avermelhados (minério) e fuligem do reentrar na atmosfera
	vein = octave(8) > 0.72
	col[vein] = col[vein] * 0.7 + np.array((0.35, 0.14, 0.08)) * 0.3
	left = np.clip(col, 0, 1)
	metal = Image.open(os.path.join(MOD, "art", "textures", "skins", "vehicle", "orks", "trukk.png")).convert("RGB")
	right = np.asarray(metal.resize((n // 2, n), Image.LANCZOS), float) / 255
	out = np.concatenate((left, right), 1)
	os.makedirs(os.path.dirname(TEXTURE), exist_ok=True)
	Image.fromarray((out * 255 + 0.5).astype(np.uint8)).save(TEXTURE)
	print("gravado", TEXTURE)


def mesh():
	import bmesh
	import bpy
	from mathutils import Euler, Vector, noise

	bpy.ops.wm.read_factory_settings(use_empty=True)
	rng = random.Random(1337)
	bm = bmesh.new()
	# --- a rocha
	rock = bmesh.ops.create_icosphere(bm, subdivisions=4, diameter=1.0)["verts"]
	for v in rock:
		p = v.co.normalized()
		lump = 1 + 0.28 * noise.noise(p * 1.7) + 0.12 * noise.noise(p * 4.3) + 0.05 * noise.noise(p * 9.0)
		q = p * lump
		# esticada no X, com a ponta da frente (x > 0) afinando
		q.x *= 1.9
		if q.x > 0:
			t = q.x / 1.9
			q.y *= 1 - 0.55 * t
			q.z *= 1 - 0.55 * t
		v.co = q
	# --- sucata pregada na metade de trás e em cima
	for i in range(14):
		kind = ("plate", "plate", "beam", "pipe")[i % 4]
		if kind == "plate":
			geom = bmesh.ops.create_cube(bm, size=1.0)["verts"]
			s = Vector((rng.uniform(0.5, 0.9), rng.uniform(0.4, 0.8), 0.05))
		elif kind == "beam":
			geom = bmesh.ops.create_cube(bm, size=1.0)["verts"]
			s = Vector((rng.uniform(0.9, 1.4), 0.1, 0.1))
		else:
			geom = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, diameter1=0.5, diameter2=0.5, depth=1.0)["verts"]
			s = Vector((0.14, 0.14, rng.uniform(0.8, 1.3)))
		# ponto na superfície da rocha (atrás e em cima) e a normal de lá
		a = rng.uniform(-math.pi, math.pi)
		b = rng.uniform(0.2, 1.3)
		d = Vector((-abs(math.cos(b)) * rng.uniform(0.2, 1.0) - 0.1, math.sin(a) * math.sin(b), abs(math.cos(a)) * math.sin(b) + 0.2)).normalized()
		hit = max(rock, key=lambda v: v.co.normalized().dot(d))
		nrm = hit.co.normalized()
		rot = nrm.to_track_quat("Z", "Y").to_euler()
		spin = Euler((0, 0, rng.uniform(0, math.pi)))
		for v in geom:
			c = Vector((v.co.x * s.x, v.co.y * s.y, v.co.z * s.z))
			c.rotate(spin)
			c.rotate(rot)
			v.co = c + hit.co * 1.02
	bmesh.ops.triangulate(bm, faces=bm.faces[:])
	bm.faces.ensure_lookup_table()
	me = bpy.data.meshes.new("rok")
	bm.to_mesh(me)
	bm.free()
	obj = bpy.data.objects.new("rok", me)
	bpy.context.scene.collection.objects.link(obj)
	# tamanho: comprimento LENGTH, ponta da frente para baixo (cai de bico) e enterrada
	pts = [v.co for v in me.vertices]
	k = LENGTH / (max(p.x for p in pts) - min(p.x for p in pts))
	tilt = Euler((0, math.radians(32), 0))
	for v in me.vertices:
		c = v.co * k
		c.rotate(tilt)
		v.co = c
	zmin = min(v.co.z for v in me.vertices)
	tip = min(me.vertices, key=lambda v: v.co.z).co.copy()
	for v in me.vertices:
		v.co = v.co - Vector((tip.x, tip.y, zmin + SINK))
	# UV: projeção de cubo; rocha na metade esquerda, sucata na direita
	bpy.context.view_layer.objects.active = obj
	obj.select_set(True)
	bpy.ops.object.mode_set(mode="EDIT")
	bpy.ops.mesh.select_all(action="SELECT")
	bpy.ops.uv.cube_project(cube_size=4.0)
	bpy.ops.object.mode_set(mode="OBJECT")
	uv = me.uv_layers.active.data
	n_rock_tris = sum(1 for p in me.polygons if all(i < len(rock) for i in p.vertices))
	for p in me.polygons:
		is_rock = all(i < len(rock) for i in p.vertices)
		for li in p.loop_indices:
			u, w = uv[li].uv
			u = u - math.floor(u)
			w = w - math.floor(w)
			uv[li].uv = (u * 0.5 + (0 if is_rock else 0.5), w)
		p.use_smooth = is_rock
	mat = bpy.data.materials.new("rok")
	me.materials.append(mat)
	os.makedirs(os.path.dirname(MESH), exist_ok=True)
	bpy.ops.wm.collada_export(filepath=MESH, selected=True, apply_modifiers=True, triangulate=True,
		use_texture_copies=False, include_animations=False)
	text = open(MESH, encoding="utf-8").read()
	text = re.sub(r"<init_from>(?:file://)?/[^<]*/([^/<]+)</init_from>", r"<init_from>\1</init_from>", text)
	open(MESH, "w", encoding="utf-8").write(text)
	if text.count("<triangles") != 1:
		sys.exit("%s: esperava um bloco <triangles>" % MESH)
	pts = [v.co for v in me.vertices]
	print("gravado", MESH, len(me.polygons), "triângulos, rocha", n_rock_tris,
		"caixa", [round(max(p[i] for p in pts) - min(p[i] for p in pts), 1) for i in range(3)])


if "--texture" in sys.argv:
	texture()
else:
	mesh()
