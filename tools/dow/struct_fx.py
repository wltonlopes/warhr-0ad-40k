"""Efeitos de partículas dos prédios das facções DoW (chamado por gen_dow.py).

As partículas do 0 A.D. são quadrados virados para a câmera e nascem dentro
de uma caixa (position.x/y/z uniformes, em volta da raiz do actor). Formas
maiores saem de várias caixas:
  - Eldar, todos os prédios: aura (pontos de luz azul subindo em volta da
    base) e campo de força (quatro paredes finas de brilho azul bem fraco em
    volta do prédio, com faíscas que piscam nelas);
  - Portal da Teia (arsenal Eldar): o portal plano no vão do arco (faixas
    finas empilhadas que seguem o arco ogival: um véu de brilho denso e
    faíscas girando);
  - reator Ork (gerador): raiozinhos aleatórios (textura de raio feita aqui,
    vida bem curta, ângulo e lugar ao acaso) e um clarão a cada raio;
  - reatores das outras facções (REACTOR): energia no núcleo de cada modelo
    (brilho que pulsa, raios, fagulhas que sobem), na cor da sua textura, e
    vapor nas chaminés.

Tamanhos tirados da caixa de cada malha (tools/models/export_report.json; no
jogo: x e z no chão, y para cima). Grava art/particles/dow_fx/*.xml,
art/actors/particle/dow_fx/*.xml e as texturas novas em
art/textures/particles/; devolve as linhas <prop> do actor do prédio.
"""
import math
import os
import random

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
HEADER = "<!-- Gerado por tools/dow/struct_fx.py (gen_dow.py): mude lá e rode de novo. -->\n"
GLOW = "art/textures/particles/fairy_glow_blue.png"
WHITE = "art/textures/particles/fairy_glow_white.png"
SPARK = "art/textures/particles/sparks_blue_orbital_laser_sparks.png"
BOLTS = ["art/textures/particles/dow_bolt_%d.png" % i for i in range(3)]

# Vão do Portal da Teia (arco ogival), medido na frente da malha: faixas
# (meia largura, altura de baixo, altura de cima) em metros.
GATE_BANDS = [(3.3, 0.4, 5.0), (3.9, 5.0, 9.0), (3.3, 9.0, 11.5), (2.3, 11.5, 13.5), (1.2, 13.5, 15.0)]


def write(rel, text):
	path = os.path.join(MOD, rel)
	os.makedirs(os.path.dirname(path), exist_ok=True)
	open(path, "w", encoding="utf-8").write(text)


def particles(name, texture, rate, life, box, vel, size, color, force=0.0, spin=1.0, growth=0.0, start_full=False,
		blend="add", header=HEADER, turn=False):
	"""box: ((x0, x1), (y0, y1), (z0, z1)); vel: idem; color: (r, g, b) ou
	((r0, r1), (g0, g1), (b0, b1)). blend: add (luz) ou over (poeira). turn: a
	caixa gira com o prédio (sem isso ela fica alinhada ao mapa)."""
	lines = ['<?xml version="1.0" encoding="utf-8"?>\n', header, "<particles>\n",
		"    <texture>%s</texture>\n" % texture, '    <blend mode="%s"/>\n' % blend]
	if start_full:
		lines.append("    <start_full/>\n")
	if turn:
		lines.append("    <use_relative_position/>\n")
	lines.append('    <constant name="emissionrate" value="%.2f"/>\n' % rate)
	lines.append('    <uniform name="lifetime" min="%.2f" max="%.2f"/>\n' % life)
	for axis, (a, b) in zip("xyz", box):
		lines.append('    <uniform name="position.%s" min="%.2f" max="%.2f"/>\n' % (axis, a, b))
	lines.append('    <uniform name="angle" min="-3.14" max="3.14"/>\n')
	for axis, (a, b) in zip("xyz", vel):
		lines.append('    <uniform name="velocity.%s" min="%.2f" max="%.2f"/>\n' % (axis, a, b))
	lines.append('    <uniform name="velocity.angle" min="%.2f" max="%.2f"/>\n' % (-spin, spin))
	lines.append('    <uniform name="size" min="%.2f" max="%.2f"/>\n' % size)
	if growth:
		lines.append('    <constant name="size.growthRate" value="%.2f"/>\n' % growth)
	if force:
		lines.append('    <force y="%.2f"/>\n' % force)
	for ch, c in zip("rgb", color):
		if isinstance(c, tuple):
			lines.append('    <uniform name="color.%s" min="%.3f" max="%.3f"/>\n' % (ch, c[0], c[1]))
		else:
			lines.append('    <constant name="color.%s" value="%.3f"/>\n' % (ch, c))
	lines.append("</particles>\n")
	write("art/particles/dow_fx/%s.xml" % name, "".join(lines))
	write("art/actors/particle/dow_fx/%s.xml" % name, '<?xml version="1.0" encoding="utf-8"?>\n' + header +
		'<actor version="1">\n  <group>\n    <variant name="Base">\n      <particles file="dow_fx/%s.xml"/>\n'
		'    </variant>\n  </group>\n  <material>basic_trans.xml</material>\n</actor>\n' % name)
	return '\t\t\t\t<prop actor="particle/dow_fx/%s.xml" attachpoint="root"/>\n' % name


def bolt_textures():
	"""Raios em zigue-zague (branco, borda azulada suave) em 64 x 128."""
	from PIL import Image, ImageDraw, ImageFilter
	for i, rel in enumerate(BOLTS):
		path = os.path.join(MOD, rel)
		if os.path.isfile(path):
			continue
		rnd = random.Random(70 + i)
		w, h = 64, 128
		img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
		pts, x = [], w / 2
		for k in range(9):
			pts.append((x, 6 + k * (h - 12) / 8))
			x = min(w - 10, max(10, x + rnd.uniform(-14, 14)))
		glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
		ImageDraw.Draw(glow).line(pts, fill=(120, 170, 255, 255), width=9)
		glow = glow.filter(ImageFilter.GaussianBlur(4))
		img.alpha_composite(glow)
		d = ImageDraw.Draw(img)
		d.line(pts, fill=(255, 255, 255, 255), width=3)
		# um galho
		j = rnd.randint(2, 5)
		bx, by = pts[j]
		d.line([(bx, by), (bx + rnd.choice((-1, 1)) * 16, by + 14), (bx + rnd.choice((-1, 1)) * 10, by + 28)], fill=(230, 240, 255, 230), width=2)
		os.makedirs(os.path.dirname(path), exist_ok=True)
		img.save(path)


def eldar_fx(key, r):
	"""Aura e campo de força de um prédio Eldar; o portal no Portal da Teia."""
	lo, hi = r["min"], r["max"]
	hx, hz, h = (hi[0] - lo[0]) / 2, (hi[1] - lo[1]) / 2, hi[2]
	name = key.replace("eldar_", "eldar_")
	blue = ((0.10, 0.25), (0.35, 0.6), (0.9, 1.0))
	out = particles(name + "_aura", GLOW, 3 + hx * hz * 0.06, (3.0, 5.0),
		((-hx * 0.9, hx * 0.9), (0.2, max(1.0, h * 0.3)), (-hz * 0.9, hz * 0.9)),
		((-0.2, 0.2), (0.6, 1.6), (-0.2, 0.2)), (1.6, 2.8), blue, spin=0.5)
	# Campo de força: brilho fraco e largo nas quatro paredes em volta do prédio
	# (rente ao contorno), denso o bastante para os brilhos se emendarem num véu
	# contínuo (mais forte embaixo), e clarões que piscam aqui e ali, como o
	# campo reagindo. Na distância da câmera do jogo só brilhos de 2 a 3 m
	# aparecem; faíscas pequenas somem.
	fx, fz, top = hx * 0.98 + 0.4, hz * 0.98 + 0.4, max(3.0, h * 0.7)
	walls = (("n", (-fx, fx), (fz - 0.05, fz + 0.05)), ("s", (-fx, fx), (-fz - 0.05, -fz + 0.05)),
		("e", (fx - 0.05, fx + 0.05), (-fz, fz)), ("w", (-fx - 0.05, -fx + 0.05), (-fz, fz)))
	for side, bx, bz in walls:
		length = 2 * (fx if side in "ns" else fz)
		for band, (y0, y1, dens, col) in enumerate(((0.0, top * 0.45, 0.09, ((0.03, 0.06), (0.1, 0.16), (0.3, 0.4))),
				(top * 0.45, top, 0.05, ((0.02, 0.04), (0.07, 0.11), (0.2, 0.28))))):
			out += particles("%s_field_%s%d" % (name, side, band), GLOW, length * (y1 - y0) * dens, (2.5, 3.5), (bx, (y0, y1), bz),
				((-0.05, 0.05), (0.1, 0.3), (-0.05, 0.05)), (2.2, 3.2), col, spin=0.3, start_full=True)
	out += particles(name + "_field_flash", GLOW, 1.5 + (fx + fz) * 0.1, (0.25, 0.5),
		((-fx, fx), (0.5, top), (-fz, fz)), ((0, 0), (0, 0), (0, 0)), (1.6, 2.8), ((0.3, 0.45), (0.55, 0.75), (1.0, 1.0)), spin=0)
	if key == "eldar_webway_gate":
		for i, (w, y0, y1) in enumerate(GATE_BANDS):
			area = 2 * w * (y1 - y0)
			out += particles("%s_portal_%d" % (name, i), GLOW, area * 1.6, (1.2, 2.2), ((-w, w), (y0, y1), (-0.12, 0.12)),
				((-0.6, 0.6), (-0.4, 0.6), (0, 0)), (1.6, 2.6), ((0.15, 0.35), (0.3, 0.6), (0.85, 1.0)), spin=1.5, start_full=True)
			out += particles("%s_portal_swirl_%d" % (name, i), WHITE, area * 0.5, (0.6, 1.4), ((-w * 0.9, w * 0.9), (y0, y1), (-0.08, 0.08)),
				((-1.5, 1.5), (-1.0, 1.0), (0, 0)), (0.25, 0.6), ((0.5, 0.8), (0.75, 0.95), (1.0, 1.0)), spin=6)
	return out


def ork_reactor_fx(key, r):
	bolt_textures()
	lo, hi = r["min"], r["max"]
	hx, hz, h = (hi[0] - lo[0]) / 2, (hi[1] - lo[1]) / 2, hi[2]
	box = ((-hx * 0.6, hx * 0.6), (h * 0.45, h * 1.05), (-hz * 0.6, hz * 0.6))
	out = ""
	for i, tex in enumerate(BOLTS):
		out += particles("%s_bolt_%d" % (key, i), tex, 1.6, (0.06, 0.16), box, ((0, 0), (0, 0), (0, 0)), (1.2, 2.6),
			((0.6, 0.8), (0.8, 1.0), (1.0, 1.0)), spin=0)
	out += particles(key + "_flash", WHITE, 4.5, (0.08, 0.2), box, ((0, 0), (0, 0), (0, 0)), (1.5, 3.0),
		((0.25, 0.4), (0.4, 0.6), (0.7, 0.9)), spin=0)
	return out


# Reatores: energia pela cor do núcleo de cada textura. O shader do jogo mistura
# a cor da partícula com a do sol (textura branca sai acinzentada), então a cor
# vem da textura: dow_glow_<cor>.png e dow_bolt_<cor>_<n>.png.
PLASMA, VIOLET, HOT, GAUSS = "plasma", "violet", "hot", "gauss"
ENERGY = {PLASMA: (30, 130, 255), VIOLET: (170, 30, 255), HOT: (255, 95, 10), GAUSS: (30, 255, 70)}


def energy_textures():
	"""Brilho redondo e raios de cada cor: miolo claro, borda na cor pura."""
	import numpy as np
	from PIL import Image
	yy, xx = np.mgrid[0:64, 0:64]
	d = np.clip(1 - np.hypot(xx - 31.5, yy - 31.5) / 31, 0, 1)
	for name, rgb in ENERGY.items():
		def save(rel, white, alpha):
			path = os.path.join(MOD, rel)
			if not os.path.isfile(path):
				px = np.array(rgb) * (1 - white[..., None]) + 255 * white[..., None]
				Image.fromarray(np.dstack([px, alpha * 255]).round().astype("uint8"), "RGBA").save(path)
		save("art/textures/particles/dow_glow_%s.png" % name, 0.6 * d ** 4, d ** 1.4)
		for i, bolt in enumerate(BOLTS):
			a = np.asarray(Image.open(os.path.join(MOD, bolt)).convert("RGBA"), float) / 255
			save("art/textures/particles/dow_bolt_%s_%d.png" % (name, i), np.clip((a[..., 0] - 0.5) * 2, 0, 1) * 0.85, a[..., 3])


# modelo: [(efeito, cor, centro (x, altura, z), meia caixa (x, altura, z))], em
# metros, medidos na malha (frente em -z). A caixa passa um pouco da superfície
# do núcleo: partícula dentro da malha não aparece.
REACTOR = {
	"marines_reator_level1": [(k, PLASMA, (x, 3.1, -3.5), (0.5, 0.9, 0.15)) for x in (-3.05, 3.05) for k in ("core", "arcs")],
	"marines_reator_level2": [("core", HOT, (x, 3.8, -4.3), (0.7, 0.5, 0.2)) for x in (-2.9, 2.9)] +
		[(k, HOT, (x, 11.0, 4.7), (0.3, 0.1, 0.3)) for x in (-2.35, 0, 2.35) for k in ("vent", "steam")],
	"chaos_reator_lvel_01": [(k, VIOLET, (x, 4.1, 2.4), (1.7, 1.0, 1.7)) for x in (-5.0, 5.0) for k in ("core", "arcs")] +
		[("motes", VIOLET, (x, 3.0, -1.6), (1.0, 0.2, 1.0)) for x in (-5.0, 5.0)],
	"chaos_reator_level_02": [("core", HOT, (0, 3.8, -2.2), (1.3, 0.8, 0.2)), ("embers", HOT, (0, 6.6, 0), (1.6, 0.3, 1.4))] +
		[(k, HOT, (x, 2.2, -1.7), (0.9, 0.4, 0.9)) for x in (-6.3, 6.3) for k in ("core", "embers")],
	"dark_eldar_plasma_generator": [("core", VIOLET, (0, 4.4, -0.4), (1.7, 0.6, 1.7)), ("arcs", VIOLET, (0, 4.6, -0.3), (2.3, 0.9, 2.3)),
		("motes", VIOLET, (0, 4.6, 0), (2.0, 0.3, 2.0))],
	"dark_eldar_thermo_plasma": [("core", HOT, (0, 1.8, -5.0), (0.8, 0.8, 0.8)), ("embers", HOT, (0, 5.0, 0), (1.2, 0.3, 1.2)),
		("core", VIOLET, (0, 5.0, 0), (1.0, 0.3, 1.0))] + [("core", HOT, (x, 4.6, -1.6), (0.4, 0.9, 0.4)) for x in (-4.7, 4.7)],
	"imperial_reator_level_01": [(k, PLASMA, (x, 3.5, -2.55), (0.7, 0.6, 0.15)) for x in (-2.05, 2.05) for k in ("core", "arcs")] +
		[("steam", PLASMA, (x, 5.6, -0.6), (0.4, 0.1, 0.4)) for x in (-2.05, 2.05)],
	"mechanicus_mars_plasma_generator": [("core", PLASMA, (0, 8.1, 0.8), (1.0, 0.2, 1.0)), ("arcs", PLASMA, (0, 8.5, 0.8), (1.7, 0.7, 1.7)),
		("motes", PLASMA, (0, 8.1, 0.8), (1.1, 0.2, 1.1)), ("core", PLASMA, (0, 4.6, -2.4), (1.0, 1.0, 0.2))],
	"mechanicus_thermic_plasma_reactor": [("core", HOT, (0, 11.6, 0.5), (1.1, 0.2, 1.1)), ("embers", HOT, (0, 11.6, 0.5), (1.2, 0.2, 1.2)),
		("steam", HOT, (0, 12.0, 0.5), (0.8, 0.2, 0.8)), ("core", HOT, (0, 3.6, -5.0), (0.9, 1.2, 0.3))],
	"necron_plasma_generator": [("core", GAUSS, (0, 4.6, -0.6), (2.0, 0.9, 2.6)), ("arcs", GAUSS, (0, 5.4, 0), (2.4, 1.5, 2.4))],
	"necron_thermo_plasma": [("core", GAUSS, (0, 5.8, 0.2), (3.0, 0.4, 0.5)), ("arcs", GAUSS, (0, 6.2, 0.2), (3.4, 0.7, 0.8)),
		("core", HOT, (0, 3.0, -3.0), (1.2, 0.3, 0.6))],
	"sororitas_sacred_plasma_generator": [("core", PLASMA, (0, 9.6, -0.8), (2.2, 1.6, 2.4)), ("arcs", PLASMA, (0, 9.6, -0.6), (1.9, 1.4, 2.0)),
		("motes", PLASMA, (0, 11.8, -0.6), (1.6, 0.5, 1.6))],
	"sororitas_thermo_plasma_shrine": [("core", HOT, (0, 11.2, -0.4), (2.8, 2.0, 3.2)), ("embers", HOT, (0, 14.0, -0.2), (2.4, 0.5, 2.4)),
		("steam", HOT, (3.9, 16.8, 2.7), (0.4, 0.1, 0.4))],
	"tau_plasma_generator": [("core", PLASMA, (0, 4.6, 0), (1.9, 1.5, 1.9)), ("arcs", PLASMA, (0, 4.6, 0.1), (2.0, 1.6, 2.0))],
	"tau_thermo_plasma": [("core", PLASMA, (0, 6.7, 0.7), (2.6, 0.2, 2.6)), ("motes", PLASMA, (0, 6.8, 0.7), (2.8, 0.2, 2.8)),
		("arcs", PLASMA, (0, 7.0, 0.7), (3.0, 0.5, 3.0))],
	"eldar_reator_eldar_01": [("core", PLASMA, (0, 4.6, 0), (2.1, 1.9, 2.1)), ("arcs", PLASMA, (0, 5.0, 0), (2.4, 1.9, 2.2))],
	"eldar_reator_eldar_02": [("core", HOT, (0, 4.3, -0.2), (1.8, 1.6, 1.8)), ("motes", HOT, (0, 5.6, -0.2), (1.8, 0.4, 1.8)),
		("arcs", HOT, (0, 4.8, -0.3), (2.2, 1.0, 2.2))],
}


def reactor_fx(key):
	"""Energia no núcleo do reator (REACTOR); raios só onde o núcleo é elétrico."""
	if key not in REACTOR:
		return ""
	bolt_textures()
	energy_textures()
	out = ""
	emit = lambda *a, **k: particles(*a, turn=True, **k)
	still = ((0, 0), (0, 0), (0, 0))
	light = ((0.8, 1.0),) * 3
	for n, (kind, color, (x, y, z), (rx, ry, rz)) in enumerate(REACTOR[key]):
		glow = "art/textures/particles/dow_glow_%s.png" % color
		if kind in ("core", "arcs") and min(rx, rz) >= 0.9:  # núcleo redondo: mais energia do lado de fora dele
			rx, rz = rx * 1.3, rz * 1.3
		box = ((x - rx, x + rx), (y - ry, y + ry), (z - rz, z + rz))
		name = "%s_%s%d" % (key, kind, n)
		wide = max(rx, ry, rz)
		if kind == "core":  # brilho que pulsa
			out += emit(name, glow, 6 + 3 * wide, (0.5, 1.1), box, ((0, 0), (0, 0.3), (0, 0)),
				(1.4 + 0.4 * wide, 2.2 + 0.6 * wide), light, spin=0.4, start_full=True)
		elif kind == "arcs":  # descargas, como as do reator Ork
			for i in range(len(BOLTS)):
				out += emit("%s_%d" % (name, i), "art/textures/particles/dow_bolt_%s_%d.png" % (color, i), 1.4, (0.08, 0.2), box, still,
					(1.6, 2.4 + 0.5 * wide), light, spin=0)
			out += emit(name + "_flash", glow, 3.0, (0.08, 0.2), box, still, (1.6, 3.0), light, spin=0)
		elif kind == "motes":  # pontos de energia que sobem
			out += emit(name, glow, 7.0, (1.0, 2.2), box, ((-0.3, 0.3), (0.8, 2.0), (-0.3, 0.3)), (0.5, 1.0), light,
				spin=1.0, start_full=True)
		elif kind == "embers":
			out += emit(name, "art/textures/particles/sparks_ash_embers.png", 7.0, (0.8, 1.8), box,
				((-0.5, 0.5), (1.2, 2.8), (-0.5, 0.5)), (0.3, 0.7), ((0.95, 1.0), (0.45, 0.65), (0.08, 0.2)), spin=3)
		elif kind == "vent":  # boca quente da chaminé
			out += emit(name, glow, 3.5, (0.5, 1.0), box, ((0, 0), (0.2, 0.6), (0, 0)), (1.2, 2.0), light, spin=0.4)
		elif kind == "steam":
			out += emit(name, WHITE, 3.0, (1.6, 2.8), box, ((0.1, 0.5), (0.9, 1.7), (-0.2, 0.2)), (0.8, 1.4),
				((0.3, 0.4), (0.3, 0.4), (0.32, 0.42)), growth=0.7, spin=0.5, blend="over", start_full=True)
	return out


# Tirânidas: o que cada prédio solta, em frações da caixa da malha (x da
# esquerda para a direita, y da frente para trás, z do chão ao topo), as mesmas
# de tools/models/tyranid_alive.py (que anima a malha).
PINK = ((0.75, 1.0), (0.1, 0.25), (0.7, 0.95))
GREEN = ((0.35, 0.55), (0.75, 0.95), (0.1, 0.25))
AMBER = ((0.9, 1.0), (0.45, 0.65), (0.05, 0.15))
EMBER = ((1.0, 1.1), (0.3, 0.55), (0.03, 0.1))
TYRANID = {
	# nome: [(efeito, x, y, z, raio em metros)]
	"tyranids_hive_spire": [("glow", 0.5, 0.33, 0.55, 1.0, PINK), ("glow", 0.5, 0.33, 0.75, 0.8, PINK), ("breath", 0.5, 0.05, 0.1, 1.5),
		("spores", 0.5, 0.55, 0.9, 4.0)],
	"tyranids_brood_spire": [("glow", 0.5, 0.25, 0.3, 0.8, PINK), ("glow", 0.5, 0.3, 0.5, 0.6, PINK), ("spores", 0.5, 0.5, 0.95, 2.0)],
	"tyranids_capillary_tower": [("glow", 0.23, 0.7, 0.72, 0.2, PINK), ("glow", 0.77, 0.7, 0.72, 0.2, PINK), ("glow", 0.09, 0.75, 0.45, 0.2, PINK),
		("glow", 0.91, 0.75, 0.45, 0.2, PINK), ("glow", 0.5, 0.3, 0.6, 0.5, PINK)],
	"tyranids_spore_chimney": [("puff", 0.5, 0.57, 0.98, 2.2), ("spores", 0.5, 0.57, 1.05, 3.5)],
	"tyranids_reclamation_pool": [("bubbles", 0.5, 0.5, 0.82, 4.0, AMBER), ("steam", 0.5, 0.5, 0.85, 3.5)],
	"tyranids_magma_vent": [("embers", 0.5, 0.3, 0.55, 1.0), ("glow", 0.5, 0.2, 0.3, 1.2, EMBER), ("smoke", 0.5, 0.5, 0.85, 1.2)],
	"tyranids_brood_womb": [("glow", 0.45, 0.25, 0.56, 1.6, GREEN), ("glow", 0.24, 0.3, 0.18, 0.7, GREEN), ("glow", 0.59, 0.24, 0.28, 0.8, GREEN),
		("glow", 0.74, 0.32, 0.14, 0.7, GREEN), ("spores", 0.5, 0.5, 0.7, 5.0)],
	"tyranids_gaunt_hive": [("breath", 0.5, 0.02, 0.15, 1.8), ("glow", 0.12, 0.2, 0.15, 1.0, PINK), ("glow", 0.88, 0.2, 0.15, 1.0, PINK),
		("spores", 0.5, 0.5, 0.8, 5.0)],
	"tyranids_carnifex_chamber": [("breath", 0.5, 0.03, 0.25, 2.8), ("spores", 0.5, 0.5, 0.9, 5.0)],
	"tyranids_trygon_warren": [("breath", 0.5, 0.06, 0.25, 2.5), ("smoke", 0.5, 0.15, 0.15, 2.0), ("spores", 0.5, 0.5, 0.8, 5.0)],
}


def tyranid_fx(key, r):
	lo, hi = r["min"], r["max"]
	size = [hi[i] - lo[i] for i in range(3)]
	out = ""
	for n, fx in enumerate(TYRANID.get(key, ())):
		kind, f, g, h, rad = fx[:5]
		x, z, y = lo[0] + f * size[0], lo[1] + g * size[1], h * hi[2]
		box = lambda r_, up=0.2: ((x - r_, x + r_), (y - up, y + up), (z - r_, z + r_))
		name = "%s_%s%d" % (key, kind, n)
		if kind == "glow":  # brilho que pisca
			out += particles(name, WHITE, 2.0, (0.5, 1.1), box(rad * 0.5, rad * 0.5), ((0, 0), (0, 0.15), (0, 0)),
				(rad * 0.8, rad * 1.6), tuple((a * 0.55, b * 0.7) for a, b in fx[5]), spin=0.3)
		elif kind == "spores":  # poeira de esporos pairando
			out += particles(name, WHITE, 8.0, (3.0, 6.0), box(rad, 1.5), ((-0.35, 0.35), (-0.1, 0.45), (-0.35, 0.35)),
				(0.3, 0.6), ((0.6, 0.85), (0.8, 1.0), (0.3, 0.5)), spin=1.0, start_full=True)
		elif kind == "puff":  # nuvem de esporos tossida pela chaminé
			out += particles(name, WHITE, 7.0, (2.0, 3.5), box(rad * 0.6), ((-0.5, 0.5), (0.9, 2.0), (-0.5, 0.5)),
				(1.0, 2.0), ((0.28, 0.4), (0.3, 0.42), (0.12, 0.2)), growth=0.7, spin=0.6, blend="over", start_full=True)
		elif kind == "bubbles":
			out += particles(name, WHITE, 9.0, (0.3, 0.7), box(rad, 0.1), ((0, 0), (0.2, 0.6), (0, 0)), (0.3, 1.0),
				tuple((a * 0.5, b * 0.6) for a, b in fx[5]), growth=0.8, spin=0)
		elif kind == "steam":
			out += particles(name, WHITE, 3.0, (2.0, 3.0), box(rad), ((-0.2, 0.2), (0.6, 1.2), (-0.2, 0.2)), (1.2, 2.2),
				((0.16, 0.22), (0.2, 0.28), (0.08, 0.12)), growth=0.6, spin=0.4)
		elif kind == "breath":  # hálito que sai da goela para a frente
			out += particles(name, WHITE, 3.0, (1.2, 2.0), box(rad * 0.5), ((-0.25, 0.25), (0.1, 0.5), (-1.6, -0.6)),
				(0.8, 1.6), ((0.3, 0.4), (0.16, 0.22), (0.22, 0.3)), growth=0.9, spin=0.4, blend="over")
		elif kind == "smoke":
			out += particles(name, WHITE, 3.0, (2.0, 3.5), box(rad * 0.5), ((-0.25, 0.25), (0.8, 1.6), (-0.25, 0.25)),
				(0.8, 1.6), ((0.14, 0.2), (0.12, 0.17), (0.12, 0.17)), growth=0.7, spin=0.5, blend="over")
		elif kind == "embers":
			out += particles(name, "art/textures/particles/sparks_ash_embers.png", 8.0, (0.8, 1.8), box(rad, 1.2),
				((-0.6, 0.6), (1.2, 3.0), (-0.6, 0.6)), (0.2, 0.5), EMBER, spin=3)
	return out


def props_for(civ, role, key, r):
	"""Linhas <prop> com os efeitos do prédio (ou "")."""
	if civ == "tyranids":
		return tyranid_fx(key, r)
	if civ == "eldar" and key.startswith("eldar_"):
		return eldar_fx(key, r) + reactor_fx(key)
	if civ == "orks" and role == "generator":
		return ork_reactor_fx(key, r)
	return reactor_fx(key)
