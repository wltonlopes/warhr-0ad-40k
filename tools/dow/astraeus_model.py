"""Astraeus, o tanque superpesado dos Space Marines (arma suprema): modelo do
usuário ("Astraeus Super-heavy Tank.glb").

  - a torre é cortada do casco no pescoço (CUT), vira malha própria com a
    origem no eixo de giro (PIVOT) e as duas pontas do corte são tampadas;
  - redução, atlas e bake de ascension_models.py; casco e torre dividem a
    mesma textura;
  - o modelo só traz a cor: o metal (cinza, sem saturação) e a pintura (azul)
    saem dela, e o fogo dos dois exaustores de trás ganha luz própria;
  - as bocas dos canhões, medidas no modelo, vão para astraeus_model.json, de
    onde kit_units.py tira as armas.

Grava art/meshes/props/marines/sm_astraeus.dae e sm_astraeus_turret.dae, as texturas em
art/textures/skins/props/marines/, o retrato e tools/dow/astraeus_model.json.
Precisa de: numpy pillow scipy DracoPy xatlas fast-simplification (pip)
Uso (na pasta do mod):  python3 tools/dow/astraeus_model.py
A malha sai fechada (conferir: tools/fps/rig/close_faces.py --dry <malha>).
"""
import json
import os
from collections import defaultdict

import numpy as np
import xatlas
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

import ascension_models as am


NAME, GROUP = "sm_astraeus", "marines"
SCALE = 19.0        # metros por unidade do GLB (19 m de comprimento, 12,5 m de largura)
TRIS, TEX = 12000, 2048
# bocas em unidades do GLB, com a frente em -y e x positivo à direita de quem olha o tanque de frente
GUNS = {"MainA": (0.109, -0.124, 0.298), "MainB": (-0.114, -0.124, 0.300), "FlankA": (0.277, -0.115, 0.114), "FlankB": (-0.298, -0.120, 0.112),
	"Hull": (0.0, -0.45, 0.10)}
CUT = 0.2535                # altura do corte entre casco e torre
PIVOT = (0.0, 0.212)        # eixo de giro: o meio do pescoço
EXHAUST = ((0.145, 0.5, 0.10), (-0.145, 0.5, 0.10))


def fire_mask(base, p, f, uv):
	"""Máscara (na textura de origem) do fogo dos exaustores: só as faces de trás."""
	h, w = base.shape[:2]
	m = Image.new("L", (w, h))
	d, c = ImageDraw.Draw(m), p[f].mean(1)
	for tri in uv[f[(c[:, 1] > 0.38) & (np.abs(c[:, 0]) > 0.08) & (np.abs(c[:, 0]) < 0.22) & (c[:, 2] < 0.2)]] % 1.0 * [w, h]:
		d.polygon([tuple(t) for t in tri], fill=255)
	r, g, b = (base[..., i].astype(float) / 255 for i in range(3))
	return np.clip((r - 0.5) / 0.3, 0, 1) * np.clip((r - b) / np.maximum(r, 1e-3) * 2.5 - 1, 0, 1) * (r > g) * (np.asarray(m) > 0)


def cut(p, f, z):
	"""Corta a malha no plano z: (triângulos de baixo, de cima), cada um (n, 3, 3)."""
	below, above = [], []
	for tri in p[f]:
		d = tri[:, 2] - z
		for keep, out in ((d <= 0, below), (d >= 0, above)):
			if keep.all():
				out.append(tri)
				continue
			poly = []
			for i in range(3):
				a, b, da, db = tri[i], tri[(i + 1) % 3], d[i], d[(i + 1) % 3]
				if keep[i]:
					poly.append(a)
				if da * db < 0:
					q = a + (b - a) * (da / (da - db))
					poly.append(np.array([q[0], q[1], z]))
			out.extend(np.array([poly[0], poly[i], poly[i + 1]]) for i in range(1, len(poly) - 1))
	return np.array(below), np.array(above)


def close_cut(tris, z):
	"""Solda os vértices e tampa as bordas abertas no plano do corte."""
	p, inv = np.unique(np.round(tris.reshape(-1, 3), 5), axis=0, return_inverse=True)
	f = inv.reshape(-1, 3)
	f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
	edges = {(a, b) for t in f for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))}
	flat = np.abs(p[:, 2] - z) < 2e-5
	after = defaultdict(list)
	for a, b in edges:
		if (b, a) not in edges and flat[a] and flat[b]:
			after[b].append(a)      # a tampa percorre a borda ao contrário
	p, caps = list(p), []
	while after:
		start = next(iter(after))
		loop, v = [start], start
		while after.get(v):
			n = after[v].pop()
			if not after[v]:
				del after[v]
			if n == start:
				break
			loop.append(n)
			v = n
		else:
			after.pop(v, None)
		if len(loop) > 2:
			p.append(np.mean([p[i] for i in loop], 0))
			caps += [(len(p) - 1, a, b) for a, b in zip(loop, loop[1:] + loop[:1])]
	return np.array(p), np.vstack([f, np.array(caps, int).reshape(-1, 3)]), len(caps)


def portrait(p, f, uv, base, path, size=256):
	"""Retrato 3/4 pela frente, fundo transparente."""
	rng = np.random.default_rng(0)
	n, area = am.face_normals(p, f)
	k = np.sort(rng.choice(len(f), 6000000, p=area / area.sum()))
	r = rng.random((len(k), 2))
	over = r.sum(1) > 1
	r[over] = 1 - r[over]
	w = np.c_[1 - r.sum(1), r][..., None]
	x, t = (p[f[k]] * w).sum(1), (uv[k] * w).sum(1)
	col = base[(t[:, 1] * (len(base) - 1)).astype(int), (t[:, 0] * (len(base) - 1)).astype(int)].astype(float)
	az, el = np.radians(-62), np.radians(24)
	d = np.array([np.cos(az) * np.cos(el), np.sin(az) * np.cos(el), np.sin(el)])     # do modelo para a câmera
	right = np.array([-np.sin(az), np.cos(az), 0])
	up = np.cross(d, right)
	big = size * 4
	sx, sy = x @ right, x @ up
	s = big * 0.94 / max(np.ptp(sx), np.ptp(sy))
	ix = ((sx - (sx.max() + sx.min()) / 2) * s + big / 2).astype(int)
	iy = (big / 2 - (sy - (sy.max() + sy.min()) / 2) * s).astype(int)
	order = np.argsort(x @ d)
	light = 0.75 + 0.75 * np.clip(n[k] @ (np.array([0.35, -0.5, 0.8]) / 1.006), 0, 1)
	out = np.zeros((big, big, 4), np.uint8)
	out[iy[order], ix[order], :3] = np.clip(col * light[:, None], 0, 255)[order]
	out[iy[order], ix[order], 3] = 255
	# alfa pré-multiplicado na redução: sem halo escuro na borda
	img = Image.fromarray(out, "RGBA").convert("RGBa").resize((size, size), Image.BOX).convert("RGBA")
	os.makedirs(os.path.dirname(path), exist_ok=True)
	img.save(path)


def main():
	p, f, uv, images = am.load(am.find("Astraeus Super-heavy Tank"))
	p = np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1)
	p[:, 2] -= p[:, 2].min()
	uv, base = uv % 1.0, images[0]
	fire = fire_mask(base, p, f, uv)
	a = base.astype(float) / 255
	hi = a.max(-1)
	grey = 1 - np.clip(((hi - a.min(-1)) / np.maximum(hi, 1e-3) - 0.18) / 0.2, 0, 1)
	rough = 0.62 - 0.22 * grey * np.clip(hi * 1.6, 0, 1)
	orm = np.stack([fire, rough, 0.25 + 0.6 * grey], -1)     # vermelho livre: leva a máscara do fogo
	p = p * SCALE
	z = CUT * SCALE
	parts = []
	for tris, share in zip(cut(p, f, z), (0.68, 0.32)):
		q, g, caps = close_cut(tris, z)
		print("peça:", len(g), "triângulos,", caps, "na tampa")
		parts.append(am.simplify(q, g, int(TRIS * share)))
	hull_faces = len(parts[0][1])
	lp, lf = np.vstack([parts[0][0], parts[1][0]]), np.vstack([parts[0][1], parts[1][1] + len(parts[0][0])])

	atlas = xatlas.Atlas()
	atlas.add_mesh(lp.astype(np.float32), lf.astype(np.uint32))
	pack = xatlas.PackOptions()
	pack.resolution, pack.padding, pack.bilinear = TEX, 3, True
	atlas.generate(pack_options=pack)
	remap, tris, auv = atlas[0]
	auv = np.asarray(auv, float) * np.array([atlas.width, atlas.height]) / max(atlas.width, atlas.height)
	remap = np.asarray(remap)
	faces, tuv = remap[tris].astype(int), auv[tris]
	colour, orm = am.bake(lp, faces, tuv, p, f, uv, [base, (orm * 255).astype(np.uint8)], TEX, reach=0.25)
	glow = np.clip(gaussian_filter(orm[..., 0] / 255.0, 1.0) * 1.2, 0, 1)
	am.textures(NAME, colour, orm, GROUP, glow)
	# xatlas mantém a ordem dos triângulos: os primeiros são do casco
	mount = np.array([PIVOT[0] * SCALE, PIVOT[1] * SCALE, z])
	at = {k: np.array(v) * SCALE for k, v in GUNS.items()}
	normals, flip = am.corner_normals(lp, faces), np.stack([tuv[..., 0], 1 - tuv[..., 1]], -1)
	# pontos do casco: 0 e 1 os canhões dos flancos, 2 a grade da frente, 3 e 4 os exaustores, 5 o eixo da torre
	hull = [tuple(at[k]) for k in ("FlankA", "FlankB", "Hull")] + [tuple(np.array(v) * SCALE) for v in EXHAUST] + [tuple(mount)]
	turret = [tuple(at[k] - mount) for k in ("MainA", "MainB")]
	for name, part, origin, points in ((NAME, slice(0, hull_faces), 0, hull), (NAME + "_turret", slice(hull_faces, None), mount, turret)):
		used, local = np.unique(faces[part], return_inverse=True)
		am.write_dae(name, lp[used] - origin, local.reshape(-1, 3), normals[part], flip[part], points, GROUP, "astraeus_model.py")
	portrait(lp, faces, tuv, colour, os.path.join(am.MOD, "art/textures/ui/session/portraits/units/marines/sm_astraeus.png"))
	info = {"src": "Astraeus Super-heavy Tank.glb", "tris": len(faces), "tris_original": len(f), "min": lp.min(0).round(2).tolist(),
		"max": lp.max(0).round(2).tolist(), "mount": mount.round(2).tolist(),
		"guns": {k: (np.array(v) * SCALE).round(2).tolist() for k, v in GUNS.items()}}
	json.dump(info, open(os.path.join(am.MOD, "tools", "dow", "astraeus_model.json"), "w"), indent=1)
	print(info, "fogo:", round(float(glow.mean()), 5))


if __name__ == "__main__":
	main()
