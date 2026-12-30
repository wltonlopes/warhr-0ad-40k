"""Estandartes das facções para o ponto estratégico (hasteados na captura).

Recorta os estandartes de banners.png (folha do usuário, 2026-12-30; fica fora
do Git) e compõe, com o pano do estandarte dos Ultramarines, os das facções que
a folha não tem (COMPOSED). As placas com os nomes das facções saem: fica só o
pano, a cor e o símbolo (unlabel). Grava, por facção (<civ> de simulation/data/civs):
  art/textures/skins/props/dow/banners/<civ>.png    (pano, alfa recorta a barra rasgada)
  art/actors/props/special/dow/banners/<civ>.xml    (malhas de tools/models/point_banner.py)
  simulation/templates/special/dow/banners/<civ>.xml

Quem hasteia é simulation/components/CaptureBanner.js.

Uso (na pasta do mod, precisa de numpy e PIL):
  python3 tools/dow/point_banners.py [banners.png]
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SIZE = 512
GAIN = 1.35  # no jogo o pano, de pé, recebe pouca luz
CREAM = np.array((214, 196, 164), float)
# (x0, x1, y0, y1) de cada estandarte na folha de 1536 x 1024.
BOX = {
	"marines": (20, 279, 0, 253), "blood_ravens": (286, 545, 0, 253), "marines_black_templars": (548, 785, 0, 253),
	"marines_salamanders": (791, 1045, 0, 253), "marines_imperial_fists": (1052, 1308, 0, 253),
	"chaos": (15, 278, 254, 506), "chaos_word_bearers": (284, 539, 254, 506), "chaos_thousand_sons": (542, 782, 254, 506),
	"chaos_emperors_children": (785, 1038, 254, 506), "chaos_world_eaters": (1042, 1293, 254, 506),
	"chaos_death_guard": (1296, 1536, 254, 506),
	"badab": (10, 281, 507, 760), "vraks": (285, 545, 507, 760), "tau": (548, 784, 507, 760), "eldar": (787, 1037, 507, 760),
	"dark_eldar": (1042, 1289, 507, 760), "necron": (1292, 1531, 507, 760),
	"tyranids": (13, 272, 761, 1024), "orks": (279, 538, 761, 1024),
}
# Fim da placa (linha, em SIZE): as de dois nomes são mais altas; padrão 90.
BOTTOM = {civ: 101 for civ in ("badab", "chaos_word_bearers", "chaos_emperors_children", "chaos_world_eaters", "vraks", "orks", "tyranids")}
# Facções sem estandarte na folha: (cor do pano, símbolo).
COMPOSED = {
	"imperial": ((66, 74, 42), "winged_skull"),
	"sororitas": ((96, 14, 20), "fleur"),
	"mechanicus": ((128, 34, 20), "cog"),
	"marines_blood_angels": ((140, 16, 18), "winged_drop"),
	"marines_dark_angels": ((16, 56, 34), "winged_sword"),
	"marines_space_wolves": ((86, 108, 128), "wolf"),
}


def crop(sheet, civ):
	"""Recorte em SIZE x SIZE com alfa: o fundo quase preto em volta sai (inunda a partir da borda)."""
	x0, x1, y0, y1 = BOX[civ]
	im = sheet.crop((x0, y0, x1, y1)).resize((SIZE, SIZE), Image.LANCZOS)
	lum = np.array(im).astype(int).max(2)
	soft = np.array(Image.fromarray(lum.astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2))).astype(int)
	wall = Image.fromarray(np.where(soft > 16, 255, 0).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))
	pad = Image.new("L", (SIZE + 2, SIZE + 2), 0)
	pad.paste(wall, (1, 1))
	ImageDraw.floodfill(pad, (0, 0), 128)
	mask = Image.fromarray(np.where(np.array(pad)[1:-1, 1:-1] == 128, 0, 255).astype(np.uint8)).filter(ImageFilter.MinFilter(5))
	# só o pedaço ligado ao meio do estandarte: sem ciscos soltos em volta
	ImageDraw.floodfill(mask, (SIZE // 2, 110), 200)
	mask = Image.fromarray(np.where(np.array(mask) == 200, 255, 0).astype(np.uint8))
	return im, mask


def unlabel(im, rng, bottom):
	"""Sem a placa do alto (e o nome da facção): o pano do próprio estandarte sobe até a barra dourada."""
	a = np.array(im).astype(float)
	area = Image.new("L", (SIZE, SIZE), 0)
	ImageDraw.Draw(area).rectangle((38, 18, SIZE - 39, bottom), fill=255)
	area = np.array(area.filter(ImageFilter.GaussianBlur(1.5))).astype(float)[..., None] / 255
	# cor do pano: a mediana logo abaixo da placa
	color = np.median(a[108:140, 60:SIZE - 60].reshape(-1, 3), axis=0)
	yy, xx = np.mgrid[0:SIZE, 0:SIZE]
	noise = np.array(Image.fromarray((rng.random((SIZE // 2, SIZE // 2)) * 255).astype(np.uint8)).resize((SIZE, SIZE), Image.BICUBIC)).astype(float) / 255 - 0.5
	folds = 1 + 0.10 * np.sin(xx / 23.0 + 0.8 * np.sin(yy / 90.0)) + 0.05 * np.sin(xx / 9.0)
	shade = folds * (1 + 0.28 * noise) * (0.5 + 0.5 * np.clip((yy - 16) / 26, 0, 1))  # sombra da barra
	a = a * (1 - area) + color * shade[..., None] * area
	return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def bright(im, box=None):
	"""Máscara (L) do que é claro (símbolos cor de osso), só dentro de box."""
	a = np.array(im).astype(int)
	m = np.clip((a.min(2) - 70) * 5, 0, 255).astype(np.uint8)
	if box:
		keep = np.zeros_like(m)
		keep[box[1]:box[3], box[0]:box[2]] = 1
		m = m * keep
	return Image.fromarray(m)


def dark(im, box):
	a = np.array(im).astype(int).max(2)
	m = np.zeros_like(a)
	m[box[1]:box[3], box[0]:box[2]] = np.clip((95 - a[box[1]:box[3], box[0]:box[2]]) * 6, 0, 255)
	return Image.fromarray(m.astype(np.uint8))


def poly(points, scale=1.0, at=(256, 290)):
	img = Image.new("L", (SIZE, SIZE), 0)
	d = ImageDraw.Draw(img)
	for value, shape in points:
		d.polygon([(at[0] + x * scale, at[1] + y * scale) for x, y in shape], fill=value)
	return img


def mirror(half):
	"""Contorno fechado a partir da metade direita (de cima para baixo)."""
	return half + [(-x, y) for x, y in reversed(half)]


def lower(img, dy):
	"""Símbolo um pouco mais baixo (sem o livro dos Blood Ravens embaixo, ficaria colado na placa)."""
	out = Image.new("L", img.size, 0)
	out.paste(img, (0, dy))
	return out


def symbol(kind, cells):
	if kind == "winged_skull":
		return lower(bright(cells["blood_ravens"][0], (30, 120, 482, 318)), 58)
	if kind == "winged_sword":
		return bright(cells["chaos_emperors_children"][0], (45, 110, 467, 430))
	if kind == "winged_drop":
		wings = bright(cells["blood_ravens"][0], (30, 120, 482, 285))
		drop = [(0, -112), (16, -70), (36, -28), (46, 8), (40, 38), (22, 58), (0, 64)]
		d = ImageDraw.Draw(wings)
		grow = [(x * 1.32 + (4 if x else 0), y * 1.2 - 2) for x, y in drop]
		d.polygon([(256 + x, 250 + y) for x, y in mirror(grow)], fill=0)
		d.polygon([(256 + x, 250 + y) for x, y in mirror(drop)], fill=255)
		return lower(wings, 48)
	if kind == "fleur":
		petal = mirror([(0, -160), (20, -118), (40, -72), (42, -28), (28, 8), (20, 34)])
		side = [(34, 34), (40, -4), (64, -52), (104, -78), (142, -62), (156, -22), (140, 14), (108, 22), (98, 0), (114, -10), (120, -28),
			(104, -38), (82, -14), (72, 34)]
		band = mirror([(0, 40), (84, 40), (84, 66), (0, 66)])
		tail = mirror([(0, 142), (18, 112), (24, 72)])
		foot = [(32, 72), (74, 72), (80, 98), (108, 116), (84, 130), (54, 118), (38, 98)]
		return poly([(255, s) for s in (petal, side, [(-x, y) for x, y in side], band, tail, foot, [(-x, y) for x, y in foot])])
	if kind == "cog":
		img = Image.new("L", (SIZE, SIZE), 0)
		d = ImageDraw.Draw(img)
		for i in range(12):
			a = np.pi * i / 6
			ux, uy = np.cos(a), np.sin(a)
			d.polygon([(256 + ux * r - uy * w, 285 + uy * r + ux * w) for r, w in ((110, 24), (158, 17), (158, -17), (110, -24))], fill=255)
		d.ellipse((256 - 128, 285 - 128, 256 + 128, 285 + 128), fill=255)
		d.ellipse((256 - 92, 285 - 92, 256 + 92, 285 + 92), fill=0)
		skull = bright(cells["chaos_world_eaters"][0], (178, 196, 332, 400))
		box = skull.getbbox()
		skull = skull.crop(box)
		k = 142 / max(skull.size)
		skull = skull.resize((int(skull.width * k), int(skull.height * k)), Image.LANCZOS)
		img.paste(255, (256 - skull.width // 2, 285 - skull.height // 2), skull)
		return img
	if kind == "wolf":
		head = mirror([(0, -62), (30, -72), (58, -92), (96, -150), (112, -96), (112, -44), (142, -8), (118, 0), (134, 34), (104, 36),
			(108, 66), (76, 62), (62, 92), (44, 128), (0, 146)])
		eye = [(24, -8), (74, -34), (66, -4), (40, 8)]
		muzzle = [(18, 6), (30, 66), (20, 78), (12, 40)]
		nose = mirror([(0, 74), (26, 74), (20, 92), (0, 102)])
		mouth = mirror([(0, 112), (32, 106), (24, 118), (0, 126)])
		ear = [(88, -112), (98, -76), (78, -66), (70, -84)]
		cuts = [eye, muzzle, ear]
		cuts += [[(-x, y) for x, y in c] for c in cuts]
		return poly([(255, head)] + [(0, c) for c in cuts + [nose, mouth]])
	raise KeyError(kind)


def cloth(cells, color, rng):
	"""Pano dos Ultramarines sem o símbolo e na cor pedida; moldura, barra dourada e rasgos ficam."""
	im, mask = cells["marines"]
	a = np.array(im).astype(float)
	r, g, b = a[..., 0], a[..., 1], a[..., 2]
	blue = (b > r + 10) & (np.arange(SIZE)[:, None] > 84)
	inner = np.zeros((SIZE, SIZE), bool)
	inner[100:432, 55:457] = True
	# o "V" dourado da barra começa mais alto nos lados
	yy, xx = np.mgrid[0:SIZE, 0:SIZE]
	inner &= yy < 375 + (201 - np.abs(xx - 256)) * 0.38
	lum = np.where(blue, 0.25 * r + 0.35 * g + 0.4 * b, np.nan)
	noise = np.array(Image.fromarray((rng.random((SIZE // 2, SIZE // 2)) * 255).astype(np.uint8)).resize((SIZE, SIZE), Image.BICUBIC)).astype(float) / 255 - 0.5
	folds = 1 + 0.10 * np.sin(xx / 23.0 + 0.8 * np.sin(yy / 90.0)) + 0.05 * np.sin(xx / 9.0)
	fill = np.nanmedian(lum) * folds * (1 + 0.28 * noise)
	lum = np.where(inner, fill, lum)
	paint = inner | blue
	ref = np.nanmedian(lum)
	out = a.copy()
	shade = (np.clip(np.nan_to_num(lum, nan=ref) / ref, 0.25, 1.3) * 0.62)[..., None]
	out[paint] = (np.array(color, float) * shade)[paint]
	return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), mask


def compose(cells, color, kind, rng):
	im, mask = cloth(cells, color, rng)
	sym = np.array(symbol(kind, cells).filter(ImageFilter.GaussianBlur(0.8))).astype(float) / 255
	grain = np.array(Image.fromarray((rng.random((SIZE // 3 + 1, SIZE // 3 + 1)) * 255).astype(np.uint8)).resize((SIZE, SIZE), Image.BICUBIC)).astype(float) / 255
	paint = CREAM * (0.86 + 0.22 * grain[..., None])
	worn = sym * np.where(grain > 0.94, 0.35, 1.0)
	a = np.array(im).astype(float)
	a = a * (1 - worn[..., None]) + paint * worn[..., None]
	im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
	return im, mask


ACTOR = '''<?xml version="1.0" encoding="utf-8"?>
<!-- Gerado por tools/dow/point_banners.py: estandarte de %s no ponto estratégico (CaptureBanner). -->
<actor version="1">
	<castshadow/>
	<group>
		<variant name="Base">
			<mesh>props/dow/banner_cloth.dae</mesh>
			<props>
				<prop actor="props/special/dow/banner_pole.xml" attachpoint="root"/>
			</props>
			<textures>
				<texture file="props/dow/banners/%s.png" name="baseTex"/>
			</textures>
		</variant>
	</group>
	<material>basic_trans.xml</material>
</actor>
'''
TEMPLATE = '''<?xml version="1.0" encoding="utf-8"?>
<!-- Gerado por tools/dow/point_banners.py. -->
<Entity parent="template_dow_banner">
  <VisualActor>
    <Actor>props/special/dow/banners/%s.xml</Actor>
  </VisualActor>
</Entity>
'''


def main():
	src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(MOD, "banners.png")
	sheet = Image.open(src).convert("RGB")
	cells = {civ: crop(sheet, civ) for civ in BOX}
	done = {civ: cell for civ, cell in cells.items() if civ != "blood_ravens"}
	for i, (civ, (color, kind)) in enumerate(COMPOSED.items()):
		done[civ] = compose(cells, color, kind, np.random.default_rng(i))
	for rel in ("art/textures/skins/props/dow/banners", "art/actors/props/special/dow/banners", "simulation/templates/special/dow/banners"):
		os.makedirs(os.path.join(MOD, rel), exist_ok=True)
	for civ, (im, mask) in sorted(done.items()):
		im = unlabel(im, np.random.default_rng(7), BOTTOM.get(civ, 90))
		im = Image.fromarray(np.clip(np.array(im).astype(float) * GAIN, 0, 255).astype(np.uint8)).convert("RGBA")
		im.putalpha(mask)
		im.save(os.path.join(MOD, "art/textures/skins/props/dow/banners", civ + ".png"))
		open(os.path.join(MOD, "art/actors/props/special/dow/banners", civ + ".xml"), "w", encoding="utf-8").write(ACTOR % (civ, civ))
		open(os.path.join(MOD, "simulation/templates/special/dow/banners", civ + ".xml"), "w", encoding="utf-8").write(TEMPLATE % civ)
	print(len(done), "estandartes:", " ".join(sorted(done)))


if __name__ == "__main__":
	main()
