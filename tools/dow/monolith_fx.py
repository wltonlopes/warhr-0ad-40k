"""Monólito dos Necrons: actor com as partículas de energia e os quatro canhões
laterais (simulation/components/SideWeapons.js). Malha, texturas e medidas:
tools/dow/monolith_model.py (monolith_model.json). Usado por kit_units.py."""
import json
import math
import os

import struct_fx as fx

HERE = os.path.dirname(os.path.abspath(__file__))
SKIN = "props/necron/nc_monolith"
GLOW = "art/textures/particles/dow_glow_gauss.png"
BOLT = "art/textures/particles/dow_bolt_gauss_%d.png"
AMMO = "props/units/weapons/ammo/"
ARC = 30     # graus para cada lado do centro do lado do canhão


def cannons():
	"""Um canhão por lado; Direction e Muzzle nos eixos do jogo (nariz +z, direita +x; a frente da malha é -y)."""
	out = []
	for side, c in json.load(open(os.path.join(HERE, "monolith_model.json")))["cannons"].items():
		x, z, y = 0.0 - c["muzzle"][0], 0.0 - c["muzzle"][1], c["muzzle"][2]
		out.append({"name": "Cannon" + side, "Range": 75, "Interval": 1600, "Direction": round(math.degrees(math.atan2(x, z))), "Arc": ARC,
			"Muzzle": "%.2f,%.2f,%.2f" % (x, y, z), "Damage": {"Pierce": 45, "Fire": 25}, "Radius": 3,
			"Projectile": AMMO + "gauss_bolt_heavy.xml", "ProjectileSpeed": 220, "ImpactActor": AMMO + "gauss_impact.xml",
			"Sound": "attack/weapon/w40k/gauss.xml", "FromBarrel": "", "FlashActor": "particle/dow_fx/gauss_impact_flash.xml"})
	return out


def particles():
	"""Energia: cristal do topo, portal, reator de trás e a sustentação embaixo (pontos flame_N da malha)."""
	fx.bolt_textures()
	fx.energy_textures()
	still, light = ((0, 0),) * 3, ((0.8, 1.0),) * 3
	box = lambda x, y, z: ((-x, x), (-y, y), (-z, z))
	out = []

	def add(point, name, *a, **k):
		out.append(fx.particles("nc_monolith_" + name, *a, **k).replace('attachpoint="root"', 'attachpoint="flame_%d"' % point))
	add(0, "crystal", GLOW, 7, (0.5, 1.1), box(0.8, 0.9, 0.8), ((0, 0), (0, 0.4), (0, 0)), (2.0, 3.4), light, spin=0.4, start_full=True)
	for i in range(3):
		add(0, "arc%d" % i, BOLT % i, 1.2, (0.08, 0.2), box(1.6, 1.6, 1.0), still, (2.0, 3.6), light, spin=0)
	add(0, "motes", GLOW, 6, (1.0, 2.2), box(1.0, 0.4, 1.0), ((-0.3, 0.3), (0.8, 2.0), (-0.3, 0.3)), (0.4, 0.9), light, start_full=True)
	for point, name in ((1, "portal"), (2, "reactor")):
		add(point, name, GLOW, 6, (0.8, 1.6), box(1.0, 2.4, 0.5), ((0, 0), (0.2, 0.8), (0, 0)), (2.0, 3.2), light, spin=0.4, start_full=True)
	add(3, "lift", GLOW, 16, (0.6, 1.3), box(8.5, 0.1, 7.0), ((-0.4, 0.4), (-0.1, 0.1), (-0.4, 0.4)), (2.0, 3.6), light, spin=0.5, start_full=True)
	return "".join(out)


def actor():
	maps = "".join('\t\t\t\t<texture file="%s%s.png" name="%s"/>\n' % (SKIN, s, n) for s, n in (("", "baseTex"), ("_norm", "normTex"), ("_spec", "specTex")))
	return ('<?xml version="1.0" encoding="utf-8"?>\n<!-- Gerado por tools/dow/monolith_fx.py (gen_dow.py): mude lá e rode de novo. -->\n'
		'<!-- Monólito: a arma suprema dos Necrons (monolito.glb do usuário, tools/dow/monolith_model.py). -->\n<actor version="1">\n\t<castshadow/>\n\t<group>\n'
		'\t\t<variant frequency="1" name="Base">\n\t\t\t<mesh>%s.dae</mesh>\n\t\t\t<props>\n%s\t\t\t</props>\n\t\t\t<textures>\n%s\t\t\t</textures>\n\t\t</variant>\n\t</group>\n'
		'\t<group>\n\t\t<variant frequency="1" name="Idle"/>\n\t\t<variant name="death">\n\t\t\t<props>\n%s\t\t\t</props>\n\t\t</variant>\n\t</group>\n'
		'\t<material>warhr_glow_norm_spec.xml</material>\n</actor>\n') % (SKIN, particles(), maps,
		"".join('\t\t\t\t<prop actor="particle/%s.xml" attachpoint="root"/>\n' % p for p in ("destruction_smoke_small", "destruction_dust_small", "flame_med")))
