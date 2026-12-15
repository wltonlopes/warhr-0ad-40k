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


def hero_art(civ, idx):
	"""Arte grande (1024 x 1024): fumaça e brilho na cor da facção, a formação
	e um esmaecimento embaixo para o texto."""
	w = h = 1024
	color = COLORS[civ]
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
	color = COLORS[civ]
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
		entry["roster"] = items[:8]
		entry["color"] = "%d %d %d" % tuple(min(255, int(c * 1.5)) for c in COLORS[entry["civ"]])
		entry["hero"] = "dow/civs/hero_%s.png" % entry["civ"]
		entry["card"] = "dow/civs/card_%s.png" % entry["civ"]
	with open(path, "w", encoding="utf-8") as out:
		out.write(json.dumps(data, indent="\t", ensure_ascii=False) + "\n")


def main():
	backgrounds()
	chrome()
	for i, civ in enumerate(F.ORDER):
		hero_art(civ, i)
		card_art(civ, i)
	random_cards()
	roster()
	print("ui ok")


main()
