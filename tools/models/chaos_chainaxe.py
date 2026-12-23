"""Machado-serra do Caos (Berserker de Khorne): modelado aqui, sem arquivo de origem.

Padrão das lâminas do mod (tools/fps/rig/tripo_weapons.py): lâmina para +Z,
origem no punho, largura no eixo Y, espessura em X. Cabo de ferro com anéis de
latão, cabeça em crescente com dentes de serra no gume (+Y), espinho atrás
(-Y) e na ponta, detalhes em vermelho-sangue. A cor vem de uma paleta pequena
(cada peça no meio de uma faixa da textura).

Grava art/meshes/props/chaos/chaos_chainaxe.dae,
art/textures/skins/props/chaos/chaos_chainaxe.png e
art/actors/props/units/weapons/chaos_chainaxe.xml.

Uso (na pasta do mod):  blender -b --python tools/models/chaos_chainaxe.py
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
NAME = "chaos_chainaxe"
# Para mãos de Astartes (~2,7 m, escala 1,5 do corpo do jogo).
SCALE = 1.5
# Outra versão (nome e escala depois de "--"): o eviscerador das Irmãs
# Repentia, humanas, sai com "-- sororitas_eviscerator 0.75".
_args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if _args:
	NAME, SCALE = _args[0], float(_args[1])

# Paleta (sRGB): faixa -> cor.
PALETTE = {
	"iron": (0.16, 0.15, 0.15),
	"brass": (0.62, 0.45, 0.20),
	"red": (0.48, 0.05, 0.04),
	"steel": (0.70, 0.70, 0.72),
	"teeth": (0.34, 0.33, 0.33),
}
KEYS = list(PALETTE)



def _cone(bm, seg, r1, r2, depth):
	"""create_cone dos dois Blenders: radius1/2 nos novos; no 2.80 o parâmetro
	se chama diameter1/2, mas age como raio."""
	try:
		return bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=depth)
	except TypeError:
		return bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, diameter1=r1, diameter2=r2, depth=depth)

def uv_of(key):
	i = KEYS.index(key)
	return ((i + 0.5) / len(KEYS), 0.5)


def tag(bm, faces, key):
	uv = bm.loops.layers.uv.verify()
	u = uv_of(key)
	for f in faces:
		for loop in f.loops:
			loop[uv].uv = u


def prism(bm, outline, thick, key):
	"""Polígono no plano YZ, extrudado em X (espessura centrada)."""
	verts = [bm.verts.new((-thick / 2, y, z)) for y, z in outline]
	face = bm.faces.new(verts)
	res = bmesh.ops.extrude_face_region(bm, geom=[face])
	moved = [e for e in res["geom"] if isinstance(e, bmesh.types.BMVert)]
	bmesh.ops.translate(bm, verts=moved, vec=(thick, 0, 0))
	new_faces = [f for f in res["geom"] if isinstance(f, bmesh.types.BMFace)]
	faces = set(new_faces) | {face}
	for v in moved:
		faces |= set(v.link_faces)
	tag(bm, faces, key)


def cylinder(bm, r, z0, z1, key, seg=10):
	res = _cone(bm, seg, r, r, z1 - z0)
	bmesh.ops.translate(bm, verts=res["verts"], vec=(0, 0, (z0 + z1) / 2))
	tag(bm, {f for v in res["verts"] for f in v.link_faces}, key)


def cone(bm, r, z0, z1, key, seg=8):
	res = _cone(bm, seg, r, 0.0, z1 - z0)
	bmesh.ops.translate(bm, verts=res["verts"], vec=(0, 0, (z0 + z1) / 2))
	tag(bm, {f for v in res["verts"] for f in v.link_faces}, key)


def build():
	bm = bmesh.new()
	# Cabo (ferro), anéis de latão, punho com tiras vermelhas.
	cylinder(bm, 0.055, -0.45, 2.55, "iron")
	for z in (-0.38, 0.32, 1.55, 2.48):
		cylinder(bm, 0.075, z - 0.04, z + 0.04, "brass")
	for z in (-0.2, 0.0, 0.18):
		cylinder(bm, 0.065, z - 0.05, z + 0.05, "red")
	cone(bm, 0.07, -0.75, -0.45, "brass")  # espinho do pomo
	cone(bm, 0.06, 2.55, 2.95, "steel")  # espinho da ponta

	# Cabeça em crescente (gume para +Y): carcaça vermelha com borda de latão.
	top, bottom, n = 2.6, 1.6, 12
	edge = []
	for i in range(n + 1):
		t = i / n
		z = bottom + t * (top - bottom)
		bulge = math.sin(t * math.pi)
		edge.append((0.55 + 0.28 * bulge, z + 0.12 * math.sin((t - 0.5) * math.pi)))
	body = [(0.03, bottom + 0.25)] + edge + [(0.03, top - 0.2)]
	prism(bm, body, 0.10, "red")
	trim = [(y + 0.02, z) for y, z in edge]
	inner = [(y - 0.09, z) for y, z in reversed(edge)]
	prism(bm, trim + inner, 0.12, "brass")
	# Dentes da serra ao longo do gume.
	for i in range(n):
		(ya, za), (yb, zb) = edge[i], edge[i + 1]
		ym, zm = (ya + yb) / 2, (za + zb) / 2
		d = Vector((yb - ya, zb - za))
		out = Vector((d.y, -d.x)).normalized() * 0.11
		prism(bm, [(ya + 0.02, za), (yb + 0.02, zb), (ym + 0.02 + out.x, zm + out.y)], 0.05, "teeth")
	# Espinho de trás (-Y) e placa do motor da serra.
	prism(bm, [(-0.04, 1.95), (-0.04, 2.25), (-0.5, 2.05)], 0.08, "steel")
	prism(bm, [(-0.07, 1.7), (0.1, 1.7), (0.1, 2.5), (-0.07, 2.5)], 0.16, "iron")
	# Runa de Khorne (estilizada) em latão nos dois lados da placa do motor.
	for side in (-1, 1):
		x = side * 0.085
		for (y0, z0), (y1, z1) in (((-0.04, 2.3), (0.07, 2.3)), ((0.015, 2.3), (0.015, 1.9)), ((-0.04, 2.1), (0.07, 2.1))):
			res = bmesh.ops.create_cube(bm, size=1.0)
			bmesh.ops.scale(bm, vec=(0.012, max(abs(y1 - y0), 0.025), max(abs(z1 - z0), 0.025)), verts=res["verts"])
			bmesh.ops.translate(bm, verts=res["verts"], vec=(x, (y0 + y1) / 2, (z0 + z1) / 2))
			tag(bm, {f for v in res["verts"] for f in v.link_faces}, "brass")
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
<!-- Machado-serra do Caos (Berserker de Khorne): tools/models/chaos_chainaxe.py.
     Lâmina para +Z, origem no punho. -->
<actor version="1">
	<castshadow/>
	<group>
		<variant frequency="1" name="Base">
			<mesh>props/chaos/%(name)s.dae</mesh>
			<textures>
				<texture file="props/chaos/%(name)s.png" name="baseTex"/>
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
	png = os.path.join(MOD, "art/textures/skins/props/chaos", NAME + ".png")
	os.makedirs(os.path.dirname(png), exist_ok=True)
	palette_png(png)
	dae = os.path.join(MOD, "art/meshes/props/chaos", NAME + ".dae")
	os.makedirs(os.path.dirname(dae), exist_ok=True)
	o.select_set(True)
	bpy.context.view_layer.objects.active = o
	bpy.ops.wm.collada_export(filepath=dae, selected=True, apply_modifiers=True, triangulate=True)
	open(os.path.join(MOD, "art/actors/props/units/weapons", NAME + ".xml"), "w", encoding="utf-8").write(ACTOR % {"name": NAME})
	print("@@", NAME, len(o.data.polygons), "faces ->", dae)


main()
