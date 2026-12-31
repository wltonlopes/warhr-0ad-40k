"""Disparos de laser (chamado por gen_dow.py): lasguns e armas laser do
Imperium (vermelho), pulso dos Tau (azul) e gauss dos Necrons (verde).

Antes eram o traçante de bala do mars_wars recolorido (um risco curto de
4,5 m); agora são feixes: a malha de planos cruzados do traçante esticada
(7 m no fuzil, 11 m nas armas pesadas), textura com núcleo branco e halo da
cor da arma (material emissivo), brilho no caminho e clarão colorido no
impacto.

Grava (os nomes antigos continuam valendo, então os templates do modo FPS e
as sentinelas também passam a atirar laser):
  art/meshes/props/laser_beam.dae, laser_beam_heavy.dae
  art/textures/skins/props/<cor>_bolt.png, <cor>_bolt_heavy.png
  art/actors/props/units/weapons/ammo/<cor>_bolt.xml, <cor>_bolt_heavy.xml, <cor>_impact.xml
  art/particles/<cor>_bolt_glow.xml (e o actor particle/<cor>_bolt_glow.xml)
"""
import os
import re

import heat_ray
import struct_fx

MOD = struct_fx.MOD
HEADER = "<!-- Gerado por tools/dow/laser_fx.py (gen_dow.py): mude lá e rode de novo. -->\n"
XML = '<?xml version="1.0" encoding="utf-8"?>\n'
AMMO = "art/actors/props/units/weapons/ammo/"

# nome: (cor do halo, rótulo)
COLORS = {
	"las": ((1.0, 0.16, 0.08), "vermelho do lasgun e das armas laser do Imperium"),
	"pulse": ((0.25, 0.7, 1.0), "azul das armas de pulso dos Tau"),
	"gauss": ((0.25, 1.0, 0.35), "verde do gauss dos Necrons"),
}
# Clarão do impacto: a cor vem da textura (a luz da cena lava a cor das partículas).
GLOWS = {"las": "fairy_glow_red", "pulse": "fairy_glow_blue", "gauss": "dow_glow_gauss"}
# variante: (comprimento, largura, tamanho do brilho, velocidade sugerida)
BEAMS = {"": (7.0, 0.22, (0.9, 1.3)), "_heavy": (11.0, 0.42, (1.6, 2.2))}


def mesh(suffix, length, width):
	"""Os planos cruzados do traçante de fuzil, esticados: cauda em z=-length."""
	src = open(os.path.join(MOD, "art/meshes/props/tracer_rifle.dae"), encoding="utf-8").read()
	m = re.search(r'(<float_array id="tracer_rifle-positions-array" count="\d+">)([^<]*)', src)
	v = [float(x) for x in m.group(2).split()]
	out = []
	for i in range(0, len(v), 3):
		x, y, z = v[i:i + 3]
		k = width / 0.34
		out += [x * k, y * k, -length if z < 0 else 0.3]
	text = src[:m.start(2)] + " ".join("%.5g" % f for f in out) + src[m.end(2):]
	path = os.path.join(MOD, "art/meshes/props/laser_beam%s.dae" % suffix)
	with open(path, "w", encoding="utf-8") as f:
		f.write(text)


def texture(name, rgb, heavy):
	"""Núcleo branco, halo colorido; a cauda (v=0) esmaece, a ponta é cheia."""
	import numpy as np
	from PIL import Image
	h, w = 256, 32
	v, u = np.mgrid[0:h, 0:w].astype(np.float32)
	v = 1.0 - v / (h - 1)                        # linha 0 da imagem = v 1 (ponta)
	d = np.abs((u + 0.5) / w - 0.5) * 2.0         # 0 no eixo, 1 na borda
	core = np.exp(-(d / (0.22 if heavy else 0.18)) ** 2)
	halo = np.exp(-(d / 0.6) ** 2)
	along = np.clip(v, 0, 1) ** 1.3 * np.clip((1.0 - v) / 0.04, 0, 1) ** 0.5
	col = np.array(rgb, np.float32)
	rgbimg = np.clip(core[..., None] * 1.0 + halo[..., None] * col * 1.1, 0, 1) * along[..., None]
	alpha = np.clip(np.maximum(core, halo * 0.85) * along, 0, 1)
	img = np.dstack([rgbimg / np.maximum(alpha, 1e-3)[..., None] * (alpha > 0)[..., None], alpha])
	path = os.path.join(MOD, "art/textures/skins/props/%s.png" % name)
	Image.fromarray((np.clip(img, 0, 1) * 255).astype("uint8"), "RGBA").save(path)


def write_glow(write, name, rgb, size):
	write("art/particles/%s_glow.xml" % name, XML + HEADER + (
		"<!-- Brilho em volta do feixe (%s): fica para trás enquanto o disparo avança. -->\n<particles>\n"
		"    <texture>art/textures/particles/tracer_glow.png</texture>\n    <blend mode=\"add\"/>\n"
		"    <constant name=\"emissionrate\" value=\"160\"/>\n    <uniform name=\"lifetime\" min=\"0.05\" max=\"0.10\"/>\n"
		"    <uniform name=\"size\" min=\"%.2f\" max=\"%.2f\"/>\n    <constant name=\"size.growthRate\" value=\"-9.0\"/>\n"
		"    <constant name=\"color.r\" value=\"%.2f\"/>\n    <constant name=\"color.g\" value=\"%.2f\"/>\n"
		"    <constant name=\"color.b\" value=\"%.2f\"/>\n</particles>\n") % ((name,) + size + rgb))
	write("art/actors/particle/%s_glow.xml" % name, XML + HEADER +
		'<actor version="1">\n  <group>\n    <variant name="Base">\n      <particles file="%s_glow.xml"/>\n'
		"    </variant>\n  </group>\n  <material>basic_trans.xml</material>\n</actor>\n" % name)


def assets(write):
	for suffix, (length, width, glow) in BEAMS.items():
		mesh(suffix, length, width)
	for color, (rgb, label) in COLORS.items():
		for suffix, (length, width, glow) in BEAMS.items():
			name = "%s_bolt%s" % (color, suffix)
			texture(name, rgb, bool(suffix))
			write_glow(write, name, rgb, glow)
			write(AMMO + name + ".xml", XML + HEADER +
				"<!-- Disparo laser %s%s: feixe de %g m, núcleo branco e halo colorido (emissivo). -->\n"
				'<actor version="1">\n  <group>\n    <variant name="Base">\n      <mesh>props/laser_beam%s.dae</mesh>\n'
				'      <props>\n        <prop actor="particle/%s_glow.xml" attachpoint="root"/>\n      </props>\n'
				'      <textures>\n        <texture file="props/%s.png" name="baseTex"/>\n'
				'        <texture file="props/tracer_norm.png" name="normTex"/>\n'
				'        <texture file="props/tracer_spec.png" name="specTex"/>\n      </textures>\n'
				"    </variant>\n  </group>\n  <material>basic_glow_norm_spec.xml</material>\n</actor>\n"
				% (label, " (pesado)" if suffix else "", length, suffix, name, name))
		# Clarão no impacto: brilho da cor da arma e faíscas.
		flash = struct_fx.particles("%s_impact_flash" % color, "art/textures/particles/%s.png" % GLOWS[color], 60, (0.08, 0.18),
			((-0.1, 0.1), (0.3, 0.6), (-0.1, 0.1)), ((0, 0), (0, 0.4), (0, 0)), (2.0, 3.0), (0.4 if color == "las" else 1,) * 3,
			spin=0.0, growth=-4.0, header=HEADER)
		sparks = struct_fx.particles("%s_impact_sparks" % color, "art/textures/particles/%s.png" % GLOWS[color], 90, (0.15, 0.35),
			((-0.1, 0.1), (0.2, 0.4), (-0.1, 0.1)), ((-3.5, 3.5), (1.5, 4.5), (-3.5, 3.5)), (0.3, 0.55),
			(1, 1, 1), force=-6.0, spin=0.0, header=HEADER)
		props = (flash + sparks).replace("\t\t\t\t", "        ")
		write(AMMO + "%s_impact.xml" % color, XML + HEADER +
			"<!-- Impacto do disparo laser (%s): clarão e faíscas da cor da arma. -->\n"
			"<!-- O motor só desenha as peças de um actor com malha: a âncora (heat_ray.py) tem 2 cm e só as segura. -->\n"
			'<actor version="1">\n  <group>\n    <variant frequency="1" name="Base">\n      <mesh>props/heat_ray/anchor.dae</mesh>\n'
			'      <props>\n        <prop actor="particle/bullet_impact_dust.xml" attachpoint="root"/>\n%s      </props>\n%s'
			"    </variant>\n  </group>\n  <material>basic_glow_norm_spec.xml</material>\n</actor>\n" % (label, props, heat_ray.TEXTURES))
