#!/usr/bin/env python3
"""Recorta os ícones de tecnologia dos atlas (refs/techs/<atlas>.png, 1536x1024,
pintados com o nome embaixo de cada quadro) para
art/textures/ui/session/portraits/technologies/w40k/<atlas>/<n>.png.

Só a pintura: o quadrado sai do miolo de cada moldura, sem o rótulo. BOXES dá,
por atlas e em ordem de leitura (linha a linha, da esquerda para a direita),
o centro (x, y) e o lado do quadrado. tools/dow/techs.py usa o número do ícone.

Uso (na pasta do mod):
  python3 tools/dow/tech_icons.py            grava os ícones
  python3 tools/dow/tech_icons.py --sheet D  só as folhas de conferência em D
"""
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.normpath(os.path.join(HERE, "..", ".."))
SRC = os.path.join(MOD, "refs", "techs")
OUT = "art/textures/ui/session/portraits/technologies/w40k"
SIZE = 128


def row(y, s, xs):
	return [(x, y, s) for x in xs]


BOXES = {
	# Space Marines: 8 dos capítulos (linha 1), 6 (linha 2), 6 gerais.
	"marines": row(362, 98, (172, 337, 536, 704, 888, 1056, 1244, 1406))
		+ row(638, 98, (204, 405, 643, 846, 1101, 1325))
		+ row(876, 110, (218, 436, 656, 876, 1097, 1325)),
	# Caos: 6 das legiões (linha 1), 6 (linha 2), 6 gerais.
	"chaos": row(255, 132, (227, 434, 677, 885, 1135, 1335))
		+ row(550, 132, (180, 412, 668, 878, 1135, 1367))
		+ row(838, 122, (192, 425, 667, 892, 1125, 1347)),
	# Guarda Imperial: armas (6) + comando (3); blindados (5) + artilharia (4);
	# fortificações (5) + logística (4); doutrinas (10).
	"imperial": row(268, 92, (95, 257, 420, 582, 742, 905, 1085, 1265, 1435))
		+ row(498, 92, (100, 264, 435, 595, 752, 935, 1122, 1292, 1455))
		+ row(716, 88, (97, 270, 430, 592, 750, 930, 1107, 1282, 1450))
		+ row(912, 80, (70, 245, 397, 550, 697, 845, 1000, 1150, 1297, 1445)),
	"orks": row(290, 160, (150, 395, 640, 885, 1135, 1385))
		+ row(538, 155, (150, 395, 640, 885, 1135, 1385))
		+ row(782, 150, (150, 395, 640, 885, 1135, 1385)),
	# Eldar: 6 linhas (psíquica, osso-espírito, pedras-espírito, Teia,
	# antigravidade, armas) de 5.
	"eldar": row(172, 88, (427, 650, 885, 1120, 1337))
		+ row(320, 88, (427, 650, 885, 1120, 1337))
		+ row(468, 88, (427, 650, 885, 1120, 1337))
		+ row(612, 88, (427, 650, 885, 1120, 1337))
		+ row(745, 82, (427, 650, 885, 1120, 1337))
		+ row(893, 88, (427, 650, 885, 1120, 1337)),
	"dark_eldar": row(258, 160, (145, 403, 648, 890, 1140, 1395))
		+ row(522, 160, (145, 403, 648, 890, 1140, 1395))
		+ row(795, 160, (145, 403, 648, 890, 1140, 1395)),
	"necron": row(360, 225, (340, 770, 1198)) + row(735, 225, (340, 770, 1198)),
	"tau": row(284, 140, (150, 403, 648, 893, 1145, 1390))
		+ row(530, 140, (150, 403, 648, 893, 1145, 1390))
		+ row(778, 140, (150, 403, 648, 893, 1145, 1390)),
}


def crop(atlas, n):
	img = Image.open(os.path.join(SRC, atlas + ".png")).convert("RGB")
	x, y, s = BOXES[atlas][n]
	h = s // 2
	return img.crop((x - h, y - h, x + h, y + h)).resize((SIZE, SIZE), Image.LANCZOS)


def icon_path(atlas, n):
	"""Caminho do ícone como o campo "icon" da tecnologia o quer (relativo a
	session/portraits/technologies/)."""
	return "w40k/%s/%02d.png" % (atlas, n)


def write_all():
	count = 0
	for atlas, boxes in BOXES.items():
		img = Image.open(os.path.join(SRC, atlas + ".png")).convert("RGB")
		d = os.path.join(MOD, OUT, atlas)
		os.makedirs(d, exist_ok=True)
		for n, (x, y, s) in enumerate(boxes):
			h = s // 2
			img.crop((x - h, y - h, x + h, y + h)).resize((SIZE, SIZE), Image.LANCZOS).save(os.path.join(d, "%02d.png" % n))
			count += 1
	return count


def sheets(dest):
	"""Atlas com os quadrados marcados (vermelho) e a folha dos recortes."""
	os.makedirs(dest, exist_ok=True)
	for atlas, boxes in BOXES.items():
		img = Image.open(os.path.join(SRC, atlas + ".png")).convert("RGB")
		draw = ImageDraw.Draw(img)
		for n, (x, y, s) in enumerate(boxes):
			h = s // 2
			draw.rectangle((x - h, y - h, x + h, y + h), outline=(255, 0, 0), width=3)
			draw.text((x - h + 4, y - h + 2), str(n), fill=(255, 255, 0))
		img.save(os.path.join(dest, atlas + "_boxes.png"))
		cols = 10
		sheet = Image.new("RGB", (cols * SIZE, ((len(boxes) + cols - 1) // cols) * SIZE))
		for n in range(len(boxes)):
			x, y, s = boxes[n]
			h = s // 2
			sheet.paste(img.crop((x - h + 3, y - h + 3, x + h - 3, y + h - 3)).resize((SIZE, SIZE)), ((n % cols) * SIZE, (n // cols) * SIZE))
		sheet.save(os.path.join(dest, atlas + "_sheet.png"))


if __name__ == "__main__":
	if len(sys.argv) > 2 and sys.argv[1] == "--sheet":
		sheets(sys.argv[2])
	else:
		print("ícones:", write_all())
