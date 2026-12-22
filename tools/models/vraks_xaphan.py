"""Arqui-Diácono Xaphan (herói de Vraks, tools/dow/vraks.py): as peças
próprias, modeladas aqui, sem arquivo de origem, como em marines_crozius.py.

  - vraks_xaphan_mitre: a mitra carmim com a coroa de ouro, as faixas de ouro
    e o halo de espinhos dourados atrás da cabeça (retrato vraks/r2c0 e a
    cinemática vraks/01). Vai no ponto "helmet" da malha do Comissário
    (imperial_commissar.dae): origem no osso prop-helmet, +Z para cima, o
    rosto para -Y; a coroa cobre o quepe do Comissário (que vai até +0,48 em
    Y, atrás) e o halo fica atrás da cabeça (+Y).
  - vraks_xaphan_staff: o cajado-relicário: haste negra com anéis de latão,
    no alto um relicário de ouro com uma caveira dentro, o sol de espinhos e a
    estrela de oito pontas do Caos. Padrão das armas do mod: ponta para +Z,
    origem no punho (ponto "weapon_R").

A cor vem de uma paleta pequena (cada peça no meio de uma faixa da textura).
As medidas são as da malha do Comissário (3,93 de altura; cabeça ~0,34 de
raio, topo a 0,24 acima do prop-helmet).

Grava art/meshes/props/vraks/*.dae, art/textures/skins/props/vraks/*.png e
art/actors/props/units/vraks/*.xml.

Uso (na pasta do mod):  blender -b --python tools/models/vraks_xaphan.py
"""
import math
import os

import bmesh
import bpy

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

PALETTE = {
	"crimson": (0.40, 0.04, 0.04),
	"gold": (0.86, 0.66, 0.26),
	"dark_gold": (0.52, 0.36, 0.12),
	"bone": (0.80, 0.75, 0.62),
	"black": (0.07, 0.06, 0.06),
	"parchment": (0.78, 0.70, 0.52),
	"ember": (1.0, 0.55, 0.15),
	"steel": (0.45, 0.45, 0.47),     # 8 cores: a textura precisa de largura potência de dois
}
KEYS = list(PALETTE)


def tag(bm, faces, key):
	uv = bm.loops.layers.uv.verify()
	u = ((KEYS.index(key) + 0.5) / len(KEYS), 0.5)
	for f in faces:
		for loop in f.loops:
			loop[uv].uv = u


def faces_of(verts):
	return {f for v in verts for f in v.link_faces}


def cone(bm, r0, r1, z0, z1, key, seg=12, center=(0, 0), scale=(1, 1)):
	# Blender 2.80: "diameter1/2" funcionam como raio (radius1/2 nas versões novas).
	try:
		res = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r0, radius2=r1, depth=z1 - z0)
	except TypeError:
		res = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, diameter1=r0, diameter2=r1, depth=z1 - z0)
	bmesh.ops.scale(bm, vec=(scale[0], scale[1], 1), verts=res["verts"])
	bmesh.ops.translate(bm, verts=res["verts"], vec=(center[0], center[1], (z0 + z1) / 2))
	tag(bm, faces_of(res["verts"]), key)
	return res["verts"]


def sphere(bm, r, center, scale, key, seg=10):
	try:
		res = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=7, radius=r)
	except TypeError:
		res = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=7, diameter=r)
	bmesh.ops.scale(bm, vec=scale, verts=res["verts"])
	bmesh.ops.translate(bm, verts=res["verts"], vec=center)
	tag(bm, faces_of(res["verts"]), key)


def box(bm, size, center, key):
	res = bmesh.ops.create_cube(bm, size=1.0)
	bmesh.ops.scale(bm, vec=size, verts=res["verts"])
	bmesh.ops.translate(bm, verts=res["verts"], vec=center)
	tag(bm, faces_of(res["verts"]), key)


def plate(bm, outline, thick, key, axis="y", at=0.0):
	"""Polígono extrudado: no plano XZ (axis y, espessura em Y) ou YZ (axis x)."""
	if axis == "y":
		verts = [bm.verts.new((a, at - thick / 2, b)) for a, b in outline]
		vec = (0, thick, 0)
	else:
		verts = [bm.verts.new((at - thick / 2, a, b)) for a, b in outline]
		vec = (thick, 0, 0)
	face = bm.faces.new(verts)
	res = bmesh.ops.extrude_face_region(bm, geom=[face])
	moved = [e for e in res["geom"] if isinstance(e, bmesh.types.BMVert)]
	bmesh.ops.translate(bm, verts=moved, vec=vec)
	tag(bm, faces_of(moved) | {face}, key)


def loft(bm, rings, key):
	"""Superfície fechada por anéis [(z, [(x, y), ...]), ...] com o mesmo número de pontos."""
	layers = [[bm.verts.new((x, y, z)) for x, y in pts] for z, pts in rings]
	n = len(layers[0])
	faces = []
	for a, b in zip(layers, layers[1:]):
		for i in range(n):
			j = (i + 1) % n
			faces.append(bm.faces.new((a[i], a[j], b[j], b[i])))
	faces.append(bm.faces.new(list(reversed(layers[0]))))
	faces.append(bm.faces.new(layers[-1]))
	tag(bm, faces, key)


def ellipse(rx, ry, n=16, cy=0.0, squash_top=1.0):
	return [(rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n) * squash_top) for i in range(n)]


def star(bm, r_out, r_in, points, center, thick, key, axis="y", rot=0.0):
	cx, cz = center
	outline = []
	for i in range(points * 2):
		r = r_out if i % 2 == 0 else r_in
		a = rot + math.pi * i / points
		outline.append((cx + r * math.sin(a), cz + r * math.cos(a)))
	plate(bm, outline, thick, key, axis=axis)


# ------------------------------------------------------------------ mitra
def mitre():
	bm = bmesh.new()
	cy = 0.10                       # centro do quepe (a copa vai para trás)
	z0 = -0.15                      # a coroa assenta na faixa do quepe, acima dos olhos
	# Coroa de ouro (faixa elíptica) sobre a testa.
	loft(bm, [(z0, ellipse(0.36, 0.44, cy=cy)), (z0 + 0.2, ellipse(0.37, 0.45, cy=cy))], "gold")
	for i in range(8):              # pontas da coroa
		a = 2 * math.pi * (i + 0.5) / 8
		x, y = 0.37 * math.cos(a), cy + 0.45 * math.sin(a)
		cone(bm, 0.05, 0.0, z0 + 0.2, z0 + 0.33, "gold", seg=6, center=(x, y))
	# Corpo da mitra: da coroa a uma crista estreita (larga de frente, fina de lado).
	rings = []
	for k, z in enumerate((z0 + 0.19, 0.18, 0.36, 0.52, 0.68)):
		t = k / 4
		rx = 0.35 * (1 - 0.45 * t * t)
		ry = 0.42 * (1 - 0.9 * t)
		rings.append((z, ellipse(rx, max(ry, 0.035), cy=cy)))
	loft(bm, rings, "crimson")
	# Faixas de ouro: a vertical da frente e de trás e a transversal.
	for side in (1, -1):
		plate(bm, [(-0.05, z0 + 0.15), (0.05, z0 + 0.15), (0.035, 0.66), (-0.035, 0.66)], 0.03, "gold", at=cy + side * 0.27)
	loft(bm, [(0.12, ellipse(0.35, 0.37, cy=cy)), (0.18, ellipse(0.345, 0.35, cy=cy))], "gold")
	sphere(bm, 0.055, (0, cy, 0.72), (1, 1, 1.2), "gold")         # pomo no alto
	# Halo de espinhos atrás da cabeça (no plano XZ, atrás da coroa).
	hy, hz = cy + 0.52, 0.30
	n = 16
	# Anel vazado: trapézios entre os raios 0,44 e 0,50.
	seg = 32
	for k in range(seg):
		a0, a1 = 2 * math.pi * k / seg, 2 * math.pi * (k + 1) / seg
		quad = [(0.44 * math.sin(a0), hz + 0.44 * math.cos(a0)), (0.50 * math.sin(a0), hz + 0.50 * math.cos(a0)),
			(0.50 * math.sin(a1), hz + 0.50 * math.cos(a1)), (0.44 * math.sin(a1), hz + 0.44 * math.cos(a1))]
		plate(bm, quad, 0.04, "dark_gold", at=hy)
	for i in range(n):
		a = 2 * math.pi * (i + 0.25) / n
		length = 0.85 if i % 2 == 0 else 0.68
		outline = [(0.47 * math.sin(a - 0.07), hz + 0.47 * math.cos(a - 0.07)), (length * math.sin(a), hz + length * math.cos(a)),
			(0.47 * math.sin(a + 0.07), hz + 0.47 * math.cos(a + 0.07))]
		plate(bm, outline, 0.03, "gold", at=hy + 0.01)
	return bm


# ----------------------------------------------------------------- cajado
def staff():
	bm = bmesh.new()
	cone(bm, 0.045, 0.045, -1.15, 2.05, "black", seg=8)            # haste
	for z in (-1.05, -0.35, 0.35, 1.05, 1.75):
		cone(bm, 0.07, 0.07, z - 0.035, z + 0.035, "dark_gold", seg=8)
	cone(bm, 0.075, 0.0, -1.35, -1.15, "dark_gold", seg=8)          # ponteira
	cone(bm, 0.06, 0.13, 2.05, 2.15, "gold", seg=8)                 # base do relicário
	# Relicário: gaiola de ouro com a caveira e a brasa dentro.
	for x in (-0.12, 0.12):
		for y in (-0.12, 0.12):
			box(bm, (0.03, 0.03, 0.42), (x, y, 2.36), "gold")
	box(bm, (0.30, 0.30, 0.04), (0, 0, 2.15), "gold")
	box(bm, (0.30, 0.30, 0.04), (0, 0, 2.57), "gold")
	sphere(bm, 0.10, (0, 0, 2.36), (0.85, 0.9, 1.0), "bone")
	for x in (-0.04, 0.04):
		sphere(bm, 0.025, (x, 0.085, 2.38), (1, 0.6, 1), "black")
	sphere(bm, 0.06, (0, 0, 2.25), (1, 1, 0.6), "ember")
	cone(bm, 0.17, 0.0, 2.59, 2.78, "gold", seg=4)                  # telhado
	# Sol de espinhos em volta do topo e a estrela do Caos em cima.
	for axis in ("y", "x"):
		ring = []
		for i in range(24):
			a = math.pi * i / 12
			r = 0.42 if i % 2 == 0 else 0.30
			ring.append((r * math.sin(a), 2.36 + r * math.cos(a)))
		plate(bm, ring, 0.025, "dark_gold", axis=axis)
	plate(bm, [(0.22 * math.sin(math.pi * i / 8), 2.36 + 0.22 * math.cos(math.pi * i / 8)) for i in range(16)], 0.035, "gold", axis="y")
	star(bm, 0.22, 0.07, 8, (0, 3.0), 0.04, "gold")
	sphere(bm, 0.05, (0, 0, 3.0), (1, 1.4, 1), "crimson")
	# Corrente com o selo (pergaminho) pendurado do relicário.
	for k in range(5):
		sphere(bm, 0.025, (0.16, 0, 2.10 - k * 0.07), (1, 0.5, 1.3), "dark_gold", seg=6)
	box(bm, (0.12, 0.02, 0.22), (0.16, 0, 1.66), "parchment")
	return bm


# --------------------------------------------------------------- arquivos
def palette_png(name, path):
	w, h = 8 * len(KEYS), 8
	img = bpy.data.images.new(name, w, h)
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
<!-- %s: tools/models/%s. -->
<actor version="1">
	<castshadow/>
	<group>
		<variant frequency="1" name="Base">
			<mesh>props/%s/%s.dae</mesh>
			<textures>
				<texture file="props/%s/%s.png" name="baseTex"/>
			</textures>
		</variant>
	</group>
	<material>basic_trans.xml</material>
</actor>
'''


def export(name, bm, note, folder="vraks", script="vraks_xaphan.py"):
	"""Grava a peça em art/meshes/props/<folder>/ (textura e actor ao lado)."""
	bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
	mesh = bpy.data.meshes.new(name)
	bm.to_mesh(mesh)
	bm.free()
	o = bpy.data.objects.new(name, mesh)
	bpy.context.scene.collection.objects.link(o)
	o.data.materials.append(bpy.data.materials.new(name))
	png = os.path.join(MOD, "art/textures/skins/props", folder, name + ".png")
	os.makedirs(os.path.dirname(png), exist_ok=True)
	palette_png(name, png)
	dae = os.path.join(MOD, "art/meshes/props", folder, name + ".dae")
	os.makedirs(os.path.dirname(dae), exist_ok=True)
	for other in bpy.context.scene.objects:
		other.select_set(False)
	o.select_set(True)
	bpy.context.view_layer.objects.active = o
	bpy.ops.wm.collada_export(filepath=dae, selected=True, apply_modifiers=True, triangulate=True)
	actor = os.path.join(MOD, "art/actors/props/units", folder, name + ".xml")
	os.makedirs(os.path.dirname(actor), exist_ok=True)
	open(actor, "w", encoding="utf-8").write(ACTOR % (note, script, folder, name, folder, name))
	print("@@", name, len(o.data.polygons), "faces ->", dae)


def main():
	bpy.ops.wm.read_factory_settings(use_empty=True)
	export("vraks_xaphan_mitre", mitre(), "Mitra e halo de espinhos do Arqui-Diácono Xaphan (ponto helmet)")
	export("vraks_xaphan_staff", staff(), "Cajado-relicário do Arqui-Diácono Xaphan (ponto weapon_R)")


# Só quando rodado direto (tools/models/legion_weapons.py importa as funções daqui).
if __name__ == "__main__":
	main()
