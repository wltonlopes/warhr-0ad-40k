"""Astraeus, a arma suprema dos Space Marines: actors do casco e da torre, torre
giratória (TankTurret.js, TurretCommand.js) e armas laterais (SideWeapons.js). Malha, texturas e medidas:
tools/dow/astraeus_model.py (astraeus_model.json). Usado por kit_units.py; os
Capítulos e Badab recolorem a pintura azul (chapters.py RECOLOR)."""
import json
import os

import struct_fx as fx

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = "units/marines/astraeus.xml"
SKIN = "props/marines/sm_astraeus"
AMMO = "props/units/weapons/ammo/"


TURN_RATE = 1.2     # rad/s do casco e da torre: meia volta em 2,6 s


def _model():
	return json.load(open(os.path.join(HERE, "astraeus_model.json")))


def guns():
	return _model()["guns"]


def _game(v):
	"""Da malha (frente -y, altura z) para os eixos do jogo (frente +z, altura y)."""
	return 0.0 - v[0], v[2], 0.0 - v[1]


def tank_turret():
	"""Torre (gen_dow.py tank_turret): ponto no casco, bocas dos dois canos a
	partir do eixo, velocidade de giro e folga de mira em graus."""
	m = _model()
	mount = _game(m["mount"])
	muzzles = [[a - b for a, b in zip(_game(m["guns"][k]), mount)] for k in ("MainA", "MainB")]
	return {"point": mount, "muzzles": " ".join("%.2f,%.2f,%.2f" % tuple(v) for v in muzzles), "turn": TURN_RATE, "tolerance": 4}


def side_weapons():
	"""Canhões laser nos dois flancos e o bólter pesado da grade da frente; nos
	eixos do jogo a frente é +z (na malha, -y) e o x troca de sinal."""
	out = []
	for name, (x, y, z) in guns().items():
		if name.startswith("Main"):
			continue
		gun = {"name": name, "Muzzle": "%.2f,%.2f,%.2f" % (0.0 - x, z, 0.0 - y)}
		if name == "Hull":
			gun.update({"Range": 60, "Interval": 400, "Direction": 0, "Arc": 50, "Damage": {"Pierce": 14, "Crush": 3}, "Radius": 1.5,
				"Projectile": AMMO + "tracer_heavy.xml", "ProjectileSpeed": 150, "ImpactActor": AMMO + "bullet_impact.xml",
				"Sound": "attack/weapon/machine_gun.xml"})
		else:
			gun.update({"Range": 75, "Interval": 2000, "Direction": 45 if x < 0 else -45, "Arc": 70, "Damage": {"Pierce": 50, "Crush": 35},
				"Radius": 3, "Projectile": AMMO + "las_bolt_heavy.xml", "ProjectileSpeed": 340, "ImpactActor": AMMO + "las_impact.xml",
				"Sound": "attack/weapon/w40k/railgun.xml"})
		out.append(gun)
	return out


def _props(*items):
	return "\t\t\t<props>\n%s\t\t\t</props>\n" % "".join('\t\t\t\t<prop actor="%s" attachpoint="%s"/>\n' % i for i in items)


def turret_model():
	return MODEL[:-4] + "_turret.xml"


def _maps():
	return "".join('\t\t\t\t<texture file="%s%s.png" name="%s"/>\n' % (SKIN, s, n) for s, n in (("", "baseTex"), ("_norm", "normTex"), ("_spec", "specTex")))


HEAD = '<?xml version="1.0" encoding="utf-8"?>\n<!-- Gerado por tools/dow/astraeus_fx.py (gen_dow.py): mude lá e rode de novo. -->\n'


def turret_actor():
	return HEAD + ('<!-- Torre do Astraeus: gira sobre o casco (simulation/components/TankTurret.js). -->\n<actor version="1">\n\t<castshadow/>\n\t<group>\n'
		'\t\t<variant frequency="1" name="Base">\n\t\t\t<mesh>%s_turret.dae</mesh>\n\t\t\t<textures>\n%s\t\t\t</textures>\n\t\t</variant>\n\t</group>\n'
		'\t<material>warhr_glow_norm_spec.xml</material>\n</actor>\n') % (SKIN, _maps())


def actor():
	smoke = fx.particles("sm_astraeus_exhaust", "art/textures/particles/smoke_128b.png", 7, (0.8, 1.6), ((-0.4, 0.4), (-0.3, 0.3), (-0.4, 0.4)),
		((-0.3, 0.3), (0.9, 1.8), (-0.3, 0.3)), (0.9, 1.5), ((0.16, 0.22), (0.15, 0.21), (0.15, 0.2)), growth=1.3, spin=0.5, blend="over")
	move = "\t\t\t<props>\n\t\t\t\t<prop actor=\"particle/dust_cav.xml\" attachpoint=\"root\"/>\n%s\t\t\t</props>\n" % "".join(
		smoke.replace('attachpoint="root"', 'attachpoint="flame_%d"' % i) for i in (3, 4))
	# a torre de verdade some com o casco: a carcaça leva uma igual, parada
	death = _props((turret_model(), "flame_5"), *(("particle/%s.xml" % p, "root") for p in ("destruction_smoke_small", "destruction_dust_small", "flame_med")))
	variants = "".join('\t\t<variant name="%s">\n%s\t\t</variant>\n' % v for v in (("Walk", move), ("Run", move), ("death", death)))
	return HEAD + ('<!-- Astraeus: a arma suprema dos Space Marines (modelo do usuário, tools/dow/astraeus_model.py). -->\n<actor version="1">\n\t<castshadow/>\n\t<group>\n'
		'\t\t<variant frequency="1" name="Base">\n\t\t\t<mesh>%s.dae</mesh>\n\t\t\t<textures>\n%s\t\t\t</textures>\n\t\t</variant>\n\t</group>\n'
		'\t<group>\n\t\t<variant frequency="1" name="Idle"/>\n%s\t</group>\n\t<material>warhr_glow_norm_spec.xml</material>\n</actor>\n') % (SKIN, _maps(), variants)
