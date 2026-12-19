"""Interface da partida no estilo grimdark (atlas refs/ui/layout_gameplay.png,
variante "Compacto"): metal escuro rebitado, molduras de bronze e ouro
desgastado, vermelho imperial, águia com caveira sobre o emblema da facção,
caveiras no alto dos painéis e anel de ferro no minimapa redondo.

Grava as texturas em art/textures/ui/dow/session/ (e o anel do minimapa por
cima do do jogo base, em art/textures/ui/session/minimap/round/border.png);
os sprites que as usam estão em gui/session/sprites.xml. Os ícones de unidades,
estruturas e facções não mudam.

Só PIL (sem numpy). Uso (na pasta do mod):  python3 tools/dow/gen_session_ui.py
"""
import math
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(MOD, "art", "textures", "ui", "dow", "session")
REF = os.path.join(MOD, "refs", "ui", "layout_gameplay.png")

# Paleta do atlas (H. Paleta de cores).
BLACK = (11, 11, 11)
ARMOR = (42, 42, 42)
RED = (122, 14, 14)
GOLD = (176, 138, 74)
GOLD_HI = (226, 190, 120)
BRONZE = (96, 72, 40)
GREEN = (57, 193, 107)
BLUE = (46, 95, 255)
ORANGE = (255, 140, 66)


def save(img, rel, base=OUT):
	path = os.path.join(base, rel)
	os.makedirs(os.path.dirname(path), exist_ok=True)
	img.save(path)
	print("  " + os.path.relpath(path, MOD))


def tile_noise(size, sigma, blur, seed):
	"""Ruído cinza que emenda nas bordas (gerado 3x3 e borrado com as vizinhas)."""
	random.seed(seed)
	n = Image.effect_noise((size, size), sigma).convert("L")
	big = Image.new("L", (size * 3, size * 3))
	for i in range(3):
		for j in range(3):
			big.paste(n, (i * size, j * size))
	big = big.filter(ImageFilter.GaussianBlur(blur))
	return big.crop((size, size, 2 * size, 2 * size))


def lerp(a, b, t):
	return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def colorize(gray, dark, light):
	"""Mapeia um canal cinza entre duas cores."""
	lut = []
	for ch in range(3):
		lut += [int(dark[ch] + (light[ch] - dark[ch]) * i / 255) for i in range(256)]
	return Image.merge("RGB", (gray, gray, gray)).point(lut)


# ----------------------------------------------------------------- metal
def metal():
	"""Chapa de metal escuro, emendável, com sujeira e arranhões."""
	n = 256
	grain = tile_noise(n, 60, 0.8, 1)
	cloud = tile_noise(n, 90, 14, 2)
	gray = ImageChops.blend(grain, cloud, 0.6)
	img = colorize(gray, (14, 14, 15), (52, 50, 48))
	d = ImageDraw.Draw(img, "RGBA")
	rnd = random.Random(7)
	for _ in range(70):
		x, y = rnd.randrange(n), rnd.randrange(n)
		ang = rnd.uniform(-0.5, 0.5) + (math.pi / 2 if rnd.random() < 0.3 else 0)
		ln = rnd.randrange(6, 40)
		for dx in (-n, 0, n):
			for dy in (-n, 0, n):
				d.line((x + dx, y + dy, x + dx + ln * math.cos(ang), y + dy + ln * math.sin(ang)), fill=(120, 116, 108, rnd.randrange(18, 50)), width=1)
	# Ferrugem/óleo em manchas.
	rust = tile_noise(n, 120, 24, 3).point(lambda v: max(0, (v - 150) * 3))
	img = Image.composite(lerp_img(img, (46, 22, 14)), img, rust)
	save(img, "metal.png")
	return img


def lerp_img(img, color, t=0.55):
	return Image.blend(img, Image.new("RGB", img.size, color), t)


def rivet(d, cx, cy, r):
	d.ellipse((cx - r - 1, cy - r - 1, cx + r + 1, cy + r + 1), fill=(0, 0, 0, 200))
	d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=BRONZE + (255,))
	d.ellipse((cx - r + 1, cy - r + 1, cx + r - 1, cy + r - 1), fill=GOLD + (255,))
	d.ellipse((cx - r * 0.5, cy - r * 0.6, cx, cy - r * 0.1), fill=GOLD_HI + (255,))


# ----------------------------------------------------------------- molduras
def frame9(n=128, b=20):
	"""Moldura de 9 fatias (cantos de b px): ferro escuro, chanfro de bronze,
	filete de ouro por dentro, cantoneiras com rebite. O miolo é transparente
	(o metal vem por baixo, ladrilhado)."""
	img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	# Aro de ferro.
	for i in range(b - 6):
		t = i / (b - 7)
		c = lerp((6, 6, 6), (40, 38, 36), math.sin(t * math.pi))
		d.rectangle((i, i, n - 1 - i, n - 1 - i), outline=c + (255,))
	# Chanfro de bronze (claro em cima/esquerda, escuro embaixo/direita).
	o = b - 7
	d.line((o, o, n - 1 - o, o), fill=GOLD + (255,), width=2)
	d.line((o, o, o, n - 1 - o), fill=GOLD + (255,), width=2)
	d.line((o, n - 1 - o, n - 1 - o, n - 1 - o), fill=BRONZE + (255,), width=2)
	d.line((n - 1 - o, o, n - 1 - o, n - 1 - o), fill=BRONZE + (255,), width=2)
	# Sombra para dentro.
	for i in range(5):
		d.rectangle((b - 4 + i, b - 4 + i, n - b + 3 - i, n - b + 3 - i), outline=(0, 0, 0, 150 - i * 30))
	# Filete externo claro (borda que pega luz).
	d.rectangle((0, 0, n - 1, n - 1), outline=(70, 62, 50, 255))
	# Cantoneiras douradas com rebite.
	for cx, cy, sx, sy in ((0, 0, 1, 1), (n - 1, 0, -1, 1), (0, n - 1, 1, -1), (n - 1, n - 1, -1, -1)):
		arm = b + 4
		d.polygon([(cx, cy), (cx + sx * arm, cy), (cx + sx * arm, cy + sy * 4), (cx + sx * 4, cy + sy * 4),
			(cx + sx * 4, cy + sy * arm), (cx, cy + sy * arm)], fill=GOLD + (255,))
		d.line((cx + sx * 1, cy + sy * 1, cx + sx * arm, cy + sy * 1), fill=GOLD_HI + (255,))
		rivet(d, cx + sx * 9, cy + sy * 9, 3)
	save(img, "frame.png")


def frame_thin(n=64, b=8):
	"""Moldura fina (tooltips, botões): ferro com filete de ouro."""
	img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	d.rectangle((0, 0, n - 1, n - 1), outline=(4, 4, 4, 255), width=2)
	d.rectangle((2, 2, n - 3, n - 3), outline=GOLD + (255,), width=1)
	d.rectangle((3, 3, n - 4, n - 4), outline=(40, 30, 18, 255), width=1)
	d.rectangle((4, 4, n - 5, n - 5), outline=(0, 0, 0, 120), width=1)
	for cx, cy, sx, sy in ((0, 0, 1, 1), (n - 1, 0, -1, 1), (0, n - 1, 1, -1), (n - 1, n - 1, -1, -1)):
		d.polygon([(cx, cy), (cx + sx * 7, cy), (cx, cy + sy * 7)], fill=GOLD_HI + (255,))
	save(img, "frame_thin.png")


def trim():
	"""Friso horizontal de bronze e ouro (pé da barra superior, alto dos painéis)."""
	w, h = 64, 16
	img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	rows = [(0, 0, 0, 200), BRONZE + (255,), GOLD + (255,), GOLD_HI + (255,), GOLD + (255,), BRONZE + (255,),
		(40, 30, 18, 255), (0, 0, 0, 220), (0, 0, 0, 140), (0, 0, 0, 60)]
	for y, c in enumerate(rows):
		d.line((0, y, w, y), fill=c)
	# Rebites espaçados (emenda a cada 64 px).
	for x in (16, 48):
		d.ellipse((x - 2, 2, x + 2, 6), fill=GOLD_HI + (255,), outline=(30, 20, 10, 255))
	save(img, "trim.png")
	save(img.transpose(Image.ROTATE_90), "trim_v.png")


def topbar():
	"""Faixa da barra superior: metal com sombra embaixo (a cor vem do metal
	ladrilhado; aqui só o degradê e o filete de cima)."""
	w, h = 8, 64
	img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	for y in range(h):
		t = y / (h - 1)
		d.line((0, y, w, y), fill=(0, 0, 0, int(40 + 120 * t)))
	d.line((0, 0, w, 0), fill=(90, 80, 64, 255))
	save(img, "topbar_shade.png")


def slot():
	"""Fundo dos botões de comando: nicho escuro com tom vermelho e aro de bronze."""
	n = 64
	img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	for i in range(n // 2):
		t = i / (n / 2)
		c = lerp((52, 10, 10), (14, 8, 8), t)
		d.rectangle((i, i, n - 1 - i, n - 1 - i), fill=c + (255,))
	d.rectangle((0, 0, n - 1, n - 1), outline=(0, 0, 0, 255), width=2)
	d.rectangle((2, 2, n - 3, n - 3), outline=BRONZE + (255,), width=2)
	d.line((4, 4, n - 5, 4), fill=GOLD + (255,))
	d.line((4, 4, 4, n - 5), fill=GOLD + (255,))
	save(img, "slot.png")


def bar(name, color):
	"""Barra de estado: degradê com brilho em cima e sombra embaixo."""
	w, h = 8, 16
	img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	hi = lerp(color, (255, 255, 255), 0.45)
	lo = lerp(color, (0, 0, 0), 0.55)
	for y in range(h):
		t = y / (h - 1)
		c = lerp(hi, color, t / 0.35) if t < 0.35 else lerp(color, lo, (t - 0.35) / 0.65)
		d.line((0, y, w, y), fill=c + (255,))
	save(img, "bar_%s.png" % name)


def ring():
	"""Anel de ferro do minimapa redondo (por cima do do jogo base): o miolo
	transparente deixa o mapa à mostra; rebites de ouro e uma faixa vermelha."""
	n = 512
	img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	c = n / 2
	r_out, r_in = c - 2, c * 0.87
	for i in range(int(r_out - r_in)):
		r = r_out - i
		t = i / (r_out - r_in)
		col = lerp((10, 10, 10), (58, 54, 50), math.sin(t * math.pi) ** 0.7)
		d.ellipse((c - r, c - r, c + r, c + r), outline=col + (255,), width=2)
	# Bronze nas duas beiradas.
	for r, col, wdt in ((r_out, GOLD, 4), (r_out - 5, BRONZE, 2), (r_in + 3, GOLD, 3), (r_in, (0, 0, 0), 3)):
		d.ellipse((c - r, c - r, c + r, c + r), outline=col + (255,), width=wdt)
	mid = (r_out + r_in) / 2
	for k in range(16):
		a = k * math.pi / 8 + math.pi / 16
		x, y = c + mid * math.cos(a), c + mid * math.sin(a)
		rivet(d, x, y, 6 if k % 2 else 4)
	# Sombra para dentro do mapa.
	sh = Image.new("RGBA", (n, n), (0, 0, 0, 0))
	ImageDraw.Draw(sh).ellipse((c - r_in + 2, c - r_in + 2, c + r_in - 2, c + r_in - 2), outline=(0, 0, 0, 200), width=10)
	sh = sh.filter(ImageFilter.GaussianBlur(5))
	mask = Image.new("L", (n, n), 0)
	ImageDraw.Draw(mask).ellipse((c - r_in, c - r_in, c + r_in, c + r_in), fill=255)
	sh.putalpha(ImageChops.multiply(sh.getchannel("A"), mask))
	img.alpha_composite(sh)
	save(img.resize((256, 256), Image.LANCZOS), "session/minimap/round/border.png", os.path.join(MOD, "art", "textures", "ui"))


# ----------------------------------------------------------------- do atlas
def keyed(box, scale, thresh=0.16, soft=0.22):
	"""Recorte do atlas sobre fundo preto, com alfa pelo brilho."""
	src = Image.open(REF).convert("RGB").crop(box)
	src = src.resize((src.width * scale, src.height * scale), Image.LANCZOS)
	lum = src.convert("L")
	alpha = lum.point(lambda v: int(max(0, min(255, (v / 255 - thresh) / soft * 255))))
	out = src.copy()
	out.putalpha(alpha)
	return out


def square(img, size):
	img = img.copy()
	img.thumbnail((size, size), Image.LANCZOS)
	sq = Image.new("RGBA", (size, size), (0, 0, 0, 0))
	sq.alpha_composite(img, ((size - img.width) // 2, (size - img.height) // 2))
	return sq


def crest():
	"""Brasão do centro da barra superior: estandarte vermelho de ponta, com
	a águia (do atlas) por trás; o emblema da facção fica por cima, no jogo."""
	w, h = 512, 256
	img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
	if os.path.isfile(REF):
		eagle = keyed((1362, 2, 1528, 78), 3)
		eagle = eagle.resize((w, int(eagle.height * w / eagle.width)), Image.LANCZOS)
		img.alpha_composite(eagle, (0, 0))
	# Estandarte.
	ban = Image.new("RGBA", (w, h), (0, 0, 0, 0))
	d = ImageDraw.Draw(ban)
	cx, top, bw, tip = w // 2, 18, 150, h - 6
	poly = [(cx - bw // 2, top), (cx + bw // 2, top), (cx + bw // 2, tip - 60), (cx, tip), (cx - bw // 2, tip - 60)]
	d.polygon(poly, fill=GOLD + (255,))
	inner = [(cx - bw // 2 + 8, top), (cx + bw // 2 - 8, top), (cx + bw // 2 - 8, tip - 64), (cx, tip - 14), (cx - bw // 2 + 8, tip - 64)]
	d.polygon(inner, fill=RED + (255,))
	shade = Image.new("RGBA", (w, h), (0, 0, 0, 0))
	sd = ImageDraw.Draw(shade)
	for i in range(bw // 2 - 8):
		sd.line((cx - bw // 2 + 8 + i, top, cx - bw // 2 + 8 + i, tip), fill=(0, 0, 0, int(90 * (1 - i / (bw / 2)))))
		sd.line((cx + bw // 2 - 8 - i, top, cx + bw // 2 - 8 - i, tip), fill=(0, 0, 0, int(90 * (1 - i / (bw / 2)))))
	m = Image.new("L", (w, h), 0)
	ImageDraw.Draw(m).polygon(inner, fill=255)
	shade.putalpha(ImageChops.multiply(shade.getchannel("A"), m))
	ban.alpha_composite(shade)
	d.line(inner[2:] + inner[:1], fill=(60, 8, 8, 255), width=2)
	d.polygon([(cx - 10, tip - 40), (cx + 10, tip - 40), (cx, tip - 22)], fill=GOLD_HI + (255,))
	img.alpha_composite(ban)
	save(img, "crest.png")


def skull():
	"""Caveira (da águia do atlas) para o alto dos painéis."""
	if not os.path.isfile(REF):
		print("  atlas ausente (%s): caveira e águia mantidas" % REF)
		return
	sk = keyed((1430, 8, 1462, 50), 4)
	# Oval no crânio: tira as pontas das asas dos lados.
	m = Image.new("L", sk.size, 0)
	ImageDraw.Draw(m).ellipse((sk.width * 0.17, -sk.height * 0.1, sk.width * 0.83, sk.height * 1.1), fill=255)
	sk.putalpha(ImageChops.multiply(sk.getchannel("A"), m.filter(ImageFilter.GaussianBlur(2))))
	save(square(sk, 128), "skull.png")


def main():
	print("Texturas da interface da partida:")
	metal()
	frame9()
	frame_thin()
	trim()
	topbar()
	slot()
	for name, color in (("green", GREEN), ("red", (110, 16, 16)), ("blue", BLUE), ("gold", ORANGE), ("dark", (16, 14, 12))):
		bar(name, color)
	ring()
	crest()
	skull()


if __name__ == "__main__":
	main()
