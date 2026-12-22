"""Crozius Arcanum (Capelão dos Astartes): modelado aqui, sem arquivo de origem.

Padrão das lâminas do mod (tools/fps/rig/tripo_weapons.py): cabeça para +Z,
origem no punho. Cabo negro com anéis de latão; na ponta, a águia imperial
de asas abertas (para +Y e -Y) em ouro, com uma caveira de osso no meio e um
espinho no alto. A cor vem de uma paleta pequena (cada peça no meio de uma
faixa da textura), como em chaos_chainaxe.py.

Grava art/meshes/props/marines/marines_crozius.dae,
art/textures/skins/props/marines/marines_crozius.png e
art/actors/props/units/weapons/marines_crozius.xml.

Uso (na pasta do mod):  blender -b --python tools/models/marines_crozius.py
"""
import math
import os

import bmesh
import bpy

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
NAME = "marines_crozius"
# Para mãos de Astartes (~2,7 m, escala 1,5 do corpo do jogo).
SCALE = 1.5

PALETTE = {
	"black": (0.08, 0.08, 0.09),
	"brass": (0.66, 0.50, 0.22),
	"gold": (0.85, 0.66, 0.26),
	"bone": (0.82, 0.78, 0.66),
	"red": (0.45, 0.05, 0.04),
}
KEYS = list(PALETTE)


def tag(bm, faces, key):
	uv = bm.loops.layers.uv.verify()
	u = ((KEYS.index(key) + 0.5) / len(KEYS), 0.5)
	for f in faces:
		for loop in f.loops:
			loop[uv].uv = u


def prism(bm, outline, thick, key, x=0.0):
	"""Polígono no plano YZ, extrudado em X (espessura centrada em x)."""
	verts = [bm.verts.new((x - thick / 2, y, z)) for y, z in outline]
	face = bm.faces.new(verts)
	res = bmesh.ops.extrude_face_region(bm, geom=[face])
	moved = [e for e in res["geom"] if isinstance(e, bmesh.types.BMVert)]
	bmesh.ops.translate(bm, verts=moved, vec=(thick, 0, 0))
	faces = {face} | {f for f in res["geom"] if isinstance(f, bmesh.types.BMFace)}
	for v in moved:
		faces |= set(v.link_faces)
	tag(bm, faces, key)


def cone(bm, r0, r1, z0, z1, key, seg=10):
	res = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r0, radius2=r1, depth=z1 - z0)
	bmesh.ops.translate(bm, verts=res["verts"], vec=(0, 0, (z0 + z1) / 2))
	tag(bm, {f for v in res["verts"] for f in v.link_faces}, key)


def sphere(bm, r, center, scale, key):
	res = bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=7, radius=r)
	bmesh.ops.scale(bm, vec=scale, verts=res["verts"])
	bmesh.ops.translate(bm, verts=res["verts"], vec=center)
	tag(bm, {f for v in res["verts"] for f in v.link_faces}, key)


def wing(side):
	"""Asa da águia (lado +Y ou -Y): penas em degraus que descem para fora."""
	pts = [(0.06, 1.62), (0.18, 1.86), (0.34, 1.98), (0.52, 2.0), (0.62, 1.92)]
	feathers = [(0.60, 1.80), (0.50, 1.76), (0.54, 1.64), (0.42, 1.62), (0.44, 1.50), (0.32, 1.50), (0.30, 1.38), (0.06, 1.46)]
	return [(side * y, z) for y, z in pts + feathers]


def build():
	bm = bmesh.new()
	cone(bm, 0.055, 0.055, -0.4, 1.5, "black")
	for z in (-0.32, 0.3, 0.9, 1.42):
		cone(bm, 0.075, 0.075, z - 0.04, z + 0.04, "brass")
	for z in (-0.15, 0.05):
		cone(bm, 0.065, 0.065, z - 0.06, z + 0.06, "red")
	cone(bm, 0.08, 0.0, -0.65, -0.4, "brass")         # pomo
	for side in (1, -1):
		outline = wing(side)
		if side < 0:
			outline = list(reversed(outline))
		prism(bm, outline, 0.09, "gold")
	sphere(bm, 0.16, (0, 0, 1.72), (0.9, 0.85, 1.0), "bone")   # caveira
	for y in (-0.055, 0.055):                                 # órbitas
		sphere(bm, 0.035, (-0.13, y, 1.75), (0.6, 1.0, 1.0), "black")
	cone(bm, 0.09, 0.0, 1.9, 2.3, "gold", seg=8)               # espinho
	bmesh.ops.scale(bm, vec=(SCALE, SCALE, SCALE), verts=bm.verts)
	bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
	mesh = bpy.data.meshes.new(NAME)
	bm.to_mesh(mesh)
	bm.free()
	o = bpy.data.objects.new(NAME, mesh)
	bpy.context.scene.collection.objects.link(o)
	return o


def palette_png(path):
	# Largura em potência de dois (o jogo recusa 40 x 8); cada faixa fica na mesma fração da largura.
	w, h = 1 << (8 * len(KEYS) - 1).bit_length(), 8
	img = bpy.data.images.new(NAME, w, h)
	px = []
	for _y in range(h):
		for x in range(w):
			c = PALETTE[KEYS[x * len(KEYS) // w]]
			px += [c[0], c[1], c[2], 1.0]
	img.pixels = px
	img.filepath_raw = path
	img.file_format = "PNG"
	img.save()


ACTOR = '''<?xml version="1.0" encoding="utf-8"?>
<!-- Crozius Arcanum (Capelão dos Astartes): tools/models/marines_crozius.py.
     Cabeça para +Z, origem no punho. -->
<actor version="1">
	<castshadow/>
	<group>
		<variant frequency="1" name="Base">
			<mesh>props/marines/marines_crozius.dae</mesh>
			<textures>
				<texture file="props/marines/marines_crozius.png" name="baseTex"/>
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
	png = os.path.join(MOD, "art/textures/skins/props/marines", NAME + ".png")
	os.makedirs(os.path.dirname(png), exist_ok=True)
	palette_png(png)
	dae = os.path.join(MOD, "art/meshes/props/marines", NAME + ".dae")
	os.makedirs(os.path.dirname(dae), exist_ok=True)
	o.select_set(True)
	bpy.context.view_layer.objects.active = o
	bpy.ops.wm.collada_export(filepath=dae, selected=True, apply_modifiers=True, triangulate=True)
	open(os.path.join(MOD, "art/actors/props/units/weapons", NAME + ".xml"), "w", encoding="utf-8").write(ACTOR)
	print("@@", NAME, len(o.data.polygons), "faces ->", dae)


main()
