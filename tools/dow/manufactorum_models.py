"""Manufatora Kheled-IX: converte as pranchas do usuário (GLB com várias peças
lado a lado) nas peças do mapa, sem Blender.

De cada prancha (SHEETS): separa as peças, joga fora as sobras (legendas, discos
e restos soltos entre uma peça e outra, e o que ficou abaixo do piso), escala em
metros, reduz os triângulos, abre um atlas só para a prancha e assa nele a cor e
o brilho originais, com sujeira junto ao chão e máscara de luz própria
(janelas, fornalhas, lâmpadas, telas). Grava:
  - art/meshes/props/manufactorum/<peça>.dae
  - art/textures/skins/props/manufactorum/<prancha>.png, _norm.png e _spec.png
  - tools/dow/manufactorum_models.json (medidas, lidas por gen_manufactorum.py)

Os GLB são procurados em refs/manufactorum/ e na raiz do mod.

Precisa de: numpy pillow scipy DracoPy xatlas fast-simplification (pip)
Uso (na pasta do mod):  python3 tools/dow/manufactorum_models.py [prancha ...]
"""
import json
import os
import sys

import numpy as np
import xatlas
from scipy.ndimage import gaussian_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

import ascension_models as am

GROUP = "manufactorum"
OUT_JSON = os.path.join(am.MOD, "tools", "dow", "manufactorum_models.json")


def P(x0, x1, y0, y1, scale, tris=900, **o):
	"""Peça: caixa (x, y da prancha) que contém o meio das ilhas dela; escala em
	metros (número ou (largura, altura, fundo)) e triângulos.
	  floor: corta o que pende abaixo do piso;  turn: gira 90 graus antes da
	  escala;  glow: cores com luz própria;  ramp: inclina a peça (metros que o
	  topo sobe da frente para trás);  smoke: chaminés (x, em fração da largura)
	  que ganham um ponto prop-flame_N no topo."""
	return dict(o, box=(x0, x1, y0, y1), scale=(scale,) * 3 if np.isscalar(scale) else scale, tris=tris)


FIRE = ("fire",)
SHEETS = {
	"mf_kit_factory": dict(src="factory_buildings", pieces={
		"mf_factory": P(-0.5, 0.5, 0.35, 1.1, 66, 5200, floor=True, smoke=(-0.25, 0.25), glow=FIRE),
		"mf_warehouse": P(-0.5, 0.5, -0.15, 0.3, 57, 3200, floor=True, glow=FIRE),
		"mf_foundry": P(-0.5, 0.5, -0.65, -0.2, 60, 3800, floor=True, smoke=(0.27,), glow=FIRE),
		"mf_refinery": P(-0.5, 0.5, -1.1, -0.66, 62, 4200, floor=True, glow=FIRE)}),
	"mf_kit_works": dict(src="sci_fi_building_sprites", pieces={
		"mf_shrine": P(-0.3, 0.2, 0.6, 1.1, 78, 4200, floor=True, smoke=(-0.27, 0.27), glow=FIRE),
		"mf_depot": P(-0.3, 0.3, 0.2, 0.5, 74, 3000, floor=True, glow=FIRE),
		"mf_reactor_hall": P(-0.3, 0.3, -0.25, 0.1, 72, 3800, floor=True, smoke=(0.35,), glow=FIRE),
		"mf_distillery": P(-0.3, 0.3, -0.65, -0.3, 72, 3800, floor=True, glow=FIRE),
		"mf_barracks": P(-0.3, 0.3, -1.1, -0.7, 78, 3000, floor=True, glow=FIRE)}),
	"mf_kit_plant": dict(src="industrial_building_components", pieces={
		"mf_kiln": P(-0.3, 0.6, 0.5, 1.0, 40, 2400, glow=FIRE),
		"mf_chimney": P(0.6, 1.0, 0.5, 1.1, 58, 1500, smoke=(0.0,), glow=FIRE),
		"mf_tank": P(-0.9, -0.3, -0.35, 0.1, 58, 1600),
		"mf_tank_large": P(-0.3, 0.4, -0.35, 0.1, 62, 1900),
		"mf_tower": P(0.5, 1.0, -0.4, 0.3, 52, 1900, smoke=(0.1,), glow=FIRE),
		"mf_hangar": P(-1.0, -0.25, -1.1, -0.6, 44, 1300, glow=FIRE),
		"mf_bunker": P(-0.2, 0.4, -1.1, -0.6, 44, 1500)}),
	"mf_kit_machines": dict(src="industrial_components", pieces={
		"mf_cells_rack": P(0.0, 0.3, 0.8, 1.1, 30, 800, glow=FIRE), "mf_canister": P(0.75, 1.0, 0.8, 1.1, 24, 700, glow=FIRE),
		"mf_generator": P(-0.9, -0.55, 0.35, 0.6, 32), "mf_cells": P(-0.5, -0.15, 0.35, 0.6, 30, 900, glow=FIRE),
		"mf_transformer": P(-0.13, 0.28, 0.3, 0.6, 32), "mf_dynamo": P(0.3, 0.6, 0.3, 0.6, 32),
		"mf_plasma": P(0.65, 1.0, 0.3, 0.65, 42, 1400, glow=("blue",)),
		"mf_turbine": P(-0.9, -0.5, -0.15, 0.15, 34), "mf_vent": P(-0.45, -0.2, -0.15, 0.15, 30),
		"mf_pipe": P(-0.15, 0.3, -0.15, 0.1, (48.5, 34, 34), 420), "mf_roller": P(0.33, 0.65, -0.15, 0.1, 30),
		"mf_pumps": P(-0.9, -0.55, -0.6, -0.4, 34, 1100, glow=FIRE), "mf_retorts": P(-0.5, -0.15, -0.6, -0.4, 34, 1100, glow=FIRE),
		"mf_press": P(-0.12, 0.26, -0.62, -0.4, 32, 900, glow=FIRE),
		"mf_drum": P(0.4, 0.6, -0.62, -0.35, 30, 500), "mf_drums": P(0.7, 0.97, -0.62, -0.35, 32, 900, glow=FIRE),
		"mf_terminal": P(-0.05, 0.13, -1.1, -0.8, 24, 300, glow=("green",)),
		"mf_power_box": P(0.25, 0.55, -1.1, -0.8, 26, 500), "mf_console": P(0.6, 1.0, -1.1, -0.8, 26, 700, glow=("green",))}),
	"mf_kit_yard": dict(src="construction_asset_reference", pieces={
		"mf_box_red": P(-1.05, -0.65, 0.78, 1.0, (38, 36, 30)), "mf_box": P(-0.56, -0.2, 0.78, 1.0, (38, 36, 30)),
		"mf_box_open": P(-0.13, 0.18, 0.8, 1.0, 38), "mf_box_spill": P(0.28, 0.62, 0.76, 1.0, (38, 36, 30)),
		"mf_box_grey": P(0.66, 1.05, 0.77, 1.0, (38, 36, 28), 900),
		"mf_hoist": P(-0.43, -0.13, 0.29, 0.51, 42, 600), "mf_forklift": P(-0.06, 0.25, 0.28, 0.51, 24, 500),
		"mf_core": P(0.3, 0.61, 0.28, 0.5, 26, 500), "mf_rails": P(0.65, 1.05, 0.3, 0.45, 30, 300),
		"mf_barrier_a": P(-1.02, -0.68, -0.12, 0.06, 30, 420), "mf_barrier_b": P(-0.6, -0.25, -0.15, 0.04, 30, 400),
		"mf_sandbags": P(-0.17, 0.19, -0.13, 0.03, 30, 400), "mf_barrier_c": P(0.27, 0.6, -0.15, 0.03, 30, 400),
		"mf_barrier_broken": P(0.7, 1.05, -0.15, 0.04, 30, 460),
		"mf_fence": P(-0.47, -0.13, -0.585, -0.38, 34, 300), "mf_fence_spikes": P(-0.07, 0.29, -0.592, -0.36, 34, 500),
		"mf_bulkhead": P(0.68, 1.03, -0.56, -0.37, 38, 400),
		"mf_lamp": P(-0.92, -0.75, -1.01, -0.78, 34, 700, glow=FIRE), "mf_lamp_twin": P(-0.45, -0.27, -1.01, -0.8, 34, 700, glow=FIRE),
		"mf_watchtower": P(0.0, 0.2, -1.01, -0.76, 44, 400), "mf_beacon": P(0.39, 0.56, -1.0, -0.8, 18, 300, glow=("red",)),
		"mf_spotlight": P(0.74, 0.97, -1.0, -0.76, 28, 800, glow=FIRE)}),
	"mf_kit_decks": dict(src="sci_fi_doorways", pieces={
		"mf_portal": P(-1.1, -0.45, -0.3, 0.2, (40, 48, 26), 1500),
		"mf_bridge": P(-0.42, 0.08, -0.3, 0.2, (62, 62, 24), 1500), "mf_bridge_plated": P(0.1, 0.55, -0.3, 0.2, (68, 62, 24), 2200),
		# o deque: muro de arrimo entre níveis (quatro tiles de frente, giro de
		# 90 graus), metade, pilar e as rampas (inclinadas)
		"mf_wall": P(0.56, 1.1, -0.3, 0.2, (26.1, 29.5, 13), 900, turn=True, base=-3.4),
		"mf_wall_half": P(0.56, 1.1, -0.3, 0.2, (13.1, 29.5, 13), 700, turn=True, base=-3.4),
		"mf_wall_post": P(0.56, 1.1, -0.3, 0.2, (6.8, 31.5, 14), 400, turn=True, base=-3.4),
		"mf_ramp": P(0.56, 1.1, -0.3, 0.2, (62.5, 26, 20.5), 1500, ramp=6.0, base=-6.15),
		"mf_ramp_narrow": P(0.56, 1.1, -0.3, 0.2, (39, 26, 14.2), 1200, ramp=6.0, base=-6.15)}),
	"mf_kit_engines": dict(src="industrial_machinery_icons", pieces={
		"mf_valve": P(-0.2, 0.2, 0.8, 1.05, 30, 900), "mf_furnace": P(-0.25, 0.25, 0.3, 0.65, 42, 1700, glow=FIRE),
		"mf_fan": P(-0.25, 0.2, -0.15, 0.15, 36, 1600), "mf_compressor": P(-0.25, 0.25, -0.6, -0.3, 38, 1800),
		"mf_desk": P(-0.25, 0.25, -1.05, -0.8, 28, 1100, glow=("green",))}),
	"mf_kit_cargo": dict(src="industrial_structures", pieces={
		"mf_container": P(-0.25, 0.25, 0.74, 1.05, (32, 30, 30), 800, floor=True), "mf_crane": P(-0.25, 0.25, 0.34, 0.65, 60, 2400),
		"mf_barrier": P(-0.25, 0.25, -0.05, 0.2, (28, 24, 18), 600), "mf_gatehouse": P(-0.25, 0.25, -0.5, -0.2, 46, 1700),
		"mf_lighttower": P(-0.1, 0.1, -1.05, -0.6, 50, 1500, glow=FIRE)}),
	"mf_kit_cargo_b": dict(src="gate_variations", pieces={
		"mf_container_b": P(-0.25, 0.25, 0.71, 1.05, (32, 30, 32), 800, floor=True), "mf_crane_b": P(-0.25, 0.25, 0.34, 0.63, 60, 2400),
		"mf_barrier_d": P(-0.25, 0.25, -0.05, 0.17, (28, 24, 18), 600), "mf_blockhouse": P(-0.25, 0.25, -0.52, -0.22, 46, 1700),
		"mf_lighttower_b": P(-0.1, 0.1, -1.05, -0.6, 50, 1500, glow=FIRE)}),
	"mf_kit_gate": dict(src="3a7b9efa-c0c3-4915-bef2-c39c562354ec", pieces={
		"mf_arch": P(-0.55, 0.0, -0.1, 0.5, (62, 58, 34), 4906, glow=FIRE), "mf_arch_closed": P(0.02, 0.55, -0.1, 0.5, (62, 58, 34), 4040)}),
}


def islands(p, f):
	_, weld = np.unique(np.round(p, 4), axis=0, return_inverse=True)
	wf = weld.reshape(-1)[f]
	n = wf.max() + 1
	return connected_components(coo_matrix((np.ones(len(f) * 2), (wf[:, [0, 1]].ravel(), wf[:, [1, 2]].ravel())), shape=(n, n)), directed=False)[1][wf[:, 0]]


def floor_of(c):
	"""Altura do piso: a fatia mais baixa que já tem quase toda a largura da peça."""
	y = c[:, :, 1]
	lo, hi, width = y.min(), y.max(), np.ptp(c[:, :, 0])
	step = (hi - lo) / 80
	for i in range(40):
		s = c[(y.min(1) < lo + (i + 1) * step) & (y.max(1) >= lo + i * step) & (np.ptp(y, axis=1) < 6 * step)]
		if len(s) and np.ptp(s[:, :, 0]) > 0.8 * width:
			return lo + i * step
	return lo


def cut(p, f, uv, isl, middle, o):
	"""Uma peça: vértices em metros (Z para cima, frente em -Y), triângulos e UV."""
	x0, x1, y0, y1 = o["box"]
	m = middle[isl]
	part = f[(m[:, 0] >= x0) & (m[:, 0] < x1) & (m[:, 1] >= y0) & (m[:, 1] < y1)]
	if o.get("floor"):
		c = p[part]
		part = part[c[:, :, 1].mean(1) > floor_of(c) - 1e-3]
	used, inv = np.unique(part, return_inverse=True)
	q, t = p[used], inv.reshape(-1, 3)
	if o.get("turn"):
		q = np.stack([q[:, 2], q[:, 1], -q[:, 0]], 1)
	lo, hi = q.min(0), q.max(0)
	q = (q - [(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]) * np.array(o["scale"], float)
	q = np.stack([q[:, 0], -q[:, 2], q[:, 1] + o.get("base", 0)], 1)
	if o.get("ramp"):
		run = np.ptp(q[:, 1])
		q[:, 2] += (q[:, 1] / run) * o["ramp"]
	return q, t, uv[used]


def glow_mask(base, kinds):
	r, g, b = (base[..., i].astype(float) / 255 for i in range(3))
	hi, lo = np.maximum(np.maximum(r, g), b), np.minimum(np.minimum(r, g), b)
	sat = (hi - lo) / np.maximum(hi, 1e-3)
	ramp = lambda v, a, z: np.clip((v - a) / (z - a), 0, 1)
	out = np.zeros_like(r)
	if "fire" in kinds:       # laranja a amarelo, claro e saturado (ferrugem é mais escura)
		out = np.maximum(out, ramp(r, 0.78, 0.95) * ramp(sat, 0.55, 0.75) * ramp(g, 0.32, 0.5) * (r > g) * (g > b))
	if "green" in kinds:
		out = np.maximum(out, ramp(g, 0.3, 0.5) * ramp(sat, 0.3, 0.5) * (g > r * 1.15) * (g > b))
	if "blue" in kinds:
		out = np.maximum(out, ramp(b, 0.35, 0.6) * ramp(sat, 0.35, 0.55) * (b > r * 1.25))
	if "red" in kinds:
		out = np.maximum(out, ramp(r, 0.6, 0.85) * ramp(sat, 0.7, 0.85) * (g < 0.45 * r))
	return out


def build(sheet, size=2048):
	o = SHEETS[sheet]
	p, f, uv, images = am.load(am.find(o["src"]))
	if len(images) < 2:      # sem mapa de aspereza: meio fosco, metálico no claro
		b = images[0]
		images.append(np.stack([b[..., 0] * 0, 255 - b.min(-1) // 2, b[..., 0] * 0 + 110], -1).astype(np.uint8))
	isl = islands(p, f)
	lo, hi = np.full((isl.max() + 1, 2), np.inf), np.full((isl.max() + 1, 2), -np.inf)
	corner = p[f][..., :2].reshape(-1, 2)
	np.minimum.at(lo, np.repeat(isl, 3), corner)
	np.maximum.at(hi, np.repeat(isl, 3), corner)
	middle = (lo + hi) / 2

	GAP = 1000.0             # as peças ficam longe umas das outras para assar
	atlas = xatlas.Atlas()
	low, hp, hf, hu, count = [], [], [], [], 0
	for i, (name, e) in enumerate(o["pieces"].items()):
		q, t, u = cut(p, f, uv, isl, middle, e)
		lp, lf = am.simplify(q, t, e["tris"])
		low.append((name, e, lp, lf, len(t)))
		atlas.add_mesh(lp.astype(np.float32), lf.astype(np.uint32))
		hp.append(q + [GAP * i, 0, 0])
		hf.append(t + count)
		hu.append(u)
		count += len(q)
	pack = xatlas.PackOptions()
	pack.resolution, pack.padding, pack.bilinear = size, 3, True
	atlas.generate(pack_options=pack)
	side = max(atlas.width, atlas.height)
	bp, bf, buv, count, where = [], [], [], 0, []
	for i, (name, e, lp, lf, _) in enumerate(low):
		remap, tris, auv = atlas[i]
		auv = np.asarray(auv, float) * np.array([atlas.width, atlas.height]) / side
		q, t, u = lp + [GAP * i, 0, 0], np.asarray(remap)[tris].astype(int), auv[tris]
		where.append(u)
		bp.append(q)
		bf.append(t + count)
		buv.append(u)
		count += len(q)
	base, orm = am.bake(np.concatenate(bp), np.concatenate(bf), np.concatenate(buv), np.concatenate(hp), np.concatenate(hf), np.concatenate(hu),
		images, size, reach=0.25, shade=lambda pos: 0.68 + 0.32 * np.clip(pos[:, 2] / 2.0, 0, 1) ** 0.6)
	# luz própria só nas peças que a têm: a máscara vale nos recortes delas
	from PIL import Image, ImageDraw
	glow = np.zeros((size, size))
	for kinds in {e.get("glow") for _, e, *_ in low} - {None}:
		zone = Image.new("L", (size, size))
		draw = ImageDraw.Draw(zone)
		for (_, e, *_), u in zip(low, where):
			if e.get("glow") == kinds:
				for tri in u * size:
					draw.polygon([tuple(v) for v in tri], fill=1)
		glow = np.maximum(glow, glow_mask(base, kinds) * np.asarray(zone))
	glow = np.clip(gaussian_filter(glow, 1.2) * 1.3, 0, 1)
	am.textures(sheet, base, orm, GROUP, glow)
	out = {}
	for (name, e, lp, _, original), t, u, start in zip(low, bf, buv, np.cumsum([0] + [len(b) for b in bp])):
		t = t - start
		tuv = np.stack([u[..., 0], 1 - u[..., 1]], -1)
		vents, width = [], np.ptp(lp[:, 0])
		for x in e.get("smoke", ()):
			near = lp[np.abs(lp[:, 0] - x * width) < 0.13 * width]
			vents.append(near[near[:, 2].argmax()])
		am.write_dae(name, lp, t, am.corner_normals(lp, t), tuv, vents, GROUP, "manufactorum_models.py")
		if name == "mf_pipe":
			# tubulação: três canos empilhados, que se emendam de ponta a ponta
			d, h = np.ptp(lp[:, 1]), np.ptp(lp[:, 2])
			trio = [lp + [0, -d * 0.52, 0], lp + [0, d * 0.52, 0], lp + [0, 0, h * 0.88]]
			q, tt = np.concatenate(trio), np.concatenate([t + len(lp) * i for i in range(3)])
			am.write_dae("mf_pipeline", q, tt, am.corner_normals(q, tt), np.concatenate([tuv] * 3), (), GROUP, "manufactorum_models.py")
			out["mf_pipeline"] = {"src": o["src"] + ".glb", "texture": sheet, "tris": len(tt), "tris_original": 3 * original,
				"min": q.min(0).round(3).tolist(), "max": q.max(0).round(3).tolist()}
		out[name] = {"vents": len(vents), "src": o["src"] + ".glb", "texture": sheet, "tris": len(t), "tris_original": original,
			"min": lp.min(0).round(3).tolist(), "max": lp.max(0).round(3).tolist()}
	return out


def main():
	for sheet in sys.argv[1:] or list(SHEETS):
		done = build(sheet)
		# relê antes de gravar: dá para converter várias pranchas ao mesmo tempo
		import fcntl
		with open(OUT_JSON, "a+") as out:
			fcntl.flock(out, fcntl.LOCK_EX)
			out.seek(0)
			report = json.loads(out.read() or "{}")
			report.update(done)
			out.seek(0)
			out.truncate()
			json.dump(report, out, indent=1, sort_keys=True)
			out.write("\n")
		for name, e in done.items():
			print(name, e["tris"], "de", e["tris_original"], [round(b - a, 1) for a, b in zip(e["min"], e["max"])], flush=True)


if __name__ == "__main__":
	main()
