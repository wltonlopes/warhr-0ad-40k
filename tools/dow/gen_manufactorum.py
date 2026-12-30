"""Mundo-forja — Manufatora Kheled-IX (mapa manufactorum): a planta, as peças, os
pisos e o ambiente do setor industrial.

A planta segue a prancha do usuário ("Planta Tática"), numa grade de 64 x 64
células, com x para leste e z para o norte. Só a metade sudoeste é desenhada
aqui: turned() gira tudo 180 graus em torno do centro, e por isso as bases
opostas têm o mesmo caminho até cada objetivo.

  nível 0 (-6 m)   galerias de serviço: os dois poços da refinaria (F)
  nível 1 ( 0 m)   bases (A), corredores (B), pátio central e pátios de produção (E)
  nível 2 (+6 m)   passarelas e deques (D), o tablado do pátio central (C)
  nível 3 (+12 m)  as duas plataformas de vigia

Grava:
  - maps/random/w40k/manufactorum_plan.json, lida por maps/random/w40k/urban.js
  - maps/random/rmbiome/warhr/manufactorum.json
  - actors e templates das peças de tools/dow/manufactorum_models.py
    (simulation/templates/gaia/w40k/manufactorum/)
  - os pisos art/terrains/warhr_forge/ e as texturas deles
  - plan_image(): o desenho para as prévias (gen_maps.py)

Uso: python3 tools/dow/gen_manufactorum.py   (gen_maps.py chama)
"""
import json
import os

import numpy as np
from PIL import Image, ImageDraw

import gen_ascension
import gen_hive

MOD = gen_hive.MOD
MARK = "Gerado por tools/dow/gen_manufactorum.py"
MODELS = json.load(open(os.path.join(MOD, "tools", "dow", "manufactorum_models.json"), encoding="utf-8"))
LEVEL = 6.0
CELLS = 64
T = "gaia/w40k/manufactorum/"

DECK, PLATE, GRATE, EDGE, SLAG = ("warhr_forge_" + n for n in ("deck", "plate", "grate", "edge", "slag"))

# ------------------------------------------------------------------ planta
# áreas jogáveis da metade sudoeste: [nível, terreno, x0, z0, x1, z1]
AREAS = [
	[1, DECK, 2, 2, 14, 14],             # A: base
	[1, PLATE, 4, 14, 7, 44],            # B: corredor oeste, da base ao pátio de produção
	[1, PLATE, 14, 4, 44, 7],            # B: corredor sul
	[1, DECK, 3, 44, 20, 60],            # E: pátio de produção noroeste
	[1, DECK, 21, 22, 43, 42],           # C: pátio central
	[1, PLATE, 40, 7, 43, 22],           # rota de flanco: corredor sul - pátio central
	[1, PLATE, 27, 7, 37, 9],            # pé do deque sul
	[2, DECK, 26, 9, 38, 17],            # D: deque sul (ponto 2)
	[2, PLATE, 30, 17, 34, 20],          # passarela do deque ao pátio central
	[1, PLATE, 29, 20, 35, 22],
	[3, GRATE, 20, 9, 26, 15],           # vigia
	[1, PLATE, 7, 30, 11, 34],           # pé do deque oeste
	[2, DECK, 11, 28, 18, 37],           # D: deque oeste (ponto 1)
	[2, PLATE, 18, 30, 21, 34],          # passarela até o pátio central
	[2, PLATE, 13, 37, 16, 44],          # passarela até o pátio de produção
	[0, GRATE, 10, 16, 18, 26],          # F: poço da refinaria
	[0, GRATE, 18, 22, 21, 25],          # galeria até o pátio central
	[1, PLATE, 7, 19, 10, 23],           # corredor oeste - poço
	[1, PLATE, 10, 14, 14, 16],          # base - poço
]
# o tablado octogonal do pátio central
PLAZA = dict(x0=26, z0=26, x1=38, z1=38, cut=3, level=2, terrain=DECK, ring=[1.4, 2.0], ringTerrain=EDGE)
# rampas: [largura, sobe para (dx, dz), borda de cima, vão de, até, nível de baixo]
RAMPS = [
	["wide", [0, 1], 26, 30, 34, 1],     # pátio central - tablado, sul (norte: girada)
	["wide", [1, 0], 26, 30, 34, 1],     # e oeste (leste: girada)
	["wide", [0, 1], 9, 28, 36, 1],      # corredor sul - deque sul
	["wide", [0, -1], 20, 30, 34, 1],    # pátio central - passarela sul
	["narrow", [-1, 0], 26, 11, 13, 2],  # deque sul - vigia
	["wide", [1, 0], 11, 30, 34, 1],     # corredor oeste - deque oeste
	["wide", [-1, 0], 21, 30, 34, 1],    # pátio central - passarela oeste
	["wide", [0, -1], 44, 13, 16, 1],    # pátio de produção - passarela
	["wide", [-1, 0], 10, 19, 23, 0],    # poço - corredor oeste
	["wide", [0, -1], 16, 10, 14, 0],    # poço - base
	["wide", [1, 0], 21, 22, 25, 0],     # galeria - pátio central
]
POINTS = [[32, 32], [32, 13], [14.5, 32.5], [14, 20.6], [11, 52]]
# sobre os corredores, com passagem por baixo: [peça, x, z, frente (dx, dz)]
GATES = [
	["mf_arch", 5.5, 15.2, [0, 1]], ["mf_arch", 15.2, 5.5, [1, 0]],
	["mf_bridge", 5.5, 39, [0, 1]], ["mf_bridge_plated", 23, 5.5, [1, 0]], ["mf_bridge", 41.5, 18, [0, 1]],
]
# encostados na rua, do lado do quarteirão: [peça, x, z da linha da rua, frente]
MONUMENTS = [["mf_arch_closed", 32, 60, [0, -1]], ["mf_factory", 26.8, 60, [0, -1]], ["mf_factory", 37.2, 60, [0, -1]]]
LANDMARKS = [
	["mf_tank_large", 16.4, 17.7, [0, 1]], ["mf_tank", 16.6, 20.2, [0, 1]], ["mf_tank", 11.3, 24.9, [0, 1]], ["mf_plasma", 13.4, 25.2, [0, 1]],
	["mf_crane", 17, 57, [0, 1]], ["mf_crane_b", 6.4, 57.4, [0, 1]], ["mf_furnace", 4.4, 47.6, [1, 0]], ["mf_furnace", 4.4, 50, [1, 0]],
	["mf_kiln", 17.6, 48.6, [0, -1]], ["mf_compressor", 4.2, 53, [1, 0]],
	["asc_statue", 9.2, 13.2, [0, -1]], ["asc_statue", 13.2, 9.2, [-1, 0]],
	["mf_console", 11.9, 28.7, [0, 1]], ["mf_desk", 29.4, 16.2, [0, -1]], ["mf_plasma", 24, 40.6, [0, -1]],
	# linhas de produção nos pátios: ilhas de máquinas que cortam as linhas de tiro
	["mf_furnace", 9.5, 58.9, [0, -1]], ["mf_press", 11.2, 58.9, [0, -1]], ["mf_dynamo", 12.4, 58.9, [0, -1]],
	["mf_generator", 18.8, 51, [-1, 0]], ["mf_transformer", 18.8, 47, [-1, 0]], ["mf_fan", 5.6, 45.2, [0, 1]], ["mf_console", 7, 45, [0, 1]],
	["mf_depot", 16.2, 55, [0, -1]], ["mf_hangar", 7.4, 46.9, [1, 0]],
	# ilhas do pátio central: carga e máquinas nos quatro cantos
	["mf_crane", 24.4, 24.2, [0, 1]], ["mf_blockhouse", 24.2, 38.4, [1, 0]], ["mf_bunker", 39.8, 27.4, [1, 0]], ["mf_furnace", 40.6, 30, [-1, 0]],
	["mf_gatehouse", 40, 24, [0, 1]], ["mf_lighttower", 21.8, 26, [0, 1]], ["mf_lighttower_b", 41.8, 40.8, [0, 1]],
]
COVER = [
	["mf_barrier", 24, 29, [1, 0]], ["mf_barrier_a", 28.4, 24, [0, 1]], ["mf_barrier_c", 36, 24.4, [0, 1]], ["mf_container", 22.4, 36.4, [1, 0]], ["mf_container_b", 26.2, 40.6, [0, 1]], ["mf_container", 27.4, 40.6, [0, 1]],
	["mf_box_red", 26.8, 39.6, [0, 1]], ["mf_core", 38, 40.4, [0, -1]], ["mf_sandbags", 28.4, 30.8, [1, 0]], ["mf_barrier_broken", 30.6, 28.6, [0, 1]],
	["mf_sandbags", 12.4, 35.4, [0, 1]], ["mf_barrier_b", 16.8, 29.4, [1, 0]], ["mf_barrier_d", 16.4, 35, [0, 1]],
	["mf_barrier", 28, 14.6, [1, 0]], ["mf_sandbags", 36.4, 11.2, [0, 1]], ["mf_barrier_c", 35.6, 15.4, [0, 1]],
	["mf_barrier_a", 21.4, 13.6, [1, 0]], ["mf_spotlight", 21, 10, [0, 1]], ["mf_beacon", 25.2, 14.2, [0, 1]],
	["mf_box", 5, 26, [1, 0]], ["mf_barrier_b", 6.2, 34.6, [0, 1]], ["mf_box_red", 19.4, 4.9, [0, 1]], ["mf_barrier_d", 36, 6, [1, 0]],
	["mf_box_spill", 41, 13, [0, 1]], ["mf_box_grey", 8.2, 55, [0, 1]], ["mf_box_open", 12.4, 47.4, [0, 1]], ["mf_forklift", 13.6, 56.4, [1, 0]],
	["mf_container", 10, 47.2, [1, 0]], ["mf_container_b", 10.1, 48.3, [1, 0]], ["mf_hoist", 17.8, 53, [-1, 0]], ["mf_core", 13.6, 58.4, [0, -1]], ["mf_sandbags", 10.6, 46, [0, 1]],
	["mf_drums", 11, 17, [0, 1]], ["mf_barrier_broken", 14.4, 23.4, [0, 1]], ["mf_drum", 17.2, 25.2, [0, 1]], ["mf_valve", 10.7, 18.2, [1, 0]],
	["mf_terminal", 13.2, 12, [-1, 0]], ["mf_power_box", 2.8, 11.6, [1, 0]],
]
LAMPS = [["mf_lamp", 14.6, 7.2], ["mf_lamp_twin", 7.2, 26], ["mf_lamp_twin", 4.2, 19.6], ["mf_lamp", 27.6, 4.3], ["mf_lamp_twin", 33, 6.7], ["mf_lamp", 40.3, 11],
	["mf_lamp", 21.4, 34.6], ["mf_lamp_twin", 21.4, 29.4], ["mf_lamp", 29.4, 22.4], ["mf_lamp_twin", 34.6, 22.4], ["mf_lamp", 11.4, 36.6], ["mf_lamp", 17.6, 28.4],
	["mf_lamp", 26.4, 16.6], ["mf_lamp_twin", 37.6, 16.6], ["mf_lighttower", 3.8, 59], ["mf_lamp_twin", 19.6, 44.6], ["mf_lamp", 10.4, 22.9], ["mf_lamp", 17.6, 21.6],
	["mf_beacon", 28.2, 28.2], ["mf_beacon", 35.8, 28.2], ["mf_lamp", 2.4, 2.4], ["mf_lighttower_b", 13.2, 2.8]]
BANNERS = [[7.3, 14.3, [0, -1]], [14.3, 7.4, [-1, 0]]]


def flip(p):
	return [CELLS - p[0], CELLS - p[1]]


def turned(rows, turn):
	"""Cada linha e a cópia girada 180 graus, sem as repetidas."""
	out = []
	for row in rows:
		for r in (row, turn(row)):
			if r not in out:
				out.append(r)
	return out


turn_rect = lambda r: [r[0], r[1], CELLS - r[4], CELLS - r[5], CELLS - r[2], CELLS - r[3]]
turn_ramp = lambda r: [r[0], [-r[1][0], -r[1][1]], CELLS - r[2], CELLS - r[4], CELLS - r[3], r[5]]
turn_piece = lambda p: [p[0]] + flip(p[1:3]) + [[-p[3][0], -p[3][1]]]


# Bases na ordem dos jogadores: em 2 contra 2, oeste contra leste. Do quinto
# jogador em diante, os deques viram base.
def bases():
	sw, nw = [8, 8], [11, 52]
	return {"1": [sw], "2": [sw, flip(sw)], "3": [sw, flip(sw), nw], "4": [sw, nw, flip(sw), flip(nw)],
		"more": [sw, nw, flip(sw), flip(nw), [14.5, 32.5], [49.5, 31.5], [32, 13], [32, 51]]}


FACADES = {
	"tall": ["mf_factory", "mf_foundry", "mf_refinery", "mf_reactor_hall", "mf_distillery", "mf_shrine", "mf_warehouse", "mf_depot", "mf_barracks",
		"mf_foundry", "mf_reactor_hall", "mf_distillery", "mf_depot", "mf_barracks", "mf_tank_large", "mf_kiln", "mf_tower", "mf_chimney"],
	"low": ["mf_hangar", "mf_bunker", "mf_gatehouse", "mf_blockhouse", "mf_tank", "mf_furnace", "mf_portal", "mf_kiln", "mf_pipeline"],
	"fill": ["mf_pipeline", "mf_pipe", "mf_transformer", "mf_compressor", "mf_fan", "mf_turbine", "mf_dynamo", "mf_generator", "mf_pumps", "mf_press", "mf_bulkhead"],
	"rubble": ["mf_box", "mf_container", "mf_cells", "mf_retorts", "mf_cells_rack", "mf_vent", "mf_fence_spikes", "mf_fence", "mf_rails", "mf_drums", "mf_canister"],
}
TITLES = {
	"mf_factory": "Manufatora", "mf_warehouse": "Galpão", "mf_foundry": "Fundição", "mf_refinery": "Refinaria", "mf_shrine": "Forja-santuário",
	"mf_depot": "Depósito", "mf_reactor_hall": "Casa do reator", "mf_distillery": "Destilaria de promethium", "mf_barracks": "Alojamento dos servos",
	"mf_kiln": "Forno rotativo", "mf_chimney": "Chaminé", "mf_tank": "Tanque de promethium", "mf_tank_large": "Tanque de promethium",
	"mf_tower": "Torre de destilação", "mf_hangar": "Hangar", "mf_bunker": "Casamata", "mf_cells_rack": "Banco de células", "mf_canister": "Cilindro",
	"mf_generator": "Gerador", "mf_cells": "Células de energia", "mf_transformer": "Transformador", "mf_dynamo": "Dínamo", "mf_plasma": "Gerador de plasma",
	"mf_turbine": "Turbina", "mf_vent": "Respiro", "mf_pipe": "Tubulação", "mf_pipeline": "Tubulação", "mf_roller": "Rolo", "mf_pumps": "Bombas",
	"mf_retorts": "Retortas", "mf_press": "Prensa", "mf_drum": "Tambor", "mf_drums": "Tambores", "mf_terminal": "Terminal", "mf_power_box": "Quadro de força",
	"mf_console": "Console de setor", "mf_box_red": "Contêiner", "mf_box": "Contêiner", "mf_box_open": "Contêiner aberto", "mf_box_spill": "Contêiner rompido",
	"mf_box_grey": "Contêiner avariado", "mf_hoist": "Guincho", "mf_forklift": "Empilhadeira", "mf_core": "Núcleo de carga", "mf_rails": "Trilhos",
	"mf_barrier_a": "Barreira", "mf_barrier_b": "Barreira", "mf_sandbags": "Sacos de areia", "mf_barrier_c": "Barreira", "mf_barrier_broken": "Barreira avariada",
	"mf_fence": "Cerca", "mf_fence_spikes": "Cerca com pontas", "mf_bulkhead": "Comporta", "mf_lamp": "Refletor", "mf_lamp_twin": "Refletor",
	"mf_watchtower": "Guarita", "mf_beacon": "Sinalizador", "mf_spotlight": "Holofote", "mf_portal": "Portal de serviço", "mf_bridge": "Passarela suspensa",
	"mf_bridge_plated": "Ponte de serviço", "mf_wall": "Muro de arrimo", "mf_wall_half": "Muro de arrimo", "mf_wall_post": "Pilar do muro",
	"mf_ramp": "Rampa", "mf_ramp_narrow": "Rampa estreita", "mf_valve": "Válvula", "mf_furnace": "Fornalha", "mf_fan": "Exaustor", "mf_compressor": "Compressor",
	"mf_desk": "Mesa de controle", "mf_container": "Contêiner", "mf_container_b": "Contêiner", "mf_crane": "Ponte rolante", "mf_crane_b": "Ponte rolante",
	"mf_barrier": "Barreira de concreto", "mf_barrier_d": "Barreira de concreto", "mf_gatehouse": "Casa de guarda", "mf_blockhouse": "Casa-forte",
	"mf_lighttower": "Torre de luz", "mf_lighttower_b": "Torre de luz", "mf_arch": "Portal da Manufatora", "mf_arch_closed": "Portão selado",
}
STAIRS = {
	"wide": {"piece": "mf_ramp", "walk": 4, "total": 6, "run": 3, "every": 7, "max": 3},
	"narrow": {"piece": "mf_ramp_narrow", "walk": 2, "total": 4, "run": 2, "every": 8, "max": 1},
}
# passagem livre por baixo, em metros
GAPS = {"mf_arch": 16.0, "mf_bridge": 15.0, "mf_bridge_plated": 15.0, "mf_crane": 15.0, "mf_crane_b": 15.0}
FREE = ("mf_lamp", "mf_lamp_twin", "mf_beacon", "mf_wall", "mf_wall_half", "mf_wall_post", "mf_terminal")

# ------------------------------------------------------------------ ambiente
# Crepúsculo de fuligem: sol baixo e alaranjado, sombra fria, névoa de forja.
BIOME = {
	"Description": {"Title": "Mundo-forja: manufatora", "Description": MARK},
	"Environment": {
		"SkySet": "stormy",
		"SunColor": {"r": 0.84, "g": 0.62, "b": 0.46},
		"SunElevation": 0.72, "SunRotation": 0.8,
		"AmbientColor": {"r": 0.29, "g": 0.29, "b": 0.34},
		"Water": {"WaterBody": {"Color": {"r": 0.2, "g": 0.14, "b": 0.1}, "Tint": {"r": 0.3, "g": 0.2, "b": 0.15}, "Murkiness": 0.95, "Waviness": 2}},
		"Fog": {"FogThickness": 0.14, "FogFactor": 0.002, "FogColor": {"r": 0.24, "g": 0.17, "b": 0.13}},
		"Postproc": {"PostprocEffect": "hdr", "Saturation": 0.95, "Contrast": 1.1, "Bloom": 0.3},
	},
	"Terrains": {"mainTerrain": SLAG, "tier1Terrain": PLATE, "tier2Terrain": DECK, "tier3Terrain": SLAG,
		"cliff": SLAG, "road": PLATE, "roadWild": DECK, "crater": SLAG, "pavement": EDGE},
	"Gaia": {"tree1": "gaia/tree/oak_dead", "tree2": "gaia/tree/poplar_dead"},
}


# ------------------------------------------------------------------ pisos
def noise(n, seed, roughness):
	"""Ruído que se repete sem emenda (espectro 1/f), de 0 a 1."""
	rng = np.random.default_rng(seed)
	fx, fy = np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None]
	f = np.hypot(fx, fy)
	f[0, 0] = 1
	z = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) / f ** roughness).real
	z = (z - z.mean()) / z.std()
	return np.clip(z / 5 + 0.5, 0, 1)


def floor_texture(name, n=1024):
	"""Cor, altura (para o relevo) e brilho de um piso, sem emenda."""
	yy, xx = (np.mgrid[0:n, 0:n] + 0.5) / n
	dirt, grain, stain = noise(n, 3, 1.5), noise(n, 5, 0.4), noise(n, 11, 1.9)
	if name == SLAG:         # escória entre os prédios: cinza quase preta com brasas
		ember = np.clip((stain - 0.66) * 5, 0, 1) * np.clip((grain - 0.5) * 5, 0, 1)
		col = (0.07 + dirt * 0.09 + (grain - 0.5) * 0.07)[..., None] * np.array([1.0, 0.94, 0.9]) + ember[..., None] * np.array([0.5, 0.15, 0.03])
		return np.clip(col, 0, 1), dirt * 0.4 + grain * 0.35, np.full((n, n), 0.06)
	cells = {DECK: 6, PLATE: 2, GRATE: 2, EDGE: 2}[name]
	u, v = xx * cells % 1, yy * cells % 1
	ix, iy = (xx * cells).astype(int), (yy * cells).astype(int)
	tone = np.random.default_rng(7).uniform(-0.05, 0.05, (cells, cells))[iy, ix]
	rim = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v))    # distância à junta
	px = cells / n
	seam = np.clip(1 - rim / (px * 5), 0, 1)
	bevel = np.clip(rim / (px * 12), 0, 1)
	grey = 0.245 + tone * 0.8 + (dirt - 0.5) * 0.13 + (grain - 0.5) * 0.09
	height = bevel * 0.5 + (grain - 0.5) * 0.08
	col = np.stack([grey * 0.95, grey * 1.0, grey * 1.08], -1)
	rust = np.clip((stain - 0.64) * 4, 0, 1)[..., None] * np.clip(1.3 - rim * 5, 0.25, 1)[..., None]
	col = col * (1 - rust * 0.55) + np.array([0.34, 0.20, 0.11]) * rust * 0.55
	# rebites nos cantos de cada chapa
	for cu in (0.07, 0.93):
		for cv in (0.07, 0.93):
			d = np.hypot(u - cu, v - cv) / (0.02 if cells == 6 else 0.013)
			bolt = np.clip(1.6 - d, 0, 1)
			height += bolt * 0.5
			col += (bolt * 0.10 - np.clip(1 - np.abs(d - 1.7), 0, 1) * 0.12)[..., None]
	if name == PLATE:        # chapa xadrez no miolo
		a, b = (u * 22 + v * 22) % 2, (u * 22 - v * 22) % 2
		stud = ((np.abs(a - 1) < 0.16) & (np.abs(b - 0.5) < 0.42) | (np.abs(b - 1) < 0.16) & (np.abs(a - 0.5) < 0.42)) & (rim > 0.1)
		height += stud * 0.22
		col = col * 0.88 + stud[..., None] * 0.05
	if name == GRATE:        # grelha com o clarão da fornalha por baixo
		hole = ((u * 16 % 1 > 0.3) & (v * 5 % 1 > 0.14) & (rim > 0.09)).astype(float)
		heat = np.clip((stain - 0.42) * 2.6, 0, 1)[..., None]
		below = np.array([0.05, 0.035, 0.03]) + heat * np.array([0.62, 0.20, 0.04])
		col = col * (1 - hole[..., None]) + below * hole[..., None]
		height -= hole * 0.6
	if name == EDGE:         # moldura amarela gasta, como as bordas da prancha
		worn = np.clip((dirt * 0.6 + grain * 0.5 - 0.34) * 6, 0, 1)
		band = ((rim > 0.02) & (rim < 0.22)) * worn
		stripe = ((u + v) * 5 % 1 > 0.42)
		paint = np.where(stripe[..., None], np.array([0.88, 0.60, 0.10]), np.array([0.10, 0.09, 0.08]))
		col = col * (1 - band[..., None] * 0.95) + paint * band[..., None] * 0.95
	col *= (1 - seam * 0.72)[..., None]
	spec = np.clip(0.10 + bevel * 0.14 + (grain - 0.5) * 0.25 - rust[..., 0] * 0.15, 0, 1)
	return np.clip(col, 0, 1), height, spec


def terrains():
	out_dir = os.path.join(MOD, "art", "textures", "terrain", "types", "warhr_forge")
	os.makedirs(out_dir, exist_ok=True)
	for name, size in ((DECK, 24.0), (PLATE, 12.0), (GRATE, 12.0), (EDGE, 8.0), (SLAG, 20.0)):
		if not os.path.exists(os.path.join(out_dir, name + "_spec.png")):
			col, h, spec = floor_texture(name)
			gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 3, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 3
			nrm = np.stack([-gx, gy, np.ones_like(h)], -1)
			nrm = nrm / np.linalg.norm(nrm, axis=-1, keepdims=True) * 0.5 + 0.5
			for suffix, arr in (("", col), ("_norm", nrm), ("_spec", np.stack([spec] * 3, -1))):
				Image.fromarray((arr * 255).astype(np.uint8)).save(os.path.join(out_dir, name + suffix + ".png"), optimize=True)
		gen_hive.write("art/terrains/warhr_forge/%s.xml" % name, """<?xml version="1.0" encoding="utf-8"?>
<!-- %s (textura feita em floor_texture; apague os .png para refazer) -->
<terrain>
	<textures>
		<texture name="baseTex" file="types/warhr_forge/%s.png"/>
		<texture name="normTex" file="types/warhr_forge/%s_norm.png"/>
		<texture name="specTex" file="types/warhr_forge/%s_spec.png"/>
	</textures>
	<props size="%.1f" angle="0.0"/>
	<material>terrain_normweak_spec.xml</material>
</terrain>
""" % (MARK, name, name, name, size))
	gen_hive.write("art/terrains/warhr_forge/terrains.xml", """<?xml version="1.0" encoding="utf-8" standalone="no"?>

<Terrains>
	<Terrain groups="warhr_forge" />
</Terrains>
""")


# ------------------------------------------------------------------ peças
def size_of(name):
	if name not in MODELS:
		return gen_ascension.size_of(name)
	e = MODELS[name]
	return [round(e["max"][i] - e["min"][i], 2) for i in range(3)]


def template_of(name):
	return T + name if name in MODELS else gen_ascension.template_of(name)


def pillars(w, d, gap):
	side = (w - gap) / 2
	x = (gap + side) / 2
	return ('  <Obstruction>\n    <Static disable=""/>\n    <Obstructions>\n'
		'      <Left width="%.1f" depth="%.1f" x="%.1f" z="0"/>\n      <Right width="%.1f" depth="%.1f" x="%.1f" z="0"/>\n'
		'    </Obstructions>\n  </Obstruction>\n') % (side, d, -x, side, d, x)


def pieces():
	for name, title in TITLES.items():
		w, d, h = size_of(name)
		e = MODELS[name]
		props = "".join('\n\t\t\t\t<prop actor="particle/smoke_blacksmith.xml" attachpoint="flame_%d"/>' % i for i in range(e.get("vents", 0)))
		if props:
			props = "\n\t\t\t<props>%s\n\t\t\t</props>" % props
		tex = e["texture"]
		gen_hive.write("art/actors/props/manufactorum/%s.xml" % name, """<?xml version="1.0" encoding="utf-8"?>
<!-- %s -->
<!-- %s: modelo do usuário (%s, tools/dow/manufactorum_models.py). -->
<actor version="1">
	<castshadow/>
	<group>
		<variant frequency="1" name="Base">
			<mesh>props/manufactorum/%s.dae</mesh>%s
			<textures>
				<texture file="props/manufactorum/%s.png" name="baseTex"/>
				<texture file="props/manufactorum/%s_norm.png" name="normTex"/>
				<texture file="props/manufactorum/%s_spec.png" name="specTex"/>
			</textures>
		</variant>
	</group>
	<material>warhr_glow_norm_spec.xml</material>
</actor>
""" % (MARK, title, e["src"], name, props, tex, tex, tex))
		stair = next((s for s in STAIRS.values() if s["piece"] == name), None)
		if stair:            # só as beiradas bloqueiam; o meio é a rampa do terreno
			obstruction = pillars(stair["total"] * 4, stair["run"] * 4, stair["walk"] * 4)
		elif name in GAPS:
			obstruction = pillars(w, d * 0.9, GAPS[name])
		elif name in FREE:
			obstruction = '  <Obstruction disable=""/>\n'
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
    <Actor>props/manufactorum/%s.xml</Actor>
  </VisualActor>
</Entity>
""" % (MARK, w, d, h, title, obstruction, name))


def plan():
	names = set(MODELS) | {r[0] for r in LANDMARKS} | {"asc_banner"}
	lamps = [[r[0], r[1], r[2], [0, 1]] for r in LAMPS]
	data = {
		"_comment": MARK + ": planta da Manufatora Kheled-IX (maps/random/w40k/urban.js). Células de lado/64, z para o norte.",
		"cells": CELLS, "level": LEVEL, "curb": EDGE, "waste": SLAG,
		"areas": turned(AREAS, turn_rect), "plaza": PLAZA, "ramps": turned(RAMPS, turn_ramp), "stairs": STAIRS,
		"ramparts": [["mf_wall", 4], ["mf_wall_half", 2], ["mf_wall_post", 1]],
		"bases": bases(), "baseClear": 4.5, "points": turned(POINTS, flip),
		"gates": turned(GATES, turn_piece), "monuments": turned(MONUMENTS, turn_piece), "landmarks": turned(LANDMARKS, turn_piece),
		"cover": turned(COVER, turn_piece), "lamps": turned(lamps, turn_piece),
		"banners": turned([["asc_banner", x, z, front] for x, z, front in BANNERS], turn_piece),
		"facades": FACADES,
		"blockers": {"prefix": gen_ascension.T + "blocker_", "sizes": gen_ascension.BLOCKERS},
		"catalog": {n: {"t": template_of(n), "size": size_of(n)} for n in sorted(names)},
	}
	gen_hive.write("maps/random/w40k/manufactorum_plan.json", json.dumps(data, ensure_ascii=False, indent="\t") + "\n")
	gen_hive.write("maps/random/rmbiome/warhr/manufactorum.json", json.dumps(BIOME, ensure_ascii=False, indent="\t") + "\n")
	return data


# ------------------------------------------------------------------ desenho
def plan_image(w, h, accent=(255, 150, 60)):
	"""Planta tática para a prévia e o cartão do seletor."""
	n = max(w, h)
	s = n * 2
	c = s / CELLS
	img = Image.new("RGB", (s, s), (20, 15, 13))
	d = ImageDraw.Draw(img, "RGBA")
	for i in range(-s, s, max(6, s // 90)):
		d.line((i, s, i + s, 0), fill=(96, 40, 20, 140), width=max(1, s // 500))
	box = lambda x0, z0, x1, z1: (x0 * c, s - z1 * c, x1 * c, s - z0 * c)
	tone = {0: (74, 42, 30), 1: (78, 78, 82), 2: (116, 114, 112), 3: (156, 150, 140)}
	edge = max(2, s // 220)
	rim = (206, 150, 50)
	for level, _, *r in sorted(turned(AREAS, turn_rect), key=lambda a: a[0]):
		b = box(*r)
		d.rectangle((b[0] - edge, b[1] - edge, b[2] + edge, b[3] + edge), fill=rim)
	for level, _, *r in sorted(turned(AREAS, turn_rect), key=lambda a: a[0]):
		d.rectangle(box(*r), fill=tone[level])
	p = PLAZA
	x0, z0, x1, z1, q = p["x0"], p["z0"], p["x1"], p["z1"], p["cut"]
	octagon = [(x * c, s - z * c) for x, z in ((x0 + q, z0), (x1 - q, z0), (x1, z0 + q), (x1, z1 - q), (x1 - q, z1), (x0 + q, z1), (x0, z1 - q), (x0, z0 + q))]
	d.polygon(octagon, fill=tone[2])
	d.line(octagon + octagon[:2], fill=rim, width=edge * 2)
	for kind, (dx, dz), e, a, b, low in turned(RAMPS, turn_ramp):
		m, half, run = (a + b) / 2, (b - a) / 2 * 0.8, 1.2
		lo, hi = sorted((e, e - (dx or dz) * run))
		r = box(m - half, lo, m + half, hi) if dz else box(lo, m - half, hi, m + half)
		d.rectangle(r, fill=(224, 176, 70))
		for i in range(1, 4):
			if dz:
				y = r[1] + (r[3] - r[1]) * i / 4
				d.line((r[0], y, r[2], y), fill=(40, 30, 20), width=max(1, s // 400))
			else:
				x = r[0] + (r[2] - r[0]) * i / 4
				d.line((x, r[1], x, r[3]), fill=(40, 30, 20), width=max(1, s // 400))
	for name, x, z, _ in turned(LANDMARKS, turn_piece):
		if name.startswith("mf_tank"):
			d.ellipse(box(x - 0.95, z - 0.95, x + 0.95, z + 0.95), fill=(150, 34, 24), outline=(220, 180, 150), width=max(1, s // 500))
	for i, (x, z) in enumerate(bases()["4"]):
		d.rectangle(box(x - 3, z - 3, x + 3, z + 3), outline=(70, 120, 255) if i < 2 else (235, 60, 50), width=edge * 2)
	for x, z in turned(POINTS, flip):
		for r, fill in ((1.15, (20, 18, 16)), (0.95, accent), (0.55, (20, 18, 16)), (0.35, accent)):
			d.ellipse(box(x - r, z - r, x + r, z + r), fill=fill)
	arr = np.asarray(img, dtype=float)
	yy, xx = np.mgrid[0:s, 0:s]
	arr = arr * np.clip(1.25 - np.hypot(xx - s / 2, yy - s / 2) / (s * 0.8), 0.45, 1)[..., None]
	img = Image.fromarray(arr.astype(np.uint8)).resize((n, n), Image.LANCZOS).convert("RGBA")
	if w == h:
		return img
	back = Image.fromarray((np.asarray(img.convert("RGB"), dtype=float) * 0.35).astype(np.uint8)).convert("RGBA")
	back = back.crop(((n - w) // 2, (n - h) // 2, (n - w) // 2 + w, (n - h) // 2 + h))
	small = img.resize((min(w, h),) * 2, Image.LANCZOS)
	back.paste(small, ((w - small.width) // 2, (h - small.height) // 2))
	return back


def main():
	terrains()
	pieces()
	data = plan()
	print("manufatora: %d peças, %d áreas, %d rampas, %d pontos" % (len(TITLES), len(data["areas"]), len(data["ramps"]), len(data["points"])))


if __name__ == "__main__":
	main()
