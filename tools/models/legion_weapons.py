"""Armas próprias das Legiões do Caos (tools/dow/legion_units.py), modeladas
aqui com as funções de tools/models/vraks_xaphan.py (paleta pequena, sem
arquivo de origem). Padrão das armas do mod: ponta para +Z, origem no punho
(ponto "weapon_R").

  - legion_manreaper: a foice Manreaper da Deathshroud (Death Guard): haste
    negra comprida com anéis de latão, lâmina curva de aço enferrujado para a
    frente, contrapeso com caveira embaixo e sinos de praga pendurados.

Grava art/meshes/props/legions/*.dae, art/textures/skins/props/legions/*.png
e art/actors/props/units/legions/*.xml.

Uso (na pasta do mod):  blender -b --python tools/models/legion_weapons.py
"""
import importlib.util
import math
import os

import bmesh
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("vraks_xaphan", os.path.join(HERE, "vraks_xaphan.py"))
VX = importlib.util.module_from_spec(spec)
spec.loader.exec_module(VX)


def manreaper():
	bm = bmesh.new()
	VX.cone(bm, 0.05, 0.05, -1.4, 2.5, "black", seg=8)               # haste
	for z in (-1.2, -0.4, 0.4, 1.2, 2.0):
		VX.cone(bm, 0.075, 0.075, z - 0.04, z + 0.04, "dark_gold", seg=8)
	VX.sphere(bm, 0.13, (0, 0, -1.5), (0.9, 0.95, 1.0), "bone")        # contrapeso: caveira
	for x in (-0.045, 0.045):
		VX.sphere(bm, 0.03, (x, -0.11, -1.48), (1, 0.6, 1), "black")
	VX.cone(bm, 0.09, 0.14, 2.45, 2.62, "dark_gold", seg=8)          # alvado da lâmina
	# Lâmina: arco largo que sai do topo para a frente (-Y) e desce, no plano YZ.
	outer, inner = [], []
	for i in range(13):
		t = i / 12.0
		a = math.radians(-10 + 120 * t)
		r_out, r_in = 1.25, 1.25 - 0.32 * (1 - t) - 0.02
		outer.append((-r_out * math.sin(a) + 0.15, 2.0 + r_out * math.cos(a) * 0.55 + 0.1))
		inner.append((-r_in * math.sin(a) + 0.15, 2.0 + r_in * math.cos(a) * 0.55 + 0.1 - 0.12 * (1 - t)))
	VX.plate(bm, outer + list(reversed(inner)), 0.035, "steel", axis="x")
	# Espinho de trás e os sinos de praga.
	VX.plate(bm, [(0.05, 2.5), (0.45, 2.62), (0.05, 2.62)], 0.04, "dark_gold", axis="x")
	for y, z in ((0.12, 2.3), (-0.12, 2.25)):
		VX.cone(bm, 0.01, 0.01, z - 0.18, z, "black", seg=4, center=(0, y))
		VX.cone(bm, 0.03, 0.07, z - 0.3, z - 0.18, "dark_gold", seg=8, center=(0, y))
	return bm


def main():
	bpy.ops.wm.read_factory_settings(use_empty=True)
	VX.export("legion_manreaper", manreaper(), "Foice Manreaper da Deathshroud (ponto weapon_R)", folder="legions", script="legion_weapons.py")


main()
