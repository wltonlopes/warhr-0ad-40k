"""Decalque de solo que se espalha em volta das estruturas (Tirânidas e Necrons).

Imagens do usuário em tools/dow/decals/:
  - tyranids_creep.png: a biomassa (veio com o xadrez de "transparência"
    pintado e com grama em volta: a transparência sai da cor, ficam os tons
    roxos, vermelhos e escuros; o miolo é preenchido);
  - necron_circuit.png: o piso de circuitos verdes (ladrilho repetido na
    escala de TILE_M metros, com a borda circular irregular).

Cada estrutura pronta do jogador projeta o decalque num raio que cresce com o
império: raio = metade da planta + min(MaxExtra, Base + PerLevel * nível),
nível = estruturas prontas + PhaseLevels por fase acima da primeira. Os
diâmetros possíveis são SIZES (um actor por diâmetro); o componente
simulation/components/FactionMechanics.js ("Creep") escolhe o mais próximo,
troca o decalque quando o raio muda e aplica as regras:
  - unidades do jogador em cima do decalque: Own (velocidade, regeneração...);
  - inimigos em cima: Foe (Tirânidas: a biomassa os atrasa);
  - mortes em cima: a chance de reanimação passa a CreepChance (Reanimation),
    com o atraso CreepDelay (Necrons: mais forte; Tirânidas: só na biomassa).

Chamado por tools/dow/gen_dow.py (assets) e tools/dow/mechanics.py (config).
"""
import os

import numpy as np
from PIL import Image, ImageFilter

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "decals")
SIZES = [16, 24, 32, 40, 48, 56, 64]
TILE_M = 20.0
TEX = "props/dow_creep/%s_%d.png"        # em art/textures/skins/
NORM = "props/dow_creep/flat_norm.png"
ACTOR = "props/dow/creep/%s_%d.xml"      # em art/actors/

FAMILIES = {
	"tyranids": dict(src="tyranids_creep.png", kind="blob", name="biomassa"),
	"necron": dict(src="necron_circuit.png", kind="tile", name="circuitos da tumba"),
}

HEADER = "<!-- Gerado por tools/dow/creep.py (gen_dow.py): mude lá e rode de novo. -->\n"
ACTOR_XML = """<?xml version="1.0" encoding="utf-8"?>
%s<!-- Decalque de solo (%s) com %d m de diâmetro em volta de uma estrutura. -->
<actor version="1">
  <group>
    <variant>
      <decal angle="0" depth="%d" offsetx="0" offsetz="0" width="%d"/>
      <textures>
        <texture file="%s" name="baseTex"/>
        <texture file="%s" name="normTex"/>
        <texture file="null_black.dds" name="specTex"/>
      </textures>
    </variant>
  </group>
  <material>terrain_norm_spec.xml</material>
</actor>
"""


def _sm(x, a, b):
	return np.clip((x - a) / (b - a), 0, 1)


def _blur(m, r):
	im = Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(r))
	return np.asarray(im).astype(np.float32) / 255.0


def blob(src):
	"""Biomassa com alfa: tons roxos, vermelhos e escuros; sem o xadrez cinza,
	a grama e a terra clara; miolo preenchido e borda zerada antes do fim."""
	hsv = np.asarray(src.convert("HSV")).astype(np.float32) / 255.0
	h, s, v = hsv[..., 0] * 360, hsv[..., 1], hsv[..., 2]
	checker = (1 - _sm(s, 0.04, 0.09)) * _sm(v, 0.55, 0.65)
	green = _sm(h, 45, 60) * (1 - _sm(h, 160, 180)) * _sm(s, 0.15, 0.3)
	brown = _sm(h, 15, 25) * (1 - _sm(h, 45, 55)) * _sm(v, 0.35, 0.5)
	purple = np.maximum(_sm(h, 230, 260), 1 - _sm(h, 8, 20)) * _sm(s, 0.12, 0.22)
	dark = 1 - _sm(v, 0.22, 0.36)
	alpha = np.clip(np.maximum(purple, dark) * (1 - checker) * (1 - green) * (1 - brown * 0.8), 0, 1)
	alpha = _blur(alpha, 2.0)
	alpha = np.maximum(alpha, _sm(_blur(alpha, 28), 0.38, 0.6))
	H, W = alpha.shape
	yy, xx = np.mgrid[0:H, 0:W]
	r = np.hypot(xx - W / 2, yy - H / 2) / (W / 2)
	alpha *= 1 - _sm(r, 0.86, 0.99)
	rgb = np.asarray(src.convert("RGB")).astype(np.float32)
	return Image.fromarray(np.dstack([rgb, alpha * 255]).astype(np.uint8), "RGBA")


def tiles(src, diameter):
	"""Piso repetido na escala de TILE_M metros, com a borda circular irregular."""
	n = 1024 if diameter > 24 else 512
	px = max(16, int(round(n / max(1.0, diameter / TILE_M))))
	tile = src.convert("RGB").resize((px, px), Image.LANCZOS)
	img = Image.new("RGB", (n, n))
	for y in range(0, n, px):
		for x in range(0, n, px):
			img.paste(tile, (x, y))
	rng = np.random.RandomState(7 + diameter)
	noise = np.asarray(Image.fromarray((rng.rand(16, 16) * 255).astype(np.uint8), "L").resize((n, n), Image.BICUBIC)).astype(np.float32) / 255
	yy, xx = np.mgrid[0:n, 0:n]
	r = np.hypot(xx - n / 2 + 0.5, yy - n / 2 + 0.5) / (n / 2)
	edge = 0.72 + 0.18 * noise
	alpha = (1 - _sm(r, edge, edge + 0.12)) * (1 - _sm(r, 0.95, 1.0))
	return Image.fromarray(np.dstack([np.asarray(img), alpha * 255]).astype(np.uint8), "RGBA")


def _save(img, rel):
	path = os.path.join(MOD, "art/textures/skins", rel)
	os.makedirs(os.path.dirname(path), exist_ok=True)
	img.save(path, optimize=True)


def _stale(rel, src):
	path = os.path.join(MOD, "art/textures/skins", rel)
	return not os.path.isfile(path) or os.path.getmtime(path) < max(os.path.getmtime(src), os.path.getmtime(__file__))


def assets(write):
	"""Texturas (uma da biomassa; uma do circuito por diâmetro), a normal lisa e os actors."""
	if _stale(NORM, __file__):
		_save(Image.new("RGB", (64, 64), (128, 128, 255)), NORM)
	for fam, c in FAMILIES.items():
		src_path = os.path.join(SRC, c["src"])
		src = Image.open(src_path)
		for d in SIZES:
			tex = TEX % (fam, 0 if c["kind"] == "blob" else d)
			if _stale(tex, src_path):
				_save(blob(src) if c["kind"] == "blob" else tiles(src, d), tex)
			write("art/actors/" + ACTOR % (fam, d), ACTOR_XML % (HEADER, c["name"], d, d, d, tex, NORM))


def config(fam, **rules):
	"""Bloco "Creep" de simulation/data/factions/<civ>.json."""
	return dict(dict(Sizes=SIZES, Actor="props/dow/creep/%s_%%d.xml" % fam, Classes=["Structure"], ExcludeClasses=[],
		UnitClasses=["Unit"], Interval=1000), **rules)
