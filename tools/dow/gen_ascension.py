"""Distrito Imperial — Praça da Ascensão (mapa ascension): a planta, as peças e
o ambiente do mapa de combate urbano 2 contra 2.

A planta é uma grade de 64 x 64 células (uma célula = lado do mapa / 64 tiles:
12 m no tamanho Pequeno, 16 m no Normal), com x para leste e z para o norte.
Só o quarto sudoeste é desenhado aqui: mirrored() o espelha nos dois eixos, e
por isso as quatro bases têm o mesmo caminho até cada objetivo.

  nível 0  bases, avenida, becos, pátios e a praça central
  nível 1  terraços ao norte e ao sul da praça, com mirantes sobre os becos
  nível 2  as duas acrópoles, atrás dos terraços

Grava:
  - maps/random/w40k/ascension_plan.json, lida por maps/random/w40k/ascension.js
  - maps/random/rmbiome/warhr/ascension.json
  - actors e templates das peças de tools/dow/ascension_models.py e os
    bloqueios invisíveis dos quarteirões (simulation/templates/gaia/w40k/ascension/)
  - plan_image(): o desenho para as prévias (gen_maps.py)

Uso: python3 tools/dow/gen_ascension.py   (gen_maps.py chama)
"""
import json
import os

import numpy as np
from PIL import Image, ImageDraw

import gen_hive

MOD = gen_hive.MOD
MARK = "Gerado por tools/dow/gen_ascension.py"
MODELS = json.load(open(os.path.join(MOD, "tools", "dow", "ascension_models.json"), encoding="utf-8"))
LEVEL = 6.0
CELLS = 64
T = "gaia/w40k/ascension/"

GOTHIC, METAL, BASALT = "warhr_hive_gothic", "warhr_hive_metal", "warhr_hive_basalt"

# ------------------------------------------------------------------ planta
# áreas jogáveis do quarto sudoeste: [nível, terreno, x0, z0, x1, z1]
AREAS = [
	[0, METAL, 3, 3, 16, 16],            # base
	[0, BASALT, 7, 16, 10, 27],          # rua dos aliados: base - pátio - base
	[0, GOTHIC, 4, 27, 15, 37],          # pátio interno
	[0, "warhr_hive_concrete_ew", 15, 30, 27, 34],  # avenida até a praça
	[0, BASALT, 16, 12, 19, 15],         # saída leste da base
	[0, BASALT, 17, 12, 19, 27],         # beco de flanco
	[0, BASALT, 19, 25, 27, 27],         # beco até o canto da praça
	[0, BASALT, 19, 14, 22, 18],         # pé da escadaria oeste do terraço
	[0, BASALT, 23, 23, 25, 25],         # pé da escada do mirante
	[0, GOTHIC, 28, 20, 36, 25],         # praça - escadaria monumental
	[0, BASALT, 16, 6, 20, 9],           # caminho de trás para a acrópole
	[1, BASALT, 20, 6, 25, 9],
	[1, METAL, 22, 12, 42, 20],          # terraço
	[1, METAL, 22, 20, 26, 23],          # mirante
	[2, GOTHIC, 25, 5, 39, 12],          # acrópole
]
# octógono; ring: faixa escura [de, até] em células a partir da borda
PLAZA = dict(x0=25, z0=25, x1=39, z1=39, cut=4, terrain=GOTHIC, ring=[2.4, 3.2], ringTerrain=BASALT)
# escadarias: [peça, sobe para (dx, dz), borda de cima, vão de, até, nível de baixo]
RAMPS = [
	["wide", [0, -1], 20, 28, 36, 0],
	["wide", [1, 0], 22, 14, 18, 0],
	["narrow", [0, -1], 23, 23, 25, 0],
	["wide", [0, -1], 12, 28, 36, 1],
	["wide", [1, 0], 20, 6, 9, 0],
	["wide", [1, 0], 25, 6, 9, 1],
]
BASE = [9.5, 9.5]
POINTS = [[32, 32], [32, 16.5], [32, 8], [9.5, 32], [13.5, 13.5]]
# marcos do quarto: [peça, x, z, olha para (dx, dz)]
LANDMARKS = [
	["asc_aquila", 32, 28.2, [0, -1]],
	["asc_obelisk", 28.6, 28.6, [0, 1]],
	["asc_statue", 27, 13.6, [0, 1]],
	["asc_statue", 27.4, 24.2, [0, 1]],
	["asc_reliquary", 5, 35.2, [1, 0]],
	["asc_reliquary", 26, 6.2, [1, 0]],
	["asc_brazier", 30, 30, [0, 1]],
	["asc_brazier", 27, 21, [0, 1]],
	["asc_brazier", 12.6, 28.2, [0, 1]],
	["asc_brazier", 27, 10.4, [0, 1]],
]
# cobertura do quarto: [peça, x, z, lado da frente (dx, dz)]
COVER = [
	["asc_sandbags", 27.4, 31, [1, 0]], ["asc_sandbags", 30.4, 28.8, [0, 1]],
	["asc_metal", 21, 31.2, [1, 0]], ["asc_crates", 18, 33.2, [0, 1]], ["asc_concrete_low", 24, 33.2, [1, 0]],
	["asc_sandbags", 12.4, 30.4, [1, 0]], ["asc_crates", 5.2, 28.2, [0, 1]], ["asc_sandbags_low", 7, 30, [0, 1]],
	["asc_sandbags", 29, 18.6, [0, 1]], ["asc_sandbags_low", 24, 22, [0, 1]], ["asc_crates", 23.2, 13.1, [1, 0]],
	["asc_concrete", 30, 10.6, [0, 1]], ["asc_metal_low", 25.9, 8.9, [1, 0]], ["asc_crate", 27, 7, [0, 1]],
	["asc_concrete_low", 29.2, 23.6, [0, 1]], ["asc_crate", 18.4, 21, [1, 0]], ["asc_metal_low", 21.4, 25.5, [1, 0]],
]
LAMPS = [["asc_lamp_tower", 27, 29.8], ["asc_lamp", 23, 30.3], ["asc_lamp", 19, 30.3], ["asc_lamp_tower", 15.4, 30.4], ["asc_lamp", 28.4, 22],
	["asc_lamp", 22.6, 18.4], ["asc_lamp_tower", 35.8, 13.4], ["asc_lamp", 9.7, 18], ["asc_lamp", 9.7, 23], ["asc_lamp_tower", 14.5, 27.5],
	["asc_lamp", 15.6, 10], ["asc_lamp", 18.7, 23], ["asc_lamp", 25.3, 11.6]]
# estandartes: [x, z, frente], encostados nas fachadas
BANNERS = [[15.8, 29.7, [0, 1]], [27.8, 20.7, [1, 0]], [16, 15.2, [1, 0]], [4.2, 32.8, [1, 0]], [25.3, 5.3, [1, 0]], [29.4, 5.2, [0, 1]]]


def mirrored(rows, flip):
	"""As quatro cópias de cada linha, sem as repetidas (o que cruza um eixo)."""
	out = []
	for row in rows:
		for mx in (False, True):
			for mz in (False, True):
				r = flip(row, mx, mz)
				if r not in out:
					out.append(r)
	return out


def flip_rect(r, mx, mz):
	level, terrain, x0, z0, x1, z1 = r
	if mx:
		x0, x1 = CELLS - x1, CELLS - x0
	if mz:
		z0, z1 = CELLS - z1, CELLS - z0
	return [level, terrain, x0, z0, x1, z1]


def flip_ramp(r, mx, mz):
	kind, (dx, dz), edge, a, b, low = r
	along_x = dz != 0            # a borda corre no eixo x
	if (mz if along_x else mx):
		edge = CELLS - edge
	if (mx if along_x else mz):
		a, b = CELLS - b, CELLS - a
	return [kind, [-dx if mx else dx, -dz if mz else dz], edge, a, b, low]


def flip_point(p, mx, mz):
	return [CELLS - p[0] if mx else p[0], CELLS - p[1] if mz else p[1]]


def flip_piece(p, mx, mz):
	t, x, z, (dx, dz) = p
	return [t] + flip_point([x, z], mx, mz) + [[-dx if mx else dx, -dz if mz else dz]]


# Bases na ordem dos jogadores (times juntos): oeste contra leste. Em 1 contra 1,
# cantos opostos. Do quinto jogador em diante, pátios e terraços viram base.
def bases():
	w, s = BASE
	e, n = CELLS - w, CELLS - s
	return {
		"1": [[w, s]],
		"2": [[w, s], [e, n]],
		"3": [[w, s], [e, n], [w, n]],
		"4": [[w, s], [w, n], [e, n], [e, s]],
		"more": [[w, s], [w, n], [e, n], [e, s], [9.5, 32], [54.5, 32], [32, 16.5], [32, 47.5]],
	}


# prédios das fachadas, do maior para o menor (as larguras vêm do catálogo)
FACADES = {
	"tall": ["hive_cathedral", "hive_hab_bastion", "hive_hab_block", "hive_stepped_complex", "hive_tenement", "hive_tower_block",
		"hive_hab_tower", "hive_manufactorum", "asc_dome", "hive_chapel_ruin", "hive_townhouse", "hive_townhouse", "hive_worker_house"],
	"low": ["hive_dormitory", "hive_bastion_deck", "hive_warehouse", "hive_chapel_ruin"],
	"fill": ["hive_wall", "hive_wall", "hive_kiosk", "asc_metal", "asc_concrete"],
	"rubble": ["hive_rubble", "hive_rubble", "asc_crates", "asc_sandbags_low"],
}
TITLES = {
	"asc_cathedral": "Catedral da Ascensão", "asc_dome": "Basílica da Caveira", "asc_rampart": "Muralha do terraço",
	"asc_rampart_half": "Muralha do terraço", "asc_rampart_post": "Pilar da muralha",
	"asc_stairs": "Escadaria monumental", "asc_stairs_narrow": "Escada do mirante",
	"asc_statue": "Estátua imperial", "asc_aquila": "Águia imperial", "asc_banner": "Estandarte", "asc_obelisk": "Obelisco",
	"asc_brazier": "Pira", "asc_lamp": "Lampião", "asc_lamp_tower": "Torre de luz", "asc_reliquary": "Relicário",
	"asc_sandbags": "Sacos de areia", "asc_sandbags_low": "Sacos de areia", "asc_concrete": "Barreira de concreto",
	"asc_concrete_low": "Barreira de concreto", "asc_metal": "Barreira metálica", "asc_metal_low": "Barreira metálica",
	"asc_crates": "Caixas de munição", "asc_crate": "Caixas de munição",
}
# escadas: largura livre entre os corrimãos, largura total e comprimento, em
# tiles. A larga deixa passar veículo (raio de 4 m); a estreita, só infantaria.
STAIRS = {
	"wide": {"piece": "asc_stairs", "walk": 4, "total": 8, "run": 3, "every": 9, "max": 3},
	"narrow": {"piece": "asc_stairs_narrow", "walk": 2, "total": 4, "run": 2, "every": 8, "max": 1},
}
# lados dos bloqueios, em tiles: há múltiplos de cada tamanho de célula (2 a 8)
BLOCKERS = [16, 15, 14, 12, 10, 8, 7, 6, 5, 4, 3, 2, 1]

# ------------------------------------------------------------------ ambiente
# Anoitecer: sol baixo e quente, sombra azulada.
BIOME = {
	"Description": {"Title": "Distrito Imperial", "Description": MARK},
	"Environment": {
		"SkySet": "stormy",
		"SunColor": {"r": 0.80, "g": 0.66, "b": 0.54},
		"SunElevation": 0.62, "SunRotation": -0.75,
		"AmbientColor": {"r": 0.25, "g": 0.28, "b": 0.36},
		"Water": {"WaterBody": {"Color": {"r": 0.2, "g": 0.18, "b": 0.15}, "Tint": {"r": 0.3, "g": 0.25, "b": 0.2}, "Murkiness": 0.95, "Waviness": 2}},
		"Fog": {"FogThickness": 0.12, "FogFactor": 0.002, "FogColor": {"r": 0.20, "g": 0.19, "b": 0.21}},
		"Postproc": {"PostprocEffect": "hdr", "Saturation": 0.9, "Contrast": 1.12, "Bloom": 0.25},
	},
	"Terrains": {"mainTerrain": "warhr_hive_soot", "tier1Terrain": BASALT, "tier2Terrain": METAL, "tier3Terrain": "warhr_hive_soot",
		"cliff": "warhr_hive_soot", "road": "warhr_hive_concrete", "roadWild": BASALT, "crater": "warhr_hive_soot", "pavement": GOTHIC},
	"Gaia": {"tree1": "gaia/tree/oak_dead", "tree2": "gaia/tree/poplar_dead"},
}


def size_of(name):
	e = MODELS.get(name) or gen_hive.REPORT[name]
	return [round(e["max"][i] - e["min"][i], 2) for i in range(3)]


def template_of(name):
	return (T if name in MODELS else gen_hive.T) + name


def plan():
	names = set(n for lst in FACADES.values() for n in lst) | set(MODELS)
	names |= {r[0] for r in LANDMARKS + COVER + LAMPS}
	data = {
		"_comment": MARK + ": planta da Praça da Ascensão (maps/random/w40k/ascension.js). Células de lado/64, z para o norte.",
		"cells": CELLS, "level": LEVEL,
		"areas": mirrored(AREAS, flip_rect),
		"plaza": PLAZA,
		"ramps": mirrored(RAMPS, flip_ramp),
		"stairs": STAIRS,
		"bases": bases(), "baseClear": 4.5,
		"points": mirrored(POINTS, flip_point),
		"landmarks": mirrored(LANDMARKS, flip_piece),
		"cathedral": {"piece": "asc_cathedral", "x": 32, "edge": 59},
		"cover": mirrored(COVER, flip_piece),
		"lamps": mirrored([[t, x, z, [0, 1]] for t, x, z in LAMPS], flip_piece),
		"banners": mirrored([["asc_banner", x, z, front] for x, z, front in BANNERS], flip_piece),
		"facades": FACADES,
		"blockers": {"prefix": T + "blocker_", "sizes": BLOCKERS},
		"catalog": {n: {"t": template_of(n), "size": size_of(n)} for n in sorted(names)},
	}
	gen_hive.write("maps/random/w40k/ascension_plan.json", json.dumps(data, ensure_ascii=False, indent="\t") + "\n")
	gen_hive.write("maps/random/rmbiome/warhr/ascension.json", json.dumps(BIOME, ensure_ascii=False, indent="\t") + "\n")
	return data


# ------------------------------------------------------------------ peças
def pieces():
	for name, title in TITLES.items():
		w, d, h = size_of(name)
		stair = next((s for s in STAIRS.values() if s["piece"] == name), None)
		props = ""
		if MODELS[name].get("flames"):
			props = "\n\t\t\t<props>%s\n\t\t\t</props>" % "".join(
				'\n\t\t\t\t<prop actor="particle/flame_firepit_1.xml" attachpoint="flame_%d"/>' % i for i in range(MODELS[name]["flames"]))
		if name == "asc_brazier":
			props = '\n\t\t\t<props>\n\t\t\t\t<prop actor="particle/smoke_small_light.xml" attachpoint="root"/>\n\t\t\t</props>'
		tex = MODELS[name].get("texture", name)
		gen_hive.write("art/actors/props/ascension/%s.xml" % name, """<?xml version="1.0" encoding="utf-8"?>
<!-- %s -->
<!-- %s: modelo do usuário (%s, tools/dow/ascension_models.py). -->
<actor version="1">
	<castshadow/>
	<group>
		<variant frequency="1" name="Base">
			<mesh>props/ascension/%s.dae</mesh>%s
			<textures>
				<texture file="props/ascension/%s.png" name="baseTex"/>
				<texture file="props/ascension/%s_norm.png" name="normTex"/>
				<texture file="props/ascension/%s_spec.png" name="specTex"/>
			</textures>
		</variant>
	</group>
	<material>no_trans_norm_spec.xml</material>
</actor>
""" % (MARK, title, MODELS[name]["src"], name, props, tex, tex, tex))
		if stair:
			# só os corrimãos bloqueiam; os degraus são a rampa do terreno
			side = (stair["total"] - stair["walk"]) / 2 * 4
			x = (stair["walk"] * 4 + side) / 2
			obstruction = ('  <Obstruction>\n    <Static disable=""/>\n    <Obstructions>\n'
				'      <Left width="%.1f" depth="%.1f" x="%.1f" z="0"/>\n      <Right width="%.1f" depth="%.1f" x="%.1f" z="0"/>\n'
				'    </Obstructions>\n  </Obstruction>\n') % (side, stair["run"] * 4, -x, side, stair["run"] * 4, x)
		elif name.startswith("asc_rampart") or name in ("asc_banner", "asc_lamp", "asc_lamp_tower"):
			obstruction = '  <Obstruction disable=""/>\n'   # na muralha, o barranco já bloqueia
		else:
			obstruction = '  <Obstruction>\n    <Static width="%.1f" depth="%.1f"/>\n  </Obstruction>\n' % (w * 0.95, d * 0.95)
		gen_hive.write("simulation/templates/%s%s.xml" % (T, name), """<?xml version="1.0" encoding="utf-8"?>
<!-- %s -->
<Entity parent="template_gaia">
  <Footprint>
    <Square width="%.1f" depth="%.1f"/>
    <Height>%.1f</Height>
  </Footprint>
  <Identity>
    <GenericName>%s</GenericName>
    <Icon>gaia/geology_stone.png</Icon>
  </Identity>
%s  <VisualActor>
    <Actor>props/ascension/%s.xml</Actor>
  </VisualActor>
</Entity>
""" % (MARK, w, d, h, title, obstruction, name))
	for n in BLOCKERS:
		gen_hive.write("simulation/templates/%sblocker_%d.xml" % (T, n), """<?xml version="1.0" encoding="utf-8"?>
<!-- %s -->
<!-- Quarteirão inacessível: bloqueio invisível de %d x %d tiles, sob os prédios do cenário. -->
<Entity parent="template_gaia">
  <AIProxy disable=""/>
  <Fogging disable=""/>
  <Footprint>
    <Square width="%d" depth="%d"/>
    <Height>1.0</Height>
  </Footprint>
  <Identity>
    <GenericName>Quarteirão</GenericName>
    <Icon>gaia/geology_stone.png</Icon>
  </Identity>
  <Obstruction>
    <Static width="%d" depth="%d"/>
  </Obstruction>
  <OverlayRenderer disable=""/>
  <Selectable disable=""/>
  <StatusBars disable=""/>
  <VisualActor disable=""/>
</Entity>
""" % (MARK, n, n, n * 4, n * 4, n * 4, n * 4))


# ------------------------------------------------------------------ desenho
def plan_image(w, h, accent=(255, 196, 96)):
	"""Planta tática para a prévia e o cartão do seletor."""
	n = max(w, h)
	k = 2
	s = n * k
	c = s / CELLS
	img = Image.new("RGB", (s, s), (24, 14, 14))
	d = ImageDraw.Draw(img, "RGBA")
	# quarteirões inacessíveis: hachura vermelha, como na prancha
	for i in range(-s, s, max(6, s // 90)):
		d.line((i, s, i + s, 0), fill=(110, 28, 24, 150), width=max(1, s // 500))
	box = lambda x0, z0, x1, z1: (x0 * c, s - z1 * c, x1 * c, s - z0 * c)
	tone = {0: (70, 70, 74), 1: (104, 103, 104), 2: (142, 138, 132)}
	areas = mirrored(AREAS, flip_rect)
	p = PLAZA
	x0, z0, x1, z1, q = p["x0"], p["z0"], p["x1"], p["z1"], p["cut"]
	octagon = [(x * c, s - z * c) for x, z in ((x0 + q, z0), (x1 - q, z0), (x1, z0 + q), (x1, z1 - q), (x1 - q, z1), (x0 + q, z1), (x0, z1 - q), (x0, z0 + q))]
	edge = max(2, s // 220)
	for _, _, *r in areas:
		b = box(*r)
		d.rectangle((b[0] - edge, b[1] - edge, b[2] + edge, b[3] + edge), fill=(190, 184, 172))
	d.line(octagon + octagon[:1], fill=(190, 184, 172), width=edge * 2)
	for level, _, *r in sorted(areas, key=lambda a: a[0]):
		d.rectangle(box(*r), fill=tone[level])
	d.polygon(octagon, fill=(84, 82, 82))
	for kind, (dx, dz), e, a, b, low in mirrored(RAMPS, flip_ramp):
		run = 1.4
		m, half = (a + b) / 2, (b - a) / 2 * (0.8 if kind == "wide" else 0.5)
		lo, hi = sorted((e, e - (dx or dz) * run))
		r = box(m - half, lo, m + half, hi) if dz else box(lo, m - half, hi, m + half)
		d.rectangle(r, fill=(206, 170, 96))
		for i in range(1, 5):
			if dz:
				y = r[1] + (r[3] - r[1]) * i / 5
				d.line((r[0], y, r[2], y), fill=(60, 48, 30), width=max(1, s // 500))
			else:
				x = r[0] + (r[2] - r[0]) * i / 5
				d.line((x, r[1], x, r[3]), fill=(60, 48, 30), width=max(1, s // 500))
	for i, (x, z) in enumerate(bases()["4"]):
		col = (70, 120, 255) if i < 2 else (235, 60, 50)
		d.rectangle(box(x - 3, z - 3, x + 3, z + 3), outline=col, width=edge * 2)
	for x, z in mirrored(POINTS, flip_point):
		for r, fill in ((1.15, (20, 18, 16)), (0.95, accent), (0.55, (20, 18, 16)), (0.35, accent)):
			d.ellipse(box(x - r, z - r, x + r, z + r), fill=fill)
	arr = np.asarray(img, dtype=float)
	yy, xx = np.mgrid[0:s, 0:s]
	arr *= np.clip(1.25 - np.hypot(xx - s / 2, yy - s / 2) / (s * 0.8), 0.45, 1)[..., None]
	img = Image.fromarray(arr.astype(np.uint8)).resize((n, n), Image.LANCZOS).convert("RGBA")
	if w == h:
		return img
	# cartão largo: a planta inteira no meio, sobre ela mesma ampliada e escura
	back = Image.fromarray((np.asarray(img.convert("RGB"), dtype=float) * 0.35).astype(np.uint8)).convert("RGBA")
	back = back.crop(((n - w) // 2, (n - h) // 2, (n - w) // 2 + w, (n - h) // 2 + h))
	small = img.resize((min(w, h),) * 2, Image.LANCZOS)
	back.paste(small, ((w - small.width) // 2, (h - small.height) // 2))
	return back


def main():
	pieces()
	data = plan()
	print("ascensão: %d peças, %d áreas, %d escadarias, %d pontos" % (len(TITLES), len(data["areas"]), len(data["ramps"]), len(data["points"])))


if __name__ == "__main__":
	main()
