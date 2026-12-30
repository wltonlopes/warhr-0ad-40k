"""Cenário low poly com textura definida: refaz a malha e a textura das peças
de impressão 3D (props/scenery, tools/dow/scenery_mesh.py), dos prédios
grandes da Cidade Colmeia (kit hive_structures, que dividiam uma textura só)
e dos adereços dela com triângulos demais.

Para cada peça (JOBS), a partir da malha e da textura que estão no mod:
  1. faces: vira as do avesso, tira as escondidas (dae_faces.py);
  2. malha baixa com o limite de triângulos da peça, UV novo (xatlas);
  3. textura nova, pintada texel a texel sobre a malha detalhada:
     - a cor do tema (THEMES), com friso e fundo em tons diferentes conforme a
       superfície salta ou recua, e o desenho que a textura antiga já tinha;
     - nas partes lisas, blocos de pedra com juntas ou chapas com emendas e
       rebites; faixas de perigo onde a peça é industrial;
     - quinas gastas, sujeira nas frestas, escorridos, ferrugem, musgo, poeira
       no pé e sombra de oclusão;
  4. relevo (_norm): as formas da malha detalhada que a baixa perdeu mais o
     relevo da pintura; brilho (_spec) pelo material; luz própria nas janelas
     dos prédios da Colmeia (alfa do _spec, material warhr_glow_norm_spec).

A malha refeita leva a marca MARK: rodar de novo pula as prontas (a fonte é a
versão anterior do arquivo: git checkout dela para refazer).

Precisa de: numpy pillow scipy DracoPy xatlas fast-simplification (pip)
Uso (na pasta do mod):  python3 tools/dow/scenery_refine.py [peça ...]
"""
import heapq
import os
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")   # várias peças em paralelo
import numpy as np
import xatlas
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, grey_opening, map_coordinates
from scipy.spatial import cKDTree

import ascension_models as am
import dae_faces

sys.path.insert(0, os.path.join(am.MOD, "tools", "models"))
from hive_retexture import _hash, smooth  # noqa: E402

MARK = "scenery_refine.py"
GRAINS = np.random.default_rng(7).random((64, 64, 64), np.float32)
C = np.array


def theme(base, alt, trim, deep, edge, stain, kind, **o):
	return dict(o, base=C(base), alt=C(alt), trim=C(trim), deep=C(deep), edge=C(edge), stain=C(stain), kind=kind)


# base/alt: parede; trim: o que salta; deep: o que recua; edge: quina gasta
THEMES = {
	"stone": theme((.55, .51, .45), (.45, .43, .40), (.64, .60, .52), (.33, .31, .29), (.80, .76, .68), (.24, .21, .17), "stone", moss=.55),
	"ceramite": theme((.34, .40, .42), (.40, .42, .38), (.47, .46, .43), (.17, .19, .21), (.74, .72, .66), (.40, .22, .11), "metal", hazard=True),
	"hive": theme((.40, .39, .36), (.33, .36, .37), (.50, .44, .34), (.18, .18, .18), (.72, .69, .60), (.36, .21, .11), "metal", hazard=True),
	"rust": theme((.46, .27, .14), (.34, .31, .28), (.55, .43, .24), (.17, .12, .09), (.70, .62, .52), (.27, .13, .06), "metal"),
	"titan": theme((.31, .32, .34), (.34, .29, .25), (.40, .36, .30), (.13, .13, .14), (.64, .62, .57), (.30, .17, .09), "metal", drawn=2.0, pattern=.5),
	"ship": theme((.27, .27, .30), (.32, .28, .24), (.41, .34, .22), (.12, .12, .14), (.68, .58, .40), (.33, .19, .09), "metal"),
	# muros góticos e ruínas: tijolos e arcos já vinham desenhados
	"gothic": theme((.55, .51, .45), (.45, .43, .40), (.64, .60, .52), (.33, .31, .29), (.80, .76, .68), (.24, .21, .17), "stone", moss=.5, drawn=2.6, pattern=.3),
	"shrine": theme((.62, .57, .47), (.52, .47, .40), (.68, .51, .20), (.27, .23, .19), (.92, .78, .44), (.26, .20, .14), "stone", moss=.15),
	# prédios da Colmeia: a pintura do Tripo (janelas, portas) manda na cor
	"keep": theme((.40, .38, .35), (.34, .33, .32), (.46, .43, .38), (.18, .18, .18), (.66, .62, .54), (.22, .18, .14), "stone", keep=True, pattern=.55),
}


def jobs():
	from scenery import SCENERY
	out = {}
	for s in SCENERY:
		t = s["tris"]
		# caixas e muros: um terço; ruínas vazadas e destroços precisam de mais
		limit = {10000: 4200, 9000: 3800, 8000: 3600, 7000: 3000, 6000: 2600, 5000: 2000, 4500: 1500, 4000: 1300, 3500: 1200, 3000: 1200, 2500: 1300}[t]
		out[s["name"]] = dict(group="scenery", theme="gothic" if s["name"].startswith("gothic_") else s["theme"], tris=limit, tex=s.get("tex", 1024), old=s["name"])
	for name, limit in (("hab_bastion", 5000), ("bastion_deck", 4000), ("cathedral", 4000), ("warehouse", 3500), ("tower_block", 3000), ("manufactorum", 2600)):
		out["hive_" + name] = dict(group="hive", theme="keep", tris=limit, tex=2048, old="hive_structures")
	# adereços da Colmeia com triângulos demais para o tamanho
	for name, limit, tex, old in (("planter", 1400, 1024, "hive_street"), ("marine_statue", 1500, 1024, "hive_street"), ("lantern", 600, 512, "industrial_props"),
		("streetlamp", 900, 512, "industrial_props"), ("cogitator", 700, 512, "industrial_props"), ("crate", 400, 512, "industrial_props")):
		out["hive_" + name] = dict(group="hive", theme="keep", tris=limit, tex=tex, old=old)
	# redução mais lenta e fiel: malhas abertas, tijolos soltos, formas redondas
	for name, job in out.items():
		job["careful"] = job["group"] == "hive" or job["theme"] in ("gothic", "ship", "titan") or name.startswith(("scatter_", "barricade", "sump_12"))
		job["tris"] += 1500 * (job["theme"] == "titan")
	return out


def read(path):
	"""Triângulos (T,3,3), UV (T,3,2) do único <triangles> do .dae."""
	import mesh_ao
	m = mesh_ao.read_dae(path)
	return m["pos"], m["uv0"]


def fbm(p, scale, octaves=4, seed=0):
	"""Ruído 3D (0..1) em oitavas, lido de uma tabela que se repete."""
	total, amp, norm = 0, 1.0, 0
	for o in range(octaves):
		q = p.T.astype(np.float32) * (scale * 2 ** o) + np.float32((seed + o) * 7.37)
		i = np.floor(q)
		f = q - i
		total = total + amp * map_coordinates(GRAINS, np.mod(i + f * f * (3 - 2 * f), 64), order=1, mode="grid-wrap")
		norm += amp
		amp *= .5
	return total / norm


# --------------------------------------------------------------- superfície
class Depth:
	"""Mapas de profundidade da malha em várias direções: oclusão e saliência."""

	def __init__(self, T, size=420):
		self.T, self.size = T, size

	def maps(self, d):
		up = C([0, 0, 1.0]) if abs(d[2]) < .9 else C([0, 1.0, 0])
		r = np.cross(up, d)
		r /= np.linalg.norm(r)
		return r, np.cross(d, r)

	def sky(self, p, n, rays=32):
		"""Fração do céu que cada ponto vê (peso cosseno), com o chão."""
		i = np.arange(rays) + .5
		z = i / rays * 1.15 - .15
		a = i * np.pi * (3 - 5 ** .5)
		s = np.sqrt(np.clip(1 - z * z, 0, 1))
		free, total = np.zeros(len(p)), np.zeros(len(p))
		c = self.T.reshape(-1, 3)
		for d in np.stack([s * np.cos(a), s * np.sin(a), z], 1):
			w = np.clip(n @ d, 0, 1)
			r, u = self.maps(d)
			xy = np.stack([c @ r, c @ u], 1)
			lo, step = xy.min(0), np.ptp(xy, axis=0).max() / (self.size - 1)
			zb = dae_faces.depth_map(((xy - lo) / step).reshape(-1, 3, 2), (c @ d).reshape(-1, 3), self.size)
			q = np.clip(((np.stack([p @ r, p @ u], 1) - lo) / step + .5).astype(int), 0, self.size - 1)
			hit = zb[q[:, 1], q[:, 0]] > p @ d + 2.5 * step
			if d[2] < 0:
				hit |= True
			free += w * ~hit
			total += w
		return free / np.maximum(total, 1e-6)

	def relief(self, p, n, blur):
		"""Quanto a superfície salta (+) ou recua (-) da vizinhança, em metros."""
		out = np.zeros(len(p))
		c = self.T.reshape(-1, 3)
		which = np.abs(n).argmax(1) * 2 + (np.take_along_axis(n, np.abs(n).argmax(1)[:, None], 1)[:, 0] < 0)
		for k in range(6):
			m = which == k
			if not m.any():
				continue
			d = np.zeros(3)
			d[k // 2] = -1 if k % 2 else 1
			r, u = self.maps(d)
			xy = np.stack([c @ r, c @ u], 1)
			lo, step = xy.min(0), np.ptp(xy, axis=0).max() / (self.size - 1)
			zb = dae_faces.depth_map(((xy - lo) / step).reshape(-1, 3, 2), (c @ d).reshape(-1, 3), self.size)
			full = np.isfinite(zb)
			s = blur / step
			weight = gaussian_filter(full.astype(float), s)
			mean = gaussian_filter(np.where(full, zb, 0), s) / np.maximum(weight, 1e-6)
			q = np.clip(((np.stack([p[m] @ r, p[m] @ u], 1) - lo) / step + .5).astype(int), 0, self.size - 1)
			out[m] = p[m] @ d - mean[q[:, 1], q[:, 0]]
		return out


def reduce_open(p, f, target):
	"""Redução por erro quadrático que segura as bordas abertas: as malhas do
	Tripo são chapas soltas, e o fast_simplification engole pisos e escadas."""
	n, area = am.face_normals(p, f)
	plane = np.concatenate([n, -(n * p[f[:, 0]]).sum(1)[:, None]], 1)
	Q = np.zeros((len(p), 4, 4))
	for c in range(3):
		np.add.at(Q, f[:, c], plane[:, :, None] * plane[:, None] * area[:, None, None])
	e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
	owner = np.tile(np.arange(len(f)), 3)
	_, inv, count = np.unique(np.sort(e, 1), axis=0, return_inverse=True, return_counts=True)
	rim = count[inv.reshape(-1)] == 1
	a, b = p[e[rim, 0]], p[e[rim, 1]]
	side = np.cross(b - a, n[owner[rim]])
	length = np.linalg.norm(side, axis=1)
	side /= np.maximum(length, 1e-9)[:, None]
	wall = np.concatenate([side, -(side * a).sum(1)[:, None]], 1)
	wall = wall[:, :, None] * wall[:, None] * (3 * length ** 2)[:, None, None]
	for c in (0, 1):
		np.add.at(Q, e[rim, c], wall)
	pos = [tuple(v) for v in p.tolist()]
	tri = [list(x) for x in f.tolist()]
	around = [set() for _ in pos]
	for i, x in enumerate(tri):
		for v in x:
			around[v].add(i)
	stamp = [0] * len(pos)
	heap = []

	def push(u, v):
		q = Q[u] + Q[v]
		best = None
		pu, pv = pos[u], pos[v]
		for c in (pu, pv, tuple((x + y) / 2 for x, y in zip(pu, pv))):
			h = np.array(c + (1.0,))
			cost = float(h @ q @ h)
			if best is None or cost < best[0]:
				best = (cost, c)
		near = sum((x - y) ** 2 for x, y in zip(pu, pv))
		heapq.heappush(heap, (max(best[0], 0) + 1e-7 * near, u, v, stamp[u], stamp[v], best[1]))
	for u, v in np.unique(np.sort(e, 1), axis=0).tolist():
		push(u, v)

	def cross(a, b, c):
		x, y, z = b[0] - a[0], b[1] - a[1], b[2] - a[2]
		i, j, k = c[0] - a[0], c[1] - a[1], c[2] - a[2]
		return y * k - z * j, z * i - x * k, x * j - y * i
	alive = len(tri)
	while alive > target and heap:
		_, u, v, su, sv, c = heapq.heappop(heap)
		if stamp[u] != su or stamp[v] != sv:
			continue
		gone = around[u] & around[v]
		good = True
		for w in (u, v):               # nenhuma face vizinha pode virar
			for i in around[w] - gone:
				x = tri[i]
				old = cross(*(pos[k] for k in x))
				new = cross(*(c if k == w else pos[k] for k in x))
				dot = sum(s * q for s, q in zip(old, new))
				if dot <= .2 * (sum(s * s for s in old) * sum(s * s for s in new)) ** .5:
					good = False
					break
			if not good:
				break
		if not good:
			continue
		pos[u] = c
		Q[u] += Q[v]
		for i in gone:
			for k in tri[i]:
				around[k].discard(i)
			tri[i] = None
		alive -= len(gone)
		for i in around[v]:
			tri[i][tri[i].index(v)] = u
			around[u].add(i)
		around[v] = set()
		stamp[u] += 1
		stamp[v] = -1
		for k in {k for i in around[u] for k in tri[i]} - {u}:
			push(min(u, k), max(u, k))
	f = np.array([x for x in tri if x])
	return np.array(pos), f[am.face_normals(np.array(pos), f)[1] > 1e-6]


def without_studs(p, T, width=.34, tall=.22):
	"""Vértices com rebites e parafusos achatados na chapa: na malha baixa eles
	virariam farpas; continuam na pintura e no relevo."""
	p = p.copy()
	corners = T.reshape(-1, 3)
	depth = Depth(T, 512)
	for k in range(6):
		d = np.zeros(3)
		d[k // 2] = -1 if k % 2 else 1
		r, u = depth.maps(d)
		xy = np.stack([corners @ r, corners @ u], 1)
		lo, step = xy.min(0), np.ptp(xy, axis=0).max() / (depth.size - 1)
		side = int(round(width / step)) | 1
		if side < 3:
			continue
		zb = dae_faces.depth_map(((xy - lo) / step).reshape(-1, 3, 2), (corners @ d).reshape(-1, 3), depth.size)
		zb = np.where(np.isfinite(zb), zb, (corners @ d).min() - 9)
		flat = grey_opening(zb, size=(side, side))
		q = np.clip(((np.stack([p @ r, p @ u], 1) - lo) / step + .5).astype(int), 0, depth.size - 1)
		over = p @ d - flat[q[:, 1], q[:, 0]]
		stud = (over > .004) & (over < tall) & (p @ d > zb[q[:, 1], q[:, 0]] - .06)
		p[stud] -= d * over[stud, None]
	return p


def creases(T, angle=32):
	"""Pontos ao longo das quinas da malha: (salientes, reentrantes)."""
	p, f = dae_faces.weld(T.reshape(-1, 3), np.arange(len(T) * 3).reshape(-1, 3))
	n, area = am.face_normals(p, f)
	e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
	t = np.tile(np.arange(len(f)), 3)
	e.sort(1)
	order = np.lexsort((e[:, 1], e[:, 0]))
	e, t = e[order], t[order]
	i = np.flatnonzero((e[1:] == e[:-1]).all(1))
	a, b, e = t[i], t[i + 1], e[i]
	sharp = (n[a] * n[b]).sum(1) < np.cos(np.radians(angle))
	a, b, e = a[sharp], b[sharp], e[sharp]
	bump = ((p[f[b]].mean(1) - p[f[a]].mean(1)) * n[a]).sum(1) < 0
	step = np.ptp(p, axis=0).max() / 700
	out = []
	for m in (bump, ~bump):
		q0, q1 = p[e[m][:, 0]], p[e[m][:, 1]]
		k = np.maximum((np.linalg.norm(q1 - q0, axis=1) / step).astype(int), 1) + 1
		j = np.repeat(np.arange(len(k)), k)
		s = (np.arange(len(j)) - np.repeat(np.cumsum(k) - k, k)) / np.maximum(k[j] - 1, 1)
		out.append(q0[j] + (q1[j] - q0[j]) * s[:, None] if len(j) else np.full((1, 3), 1e6))
	return out


def texels(uv, size):
	"""(triângulo, baricêntricas, texel) de cada texel coberto, com folga na borda."""
	xy = uv * size - .5
	a, b = np.maximum(np.floor(xy.min(1)).astype(np.int32) - 1, 0), np.minimum(np.ceil(xy.max(1)).astype(np.int32) + 1, size - 1)
	w, h = b[:, 0] - a[:, 0] + 1, b[:, 1] - a[:, 1] + 1
	e0, e1 = xy[:, 1] - xy[:, 0], xy[:, 2] - xy[:, 0]
	den = e0[:, 0] * e1[:, 1] - e0[:, 1] * e1[:, 0]
	n = np.where(np.abs(den) > 1e-7, w * h, 0)
	t = np.repeat(np.arange(len(uv)), n)
	k = np.arange(len(t)) - np.repeat(np.cumsum(n) - n, n)
	x, y = a[t, 0] + k % w[t], a[t, 1] + k // w[t]
	dx, dy = x - xy[t, 0, 0], y - xy[t, 0, 1]
	u, v = (dx * e1[t, 1] - dy * e1[t, 0]) / den[t], (e0[t, 0] * dy - e0[t, 1] * dx) / den[t]
	slack = (.8 * np.maximum(np.linalg.norm(e0, axis=1), np.linalg.norm(e1, axis=1)) / np.maximum(np.abs(den), 1e-7))[t]
	worst = np.minimum(np.minimum(u, v), 1 - u - v)
	ok = np.flatnonzero(worst > -slack)
	ok = ok[np.argsort(worst[ok], kind="stable")]       # o de dentro grava por último
	where = y[ok] * size + x[ok]
	last = len(where) - 1 - np.unique(where[::-1], return_index=True)[1]
	ok, where = ok[last], where[last]
	return t[ok], np.stack([1 - u[ok] - v[ok], u[ok], v[ok]], 1), where


# ------------------------------------------------------------------ pintura
def wall_axes(p, n):
	"""Coordenadas (ao longo, para cima) no plano da face, em metros."""
	flat = np.abs(n[:, 2]) > .75
	along_y = np.abs(n[:, 0]) > np.abs(n[:, 1])
	u = np.where(flat, p[:, 0], np.where(along_y, p[:, 1], p[:, 0]))
	return u, np.where(flat, p[:, 1], p[:, 2]), flat, along_y


def blocks(u, v, bw, bh, seed, shift=.5):
	"""Grade de blocos: distância à junta (m) e um número por bloco."""
	row = np.floor(v / bh)
	uu = u / bw + shift * (row % 2)
	col = np.floor(uu)
	fu, fv = uu - col, v / bh - row
	joint = np.minimum(np.minimum(fu, 1 - fu) * bw, np.minimum(fv, 1 - fv) * bh)
	return joint, _hash(col.astype(np.int64), row.astype(np.int64), np.zeros(len(u), np.int64), seed), fu * bw, fv * bh


def paint(th, p, n, old, ex, ec, ao, rel, size, seed, px):
	"""Cor, altura (m) e brilho de cada texel. px: metros por texel."""
	N = len(p)
	u, v, flat, along_y = wall_axes(p, n)
	mix = lambda a, b, t: a + (b - a) * (t[:, None] if np.ndim(t) else t)
	big, mid, fine = fbm(p, 1.6 / size, 3, seed), fbm(p, .55, 3, seed + 7), fbm(p, 3.2, 3, seed + 11)
	grain = fbm(p, 13.0, 2, seed + 15)
	lum = old @ C([.3, .59, .11])
	stone = th["kind"] == "stone"

	# desenho que a textura antiga já tinha (tijolos, rebites, frisos)
	drawn = np.clip(lum / np.maximum(old_mean(p, lum, .9), .03), .35, 1.9)
	if th.get("keep"):
		col = old.copy()
	else:
		col = mix(th["base"], th["alt"], smooth(.42, .6, big))
		col = mix(col, th["trim"], .8 * smooth(.03, .16, rel))
		col = mix(col, th["deep"], .75 * smooth(.05, .30, -rel))
		col *= (drawn ** th.get("drawn", 1.25))[:, None]
	height = .03 * (np.clip(drawn, .6, 1.4) - 1)

	# partes lisas: blocos ou chapas; somem perto de qualquer forma da malha
	busy = np.minimum(ex, ec)
	plain = smooth(.10, .32, busy) * (1 - smooth(.10, .30, np.abs(drawn - 1)))
	plain *= th.get("pattern", 1)
	if stone:
		bw, bh = np.where(flat, 1.5, 1.25), np.where(flat, 1.5, .62)
		wob = (fine - .5) * .05
		joint, tone, fu, fv = blocks(u + wob, v + wob, bw, bh, seed + 21)
		gap = 1 - smooth(.012, .05 + px, joint)
		col *= (1 + plain * ((tone - .5) * .34))[:, None]
		col *= (1 - plain * gap * .55)[:, None]
		lip = smooth(.03, .06, joint) * (1 - smooth(.06, .12, joint))
		col *= (1 + plain * lip * .16)[:, None]
		height -= plain * gap * .035
		# trincas e lascas
		vein = np.abs(fbm(p, .9, 4, seed + 31) - .5)
		crack = (1 - smooth(.004, .013, vein)) * smooth(.52, .62, mid)
		col *= (1 - .55 * crack)[:, None]
		height -= crack * .03
		pit = smooth(.66, .78, fbm(p, 6.0, 2, seed + 37))
		col *= (1 - .22 * pit)[:, None]
		height -= pit * .012
	else:
		bw, bh = np.where(flat, 3.0, 3.4), np.where(flat, 3.0, 2.6)
		joint, tone, fu, fv = blocks(u + .4, v - .3, bw, bh, seed + 21, 0)
		seam = 1 - smooth(.010, .035 + px, joint)
		col *= (1 + plain * (tone - .5) * .22)[:, None]
		tint = plain * (tone > .8) * .4
		col = mix(col, th["trim"] * .85, tint)
		col *= (1 - plain * seam * .62)[:, None]
		lip = smooth(.03, .05, joint) * (1 - smooth(.05, .09, joint))
		col = mix(col, th["edge"], plain * lip * .30)
		height -= plain * seam * .03
		# rebites ao longo das emendas
		ru, rv = np.minimum(fu, bw - fu), np.minimum(fv, bh - fv)
		cu, cv = (fu / .30 - np.floor(fu / .30) - .5) * .30, (fv / .30 - np.floor(fv / .30) - .5) * .30
		r = np.minimum(np.hypot(cu, rv - .13), np.hypot(cv, ru - .13))
		rivet = 1 - smooth(.028, .045 + px * .5, r)
		ring = smooth(.035, .05, r) * (1 - smooth(.055, .085, r))
		col = mix(col, th["edge"] * .9, plain * rivet * .55)
		col *= (1 - plain * ring * .35)[:, None]
		height += plain * rivet * .02
		# riscos
		scr = fbm(np.stack([u * 1.1 + v * .35, v * 14 - u * 3, 0 * u + along_y], 1), 1.0, 2, seed + 41)
		scratch = smooth(.70, .76, scr) * smooth(.5, .65, fine)
		col = mix(col, th["edge"], .4 * scratch)
	col *= (.84 + .20 * fine + .14 * grain)[:, None]
	height += .010 * (fine - .5) + .006 * (grain - .5)

	# faixas de perigo numa cinta a meia altura das paredes lisas
	if th.get("hazard"):
		zone = ~flat & (_hash(np.floor(u / 4.8).astype(np.int64), along_y.astype(np.int64), (n.sum(1) > 0).astype(np.int64), seed + 51) < .45)
		band = zone * smooth(.50, .53, v) * (1 - smooth(1.02, 1.05, v)) * smooth(.05, .12, busy)
		stripe = smooth(.46, .5, np.abs(((u + v) / .62) % 1 - .5) * 2)
		worn = smooth(.40, .56, .6 * fine + .4 * mid)
		paint_ = mix(np.tile(C([.075, .07, .065]), (N, 1)), C([.80, .53, .08]), stripe) * (.78 + .3 * fine)[:, None]
		col = mix(col, paint_, band * (1 - .75 * worn))

	# escorridos sob as saliências, ferrugem e sujeira das frestas
	run = fbm(np.stack([u * 2.6, v * .16, along_y * 9.0], 1), 1.0, 3, seed + 61)
	streak = smooth(.52, .72, run) * ~flat
	col = mix(col, col * .55 + th["stain"] * .25, .55 * streak * (1 - .5 * plain * (not stone)))
	rust = smooth(.56, .74, .55 * mid + .45 * fine) * (1 - smooth(0, .9, ec) * .55)
	col = mix(col, th["stain"] * (.8 + .5 * grain)[:, None], (.50 if not stone else .22) * rust)
	groove = 1 - smooth(0, .16, ec)
	col *= (1 - .52 * groove)[:, None]
	col = mix(col, th["stain"] * .6, .28 * groove)
	# quinas gastas: fio claro, falhado
	wear = (1 - smooth(.015, .055 + .6 * px, ex)) * smooth(.30, .52, .55 * fine + .45 * mid) + .35 * (1 - smooth(0, .13, ex))
	col = mix(col, th["edge"], np.clip(wear, 0, 1) * (.45 if th.get("keep") else .72))
	height += .012 * np.clip(wear, 0, 1)
	if th.get("moss"):
		m = smooth(.50, .68, .6 * mid + .4 * fine) * np.clip(n[:, 2] * .8 + .25 + .6 * (1 - smooth(0, 1.4, p[:, 2])), 0, 1) * th["moss"]
		col = mix(col, C([.25, .27, .14]) * (.7 + .6 * grain)[:, None], m)
	# poeira no pé e no que olha para cima
	dust = .42 * (1 - smooth(0, .055 * size + .5, p[:, 2])) * (.5 + mid) + .16 * smooth(.6, .95, n[:, 2]) * mid
	col = mix(col, C([.42, .36, .29]), np.clip(dust, 0, .6))
	shade = .40 + .60 * np.clip(ao * 1.25, 0, 1) ** .8
	if th.get("keep"):
		shade = .62 + .38 * shade
		# vidros e portas acesos ficam por cima de tudo
		fire = glow_of(old)
		col = mix(col, np.clip(old * 1.15, 0, 1), fire)
	col *= shade[:, None]
	gloss = (.10 if stone else .30) * (.6 + .8 * fine) + (.05 if stone else .45) * np.clip(wear, 0, 1) - .25 * rust - .2 * groove
	return np.clip(col, 0, 1), height, np.clip(gloss, .02, .9)


def glow_of(c):
	"""Janelas e fornalhas acesas: laranja claro e saturado."""
	r, g, b = c.T
	return smooth(.62, .80, r) * smooth(.28, .46, r - b) * smooth(.10, .20, r - g + .06)


def old_mean(p, x, radius):
	"""Média de x em volta de cada ponto (grade de células de radius, suavizada)."""
	q = p / radius
	i = np.floor(q - .5).astype(np.int64)
	f = q - .5 - i
	lo = i.min(0)
	i -= lo
	dim = i.max(0) + 2
	flat = lambda a: (a[:, 0] * dim[1] + a[:, 1]) * dim[2] + a[:, 2]
	s, w = np.zeros(dim.prod()), np.zeros(dim.prod())
	corners = [(C(c), np.prod(np.where(c, f, 1 - f), 1)) for c in np.ndindex(2, 2, 2)]
	for c, k in corners:
		np.add.at(s, flat(i + c), k * x)
		np.add.at(w, flat(i + c), k)
	m = s / np.maximum(w, 1e-9)
	return sum(k * m[flat(i + c)] for c, k in corners)


# ------------------------------------------------------------------- peça
def load_old(job):
	path = os.path.join(am.MOD, "art", "textures", "skins", "props", job["group"], job["old"] + ".png")
	img = np.asarray(Image.open(path).convert("RGB"), float) / 255
	return img


def sample(img, uv):
	"""Leitura bilinear (v para cima)."""
	h, w = img.shape[:2]
	x, y = np.clip(uv[:, 0] % 1.0000001 * w - .5, 0, w - 1.001), np.clip((1 - uv[:, 1] % 1.0000001) * h - .5, 0, h - 1.001)
	i, j = x.astype(int), y.astype(int)
	a, b = (x - i)[:, None], (y - j)[:, None]
	return (img[j, i] * (1 - a) + img[j, i + 1] * a) * (1 - b) + (img[j + 1, i] * (1 - a) + img[j + 1, i + 1] * a) * b


def build(name, job, out):
	path = os.path.join(am.MOD, "art", "meshes", "props", job["group"], name + ".dae")
	if MARK in open(path, encoding="utf-8").read(400):
		print(name, "já refeita", flush=True)
		return
	seed = sum(map(ord, name)) % 97
	T, uv = read(path)
	before = len(T)
	size = np.ptp(T.reshape(-1, 3), axis=0).max()
	T, uv = T[(ok := np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) > 1e-7)], uv[ok]
	one = dae_faces.single(T)
	T, uv = T[one], uv[one]
	keep, flip, _ = dae_faces.repair(T)
	T[flip], uv[flip] = T[flip][:, ::-1], uv[flip][:, ::-1]
	T, uv = T[keep], uv[keep]
	# a detalhada, com normais por canto
	hp, hf = dae_faces.weld(T.reshape(-1, 3), np.arange(len(T) * 3).reshape(-1, 3))
	hn = am.corner_normals(hp, hf, .8)
	# a baixa
	if job["careful"]:
		lp, lf = reduce_open(hp, hf, job["tris"])
	else:
		lp, lf = am.simplify(without_studs(hp, T) if THEMES[job["theme"]]["kind"] == "metal" else hp, hf, job["tris"])
	L = lp[lf]
	kept, turn, both = dae_faces.repair(L)
	lf[turn] = lf[turn][:, ::-1]
	lf, both = lf[kept], both[kept]
	used, inv = np.unique(lf, return_inverse=True)
	lp, lf = lp[used], inv.reshape(-1, 3)
	res = job["tex"]
	atlas = xatlas.Atlas()
	atlas.add_mesh(lp.astype(np.float32), lf.astype(np.uint32))
	chart = xatlas.ChartOptions()
	chart.max_cost, chart.normal_deviation_weight = 3.0, 1.4
	pack = xatlas.PackOptions()
	pack.resolution, pack.padding, pack.bilinear = res, 3, True
	atlas.generate(chart_options=chart, pack_options=pack)
	remap, tris, auv = atlas[0]
	auv = np.asarray(auv, float) * [atlas.width, atlas.height] / max(atlas.width, atlas.height)
	lf, tuv = np.asarray(remap)[tris].astype(int), auv[tris]
	ln = am.corner_normals(lp, lf)

	# de cada texel ao ponto da malha detalhada
	t, w, where = texels(tuv, res)
	low_p, low_n = np.einsum("nk,nkc->nc", w, lp[lf[t]]), np.einsum("nk,nkc->nc", w, ln[t])
	low_n /= np.maximum(np.linalg.norm(low_n, axis=1), 1e-9)[:, None]
	face = am.face_normals(lp, lf)[0][t]
	rng = np.random.default_rng(1)
	count = int(min(max(3 * len(t), 600000), 2600000))
	area = am.face_normals(hp, hf)[1]
	pick = np.repeat(np.arange(len(hf)), rng.multinomial(count, area / area.sum()))
	r = rng.random((count, 2))
	s = np.sqrt(r[:, :1])
	b = np.hstack([1 - s, s * (1 - r[:, 1:]), s * r[:, 1:]])
	src, flatn = np.einsum("nk,nkc->nc", b, T[pick]), am.face_normals(hp, hf)[0][pick]
	k = .25
	_, near = cKDTree(np.hstack([src, flatn * k])).query(np.hstack([low_p, face * k]), workers=2)
	pick, b = pick[near], b[near]
	high_n = np.einsum("nk,nkc->nc", b, hn[pick])
	high_n /= np.maximum(np.linalg.norm(high_n, axis=1), 1e-9)[:, None]
	img = load_old(job)
	old = sample(img, np.einsum("nk,nkc->nc", b, uv[pick]))
	# manchas pretas do bake antigo: sem dado, fica a cor média da vizinhança
	lum = old.max(1)
	hole = lum < .035
	if hole.any() and not hole.all():
		mean = np.median(old[~hole], 0)
		old[hole] = mean

	depth = Depth(T)
	# um texel em cada quatro basta para a oclusão e a saliência
	y, x = np.divmod(where, res)
	cell = (y // 2) * (res // 2) + x // 2
	_, some, back = np.unique(cell, return_index=True, return_inverse=True)
	ao = depth.sky((low_p + face * .02)[some], high_n[some])[back]
	rel = depth.relief(low_p[some], face[some], .8)[back]
	convex, concave = creases(T)
	ex = cKDTree(convex).query(low_p, distance_upper_bound=1.5, workers=2)[0]
	ec = cKDTree(concave).query(low_p, distance_upper_bound=1.5, workers=2)[0]
	ex, ec = np.minimum(ex, 1.5), np.minimum(ec, 1.5)
	q1, q2 = tuv[:, 1] - tuv[:, 0], tuv[:, 2] - tuv[:, 0]
	px = float(np.sqrt(am.face_normals(lp, lf)[1].sum() / np.abs(q1[:, 0] * q2[:, 1] - q1[:, 1] * q2[:, 0]).sum())) / res
	th = THEMES[job["theme"]]
	col, height, gloss = paint(th, low_p, high_n, old, ex, ec, ao, rel, size, seed, px)

	used = np.zeros(res * res, bool)
	used[where] = True
	iy, ix = distance_transform_edt(~used.reshape(res, res), return_distances=False, return_indices=True)

	def plate(x):
		full = np.zeros((res * res,) + x.shape[1:])
		full[where] = x
		return full.reshape((res, res) + x.shape[1:])[iy, ix]
	color = plate(col)
	color = np.clip(color + .45 * (color - gaussian_filter(color, (.9, .9, 0))), 0, 1)

	# relevo: a normal da malha detalhada no plano da baixa + o da pintura
	e1, e2 = lp[lf[:, 1]] - lp[lf[:, 0]], lp[lf[:, 2]] - lp[lf[:, 0]]
	d1, d2 = tuv[:, 1] - tuv[:, 0], tuv[:, 2] - tuv[:, 0]
	det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]
	det = np.where(np.abs(det) < 1e-12, 1e-12, det)[:, None]
	tan = ((e1 * d2[:, 1:] - e2 * d1[:, 1:]) / det)[t]       # +u (coluna)
	bit = (-(e2 * d1[:, :1] - e1 * d2[:, :1]) / det)[t]      # para cima na imagem
	tan -= low_n * (tan * low_n).sum(1)[:, None]
	tan /= np.maximum(np.linalg.norm(tan, axis=1), 1e-9)[:, None]
	bit -= low_n * (bit * low_n).sum(1)[:, None] + tan * (bit * tan).sum(1)[:, None]
	bit /= np.maximum(np.linalg.norm(bit, axis=1), 1e-9)[:, None]
	nx, ny = (high_n * tan).sum(1), (high_n * bit).sum(1)
	nz = np.clip((high_n * low_n).sum(1), .35, 1)
	gy, gx = np.gradient(plate(height) / px)
	inner = distance_transform_edt(used.reshape(res, res)) > 1.5
	nrm = np.stack([plate(np.clip(nx / nz, -1.2, 1.2)) - gx * inner * .9, plate(np.clip(ny / nz, -1.2, 1.2)) + gy * inner * .9, np.ones((res, res))], -1)
	half = max(512, res // 2)
	shrink = lambda a: a.reshape(half, res // half, half, res // half, -1).mean((1, 3))
	nrm = shrink(nrm)
	nrm = nrm / np.linalg.norm(nrm, axis=-1, keepdims=True) * .5 + .5
	spec = shrink(plate(gloss)[..., None])[..., 0]
	layers = [spec] * 3
	if th.get("keep"):
		layers.append(1 - np.clip(gaussian_filter(shrink(plate(glow_of(old))[..., None])[..., 0], .8), 0, 1))

	folder = os.path.join(out, "art", "textures", "skins", "props", job["group"])
	os.makedirs(folder, exist_ok=True)
	save = lambda a, end: Image.fromarray((a * 255 + .5).astype(np.uint8)).save(os.path.join(folder, name + end), optimize=True)
	save(color, ".png")
	save(nrm, "_norm.png")
	save(np.stack(layers, -1) if len(layers) > 3 else spec, "_spec.png")
	# chapas finas ganham verso (mesmos texels)
	back = dae_faces.repair(lp[lf], hidden=False)[2]
	lf, ln, tuv = np.concatenate([lf, lf[back][:, ::-1]]), np.concatenate([ln, -ln[back][:, ::-1]]), np.concatenate([tuv, tuv[back][:, ::-1]])
	mod, am.MOD = am.MOD, out
	am.write_dae(name, lp, lf, ln, np.stack([tuv[..., 0], 1 - tuv[..., 1]], -1), (), job["group"], MARK)
	am.MOD = mod
	print("%s: %d -> %d triângulos, %.1f px/m" % (name, before, len(lf), 1 / px), flush=True)


def main():
	args = sys.argv[1:]
	out = am.MOD
	if "--out" in args:                       # ensaio: grava em outra pasta
		i = args.index("--out")
		out = args[i + 1]
		del args[i:i + 2]
	table = jobs()
	for name in args or table:
		build(name, table[name], out)


if __name__ == "__main__":
	main()
