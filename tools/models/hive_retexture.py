#!/usr/bin/env python3
"""Textura nova (procedural) para prédios do Tripo com o UV ruim.

O Tripo deixou os prédios residenciais da Hive City ("PREDIOS DA HIVECITY.glb")
com a textura quase toda preta e o resto em faixas borradas. O
tools/models/tripo_structures.py dá a eles um UV novo (projeção inteligente),
exporta o .dae e chama paint() aqui. A função pinta cada texel pela posição e
pela normal da face, no estilo da prancha do usuário
(refs/props/hive/hive_housing/referencia.png):
  - paredes de pedra escura em blocos, com juntas, sujeira, escorridos de
    chuva, fuligem no pé e cantoneiras claras nas quinas;
  - janelas em arco, centradas em cada pano de parede, alinhadas pelos
    andares do prédio inteiro, a maioria acesa em âmbar;
  - telhados inclinados de chapa escura com emendas e ferrugem;
  - lajes de concreto escuro e faces pequenas (canos, frisos) em metal preto.

Também roda sozinho, para ver o resultado sem o Blender (python com numpy):
  python3 tools/models/hive_retexture.py <malha.dae> <saída.png> <andar em m> [tamanho] [ao.png]
"""
import sys

import numpy as np

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import mesh_ao  # noqa: E402

STONE = np.array((0.44, 0.41, 0.375))
QUOIN = np.array((0.50, 0.475, 0.44))
ROOF = np.array((0.20, 0.19, 0.19))
RUST = np.array((0.34, 0.21, 0.13))
SLAB = np.array((0.28, 0.27, 0.26))
METAL = np.array((0.13, 0.125, 0.12))
LIT = np.array((1.0, 0.64, 0.24))
LIT_EDGE = np.array((0.78, 0.40, 0.12))
DARK_GLASS = np.array((0.07, 0.075, 0.085))


# ------------------------------------------------------------------ ruído
def _hash(ix, iy, iz, seed):
	h = (ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791) ^ (seed * 2654435761)
	h = (h ^ (h >> 13)) * 1274126177
	return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def noise(p, scale, seed=0):
	"""Ruído de valor 3D (0..1), interpolação suave."""
	q = p * scale
	i = np.floor(q).astype(np.int64)
	f = q - i
	f = f * f * (3 - 2 * f)
	out = 0
	for dx in (0, 1):
		for dy in (0, 1):
			for dz in (0, 1):
				w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
				out = out + w * _hash(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, seed)
	return out


def fbm(p, scale, octaves=4, seed=0):
	tot, amp, norm = 0, 1.0, 0
	for o in range(octaves):
		tot = tot + amp * noise(p, scale * 2 ** o, seed + o)
		norm += amp
		amp *= 0.5
	return tot / norm


def smooth(e0, e1, x):
	t = np.clip((x - e0) / (e1 - e0), 0, 1)
	return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ malha
def regions(pos):
	"""Panos planos: triângulos vizinhos (aresta comum) no mesmo plano."""
	T = len(pos)
	n = np.cross(pos[:, 1] - pos[:, 0], pos[:, 2] - pos[:, 0])
	area = np.linalg.norm(n, axis=1) / 2
	n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
	d = np.einsum("tk,tk->t", n, pos.mean(1))
	keys = {}
	vid = np.array([[keys.setdefault(tuple(np.round(c, 3)), len(keys)) for c in t] for t in pos])
	parent = np.arange(T)

	def find(a):
		while parent[a] != a:
			parent[a] = parent[parent[a]]
			a = parent[a]
		return a
	edges = {}
	for t in range(T):
		for a, b in ((0, 1), (1, 2), (2, 0)):
			e = (min(vid[t, a], vid[t, b]), max(vid[t, a], vid[t, b]))
			edges.setdefault(e, []).append(t)
	for ts in edges.values():
		for i in range(len(ts)):
			for j in range(i + 1, len(ts)):
				a, b = ts[i], ts[j]
				if n[a] @ n[b] > 0.995 and abs(d[a] - d[b]) < 0.05:
					ra, rb = find(a), find(b)
					if ra != rb:
						parent[ra] = rb
	root = np.array([find(t) for t in range(T)])
	_, reg = np.unique(root, return_inverse=True)
	return reg, n, area


def layout(pos, reg, n, area, floor, tri_ao=None):
	"""Por pano de parede: eixo horizontal, limites e a grade de janelas."""
	R = reg.max() + 1
	info = {k: np.zeros(R) for k in ("umid", "nb", "zmin", "zmax", "umin", "umax", "pane", "area", "own")}
	axis = np.zeros((R, 3))
	z = np.array((0, 0, 1.0))
	ww, wh, bay = 0.36 * floor, 0.52 * floor, 0.72 * floor
	top = pos[:, :, 2].max()
	for r in range(R):
		ts = np.where(reg == r)[0]
		nr = n[ts[0]]
		info["area"][r] = area[ts].sum()
		if abs(nr[2]) > 0.3:
			continue
		t = np.cross(z, nr)
		t /= max(np.linalg.norm(t), 1e-9)
		axis[r] = t
		pts = pos[ts].reshape(-1, 3)
		u = pts @ t
		info["umin"][r], info["umax"][r] = u.min(), u.max()
		info["umid"][r] = (u.min() + u.max()) / 2
		info["zmin"][r], info["zmax"][r] = pts[:, 2].min(), pts[:, 2].max()
		width, height = u.max() - u.min(), pts[:, 2].max() - pts[:, 2].min()
		fill = info["area"][r] / max(width * height, 1e-6)
		recessed = tri_ao is not None and np.average(tri_ao[ts], weights=area[ts] + 1e-9) < 0.62
		if 0.55 * ww <= width <= 1.6 * ww and 0.5 * wh <= height <= 1.5 * wh and fill > 0.7 and recessed \
				and pts[:, 2].max() < 0.85 * top:  # não na chaminé
			info["pane"][r] = 1  # recuo de janela modelado pelo Tripo (fundo sombreado): o pano inteiro é vidro
		elif width >= ww * 1.4 and height >= wh * 1.2 and fill > 0.6:
			info["nb"][r] = max(1, int((width - 0.5 * ww) // bay))
			# pano de um andar só (vão recuado da fachada): a janela no meio dele,
			# não na grade de andares do prédio
			info["own"][r] = height < 1.5 * floor
	return info, axis, (ww, wh, bay)


def raster_uv(uv, size):
	"""Triângulo e baricêntricas de cada texel do UV 0 (linha 0 = v 0)."""
	tid = -np.ones((size, size), np.int64)
	bary = np.zeros((size, size, 3))
	P = uv * size
	for t in range(len(P)):
		a, b, c = P[t]
		x0, y0 = np.floor(np.minimum(np.minimum(a, b), c)).astype(int)
		x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int)
		x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, size - 1), min(y1, size - 1)
		if x1 < x0 or y1 < y0:
			continue
		xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
		den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
		if abs(den) < 1e-12:
			continue
		l1 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / den
		l2 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / den
		l3 = 1 - l1 - l2
		m = (l1 >= -0.01) & (l2 >= -0.01) & (l3 >= -0.01)
		sub = tid[y0:y1 + 1, x0:x1 + 1]
		sub[m] = t
		bary[y0:y1 + 1, x0:x1 + 1][m] = np.stack((l1, l2, l3), -1)[m]
	return tid, bary


def dilate(img, filled, steps=12):
	for _ in range(steps):
		acc = np.zeros_like(img)
		cnt = np.zeros(filled.shape)
		for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
			acc += np.roll(np.roll(np.where(filled[..., None], img, 0), dy, 0), dx, 1)
			cnt += np.roll(np.roll(filled.astype(float), dy, 0), dx, 1)
		grow = ~filled & (cnt > 0)
		img = np.where(grow[..., None], acc / np.maximum(cnt, 1)[..., None], img)
		filled = filled | grow
	img[~filled] = STONE
	return img


# ------------------------------------------------------------------ pintura
def paint(dae, size, floor, ao=None, seed=1):
	"""Cor (size x size x 3, 0..1, linha 0 embaixo) para o UV 0 do .dae.
	ao: a imagem de oclusão do UV 1 (mesh_ao.bake), para achar os recuos de janela."""
	m = mesh_ao.read_dae(dae)
	pos = m["pos"]
	reg, n, area = regions(pos)
	tri_ao = None
	if ao is not None:
		c = m["uv1"].mean(1)
		h, w_ = ao.shape[:2]
		tri_ao = ao[np.clip((c[:, 1] * h).astype(int), 0, h - 1), np.clip((c[:, 0] * w_).astype(int), 0, w_ - 1)]
	info, axis, (ww, wh, bay) = layout(pos, reg, n, area, floor, tri_ao)
	tid, bary = raster_uv(m["uv0"], size)
	filled = tid >= 0
	T = tid[filled]
	p = np.einsum("nk,nkc->nc", bary[filled], pos[T])
	nt = n[T]
	r = reg[T]
	N = len(T)
	col = np.zeros((N, 3))
	nz = nt[:, 2]
	is_roof = (nz > 0.2) & (nz < 0.93)
	is_top = nz >= 0.93
	is_under = nz <= -0.3
	small = info["area"][r] < 1.2
	is_wall = ~(is_roof | is_top | is_under)
	grime = fbm(p, 0.12, 4, seed)
	fine = fbm(p, 1.6, 3, seed + 10)

	# ---- paredes de pedra
	w = is_wall & ~small
	if w.any():
		pw, rw = p[w], r[w]
		u = np.einsum("nk,nk->n", pw, axis[rw])
		zz = pw[:, 2]
		bh, bw = 0.62 * floor / 3.0, 1.25 * floor / 3.0
		row = np.floor(zz / bh)
		uu = u / bw + 0.5 * (row % 2)
		col_i = np.floor(uu)
		fu, fv = uu - col_i, zz / bh - row
		joint = np.minimum(np.minimum(fu, 1 - fu) * bw, np.minimum(fv, 1 - fv) * bh)
		mortar = 1 - 0.35 * (1 - smooth(0.0, 0.05, joint))
		block = 0.9 + 0.2 * _hash(col_i.astype(np.int64), row.astype(np.int64), rw, seed + 3)
		base = STONE * block[:, None]
		# cantoneiras: blocos claros alternados nas quinas do pano
		edge = np.minimum(u - info["umin"][rw], info["umax"][rw] - u)
		quoin = (edge < 0.55 * bw) & (row % 2 == 0) & (info["umax"][rw] - info["umin"][rw] > 3 * bw)
		base = np.where(quoin[:, None], QUOIN * block[:, None], base)
		c = base * mortar[:, None]
		# sujeira larga, escorridos (ruído esticado na vertical) e fuligem no pé
		streak = fbm(np.stack((u * 2.2, zz * 0.12, pw[:, 0] * 0 + rw * 7.0), 1), 1.0, 3, seed + 20)
		c *= (0.78 + 0.32 * grime[w])[:, None] * (0.86 + 0.2 * fine[w])[:, None]
		c *= (1 - 0.28 * smooth(0.55, 0.8, streak))[:, None]
		c *= (0.62 + 0.38 * smooth(0.0, 2.2, zz))[:, None]
		# janelas
		nb = info["nb"][rw]
		k = np.round((u - info["umid"][rw]) / bay + (nb - 1) / 2)
		k = np.clip(k, 0, np.maximum(nb - 1, 0))
		du = u - (info["umid"][rw] + (k - (nb - 1) / 2) * bay)
		lvl = np.floor((zz - 0.3 * floor) / floor)
		zb = lvl * floor + 0.3 * floor
		ok_row = (zb >= info["zmin"][rw] + 0.6) & (zb + wh <= info["zmax"][rw] - 0.12 * floor) & (lvl >= 0)
		own = info["own"][rw] > 0
		hgt = info["zmax"][rw] - info["zmin"][rw]
		wh_t = np.where(own, np.minimum(wh, hgt - 0.5), wh)
		zb = np.where(own, info["zmin"][rw] + (hgt - wh_t) * 0.45, zb)
		lvl = np.where(own, 0, lvl)
		ok_row = ok_row | own
		dv = zz - zb
		half = ww / 2
		spring = wh_t - half  # começo do arco
		inside = (np.abs(du) <= half) & (dv >= 0) & ((dv <= spring) | (du * du + (dv - spring) ** 2 <= half * half))
		win = (nb > 0) & ok_row & inside
		# recuos modelados: o pano todo vira janela
		pane = info["pane"][rw] > 0
		pu = (u - info["umid"][rw])
		pdv = zz - info["zmin"][rw]
		win |= pane
		du = np.where(pane, pu, du)
		dv = np.where(pane, pdv, dv)
		hw_ = np.where(pane, (info["umax"][rw] - info["umin"][rw]) / 2, half)
		ht_ = np.where(pane, info["zmax"][rw] - info["zmin"][rw], wh_t)
		key = np.where(pane, rw * 131, rw * 131 + k * 17 + lvl * 7).astype(np.int64)
		lit = _hash(key, rw.astype(np.int64), np.zeros_like(key), seed + 5) < 0.72
		# vidro aceso: âmbar mais forte no meio; caixilho escuro em cruz
		glow = 1 - 0.45 * np.clip(np.hypot(du / np.maximum(hw_, 1e-3), (dv / np.maximum(ht_, 1e-3) - 0.5) * 1.6), 0, 1)
		glass = np.where(lit[:, None], LIT_EDGE + (LIT - LIT_EDGE) * glow[:, None], DARK_GLASS * (0.8 + 0.4 * fine[w][:, None]))
		mull = (np.abs(du) < 0.035 * floor) | (np.abs(dv - 0.55 * ht_) < 0.03 * floor)
		frame = (np.abs(du) > hw_ - 0.06 * floor) | (dv < 0.05 * floor)
		glass = np.where((mull | frame)[:, None], METAL * 0.9, glass)
		c = np.where(win[:, None], glass, c)
		# peitoril claro embaixo de cada janela da grade
		sill = (nb > 0) & ok_row & (np.abs(du) <= half + 0.08 * floor) & (dv < 0) & (dv > -0.08 * floor)
		c = np.where(sill[:, None], QUOIN * 0.95, c)
		col[w] = c

	# ---- faces pequenas (canos, frisos, grades): metal preto
	s = is_wall & small
	col[s] = METAL * (0.8 + 0.4 * fine[s])[:, None]

	# ---- telhados de chapa: emendas no sentido da queda, ferrugem
	if is_roof.any():
		pr, nr = p[is_roof], nt[is_roof]
		t = np.cross(np.array((0, 0, 1.0)), nr)
		t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
		su = np.einsum("nk,nk->n", pr, t) / (0.14 * floor)
		f = su - np.floor(su)
		seam = 1 - 0.45 * (1 - smooth(0.0, 0.12, np.minimum(f, 1 - f))) + 0.12 * smooth(0.4, 0.5, f) * (1 - smooth(0.5, 0.6, f))
		rust = smooth(0.55, 0.75, fbm(pr, 0.25, 4, seed + 30))
		c = ROOF + (RUST - ROOF) * (rust * 0.6)[:, None]
		c *= (seam * (0.8 + 0.3 * fine[is_roof]))[:, None]
		col[is_roof] = c

	# ---- lajes de concreto: placas, manchas
	if is_top.any():
		pt = p[is_top]
		g = np.minimum(np.abs(pt[:, 0] / 4 - np.round(pt[:, 0] / 4)), np.abs(pt[:, 1] / 4 - np.round(pt[:, 1] / 4))) * 4
		c = SLAB * (0.75 + 0.35 * grime[is_top])[:, None] * (0.85 + 0.25 * fine[is_top])[:, None]
		c *= (1 - 0.3 * (1 - smooth(0.0, 0.06, g)))[:, None]
		col[is_top] = c
	col[is_under] = STONE * 0.45

	img = np.zeros((size, size, 3))
	img[filled] = np.clip(col, 0, 1)
	return dilate(img, filled)


if __name__ == "__main__":
	from PIL import Image
	ao = None
	if len(sys.argv) > 5:
		ao = np.asarray(Image.open(sys.argv[5]).convert("L"), float)[::-1] / 255
	a = paint(sys.argv[1], int(sys.argv[4]) if len(sys.argv) > 4 else 1024, float(sys.argv[3]), ao)
	Image.fromarray((a[::-1] * 255 + 0.5).astype(np.uint8)).save(sys.argv[2])
