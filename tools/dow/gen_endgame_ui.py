"""Tela de fim de partida no estilo Dawn of War (gui/session/zz_dow_endgame.js):
o brasão do topo com asas de bronze, espada e o título gravado em ouro.

Grava em art/textures/ui/dow/endgame/:
  crest_victory.png  asas douradas com o vermelho laqueado, espada de ouro e
                     VICTORY em letras de ouro sobre a placa;
  crest_defeat.png   o mesmo brasão em ferro enegrecido e rachado, a espada
                     quebrada e DEFEAT em vermelho-sangue;
  plate.png          a placa dos títulos das conquistas (fundo de metal).

Só PIL. Uso (na pasta do mod):  python3 tools/dow/gen_endgame_ui.py
"""
import math
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(MOD, "art", "textures", "ui", "dow", "endgame")
FONT = next((f for f in ("/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf",
	"/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf") if os.path.exists(f)), None)
W, H = 1024, 512


def save(img, name):
	os.makedirs(OUT, exist_ok=True)
	img.save(os.path.join(OUT, name))
	print("  art/textures/ui/dow/endgame/" + name)


def gradient(size, top, bottom):
	g = Image.new("RGBA", size)
	d = ImageDraw.Draw(g)
	for y in range(size[1]):
		t = y / max(1, size[1] - 1)
		d.line([(0, y), (size[0], y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)) + (255,))
	return g


def noise(size, amount, seed):
	rnd = random.Random(seed)
	n = Image.new("L", size)
	n.putdata([128 + rnd.randint(-amount, amount) for _ in range(size[0] * size[1])])
	return n.filter(ImageFilter.GaussianBlur(0.8))


def fill_masked(base, mask, layer):
	base.paste(layer, (0, 0), mask)


def bevel(mask, light, dark, depth=3):
	"""Brilho em cima e sombra embaixo da forma (relevo de metal)."""
	hi = ImageChops.subtract(mask, ImageChops.offset(mask, 0, depth))
	lo = ImageChops.subtract(mask, ImageChops.offset(mask, 0, -depth))
	out = Image.new("RGBA", mask.size, (0, 0, 0, 0))
	out.paste(Image.new("RGBA", mask.size, light), (0, 0), hi.filter(ImageFilter.GaussianBlur(1)))
	out.paste(Image.new("RGBA", mask.size, dark), (0, 0), lo.filter(ImageFilter.GaussianBlur(1)))
	return out


def wing_mask(side):
	"""Asa de penas em leque, aberta para cima e para fora (side = 1 direita,
	-1 esquerda): penas longas em cima, curtas embaixo."""
	m = Image.new("L", (W, H), 0)
	d = ImageDraw.Draw(m)
	cx, cy = W // 2, 290
	feathers = []
	for i in range(10):
		a = math.radians(62 - i * 8.5)          # ângulo acima da horizontal
		length = 400 - i * 14
		root = (cx + side * (70 + i * 4), cy - 10 + i * 9)
		tip = (root[0] + side * length * math.cos(a), root[1] - length * math.sin(a))
		width = 40 - i * 1.5
		# normal ao eixo da pena, para baixo/fora
		nx, ny = side * math.sin(a), math.cos(a)
		mid = (root[0] * 0.35 + tip[0] * 0.65, root[1] * 0.35 + tip[1] * 0.65)
		poly = [(root[0] - nx * width * 0.5, root[1] - ny * width * 0.5),
			(mid[0] - nx * width * 0.55, mid[1] - ny * width * 0.55), (tip[0], tip[1]),
			(mid[0] + nx * width, mid[1] + ny * width), (root[0] + nx * width, root[1] + ny * width)]
		feathers.append(poly)
	for poly in feathers:
		d.polygon(poly, fill=255)
	# ombro da asa: a base arredondada junto à placa
	d.ellipse([cx + side * 40 - 90, cy - 70, cx + side * 40 + 90, cy + 60], fill=255)
	return m, feathers


def crest(victory, title=None):
	img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
	metal_hi, metal_lo = ((236, 198, 120), (120, 82, 36)) if victory else ((120, 116, 110), (38, 36, 34))
	lacquer = (150, 22, 18) if victory else (70, 10, 8)
	# espada atrás, de pé
	sword = Image.new("L", (W, H), 0)
	d = ImageDraw.Draw(sword)
	cx = W // 2
	d.rectangle([cx - 22, 10, cx + 22, 60], fill=255)            # pomo e punho
	d.ellipse([cx - 30, 0, cx + 30, 40], fill=255)
	d.rectangle([cx - 110, 96, cx + 110, 122], fill=255)          # guarda
	d.polygon([(cx - 136, 109), (cx - 110, 92), (cx - 110, 126)], fill=255)
	d.polygon([(cx + 136, 109), (cx + 110, 92), (cx + 110, 126)], fill=255)
	d.rectangle([cx - 12, 56, cx + 12, 98], fill=255)
	blade_end = 330 if victory else 230
	d.polygon([(cx - 36, 126), (cx + 36, 126), (cx + 30, blade_end), (cx - 30, blade_end)], fill=255)
	if not victory:
		d.polygon([(cx - 30, blade_end), (cx + 30, blade_end), (cx + 8, blade_end - 22), (cx - 12, blade_end + 14)], fill=0)
	layer = gradient((W, H), metal_hi, metal_lo)
	layer = Image.composite(layer, Image.new("RGBA", (W, H), (0, 0, 0, 0)), sword)
	img.alpha_composite(layer)
	img.alpha_composite(bevel(sword, metal_hi + (200,), (20, 14, 8, 220), 3))
	# asas
	for side in (1, -1):
		wm, feathers = wing_mask(side)
		gold = gradient((W, H), metal_hi, metal_lo)
		n = noise((W, H), 40, 7 + side)
		gold = Image.merge("RGBA", [ImageChops.multiply(c, n.point(lambda v: min(255, v + 110))) for c in gold.split()[:3]] + [gold.split()[3]])
		img.paste(gold, (0, 0), wm)
		# vermelho laqueado no miolo de cada pena
		d = ImageDraw.Draw(img)
		for poly in feathers:
			(rx, ry), (mx, my), (tx, ty), (ox, oy), (bx, by) = poly
			inner = [((rx + bx) / 2 * 0.6 + tx * 0.4, (ry + by) / 2 * 0.6 + ty * 0.4), ((mx + ox) / 2 * 0.3 + tx * 0.7, (my + oy) / 2 * 0.3 + ty * 0.7),
				(ox * 0.8 + tx * 0.2, oy * 0.8 + ty * 0.2), (ox * 0.7 + bx * 0.3, oy * 0.7 + by * 0.3)]
			d.polygon(inner, fill=lacquer + (235,))
			d.line([poly[0], poly[1], poly[2]], fill=(40, 24, 10, 255), width=3)
		img.alpha_composite(bevel(wm, metal_hi + (160,), (25, 15, 5, 200), 2))
	# placa central (recebe o nome do mapa e o título)
	plate = Image.new("L", (W, H), 0)
	pd = ImageDraw.Draw(plate)
	pd.polygon([(cx - 300, 262), (cx + 300, 262), (cx + 330, 336), (cx + 280, 420), (cx - 280, 420), (cx - 330, 336)], fill=255)
	base = gradient((W, H), (60, 18, 14) if victory else (34, 30, 28), (20, 8, 6) if victory else (12, 10, 10))
	img.paste(base, (0, 0), plate)
	rim = ImageChops.subtract(plate.filter(ImageFilter.MaxFilter(9)), plate)
	img.paste(gradient((W, H), metal_hi, metal_lo), (0, 0), rim)
	img.alpha_composite(bevel(plate, (255, 220, 160, 90), (0, 0, 0, 160), 4))
	if not victory:
		# rachaduras
		rnd = random.Random(3)
		d = ImageDraw.Draw(img)
		for _ in range(14):
			x, y = rnd.randint(180, 840), rnd.randint(60, 420)
			for _ in range(5):
				nx, ny = x + rnd.randint(-40, 40), y + rnd.randint(-20, 30)
				d.line([(x, y), (nx, ny)], fill=(10, 6, 4, 230), width=2)
				x, y = nx, ny
	# título gravado
	title = title or ("VICTORY" if victory else "DEFEAT")
	tm = Image.new("L", (W, H), 0)
	td = ImageDraw.Draw(tm)
	# encolhe a letra até o título caber na placa
	for pt in range(104, 60, -4):
		font = ImageFont.truetype(FONT, pt) if FONT else ImageFont.load_default()
		bw = td.textbbox((0, 0), title, font=font)
		if bw[2] - bw[0] <= 540 or not FONT:
			break
	pos = (cx - (bw[2] - bw[0]) // 2 - bw[0], 296 - bw[1])
	td.text(pos, title, font=font, fill=255)
	shadow = tm.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(3))
	img.paste(Image.new("RGBA", (W, H), (0, 0, 0, 230)), (0, 0), shadow)
	if victory:
		glow = tm.filter(ImageFilter.GaussianBlur(14))
		img.paste(Image.new("RGBA", (W, H), (255, 120, 40, 120)), (0, 0), glow)
		letters = gradient((W, H), (255, 240, 190), (190, 130, 50))
	else:
		letters = gradient((W, H), (230, 70, 50), (110, 14, 10))
	img.paste(letters, (0, 0), tm)
	img.alpha_composite(bevel(tm, (255, 255, 230, 200) if victory else (255, 160, 140, 160), (40, 10, 0, 220), 2))
	return img


def plate():
	img = gradient((512, 128), (34, 32, 30), (14, 13, 12))
	n = noise((512, 128), 20, 11)
	img = Image.merge("RGBA", [ImageChops.multiply(c, n.point(lambda v: min(255, v + 120))) for c in img.split()[:3]] + [img.split()[3]])
	d = ImageDraw.Draw(img)
	d.rectangle([0, 0, 511, 127], outline=(120, 92, 52, 255), width=2)
	d.rectangle([3, 3, 508, 124], outline=(40, 30, 18, 255), width=1)
	return img


def main():
	save(crest(True), "crest_victory.png")
	save(crest(False), "crest_defeat.png")
	save(plate(), "plate.png")


if __name__ == "__main__":
	main()
