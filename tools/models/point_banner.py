"""Mastro e pano do estandarte do ponto estratégico (simulation/components/CaptureBanner.js).

O pano (dois lados, com uma leve ondulação) usa a textura da facção, feita por
tools/dow/point_banners.py; o mastro tem o pomo e os anéis na cor do jogador.
Origem no chão, frente em -Y, Z para cima. A entidade inteira sobe de dentro
do pedestal, então o mastro só precisa ir até o alto.

Grava art/meshes/props/dow/banner_{cloth,pole}.dae,
art/textures/skins/props/dow/banner_pole.png e
art/actors/props/special/dow/banner_pole.xml.

Uso (na pasta do mod):  blender -b --python tools/models/point_banner.py
"""
import math
import os

import bmesh
import bpy

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
TOP, SIDE = 13.0, 5.6        # alto do pano e lado dele (a textura é quadrada)
NX, NZ = 8, 8
# metal e ouro opacos; "team" com alfa 0 recebe a cor do jogador (player_trans)
PALETTE = {"iron": (0.20, 0.19, 0.18, 1.0), "gold": (0.62, 0.45, 0.18, 1.0), "team": (0.75, 0.75, 0.75, 0.0)}
KEYS = list(PALETTE)


def add(name, bm):
	bmesh.ops.recalc_face_normals(bm, faces=bm.faces) if name.endswith("pole") else None
	mesh = bpy.data.meshes.new(name)
	bm.to_mesh(mesh)
	bm.free()
	mesh.materials.append(bpy.data.materials.new(name))
	o = bpy.data.objects.new(name, mesh)
	bpy.context.scene.collection.objects.link(o)
	for other in bpy.context.scene.objects:
		other.select_set(other == o)
	bpy.context.view_layer.objects.active = o
	for p in mesh.polygons:
		p.use_smooth = True
	path = os.path.join(MOD, "art/meshes/props/dow", name + ".dae")
	os.makedirs(os.path.dirname(path), exist_ok=True)
	bpy.ops.wm.collada_export(filepath=path, selected=True, apply_modifiers=True, triangulate=True)
	print("@@", name, len(mesh.polygons), "faces")


def cloth():
	bm = bmesh.new()
	uv = bm.loops.layers.uv.verify()
	for back in (False, True):
		grid = []
		for j in range(NZ + 1):
			t = j / NZ                       # 0 no alto, 1 na barra
			row = []
			for i in range(NX + 1):
				s = i / NX
				loose = max(0.0, t - 0.2) / 0.8   # a placa do alto é rígida
				y = -0.26 - loose * (0.36 + 0.22 * math.sin(s * math.pi * 2.2 + 0.5) + 0.12 * math.sin(t * 5.0))
				row.append((bm.verts.new(((s - 0.5) * SIDE, y + (0.03 if back else 0.0), TOP - t * SIDE)), s, t))
			grid.append(row)
		for j in range(NZ):
			for i in range(NX):
				quad = [grid[j][i], grid[j + 1][i], grid[j + 1][i + 1], grid[j][i + 1]]
				if back:
					quad.reverse()
				f = bm.faces.new([q[0] for q in quad])
				for loop, (_v, s, t) in zip(f.loops, quad):
					# atrás a imagem é espelhada, para o nome continuar legível
					loop[uv].uv = (1 - s if back else s, 1 - t)
	add("banner_cloth", bm)


def pole():
	bm = bmesh.new()
	uv = bm.loops.layers.uv.verify()

	def part(key, make, center, rot=None, **kw):
		verts = make(bm, **kw)["verts"]
		if rot:
			for v in verts:
				v.co.x, v.co.z = v.co.z, v.co.x
		bmesh.ops.translate(bm, verts=verts, vec=center)
		for f in {f for v in verts for f in v.link_faces}:
			for loop in f.loops:
				loop[uv].uv = ((KEYS.index(key) + 0.5) / len(KEYS), 0.5)
	cone, ball = bmesh.ops.create_cone, bmesh.ops.create_uvsphere
	part("iron", cone, (0, 0, 6.6), cap_ends=True, segments=10, radius1=0.2, radius2=0.14, depth=13.2)
	for z in (4.4, 6.6):
		part("gold", cone, (0, 0, z), cap_ends=True, segments=10, radius1=0.27, radius2=0.27, depth=0.22)
	part("team", cone, (0, 0, 5.5), cap_ends=True, segments=10, radius1=0.25, radius2=0.25, depth=0.9)
	part("iron", cone, (0, -0.1, TOP - 0.35), rot=True, cap_ends=True, segments=8, radius1=0.1, radius2=0.1, depth=SIDE * 0.9)
	part("gold", cone, (0, 0, 13.25), cap_ends=True, segments=10, radius1=0.3, radius2=0.2, depth=0.25)
	part("team", ball, (0, 0, 13.7), u_segments=12, v_segments=8, radius=0.42)
	part("gold", cone, (0, 0, 14.35), cap_ends=True, segments=8, radius1=0.16, radius2=0.0, depth=0.6)
	add("banner_pole", bm)


def palette_png():
	w, h = 64, 8
	img = bpy.data.images.new("banner_pole", w, h, alpha=True)
	img.alpha_mode = "STRAIGHT"
	img.pixels = [c for _y in range(h) for x in range(w) for c in PALETTE[KEYS[min(len(KEYS) - 1, x * len(KEYS) // w)]]]
	img.filepath_raw = os.path.join(MOD, "art/textures/skins/props/dow/banner_pole.png")
	img.file_format = "PNG"
	img.save()


ACTOR = '''<?xml version="1.0" encoding="utf-8"?>
<!-- Mastro do estandarte do ponto estratégico, com o pomo na cor do jogador: tools/models/point_banner.py. -->
<actor version="1">
	<castshadow/>
	<group>
		<variant name="Base">
			<mesh>props/dow/banner_pole.dae</mesh>
			<textures>
				<texture file="props/dow/banner_pole.png" name="baseTex"/>
			</textures>
		</variant>
	</group>
	<material>player_trans.xml</material>
</actor>
'''

bpy.ops.wm.read_factory_settings(use_empty=True)
os.makedirs(os.path.join(MOD, "art/textures/skins/props/dow"), exist_ok=True)
cloth()
pole()
palette_png()
path = os.path.join(MOD, "art/actors/props/special/dow/banner_pole.xml")
os.makedirs(os.path.dirname(path), exist_ok=True)
open(path, "w", encoding="utf-8").write(ACTOR)
