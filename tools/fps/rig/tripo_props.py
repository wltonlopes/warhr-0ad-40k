"""Armas e objetos de mão avulsos do usuário (Tripo3D: um .zip por objeto,
com OBJ e textura própria) em props pendurados em weapon_R.

Padrão dos props do mod (o mesmo de tripo_weapons.py):
  gun   (tiro): cano para -Y, cima +Z, origem na empunhadura; pontos
        prop_projectile e prop_shoot na boca;
  staff (cajado): de pé, ponta para +Z, origem na empunhadura (a mão segura
        como a lança do jogo base); prop_projectile e prop_shoot na ponta;
  blade (lâmina): como o cajado (lâmina para +Z, origem no punho), sem
        pontos de tiro.
O cajado do OBJ pode vir em qualquer direção: o eixo mais comprido (PCA)
vira o eixo do cajado e a ponta é a ponta mais alta do OBJ.

Grava art/meshes/props/tripo/<nome>.dae, a textura em
art/textures/skins/props/tripo/<nome>.png (convertida antes, fora do
Blender: o Python dele não tem PIL) e
art/actors/props/units/weapons/tripo_<nome>.xml.

Uso (na pasta do mod; um objeto por processo):
  blender -b --python tools/fps/rig/tripo_props.py -- <pasta de trabalho> <nome>
"""
import glob
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))

# nome: (pasta de trabalho, tipo, comprimento no jogo, empunhadura, rótulo)
# empunhadura: fração do comprimento a partir da base (cajado) ou da
# traseira (arma); na arma, (x, z) em frações da caixa.
PROPS = {
	"eldar_bonesinger_staff": ("dl_bonesinger_cajado", "staff", 4.6, 0.42, "Cajado do Cantor dos Ossos (Eldar)"),
	"eldar_avatar_sword": ("dl_avatar_swords", "blade", 6.4, 0.13, "Suin Daellae, a espada do Avatar de Khaine (Eldar)"),
	"eldar_harlequin_pistol": ("dl_harlequin_pistol", "gun", 1.9, (0.16, 0.42), "Pistola do Arlequim (Eldar)"),
}

ACTOR = '''<?xml version="1.0" encoding="utf-8"?>
<!-- %s: modelo do usuário (Tripo3D, refs/fps/), tools/fps/rig/tripo_props.py.
     %s -->
<actor version="1">
	<castshadow/>
	<group>
		<variant frequency="1" name="Base">
			<mesh>props/tripo/%s.dae</mesh>
			<textures>
				<texture file="props/tripo/%s.png" name="baseTex"/>
			</textures>
		</variant>
	</group>
	<material>basic_trans.xml</material>
</actor>
'''


def log(*a):
	print("@@", *a, flush=True)


def load(src):
	bpy.ops.wm.read_factory_settings(use_empty=True)
	bpy.ops.wm.obj_import(filepath=glob.glob(os.path.join(src, "*.obj"))[0])
	o = [x for x in bpy.context.scene.objects if x.type == "MESH"][0]
	o.data.transform(o.matrix_world)
	o.matrix_world = Matrix()
	return o


def place_staff(o, length, grip):
	co = np.array([v.co[:] for v in o.data.vertices])
	c = co.mean(0)
	axis = np.linalg.svd(co - c)[2][0]
	if axis[2] < 0:
		axis = -axis  # a ponta é a ponta mais alta do OBJ
	t = (co - c) @ axis
	t0, t1 = t.min(), t.max()
	s = length / (t1 - t0)
	a = Vector(axis.tolist())
	rot = a.rotation_difference(Vector((0, 0, 1))).to_matrix().to_4x4()
	base = Vector((c + axis * t0).tolist())
	origin = base + a * (grip * (t1 - t0))
	m = Matrix.Scale(s, 4) @ rot @ Matrix.Translation(-origin)
	o.data.transform(m)
	# ponta: a média dos vértices perto do alto
	zs = [v.co.z for v in o.data.vertices]
	top = max(zs)
	near = [v.co for v in o.data.vertices if v.co.z > top - 0.03 * length]
	tip = sum(near, Vector()) / len(near)
	return tip


def place_gun(o, length, grip):
	co = [v.co for v in o.data.vertices]
	x0, x1 = min(c.x for c in co), max(c.x for c in co)
	z0, z1 = min(c.z for c in co), max(c.z for c in co)
	y0, y1 = min(c.y for c in co), max(c.y for c in co)
	s = length / (x1 - x0)
	origin = Vector((x0 + grip[0] * (x1 - x0), (y0 + y1) / 2, z0 + grip[1] * (z1 - z0)))
	rot = Matrix.Rotation(math.radians(-90), 4, "Z")  # +X (boca) -> -Y
	m = rot @ Matrix.Scale(s, 4) @ Matrix.Translation(-origin)
	front = [c for c in co if c.x > x1 - 0.03 * (x1 - x0)]
	muzzle = m @ Vector((x1, (y0 + y1) / 2, sum(c.z for c in front) / len(front)))
	o.data.transform(m)
	return muzzle


def export(o, name, muzzle, points=True):
	for v in bpy.context.scene.objects:
		v.select_set(False)
	sel = [o]
	for point in ("prop_projectile", "prop_shoot") if points else ():
		e = bpy.data.objects.new(point, None)
		bpy.context.scene.collection.objects.link(e)
		e.location = muzzle
		e.parent = o
		sel.append(e)
	o.data.materials.clear()
	o.data.materials.append(bpy.data.materials.new(name))
	for v in sel:
		v.select_set(True)
	bpy.context.view_layer.objects.active = o
	path = os.path.join(MOD, "art/meshes/props/tripo", name + ".dae")
	os.makedirs(os.path.dirname(path), exist_ok=True)
	bpy.ops.wm.collada_export(filepath=path, selected=True, apply_modifiers=True, triangulate=True)
	return path


def main():
	args = sys.argv[sys.argv.index("--") + 1:]
	work, name = args[0], args[1]
	folder, kind, length, grip, label = PROPS[name]
	o = load(os.path.join(work, folder))
	if kind in ("staff", "blade"):
		muzzle = place_staff(o, length, grip)
		desc = "De pé: ponta para +Z, origem na empunhadura; prop_shoot e prop_projectile na ponta."
		if kind == "blade":
			desc = "Lâmina para +Z, origem no punho."
	else:
		muzzle = place_gun(o, length, grip)
		desc = "Cano para -Y, origem na empunhadura; prop_shoot e prop_projectile na boca."
	path = export(o, name, muzzle, kind != "blade")
	bb = [tuple(round(f(v.co[k] for v in o.data.vertices), 2) for f in (min, max)) for k in range(3)]
	actor = os.path.join(MOD, "art/actors/props/units/weapons/tripo_%s.xml" % name)
	open(actor, "w", encoding="utf-8").write(ACTOR % (label, desc, name, name))
	log(name, len(o.data.vertices), "vértices", bb, "boca", tuple(round(c, 2) for c in muzzle), "->", os.path.relpath(path, MOD))


main()
