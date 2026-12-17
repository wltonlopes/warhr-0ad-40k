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
    vida bem curta, ângulo e lugar ao acaso) e um clarão a cada raio.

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
		blend="add", header=HEADER):
	"""box: ((x0, x1), (y0, y1), (z0, z1)); vel: idem; color: (r, g, b) ou
	((r0, r1), (g0, g1), (b0, b1)). blend: add (luz) ou over (poeira)."""
	lines = ['<?xml version="1.0" encoding="utf-8"?>\n', header, "<particles>\n",
		"    <texture>%s</texture>\n" % texture, '    <blend mode="%s"/>\n' % blend]
	if start_full:
		lines.append("    <start_full/>\n")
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


def props_for(civ, role, key, r):
	"""Linhas <prop> com os efeitos do prédio (ou "")."""
	if civ == "eldar" and key.startswith("eldar_"):
		return eldar_fx(key, r)
	if civ == "orks" and role == "generator":
		return ork_reactor_fx(key, r)
	return ""
