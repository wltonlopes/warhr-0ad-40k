#!/usr/bin/env python3
"""Separa e pinta as unidades básicas Tirânidas (refs/vehicles/tyranids/
TYRANID_BASIC UNITS.glb: uma malha só, sem UV e sem textura, as cinco
criaturas empilhadas no eixo Y).

Para cada criatura:
  - corta a faixa de altura dela (como tools/models/glb_split.py);
  - cria os UVs: cada par de triângulos ganha uma célula quadrada própria
    numa grade da textura (atlas por triângulo, sem costuras para corrigir);
  - pinta a textura no espaço 3D, como na folha de referência
    (TYRANID_UNITS.png): pele cor de osso, carapaça roxa em placas nas
    costas, na crista e nos ombros, bordas rosadas entre as duas, sulcos
    escuros nas cavidades e manchas suaves. O canal alfa marca uma faixa
    nas placas para a cor do jogador (material player_trans);
  - grava <saída>/<nome>/tripo_convert_<nome>.obj e <nome>_basecolor.png,
    que tools/fps/rig/rig_creature.py lê (CREATURES["tyranid_*"]).

Uso (na pasta do mod):
  python3 tools/models/tyranid_units.py "refs/vehicles/tyranids/TYRANID_BASIC UNITS.glb" refs/vehicles/tyranids
"""
import json
import os
import struct
import sys

import numpy as np
from PIL import Image


# De baixo para cima no GLB.
NAMES = ["genestealer", "ravener", "warrior", "termagant", "hormagaunt"]
TEX = 1024

SKIN = np.array([218, 196, 160], float)       # osso / pele clara
SKIN_DARK = np.array([138, 104, 88], float)   # sulcos da pele
FLESH = np.array([186, 104, 112], float)      # borda rosada entre pele e carapaça
CHITIN = np.array([88, 34, 84], float)        # carapaça roxa
CHITIN_HI = np.array([150, 74, 140], float)   # brilho na borda das placas
CHITIN_GAP = np.array([40, 14, 38], float)    # vão entre as placas


def load(path):
	b = open(path, "rb").read()
	n = struct.unpack("<I", b[12:16])[0]
	j = json.loads(b[20:20 + n])
	data = b[20 + n + 8:]

	def acc(i):
		a = j["accessors"][i]
		v = j["bufferViews"][a["bufferView"]]
		k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]
		dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[a["componentType"]]
		arr = np.frombuffer(data, dt, count=a["count"] * k, offset=v.get("byteOffset", 0) + a.get("byteOffset", 0))
		return arr.reshape(-1, k) if k > 1 else arr
	p = j["meshes"][0]["primitives"][0]
	return acc(p["attributes"]["POSITION"]).astype(float), acc(p["indices"]).astype(int).reshape(-1, 3)


def bands(pos, idx):
	lo = pos[idx][:, :, 1].min(1)
	hi = pos[idx][:, :, 1].max(1)
	order = np.argsort(lo)
	groups, cur, top = [], [order[0]], hi[order[0]]
	for t in order[1:]:
		if lo[t] > top + 1e-4:
			groups.append(cur)
			cur, top = [t], hi[t]
		else:
			cur.append(t)
			top = max(top, hi[t])
	groups.append(cur)
	groups = sorted(groups, key=len, reverse=True)[:len(NAMES)]
	return sorted((np.array(g) for g in groups), key=lambda g: lo[g].min())


def drop_floating(pos, f, tris):
	"""Tira as peças soltas pequenas (menos de 10% dos triângulos) que nem
	encostam na caixa da peça principal (sobras do Tripo flutuando atrás)."""
	key = np.round(pos / 1e-5).astype(np.int64)
	_, vid = np.unique(key, axis=0, return_inverse=True)
	vid = vid.reshape(-1)
	parent = np.arange(vid.max() + 1)

	def find(a):
		while parent[a] != a:
			parent[a] = parent[parent[a]]
			a = parent[a]
		return a
	for a, b, c in vid[f]:
		ra = find(a)
		parent[find(b)] = ra
		parent[find(c)] = ra
	comp = np.array([find(vid[t[0]]) for t in f])
	labels, counts = np.unique(comp, return_counts=True)
	main = comp == labels[counts.argmax()]
	p = pos[f[main].reshape(-1)]
	lo, hi = p.min(0), p.max(0)
	pad = 0.02 * (hi - lo).max()
	keep = np.ones(len(f), bool)
	for lab, n in zip(labels, counts):
		mine = comp == lab
		q = pos[f[mine].reshape(-1)]
		if n < 0.1 * len(f) and ((q.min(0) > hi + pad).any() or (q.max(0) < lo - pad).any()):
			keep[mine] = False
			print("  descartada: peça solta de %d triângulos" % n)
	return tris[keep]


def smoothstep(a, b, x):
	t = np.clip((x - a) / (b - a), 0, 1)
	return t * t * (3 - 2 * t)


def value_noise(p, freq, seed):
	"""Ruído de valor 3D (interpolação trilinear de uma grade aleatória)."""
	rng = np.random.default_rng(seed)
	g = rng.random((32, 32, 32))
	q = p * freq
	i = np.floor(q).astype(int)
	f = q - i
	f = f * f * (3 - 2 * f)
	out = 0
	for dx in (0, 1):
		for dy in (0, 1):
			for dz in (0, 1):
				w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
				out = out + w * g[(i[:, 0] + dx) % 32, (i[:, 1] + dy) % 32, (i[:, 2] + dz) % 32]
	return out


def vertex_data(pos, f):
	"""Normais suaves e concavidade por vértice (positivo = sulco)."""
	P = pos[f]
	fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
	vn = np.zeros_like(pos)
	for k in range(3):
		np.add.at(vn, f[:, k], fn)
	vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12
	nb = np.zeros_like(pos)
	cnt = np.zeros(len(pos))
	for a, b in ((0, 1), (1, 2), (2, 0), (1, 0), (2, 1), (0, 2)):
		np.add.at(nb, f[:, a], pos[f[:, b]])
		np.add.at(cnt, f[:, a], 1)
	nb /= np.maximum(cnt, 1)[:, None]
	edge = np.linalg.norm(nb - pos, axis=1) + 1e-9
	cav = ((nb - pos) * vn).sum(1) / edge
	return vn, cav


def paint(p, n, cav, lo, hi):
	"""Cor e alfa de cada ponto da superfície (p, n no espaço do GLB:
	Y para cima, frente em +Z)."""
	size = hi - lo
	h = (p[:, 1] - lo[1]) / size[1]                 # 0 no chão, 1 no topo
	cx = (lo[0] + hi[0]) / 2
	side = np.abs(p[:, 0] - cx) / (size[0] / 2)      # 0 no meio, 1 na ponta
	scale = size.max()
	q = (p - lo) / scale
	back = n @ (np.array([0.0, 0.5, -1.0]) / np.sqrt(1.25))
	up = n[:, 1]
	out = np.abs(n[:, 0])
	nz1 = value_noise(q, 9.0, 1)
	nz2 = value_noise(q, 23.0, 2)
	# Carapaça: costas e crista (viradas para trás ou para cima), ombros e
	# a parte de fora das coxas; as pernas de baixo e a barriga ficam pele.
	c = smoothstep(0.05, 0.45, back + 0.25 * (nz1 - 0.5))
	c = np.maximum(c, smoothstep(0.35, 0.75, up) * smoothstep(0.45, 0.6, h))
	c = np.maximum(c, smoothstep(0.82, 0.9, h) * smoothstep(-0.4, 0.2, back + 0.6 * up))   # crista
	c = np.maximum(c, smoothstep(0.55, 0.85, out) * smoothstep(0.3, 0.45, h) * (1 - smoothstep(0.7, 0.8, h)) * 0.9)
	c *= 1 - 0.9 * smoothstep(0.3, 0.16, h)                                                  # canelas e pés claros
	mask = smoothstep(0.45, 0.6, c)
	# Placas: faixas ao longo da altura (e um pouco para o lado), com vão
	# escuro e brilho na borda de cima de cada placa.
	band = (h * 14.0 + side * 2.5 + 0.35 * nz1) % 1.0
	gap = smoothstep(0.1, 0.0, band) + smoothstep(0.92, 1.0, band)
	hi_edge = smoothstep(0.55, 0.9, band) * (1 - smoothstep(0.9, 0.98, band))
	chitin = CHITIN * (0.85 + 0.3 * nz2[:, None]) + (CHITIN_HI - CHITIN) * hi_edge[:, None] * 0.8
	chitin = chitin * (1 - gap[:, None]) + CHITIN_GAP * gap[:, None]
	# Pele: osso com manchas, mais escura nos sulcos; costelas leves na barriga.
	rib = 0.5 + 0.5 * np.sin(h * 70.0 + nz1 * 3.0)
	skin = SKIN * (0.9 + 0.18 * nz2[:, None]) - 18 * rib[:, None] * smoothstep(0.4, 0.6, h)[:, None] * smoothstep(0.2, 0.6, -back)[:, None]
	groove = smoothstep(0.02, 0.25, cav)
	skin = skin * (1 - 0.7 * groove[:, None]) + SKIN_DARK * 0.7 * groove[:, None]
	# Borda rosada entre a pele e a carapaça.
	rim = smoothstep(0.25, 0.45, c) * (1 - smoothstep(0.45, 0.65, c))
	skin = skin * (1 - 0.8 * rim[:, None]) + FLESH * 0.8 * rim[:, None]
	col = skin * (1 - mask[:, None]) + chitin * mask[:, None]
	col *= (1 - 0.35 * smoothstep(0.0, 0.3, cav))[:, None]
	# Cor do jogador: o brilho das placas da carapaça (alfa < 1 vira a cor do time).
	alpha = 1 - 0.75 * mask * hi_edge * (1 - gap)
	return np.clip(col, 0, 255), np.clip(alpha, 0, 1)


def atlas(nt):
	"""Célula de cada triângulo: (canto x, canto y, metade 0/1) em pixels."""
	cells = (nt + 1) // 2
	grid = int(np.ceil(np.sqrt(cells)))
	cs = TEX // grid
	t = np.arange(nt)
	c = t // 2
	return grid, cs, (c % grid) * cs, (c // grid) * cs, t % 2


def tri_uv(cs, x0, y0, half):
	"""Vértices do triângulo na célula (pixels, recuados 1,5 px da borda e da diagonal)."""
	m = 1.5
	a = np.stack([x0 + m, y0 + m], 1)
	b = np.stack([x0 + cs - 2 * m - 1, y0 + m], 1)
	c = np.stack([x0 + m, y0 + cs - 2 * m - 1], 1)
	a2 = np.stack([x0 + cs - m, y0 + cs - m], 1)
	b2 = np.stack([x0 + 2 * m + 1, y0 + cs - m], 1)
	c2 = np.stack([x0 + cs - m, y0 + 2 * m + 1], 1)
	h = half[:, None]
	return np.stack([np.where(h, a2, a), np.where(h, b2, b), np.where(h, c2, c)], 1)


def bake(pos, f):
	vn, cav = vertex_data(pos, f)
	lo, hi = pos[f].reshape(-1, 3).min(0), pos[f].reshape(-1, 3).max(0)
	nt = len(f)
	grid, cs, x0, y0, half = atlas(nt)
	uv = tri_uv(cs, x0, y0, half)                       # nt, 3, 2 (pixels)
	# Cada pixel: célula -> triângulo (pela diagonal) -> baricêntricas (fora do
	# triângulo, presas à borda: a cor se estende e não sangra preto no mipmap).
	py, px = np.mgrid[0:TEX, 0:TEX]
	px = px.ravel() + 0.5
	py = py.ravel() + 0.5
	gx = np.minimum((px // cs).astype(int), grid - 1)
	gy = np.minimum((py // cs).astype(int), grid - 1)
	lx, ly = px - gx * cs, py - gy * cs
	t = (gy * grid + gx) * 2 + (lx + ly > cs).astype(int)
	ok = t < nt
	t = np.where(ok, t, 0)
	A, B, C = uv[t, 0], uv[t, 1], uv[t, 2]
	v0, v1 = B - A, C - A
	d = v0[:, 0] * v1[:, 1] - v0[:, 1] * v1[:, 0]
	rx, ry = px - A[:, 0], py - A[:, 1]
	wb = (rx * v1[:, 1] - ry * v1[:, 0]) / d
	wc = (v0[:, 0] * ry - v0[:, 1] * rx) / d
	w = np.clip(np.stack([1 - wb - wc, wb, wc], 1), 0, None)
	w /= w.sum(1, keepdims=True)
	tri = f[t]
	p = (pos[tri] * w[:, :, None]).sum(1)
	n = (vn[tri] * w[:, :, None]).sum(1)
	n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
	cv = (cav[tri] * w).sum(1)
	col, alpha = paint(p, n, cv, lo, hi)
	img = np.zeros((TEX * TEX, 4), np.uint8)
	img[:, :3] = col
	img[:, 3] = alpha * 255
	img[~ok] = (120, 90, 100, 255)
	return Image.fromarray(img.reshape(TEX, TEX, 4), "RGBA"), uv


def main():
	if len(sys.argv) != 3:
		sys.exit(__doc__)
	src, out = sys.argv[1], sys.argv[2]
	pos, idx = load(src)
	for name, tris in zip(NAMES, bands(pos, idx)):
		f0 = idx[drop_floating(pos, idx[tris], tris)]
		used = np.unique(f0)
		remap = -np.ones(len(pos), int)
		remap[used] = np.arange(len(used))
		p = pos[used]
		f = remap[f0]
		img, uv = bake(p, f)
		folder = os.path.join(out, name)
		os.makedirs(folder, exist_ok=True)
		img.save(os.path.join(folder, "%s_basecolor.png" % name))
		with open(os.path.join(folder, "tripo_convert_%s.obj" % name), "w") as fh:
			fh.write("o %s\n" % name)
			for v in p:
				fh.write("v %.6f %.6f %.6f\n" % tuple(v))
			for t in uv.reshape(-1, 2):
				fh.write("vt %.6f %.6f\n" % (t[0] / TEX, 1.0 - t[1] / TEX))
			for i, (a, b, c) in enumerate(f + 1):
				k = 3 * i + 1
				fh.write("f %d/%d %d/%d %d/%d\n" % (a, k, b, k + 1, c, k + 2))
		lo, hi = p.min(0), p.max(0)
		print("%-12s %5d tris  altura %.3f  largura %.3f  fundo %.3f" % (name, len(f), hi[1] - lo[1], hi[0] - lo[0], hi[2] - lo[2]))


if __name__ == "__main__":
	main()
