"""Lâmina ritual dos Tzaangors (Thousand Sons): modelada aqui a partir da ficha
"Ficha de Tzaangors de Tzeentch" (Arma Cerimonial): foice larga de aço, guarda
de ouro com pontas e o olho de âmbar no meio, cabo de couro com pomo.

Padrão das lâminas do mod: lâmina para +Z (gume para -Y, a frente), origem no
punho. A cor vem de uma paleta pequena, como em marines_crozius.py.

Grava art/meshes/props/chaos/tzaangor_blade.dae,
art/textures/skins/props/chaos/tzaangor_blade.png e
art/actors/props/units/weapons/tzaangor_blade.xml.

Uso (na pasta do mod):  blender -b --python tools/models/tzaangor_blade.py
"""
import math
import os

import bmesh
import bpy

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
NAME = "tzaangor_blade"
SCALE = 1.3
PALETTE = {"steel": (0.50, 0.50, 0.54), "edge": (0.80, 0.80, 0.83), "gold": (0.78, 0.55, 0.18), "leather": (0.17, 0.12, 0.10),
	"amber": (0.95, 0.42, 0.06)}
KEYS = list(PALETTE)
STEPS = 12


def tag(bm, faces, key):
	uv = bm.loops.layers.uv.verify()
	for f in faces:
		for loop in f.loops:
			loop[uv].uv = ((KEYS.index(key) + 0.5) / len(KEYS), 0.5)


def solid(bm, make, key, center, **kw):
	res = make(bm, **kw)
	bmesh.ops.translate(bm, verts=res["verts"], vec=center)
	tag(bm, {f for v in res["verts"] for f in v.link_faces}, key)
	return res["verts"]


def blade(bm):
	"""Foice: seções ao longo de um arco; costas grossas, gume em zero."""
	rows = []
	for i in range(STEPS + 1):
		t = i / STEPS
		a = math.radians(10 + 98 * t)
		# linha das costas: arco que sai do cabo e cai para a frente
		y, z = 0.55 - 1.05 * (1 - math.cos(a)) - 0.55, 0.62 + 1.25 * math.sin(a)
		wide = 0.50 * math.sin(math.pi * min(1.0, 0.22 + 0.78 * t)) ** 0.8 if t < 1 else 0.0
		n = (-math.cos(a) * 0.55 - 0.25, -math.sin(a))   # para dentro da curva
		k = math.hypot(*n)
		at = lambda s: (y + n[0] / k * wide * s, z + n[1] / k * wide * s)
		th = 0.055 * (1 - 0.8 * t)
		(by, bz), (my, mz), (ey, ez) = at(0), at(0.62), at(1.0)
		rows.append([bm.verts.new(p) for p in ((th, by, bz), (th * 0.7, my, mz), (0, ey, ez), (-th * 0.7, my, mz), (-th, by, bz))])
	for a, b in zip(rows, rows[1:]):
		for j in range(5):
			f = bm.faces.new((a[j], a[(j + 1) % 5], b[(j + 1) % 5], b[j]))
			tag(bm, [f], "edge" if j in (1, 2) else "steel")
	tag(bm, [bm.faces.new(rows[0])], "steel")


def build():
	bm = bmesh.new()
	cone, ball = bmesh.ops.create_cone, bmesh.ops.create_uvsphere
	solid(bm, cone, "leather", (0, 0, 0.05), cap_ends=True, segments=8, radius1=0.055, radius2=0.055, depth=0.9)
	for z in (-0.36, 0.42):
		solid(bm, cone, "gold", (0, 0, z), cap_ends=True, segments=8, radius1=0.085, radius2=0.085, depth=0.08)
	solid(bm, cone, "gold", (0, 0, -0.52), cap_ends=True, segments=8, radius1=0.0, radius2=0.08, depth=0.24)
	blade(bm)
	# guarda: disco de ouro de pé, o olho dos dois lados e as pontas em volta
	disc = bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.21)
	bmesh.ops.scale(bm, vec=(0.42, 1, 1), verts=disc["verts"])
	bmesh.ops.translate(bm, verts=disc["verts"], vec=(0, 0, 0.66))
	tag(bm, {f for v in disc["verts"] for f in v.link_faces}, "gold")
	for x in (0.07, -0.07):
		solid(bm, ball, "amber", (x, 0, 0.66), u_segments=8, v_segments=6, radius=0.095)
	for ang in (75, -75, 115, -115):
		res = cone(bm, cap_ends=True, segments=5, radius1=0.07, radius2=0.0, depth=0.26)
		r = math.radians(ang)
		c, s = math.cos(r), math.sin(r)
		for v in res["verts"]:
			y, z = v.co.y, v.co.z + 0.27
			v.co.y, v.co.z = y * c + z * s, -y * s + z * c + 0.66
		tag(bm, {f for v in res["verts"] for f in v.link_faces}, "gold")
	bmesh.ops.scale(bm, vec=(SCALE,) * 3, verts=bm.verts)
	bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])
	bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
	mesh = bpy.data.meshes.new(NAME)
	bm.to_mesh(mesh)
	bm.free()
	o = bpy.data.objects.new(NAME, mesh)
	bpy.context.scene.collection.objects.link(o)
	return o


def palette_png(path):
	w, h = 64, 8
	img = bpy.data.images.new(NAME, w, h)
	img.pixels = [c for _y in range(h) for x in range(w) for c in (*PALETTE[KEYS[x * len(KEYS) // w]], 1.0)]
	img.filepath_raw = path
	img.file_format = "PNG"
	img.save()


ACTOR = '''<?xml version="1.0" encoding="utf-8"?>
<!-- Lâmina ritual dos Tzaangors: tools/models/tzaangor_blade.py. Lâmina para +Z, origem no punho. -->
<actor version="1">
	<castshadow/>
	<group>
		<variant frequency="1" name="Base">
			<mesh>props/chaos/tzaangor_blade.dae</mesh>
			<textures>
				<texture file="props/chaos/tzaangor_blade.png" name="baseTex"/>
			</textures>
		</variant>
	</group>
	<material>basic_trans.xml</material>
</actor>
'''


def main():
	bpy.ops.wm.read_factory_settings(use_empty=True)
	o = build()
	o.data.materials.append(bpy.data.materials.new(NAME))
	for rel in ("art/textures/skins/props/chaos", "art/meshes/props/chaos"):
		os.makedirs(os.path.join(MOD, rel), exist_ok=True)
	palette_png(os.path.join(MOD, "art/textures/skins/props/chaos", NAME + ".png"))
	o.select_set(True)
	bpy.context.view_layer.objects.active = o
	bpy.ops.wm.collada_export(filepath=os.path.join(MOD, "art/meshes/props/chaos", NAME + ".dae"), selected=True, apply_modifiers=True, triangulate=True)
	open(os.path.join(MOD, "art/actors/props/units/weapons", NAME + ".xml"), "w", encoding="utf-8").write(ACTOR)
	print("@@", NAME, len(o.data.polygons), "faces")


main()
