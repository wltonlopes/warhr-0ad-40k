"""Raio térmico do Triarch Stalker, do Monólito e do Seraptek (assets chamado por
necron_tomb.py; os três usam beam_xml): um feixe de luz
contínuo da boca do canhão até o alvo e chamas no ponto atingido.

O jogo não estica actors, então há uma malha e um actor por comprimento, de STEP
em STEP metros; simulation/components/LaserBeam.js escolhe, gira e inclina.

Grava:
  art/meshes/props/heat_ray/beam_NNN.dae
  art/textures/skins/props/heat_ray.png
  art/actors/props/units/weapons/heat_ray/beam_NNN.xml, impact.xml, fire.xml
  art/particles/dow_fx/heat_ray_*.xml (e os actors particle/dow_fx/)
  simulation/templates/special/heat_ray_fire.xml
"""
import os
import re

import struct_fx

MOD = struct_fx.MOD
STEP, LONGEST = 4, 100      # m
WIDTH = 2.6                 # m, halo incluído
RIPPLE = 8.0                # m por repetição da textura
MUZZLE = (0.0, 8.35, 3.3)   # x, altura, frente (malha nc_triarch_stalker)
XML = '<?xml version="1.0" encoding="utf-8"?>\n'
HEADER = "<!-- Gerado por tools/dow/heat_ray.py: mude lá e rode de novo. -->\n"
ACTORS = "props/units/weapons/heat_ray/"
FIRE = "special/heat_ray_fire"
GLOW = "art/textures/particles/dow_glow_gauss.png"
FLAME = "art/textures/particles/flame.png"


def beam_xml(muzzle=MUZZLE):
	"""O componente LaserBeam do template."""
	return ("  <LaserBeam>\n    <BeamActorPrefix>%sbeam_</BeamActorPrefix>\n    <BeamStep>%d</BeamStep>\n"
		"    <MaxBeamLength>%d</MaxBeamLength>\n    <Duration>0.7</Duration>\n    <Muzzle>%s</Muzzle>\n"
		"    <TargetHeight>1.6</TargetHeight>\n    <ImpactActor>%simpact.xml</ImpactActor>\n"
		"    <GroundFire>%s</GroundFire>\n  </LaserBeam>\n") % (
		ACTORS, STEP, LONGEST, ",".join("%g" % v for v in muzzle), ACTORS, FIRE)


def mesh(length, width=WIDTH, name=None):
	"""Os planos cruzados do traçante, deitados: a frente dos modelos é o -Y da malha."""
	src = open(os.path.join(MOD, "art/meshes/props/tracer_rifle.dae"), encoding="utf-8").read()
	k = width / 0.34

	def swap(name, fn, size):
		nonlocal src
		m = re.search(r'(<float_array id="tracer_rifle-%s-array" count="\d+">)([^<]*)' % name, src)
		v = [float(x) for x in m.group(2).split()]
		out = [f for i in range(0, len(v), size) for f in fn(*v[i:i + size])]
		src = src[:m.start(2)] + " ".join("%.5g" % (f + 0.0) for f in out) + src[m.end(2):]

	# Rotação em torno de X (sem espelhar): (x, y, z) -> (x, -z, y); a cauda (z < 0) é a boca.
	swap("positions", lambda x, y, z: (x * k, 0.0 if z < 0 else -length, y * k), 3)
	swap("normals", lambda x, y, z: (x, -z, y), 3)
	swap("map-0", lambda s, t: (s, t * length / RIPPLE), 2)
	path = os.path.join(MOD, "art/meshes/props/heat_ray/%s.dae" % (name or "beam_%03d" % length))
	os.makedirs(os.path.dirname(path), exist_ok=True)
	with open(path, "w", encoding="utf-8") as f:
		f.write(src)


def texture():
	"""Núcleo branco, halo verde; o calor ondula ao longo do feixe (emenda sem costura)."""
	import numpy as np
	from PIL import Image
	h, w = 256, 64
	v, u = np.mgrid[0:h, 0:w].astype(np.float32)
	a = v / h * 2 * np.pi
	wave = 0.12 * np.sin(a * 2) + 0.08 * np.sin(a * 5 + 1.0) + 0.05 * np.sin(a * 11 + 2.0)
	d = np.abs((u + 0.5) / w - 0.5) * 2.0
	core = np.exp(-(d / (0.20 * (1 + wave))) ** 2)
	halo = np.exp(-(d / (0.46 * (1 + wave))) ** 2) * np.clip((1.0 - d) / 0.25, 0, 1)
	color = np.clip(core[..., None] + halo[..., None] * np.array((0.25, 1.0, 0.30), np.float32), 0, 1)
	alpha = np.clip(np.maximum(core, halo * 0.9), 0, 1)
	img = np.dstack([color / np.maximum(color.max(axis=2), 1e-3)[..., None], alpha])
	path = os.path.join(MOD, "art/textures/skins/props/heat_ray.png")
	Image.fromarray((np.clip(img, 0, 1) * 255).astype("uint8"), "RGBA").save(path)


def actor(comment, body, material):
	return (XML + HEADER + "<!-- %s -->\n" % comment + '<actor version="1">\n  <group>\n    <variant frequency="1" name="Base">\n' +
		body + "    </variant>\n  </group>\n  <material>%s.xml</material>\n</actor>\n" % material)


# O motor só desenha as peças (<props>) de um actor que tem malha: esta, de 2 cm, só as segura.
TEXTURES = ('      <textures>\n        <texture file="props/heat_ray.png" name="baseTex"/>\n'
	'        <texture file="props/tracer_norm.png" name="normTex"/>\n'
	'        <texture file="props/tracer_spec.png" name="specTex"/>\n      </textures>\n')
ANCHOR = "      <mesh>props/heat_ray/anchor.dae</mesh>\n"


def props(*lines):
	return "      <props>\n%s      </props>\n" % "".join(lines).replace("\t\t\t\t", "        ")


def assets(write):
	texture()
	mesh(0.02, 0.02, "anchor")
	P = lambda name, *a, **k: struct_fx.particles("heat_ray_" + name, *a, header=HEADER, **k)
	muzzle = P("muzzle", GLOW, 40, (0.10, 0.20), ((-0.1, 0.1),) * 3, ((0, 0),) * 3, (2.2, 3.2), (1, 1, 1), growth=-3.0, start_full=True)
	for length in range(STEP, LONGEST + 1, STEP):
		mesh(length)
		write("art/actors/%sbeam_%03d.xml" % (ACTORS, length), actor("Raio térmico, %d m." % length,
			"      <mesh>props/heat_ray/beam_%03d.dae</mesh>\n" % length + props(muzzle) + TEXTURES,
			"basic_glow_norm_spec"))

	# O impacto: clarão verde, labareda e metal derretido espirrando.
	flash = P("flash", GLOW, 45, (0.12, 0.25), ((-0.4, 0.4), (0.6, 1.8), (-0.4, 0.4)), ((0, 0), (0, 0.5), (0, 0)), (3.0, 4.6), (1, 1, 1), growth=-4.0)
	burst = P("burst", FLAME, 90, (0.35, 0.8), ((-0.8, 0.8), (0.2, 1.6), (-0.8, 0.8)), ((-2.6, 2.6), (2.0, 6.0), (-2.6, 2.6)), (1.6, 3.0),
		(1.0, (0.45, 0.70), (0.10, 0.22)), spin=2.0)
	sparks = P("sparks", "art/textures/particles/sparks_ash_embers.png", 120, (0.4, 0.9), ((-0.3, 0.3), (0.8, 1.8), (-0.3, 0.3)),
		((-7, 7), (3, 10), (-7, 7)), (0.25, 0.5), (1.0, (0.6, 0.9), (0.2, 0.4)), force=-14.0)
	write("art/actors/%simpact.xml" % ACTORS, actor("Raio térmico: o ponto atingido, enquanto o feixe dura.",
		ANCHOR + props(flash, burst, sparks) + TEXTURES, "basic_glow_norm_spec"))

	# O chão em chamas, que fica depois do feixe.
	low = P("fire", FLAME, 70, (0.5, 1.0), ((-2.4, 2.4), (0.0, 0.5), (-2.4, 2.4)), ((-0.4, 0.4), (1.6, 3.8), (-0.4, 0.4)), (1.4, 2.6),
		(1.0, (0.42, 0.62), (0.08, 0.16)), spin=2.0, growth=-0.6)
	core = P("fire_core", FLAME, 24, (0.5, 0.9), ((-1.0, 1.0), (0.0, 0.5), (-1.0, 1.0)), ((-0.3, 0.3), (2.6, 5.0), (-0.3, 0.3)), (2.0, 3.4),
		(1.0, (0.65, 0.85), (0.25, 0.40)), spin=1.5)
	embers = P("embers", "art/textures/particles/sparks_ash_embers.png", 16, (0.8, 1.6), ((-2.0, 2.0), (0.4, 1.2), (-2.0, 2.0)),
		((-0.8, 0.8), (2.0, 4.5), (-0.8, 0.8)), (0.15, 0.32), (1.0, (0.5, 0.8), (0.1, 0.3)))
	smoke = '        <prop actor="particle/dow_fx/heat_ray_smoke.xml" attachpoint="root"/>\n'
	P("smoke", "art/textures/particles/smoke_128a.png", 7, (1.4, 2.4), ((-1.4, 1.4), (2.0, 3.2), (-1.4, 1.4)),
		((-0.4, 0.4), (1.6, 2.8), (-0.4, 0.4)), (1.6, 2.6), ((0.14, 0.20), (0.12, 0.17), (0.11, 0.15)), spin=0.5, growth=1.4, blend="over")
	write("art/actors/%sfire.xml" % ACTORS, actor("Raio térmico: chamas no chão atingido.", ANCHOR + props(low, core, embers, smoke) + TEXTURES, "basic_glow_norm_spec"))
	write("simulation/templates/%s.xml" % FIRE, XML + HEADER +
		"<!-- Chão derretido pelo raio térmico do Triarch Stalker: queima os inimigos em volta. -->\n"
		'<Entity parent="special/actor">\n  <BurningGround>\n    <Duration>4</Duration>\n    <Interval>500</Interval>\n'
		"    <Damage>\n      <Fire>8</Fire>\n    </Damage>\n    <Radius>4</Radius>\n    <FriendlyFire>false</FriendlyFire>\n"
		"  </BurningGround>\n  <Identity>\n    <Civ>gaia</Civ>\n    <GenericName>Chamas do raio térmico</GenericName>\n"
		"    <Icon>units/necron/nc_triarch_stalker.png</Icon>\n    <Undeletable>true</Undeletable>\n  </Identity>\n  <Ownership/>\n"
		"  <Visibility>\n    <RetainInFog>false</RetainInFog>\n  </Visibility>\n"
		"  <VisualActor>\n    <Actor>%sfire.xml</Actor>\n  </VisualActor>\n</Entity>\n" % ACTORS)
