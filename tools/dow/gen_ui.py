"""Arte da interface no estilo grimdark (seletor de facções, seletor de mapas
e configuração da partida): fundos, arte grande e cartões das facções (a partir
de tools/dow/keyart/<civ>.png, de render_keyart.py), molduras, botões e
ornamentos, em art/textures/ui/dow/. Também grava gui/dow_civs/factions.json
com o elenco (retratos) de cada facção.

Uso (na pasta do mod):  python3 tools/dow/gen_ui.py
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import factions as F  # noqa: E402

OUT = os.path.join(MOD, "art", "textures", "ui", "dow")
GOLD = (214, 168, 82)
GOLD_HI = (255, 214, 130)
COLORS = {
	"imperial": (160, 130, 60), "marines": (40, 90, 190), "orks": (70, 150, 40), "eldar": (30, 140, 170),
	"dark_eldar": (110, 40, 150), "chaos": (170, 30, 30), "necron": (30, 170, 80), "tau": (200, 120, 40),
}



def icon_of(rel):
	"""Retrato da unidade: os pintados do 40k_wars ficam em w40k/; os feitos dos
	próprios modelos ("units/<civ>/<malha>.png") já vêm com o caminho certo."""
	return rel if rel.startswith("units/") else "w40k/" + rel

def save(img, rel):
	path = os.path.join(OUT, rel)
	os.makedirs(os.path.dirname(path), exist_ok=True)
	img.save(path)


def fbm(w, h, seed, octaves=6, base=3):
	rng = np.random.default_rng(seed)
	out = np.zeros((h, w))
	amp = total = 0.0
	amp = 1.0
	for o in range(octaves):
		s = base * 2 ** o
		grid = rng.random((s + 1, s + 1))
		img = Image.fromarray((grid * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
		out += amp * np.asarray(img, dtype=float) / 255
		total += amp
		amp *= 0.5
	return out / total


def radial(w, h, cx, cy, r):
	yy, xx = np.mgrid[0:h, 0:w]
	return np.clip(1 - np.hypot((xx - cx) / r, (yy - cy) / r), 0, 1)


def to_img(arr, alpha=None):
	arr = np.clip(arr, 0, 255).astype(np.uint8)
	img = Image.fromarray(arr, "RGB").convert("RGBA")
	if alpha is not None:
		img.putalpha(Image.fromarray(np.clip(alpha * 255, 0, 255).astype(np.uint8)))
	return img


def smoke_backdrop(w, h, color, seed, glow=(0.5, 0.45, 0.6)):
	"""Fumaça escura com brilho na cor dada."""
	n = fbm(w, h, seed)
	n2 = fbm(w, h, seed + 7, base=2)
	g = radial(w, h, w * glow[0], h * glow[1], max(w, h) * glow[2]) ** 1.6
	c = np.array(color, dtype=float)
	base = np.array((10, 9, 10), dtype=float)
	smoke = (n * 0.6 + n2 * 0.4) ** 2
	arr = base + c[None, None, :] * (g[..., None] * (0.35 + smoke[..., None] * 0.9)) + smoke[..., None] * 18
	return arr


# ----------------------------------------------------------------- fundos
def backgrounds():
	w, h = 2048, 1024
	arr = smoke_backdrop(w, h, (120, 40, 20), 3, glow=(0.5, 1.05, 0.75))
	# Vinheta e linhas finas de grade (holo-mapa).
	yy, xx = np.mgrid[0:h, 0:w]
	vign = np.clip(1.25 - np.hypot((xx - w / 2) / (w * 0.6), (yy - h / 2) / (h * 0.75)), 0.15, 1)
	arr *= vign[..., None]
	img = to_img(arr)
	d = ImageDraw.Draw(img, "RGBA")
	for x in range(0, w, 64):
		d.line((x, 0, x, h), fill=GOLD + (10,))
	for y in range(0, h, 64):
		d.line((0, y, w, y), fill=GOLD + (10,))
	save(img, "ui/background.png")


# ----------------------------------------------------------------- facções
def keyart(civ):
	path = os.path.join(MOD, "tools", "dow", "keyart", civ + ".png")
	return Image.open(path).convert("RGBA")


# Ilustração de cada bandeira (lado direito da faixa, sem o nome nem a moldura).
BANNER_ART = {"imperial": (508, 18, 864, 204), "marines": (1366, 18, 1750, 204), "orks": (478, 236, 864, 420),
	"eldar": (1345, 236, 1750, 420), "dark_eldar": (524, 456, 864, 640), "chaos": (1345, 456, 1750, 640),
	"necron": (518, 676, 864, 864), "tau": (1345, 676, 1750, 864)}


def banner_art(civ):
	f = F.FACTIONS[civ]
	if f.get("banner"):
		# Arte própria (Vraks, tools/dow/vraks.py): (imagem, recorte).
		path, box = f["banner"]
		return Image.open(os.path.join(MOD, path)).convert("RGB").crop(box)
	if f.get("parent"):
		# Capítulo ou Legião: a arte da facção-mãe nas cores dela.
		art = banner_art(f["parent"])
		return F.sub_module(civ).recolor_art(art, f["color"]).convert("RGB") if art else None
	if civ not in BANNER_ART or not os.path.isfile(BANNERS):
		return None
	return Image.open(BANNERS).convert("RGB").crop(BANNER_ART[civ])


def color_of(civ):
	"""Cor da facção (fundos, aura); os capítulos usam a da armadura."""
	if civ in COLORS:
		return COLORS[civ]
	c = F.FACTIONS[civ]["color"]
	k = 150.0 / max(max(c), 1)
	return tuple(min(255, int(v * k) + 20) for v in c)


def cover(img, w, h, fx=0.5):
	"""Redimensiona cobrindo w x h e corta (fx: posição horizontal do corte)."""
	k = max(w / img.width, h / img.height)
	img = img.resize((max(w, round(img.width * k)), max(h, round(img.height * k))), Image.LANCZOS)
	x = int((img.width - w) * fx)
	y = (img.height - h) // 2
	return img.crop((x, y, x + w, y + h))


def hero_banner(civ, art):
	"""Arte grande a partir da ilustração da bandeira: a ilustração ampliada no
	alto, sobre ela mesma desfocada (fundo), e esmaecimento embaixo para a ficha."""
	w = h = 1024
	img = cover(art, w, h).filter(ImageFilter.GaussianBlur(28))
	img = Image.fromarray((np.asarray(img, dtype=float) * 0.45).astype(np.uint8))
	fh = 620
	front = cover(art, w, fh, 0.6).filter(ImageFilter.UnsharpMask(2, 60, 2))
	yy = np.mgrid[0:fh, 0:w][0]
	mask = np.clip(np.minimum(yy, fh - 1 - yy) / 90.0, 0, 1)
	img.paste(front, (0, 40), Image.fromarray((mask * 255).astype(np.uint8)))
	arr = np.asarray(img, dtype=float)
	yy, xx = np.mgrid[0:h, 0:w]
	fade = np.clip((yy - h * 0.58) / (h * 0.36), 0, 1) ** 1.3 * 0.94
	side = np.clip(1 - np.minimum(xx, w - 1 - xx) / (w * 0.1), 0, 1) * 0.7
	arr *= (1 - np.maximum(fade, side)[..., None])
	save(to_img(arr), "civs/hero_%s.png" % civ)


def card_banner(civ, art):
	"""Cartão da grade (512 x 256) com a ilustração da bandeira; esmaecido à
	esquerda e embaixo, onde ficam o emblema e o nome."""
	w, h = 512, 256
	arr = np.asarray(cover(art, w, h, 0.55), dtype=float)
	yy, xx = np.mgrid[0:h, 0:w]
	dark = np.clip((yy - h * 0.45) / (h * 0.55), 0, 1) ** 1.2 * 0.85
	dark = np.maximum(dark, np.clip(1 - xx / (w * 0.4), 0, 1) * 0.6)
	arr *= (1 - dark[..., None])
	save(to_img(arr), "civs/card_%s.png" % civ)


def hero_art(civ, idx):
	"""Arte grande (1024 x 1024): fumaça e brilho na cor da facção, a formação
	e um esmaecimento embaixo para o texto."""
	w = h = 1024
	color = color_of(civ)
	img = to_img(smoke_backdrop(w, h, color, 100 + idx, glow=(0.5, 0.42, 0.62)))
	art = keyart(civ)
	bbox = art.getbbox() or (0, 0, art.width, art.height)
	art = art.crop(bbox)
	k = min(h * 0.86 / art.height, w * 0.96 / art.width)
	art = art.resize((int(art.width * k), int(art.height * k)), Image.LANCZOS)
	# Sombra de contorno na cor da facção (aura).
	aura = Image.new("RGBA", art.size, color + (0,))
	aura.putalpha(art.getchannel("A").filter(ImageFilter.GaussianBlur(18)).point(lambda a: min(255, int(a * 1.4))))
	x, y = (w - art.width) // 2, int(h * 0.97) - art.height
	img.alpha_composite(aura, (x, y))
	img.alpha_composite(art, (x, y))
	# Esmaecimento embaixo (texto) e nas laterais.
	fade = np.zeros((h, w))
	yy, xx = np.mgrid[0:h, 0:w]
	fade = np.clip((yy - h * 0.55) / (h * 0.45), 0, 1) ** 1.4 * 0.92
	side = np.clip(1 - np.minimum(xx, w - 1 - xx) / (w * 0.12), 0, 1) * 0.8
	dark = np.maximum(fade, side)
	arr = np.asarray(img, dtype=float)
	arr[..., :3] *= (1 - dark[..., None])
	save(to_img(arr[..., :3]), "civs/hero_%s.png" % civ)


def card_art(civ, idx):
	"""Cartão da grade (512 x 256): a formação cortada na altura do peito, à
	direita, sobre o fundo da facção, e o emblema apagado à esquerda."""
	w, h = 512, 256
	color = color_of(civ)
	img = to_img(smoke_backdrop(w, h, color, 200 + idx, glow=(0.7, 0.5, 0.7)))
	emblem = Image.open(os.path.join(MOD, "art/textures/ui/dow/emblems/%s.png" % civ)).convert("RGBA").resize((300, 300), Image.LANCZOS)
	emblem.putalpha(emblem.getchannel("A").point(lambda a: a * 30 // 255))
	img.alpha_composite(emblem, (-60, -22))
	art = keyart(civ)
	art = art.crop(art.getbbox() or (0, 0, art.width, art.height))
	k = h * 1.55 / art.height
	art = art.resize((int(art.width * k), int(art.height * k)), Image.LANCZOS)
	x = w - art.width + int(art.width * 0.08)
	img.alpha_composite(art, (max(x, w // 2 - art.width // 2 + 60), int(-h * 0.06)))
	arr = np.asarray(img, dtype=float)
	yy, xx = np.mgrid[0:h, 0:w]
	dark = np.clip((yy - h * 0.5) / (h * 0.5), 0, 1) ** 1.2 * 0.9
	dark = np.maximum(dark, np.clip(1 - xx / (w * 0.45), 0, 1) * 0.55)
	arr[..., :3] *= (1 - dark[..., None])
	save(to_img(arr[..., :3]), "civs/card_%s.png" % civ)


def random_cards():
	w = h = 1024
	img = to_img(smoke_backdrop(w, h, (150, 110, 40), 999, glow=(0.5, 0.45, 0.55)))
	emblem = Image.open(os.path.join(MOD, "art/textures/ui/dow/emblems/random.png")).convert("RGBA").resize((520, 520), Image.LANCZOS)
	img.alpha_composite(emblem, ((w - 520) // 2, 160))
	save(img, "civs/hero_random.png")
	w, h = 512, 256
	img = to_img(smoke_backdrop(w, h, (150, 110, 40), 998, glow=(0.7, 0.5, 0.7)))
	emblem = emblem.resize((200, 200), Image.LANCZOS)
	img.alpha_composite(emblem, (w - 240, 20))
	save(img, "civs/card_random.png")


# ----------------------------------------------------------------- molduras e botões
def frame(w, h, color, width, glow=0, corner=18, fill=None):
	img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	if fill:
		d.rectangle((0, 0, w - 1, h - 1), fill=fill)
	if glow:
		g = Image.new("RGBA", (w, h), (0, 0, 0, 0))
		ImageDraw.Draw(g).rectangle((width, width, w - 1 - width, h - 1 - width), outline=color + (200,), width=glow)
		g = g.filter(ImageFilter.GaussianBlur(glow))
		img.alpha_composite(g)
	d.rectangle((0, 0, w - 1, h - 1), outline=color + (255,), width=width)
	# Cantos chanfrados (ornamento gótico simples).
	for cx, cy, sx, sy in ((0, 0, 1, 1), (w - 1, 0, -1, 1), (0, h - 1, 1, -1), (w - 1, h - 1, -1, -1)):
		d.line((cx, cy + sy * corner, cx + sx * corner, cy), fill=color + (255,), width=width + 2)
		d.polygon([(cx, cy), (cx + sx * corner * 0.6, cy), (cx, cy + sy * corner * 0.6)], fill=color + (255,))
	return img


def button(w, h, top, bottom, border, text_glow=False):
	img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
	arr = np.zeros((h, w, 4))
	t = np.linspace(0, 1, h)[:, None, None]
	arr[..., :3] = np.array(top) * (1 - t) + np.array(bottom) * t
	arr[..., 3] = 235
	img = Image.fromarray(arr.astype(np.uint8), "RGBA")
	d = ImageDraw.Draw(img)
	d.rectangle((0, 0, w - 1, h - 1), outline=border + (255,), width=3)
	d.line((6, 5, w - 7, 5), fill=tuple(min(255, c + 60) for c in top) + (120,), width=1)
	cut = h // 3
	mask = Image.new("L", (w, h), 255)
	md = ImageDraw.Draw(mask)
	for poly in ([(0, 0), (cut, 0), (0, cut)], [(w, 0), (w - cut, 0), (w, cut)], [(0, h), (cut, h), (0, h - cut)], [(w, h), (w - cut, h), (w, h - cut)]):
		md.polygon(poly, fill=0)
	img.putalpha(ImageChops.multiply(img.getchannel("A"), mask))
	for a, b in (((0, cut), (cut, 0)), ((w - 1 - cut, 0), (w - 1, cut)), ((0, h - 1 - cut), (cut, h - 1)), ((w - 1 - cut, h - 1), (w - 1, h - 1 - cut))):
		d.line((a, b), fill=border + (255,), width=3)
	return img


def chrome():
	save(frame(512, 256, GOLD, 3, corner=22), "ui/frame.png")
	save(frame(512, 256, GOLD_HI, 4, glow=6, corner=26), "ui/frame_hover.png")
	save(frame(512, 256, (255, 236, 170), 6, glow=10, corner=30), "ui/frame_selected.png")
	save(frame(1024, 512, GOLD, 3, corner=26, fill=(8, 7, 8, 215)), "ui/panel.png")
	save(frame(1024, 512, GOLD, 2, corner=20, fill=(14, 11, 10, 165)), "ui/panel_light.png")
	save(button(512, 128, (120, 84, 30), (60, 38, 12), GOLD), "ui/button_gold.png")
	save(button(512, 128, (170, 122, 46), (96, 62, 20), GOLD_HI), "ui/button_gold_over.png")
	save(button(512, 128, (34, 30, 30), (14, 12, 12), (120, 96, 56)), "ui/button_dark.png")
	save(button(512, 128, (60, 48, 40), (26, 20, 18), GOLD), "ui/button_dark_over.png")
	save(button(512, 128, (30, 28, 28), (20, 18, 18), (70, 62, 50)), "ui/button_disabled.png")
	# Divisória com losango central.
	w, h = 1024, 32
	img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	for x in range(w):
		a = int(255 * (1 - abs(x - w / 2) / (w / 2)) ** 0.6)
		d.point((x, h // 2), fill=GOLD + (a,))
		d.point((x, h // 2 + 1), fill=GOLD + (a // 2,))
	c = w // 2
	d.polygon([(c, 2), (c + 14, h // 2), (c, h - 3), (c - 14, h // 2)], fill=GOLD + (255,))
	d.polygon([(c, 9), (c + 7, h // 2), (c, h - 10), (c - 7, h // 2)], fill=(30, 20, 10, 255))
	for s in (-1, 1):
		d.polygon([(c + s * 30, h // 2 - 5), (c + s * 40, h // 2), (c + s * 30, h // 2 + 5), (c + s * 20, h // 2)], fill=GOLD + (255,))
	save(img, "ui/divider.png")
	# Faixa escura para títulos e legendas.
	w, h = 512, 64
	arr = np.zeros((h, w, 4))
	arr[..., 3] = np.clip(np.linspace(0, 1, w)[None, :] * 3, 0, 1) * np.clip((1 - np.linspace(0, 1, w)[None, :]) * 3, 0, 1) * 200
	save(Image.fromarray(arr.astype(np.uint8), "RGBA"), "ui/shade.png")
	# Gradiente vertical (de transparente a preto) para legendas sobre arte.
	arr = np.zeros((256, 16, 4))
	arr[..., 3] = (np.linspace(0, 1, 256) ** 1.2 * 235)[:, None]
	save(Image.fromarray(arr.astype(np.uint8), "RGBA"), "ui/fade_bottom.png")


# ------------------------------------------------ elementos do atlas
# Atlas de interface do usuário (refs/ui/atlas_interface.png, 1672x941, fora
# do git): ícones de facção, ícones da interface, louros e ícones da ficha
# do mapa, recortados e com o fundo escuro tirado pelo brilho.
ATLAS = os.path.join(MOD, "refs", "ui", "atlas_interface.png")
_TILE_X, _TILE_Y = [899, 971, 1044, 1116, 1189], [679, 755, 830]
ATLAS_FACTIONS = {"imperial": (0, 0), "marines": (1, 0), "orks": (2, 0), "eldar": (3, 0), "dark_eldar": (4, 0),
	"chaos": (0, 1), "necron": (1, 1), "tau": (2, 1)}
ATLAS_GLYPHS = {name: (x - 13, 878, x + 13, 904) for name, x in zip(
	["home", "globe", "swords", "gear", "people", "info", "help", "dice"], [565, 604, 644, 683, 723, 762, 801, 840])}
ATLAS_GLYPHS.update({
	"laurel": (228, 38, 282, 96), "globe_big": (868, 50, 930, 108), "world": (882, 348, 930, 396),
	"stat_players": (880, 462, 906, 486), "stat_size": (966, 462, 992, 486), "stat_resources": (1044, 462, 1072, 486),
	"stat_relief": (1124, 464, 1150, 488), "structures": (32, 412, 60, 432), "playstyle": (264, 412, 292, 432),
	"filter": (790, 150, 806, 165), "search": (478, 148, 500, 166), "back": (598, 548, 622, 570), "pin": (936, 376, 952, 392),
	"laurel_wreath": (272, 800, 340, 860),
})


def atlas_cut(atlas, box, size, gold=False):
	"""Recorte do atlas, ampliado, com alfa pelo brilho acima do fundo (a borda do recorte)."""
	img = atlas.crop(box)
	w, h = img.size
	k = max(1, size * 2 // max(w, h))
	img = img.resize((w * k, h * k), Image.LANCZOS)
	arr = np.asarray(img).astype(np.float32) / 255.0
	m = arr.max(axis=2)
	border = np.concatenate([m[0], m[-1], m[:, 0], m[:, -1]])
	bg = float(np.median(border))
	alpha = np.clip((m - bg - 0.05) / 0.25, 0, 1)
	if gold:
		# Só os tons dourados (tira o céu da arte que aparece atrás dos louros).
		alpha *= np.clip((arr[..., 0] - arr[..., 2] - 0.08) / 0.15, 0, 1)
	out = Image.fromarray(np.dstack((arr * 255, alpha * 255)).astype(np.uint8), "RGBA")
	# Quadrado potência de dois, centrado.
	out.thumbnail((size, size), Image.LANCZOS)
	sq = Image.new("RGBA", (size, size), (0, 0, 0, 0))
	sq.alpha_composite(out, ((size - out.width) // 2, (size - out.height) // 2))
	return sq


BANNERS = os.path.join(MOD, "refs", "ui", "faction_banners.png")
# Emblema de cada estandarte (lado esquerdo da faixa) no PNG de bandeiras das facções.
BANNER_EMBLEMS = {"imperial": (32, 22, 250, 200), "marines": (930, 18, 1100, 200), "orks": (55, 238, 225, 418),
	"eldar": (940, 238, 1070, 418), "dark_eldar": (65, 458, 215, 638), "chaos": (920, 458, 1100, 638),
	"necron": (55, 678, 205, 858), "tau": (935, 678, 1100, 858)}


def banner_emblems():
	"""Ícones do seletor de civs: emblemas das bandeiras, com alfa pelo brilho acima do fundo."""
	if not os.path.isfile(BANNERS):
		print("bandeiras ausentes (%s): ícones do atlas mantidos" % BANNERS)
		return
	src = Image.open(BANNERS).convert("RGB")
	for civ, box in BANNER_EMBLEMS.items():
		arr = np.asarray(src.crop(box)).astype(np.float32) / 255.0
		m = arr.max(axis=2)
		bg = float(np.percentile(np.concatenate([m[0], m[-1], m[:, 0], m[:, -1]]), 90))
		alpha = np.clip((m - bg - 0.08) / 0.2, 0, 1)
		out = Image.fromarray(np.dstack((arr * 255, alpha * 255)).astype(np.uint8), "RGBA")
		out.thumbnail((240, 240), Image.LANCZOS)
		sq = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
		sq.alpha_composite(out, ((256 - out.width) // 2, (256 - out.height) // 2))
		save(sq, "atlas/banner_%s.png" % civ)
	chapter_banners()


def chapter_banners():
	"""Ícone do seletor de cada capítulo ou facção fora do PNG de bandeiras (Tirânidas): o medalhão (emblema) dela."""
	for civ in F.ORDER:
		if civ in BANNER_EMBLEMS:
			continue
		img = Image.open(os.path.join(MOD, "art/textures/ui/dow/emblems/%s.png" % civ)).convert("RGBA")
		img.thumbnail((240, 240), Image.LANCZOS)
		sq = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
		sq.alpha_composite(img, ((256 - img.width) // 2, (256 - img.height) // 2))
		save(sq, "atlas/banner_%s.png" % civ)


def atlas_assets():
	if not os.path.isfile(ATLAS):
		print("atlas de interface ausente (%s): ícones do atlas mantidos" % ATLAS)
		return
	atlas = Image.open(ATLAS).convert("RGB")
	for civ, (cx, cy) in ATLAS_FACTIONS.items():
		x, y = _TILE_X[cx], _TILE_Y[cy]
		save(atlas_cut(atlas, (x + 5, y + 5, x + 58, y + 45), 128), "atlas/faction_%s.png" % civ)
	for name, box in ATLAS_GLYPHS.items():
		size = 128 if name in ("laurel", "globe_big", "world", "laurel_wreath") else 64
		save(atlas_cut(atlas, box, size, gold=name.startswith("laurel")), "atlas/%s.png" % name)
	# Louro da direita: o da esquerda espelhado.
	Image.open(os.path.join(OUT, "atlas/laurel.png")).transpose(Image.FLIP_LEFT_RIGHT).save(os.path.join(OUT, "atlas/laurel_r.png"))


def atlas_chrome():
	"""Peças no padrão do atlas: moldura de cantoneiras, medalhão, campo de busca e pontos de página."""
	w = h = 512
	img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	d.rectangle((10, 10, w - 11, h - 11), outline=GOLD + (150,), width=2)
	arm, t = 96, 9
	for cx, cy, sx, sy in ((0, 0, 1, 1), (w - 1, 0, -1, 1), (0, h - 1, 1, -1), (w - 1, h - 1, -1, -1)):
		d.polygon([(cx, cy), (cx + sx * arm, cy), (cx + sx * arm, cy + sy * t), (cx + sx * t, cy + sy * t),
			(cx + sx * t, cy + sy * arm), (cx, cy + sy * arm)], fill=GOLD_HI + (255,))
		d.line((cx + sx * (t + 6), cy + sy * (t + 6), cx + sx * (arm - 20), cy + sy * (t + 6)), fill=GOLD + (220,), width=2)
		d.line((cx + sx * (t + 6), cy + sy * (t + 6), cx + sx * (t + 6), cy + sy * (arm - 20)), fill=GOLD + (220,), width=2)
	save(img, "ui/frame_brackets.png")
	# Medalhão: disco escuro com aro dourado duplo.
	n = 256
	img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	d.ellipse((4, 4, n - 5, n - 5), fill=(20, 12, 10, 240), outline=GOLD + (255,), width=7)
	d.ellipse((18, 18, n - 19, n - 19), outline=GOLD + (200,), width=2)
	save(img, "ui/roundel.png")
	# Campo de busca.
	w, h = 512, 64
	img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	d.rounded_rectangle((1, 1, w - 2, h - 2), radius=10, fill=(16, 11, 10, 230), outline=(120, 96, 56, 255), width=2)
	save(img, "ui/search_field.png")
	img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
	ImageDraw.Draw(img).rounded_rectangle((1, 1, w - 2, h - 2), radius=10, fill=(24, 16, 14, 240), outline=GOLD + (255,), width=2)
	save(img, "ui/search_field_focus.png")
	# Pontos de página.
	for name, fill in (("dot", (90, 74, 50, 255)), ("dot_active", GOLD_HI + (255,))):
		img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
		ImageDraw.Draw(img).ellipse((8, 8, 23, 23), fill=fill)
		save(img, "ui/%s.png" % name)


# ----------------------------------------------------------------- dados
def roster():
	"""factions.json com o elenco: retrato e nome de cada esquadrão, veículo e herói."""
	path = os.path.join(MOD, "gui", "dow_civs", "factions.json")
	data = json.load(open(path, encoding="utf-8"))
	for entry in data:
		f = F.FACTIONS[entry["civ"]]
		units = f["units"]
		items = []
		for key, s in f["squads"].items():
			leader = s.get("leader") or s["members"][0][0]
			items.append({"name": s["name"], "icon": icon_of(units[leader]["portrait"]), "kind": "Esquadrão"})
		for key in [v["unit"] for v in f.get("vehicles", {}).values()][:3]:
			items.append({"name": units[key]["name"], "icon": icon_of(units[key]["portrait"]), "kind": "Veículo"})
		for key in f.get("heroes", {}):
			items.append({"name": units[key]["name"], "icon": icon_of(units[key]["portrait"]), "kind": "Herói"})
		entry["roster"] = items[:21]
		entry["color"] = "%d %d %d" % tuple(min(255, int(c * 1.5)) for c in color_of(entry["civ"]))
		entry["hero"] = "dow/civs/hero_%s.png" % entry["civ"]
		entry["card"] = "dow/civs/card_%s.png" % entry["civ"]
	with open(path, "w", encoding="utf-8") as out:
		out.write(json.dumps(data, indent="\t", ensure_ascii=False) + "\n")


# Arte da tela de carregamento (gui/dow_loading/): capturas do próprio mod
# (janela de 3840x2064 de tools/mars_port/showcase.sh) escolhidas à mão e
# guardadas em refs/ui/loading/<civ>_<n>.png (refs/ não vai para o git). Corta
# a barra da janela e as linhas de aviso do alto, centra em 16:9 e grava em
# 2048x1024 (o conversor de texturas só aceita lados potência de 2; a tela
# estica de volta para 16:9 ao desenhar); a interface não pode listar art/,
# então a lista vai para gui/dow_loading/art.json.
LOADING_SRC = os.path.join(MOD, "refs", "ui", "loading")
LOADING_TOP = 0.135  # barra da janela + avisos do jogo, em fração da altura


def loading_art():
	import glob
	import re
	art = {}
	for path in sorted(glob.glob(os.path.join(LOADING_SRC, "*.png"))):
		name = os.path.basename(path)
		m = re.match(r"([a-z_]+)_(\d+)\.png$", name)
		if not m:
			continue
		img = Image.open(path).convert("RGB")
		w, h = img.size
		top = int(h * LOADING_TOP)
		ch = h - top
		cw = min(w, int(ch * 16 / 9))
		ch = int(cw * 9 / 16)
		x0 = (w - cw) // 2
		img = img.crop((x0, top, x0 + cw, top + ch)).resize((2048, 1024), Image.LANCZOS)
		save(img, "loading/" + name)
		art.setdefault(m.group(1), []).append("dow/loading/" + name)
	if art:
		with open(os.path.join(MOD, "gui", "dow_loading", "art.json"), "w", encoding="utf-8") as f:
			json.dump(art, f, indent="\t", sort_keys=True)
			f.write("\n")
	print("tela de carregamento: %d imagens" % sum(len(v) for v in art.values()))


def main():
	loading_art()
	backgrounds()
	chrome()
	atlas_assets()
	banner_emblems()
	atlas_chrome()
	for i, civ in enumerate(F.ORDER):
		art = banner_art(civ)
		if art:
			hero_banner(civ, art)
			card_banner(civ, art)
		else:
			hero_art(civ, i)
			card_art(civ, i)
	random_cards()
	roster()
	print("ui ok")


main()
