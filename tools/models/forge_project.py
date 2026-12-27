#!/usr/bin/env python3
"""Pinta os prédios do Adeptus Mechanicus com as pranchas do usuário.

Cada prancha (mechanico_01.png, mecanico_02.png, mecanico_03.png,
mcanico_04.png) tem, por prédio, as vistas ortográficas de frente, dos dois
lados, de trás e de cima. Aqui cada texel do modelo (já em low poly, de
tools/models/forge_structures.py) recebe a cor da vista que o enxerga de
frente: estandartes, janelas, canos e emblemas caem no lugar do desenho. O que
nenhuma vista alcança recebe a cor média dos vizinhos no prédio. O ajuste de
escala e posição de cada vista é achado comparando com a cor do modelo
original (a textura anterior, no Git, commit ORIGINAL).

Uso (na pasta do mod; numpy e Pillow):
  python3 tools/models/forge_project.py <pasta das pranchas> [prédio ...]
"""
import io
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mesh_ao  # noqa: E402

MOD = os.path.normpath(os.path.join(HERE, "..", ".."))
ORIGINAL = "3f1abfe5"
SIDE = {"noosphere_relay": 1024, "cognis_defence_platform": 1024, "cognis_defence_platform_gun": 1024}
SHEETS = {
	"mechanico_01": ("dominus_forge_temple", "skitarii_war_foundry", "cult_mechanicus_sanctum"),
	"mecanico_02": ("forge_manufactorum", "cybernetica_control_nexus", "mechanicus_armoury"),
	"mecanico_03": ("archaeotech_archive", "mars_plasma_generator", "thermic_plasma_reactor"),
	"mcanico_04": ("noosphere_relay", "cognis_defence_platform", "void_shield_generator"),
}
BANDS = ((0, 244), (244, 461), (461, 724))
LABEL = 250          # à esquerda fica o nome do prédio
# vista: (direção para o observador, eixo para a direita da imagem, eixo para cima)
X, Y, Z = np.eye(3)
VIEWS = {"front": (-Y, X, Z), "back": (Y, -X, Z), "px": (X, Y, Z), "nx": (-X, -Y, Z), "top": (Z, X, Y)}


def runs(a, gap, least=40):
	out = []
	for i in np.where(a)[0]:
		if out and i - out[-1][1] <= gap:
			out[-1][1] = i
		else:
			out.append([i, i])
	return [(int(p), int(q) + 1) for p, q in out if q - p > least]


def cut_sheet(path):
	"""Por linha da prancha: [frente, lado, lado, trás, cima], recortes justos."""
	im = np.asarray(Image.open(path).convert("RGB"))
	ink = im.max(2) > 24
	ink[:, :LABEL] = False
	rows = []
	for y0, y1 in BANDS:
		cols = runs(ink[y0:y1].sum(0) > 1, 4)
		if len(cols) != 5:
			sys.exit("%s: %d vistas na linha %d" % (path, len(cols), y0))
		views = []
		for x0, x1 in cols:
			part = ink[y0:y1, x0:x1]
			ys = np.where(part.sum(1) > 0)[0]
			views.append(im[y0 + ys[0]:y0 + ys[-1] + 1, x0:x1])
		rows.append(views)
	return rows


def load_mesh(path, offset=(0, 0, 0)):
	m = mesh_ao.read_dae(path)
	pos = m["pos"] + np.array(offset)
	uv = m.get("uv0", m.get("uv1"))
	return pos, uv


def raster(tri2d, width, height, attrs, depth=None):
	"""Triângulos em pixels (T, 3, 2): gera (ys, xs, atributos interpolados)."""
	for t in range(len(tri2d)):
		a, b, c = tri2d[t]
		x0, y0 = np.maximum(np.floor(tri2d[t].min(0)).astype(int) - 1, 0)
		x1 = min(int(np.ceil(tri2d[t][:, 0].max())) + 1, width - 1)
		y1 = min(int(np.ceil(tri2d[t][:, 1].max())) + 1, height - 1)
		den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
		if abs(den) < 1e-9 or x1 < x0 or y1 < y0:
			continue
		xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
		l1 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / den
		l2 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / den
		l3 = 1 - l1 - l2
		m = (l1 >= -0.03) & (l2 >= -0.03) & (l3 >= -0.03)
		if m.any():
			w = np.stack((l1[m], l2[m], l3[m]), 1)
			yield t, (ys[m] - 0.5).astype(int), (xs[m] - 0.5).astype(int), w


class View:
	def __init__(self, name, img, pos, up_axis=None, right_axis=None):
		self.name = name
		self.d, self.r, self.u = VIEWS[name]
		if right_axis is not None:
			self.r, self.u = right_axis, up_axis
		self.img = img.astype(np.float32) / 255
		pts = pos.reshape(-1, 3)
		h, w = img.shape[:2]
		ru, uu = pts @ self.r, pts @ self.u
		self.scale = w / (ru.max() - ru.min())
		self.r0 = (ru.max() + ru.min()) / 2
		if name == "top":
			self.u0, self.cy = (uu.max() + uu.min()) / 2, h / 2
		else:
			self.u0, self.cy = uu.min(), float(h)
		self.cx = w / 2
		self.k = 1.0

	def project(self, p):
		s = self.scale * self.k
		return np.stack((self.cx + (p @ self.r - self.r0) * s, self.cy - (p @ self.u - self.u0) * s), -1)


def render(view, pos, uv, tex, res=1.0):
	"""Vista ortográfica do modelo com a textura dele, na grade da imagem de
	referência (vezes res): (cor, profundidade)."""
	h, w = view.img.shape[:2]
	H, W = int(h * res), int(w * res)
	col = np.zeros((H, W, 3), np.float32)
	zb = np.full((H, W), -1e9, np.float32)
	p2 = view.project(pos.reshape(-1, 3)).reshape(-1, 3, 2) * res
	dep = (pos.reshape(-1, 3) @ view.d).reshape(-1, 3)
	th, tw = tex.shape[:2]
	for t, ys, xs, wts in raster(p2, W, H, None):
		z = wts @ dep[t]
		near = z > zb[ys, xs]
		if not near.any():
			continue
		ys, xs, wts, z = ys[near], xs[near], wts[near], z[near]
		zb[ys, xs] = z
		if uv is not None:
			q = wts @ uv[t]
			col[ys, xs] = tex[np.clip(((1 - q[:, 1]) * th).astype(int), 0, th - 1), np.clip((q[:, 0] * tw).astype(int), 0, tw - 1)]
	return col, zb


def score(view, col, zb):
	"""Correlação entre a referência e a vista do modelo original."""
	ref = view.img @ (0.299, 0.587, 0.114)
	mine = col @ (0.299, 0.587, 0.114)
	a = np.where(ref > 0.09, ref, 0) + 0.5 * np.maximum(view.img[..., 0] - view.img[..., 2], 0)
	b = np.where(zb > -1e8, mine, 0) + 0.5 * np.maximum(col[..., 0] - col[..., 2], 0)
	a, b = a - a.mean(), b - b.mean()
	return float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum() + 1e-9))


def align(view, pos, uv, tex):
	best = (-9, 1.0, 0, 0)
	base = (view.cx, view.cy)
	for k in (0.93, 0.96, 0.98, 1.0, 1.02, 1.04, 1.07):
		view.k = k
		col, zb = render(view, pos, uv, tex)
		for dx in range(-10, 11, 2):
			for dy in range(-10, 11, 2):
				c = np.roll(np.roll(col, dy, 0), dx, 1)
				z = np.roll(np.roll(zb, dy, 0), dx, 1)
				s = score(view, c, z)
				if s > best[0]:
					best = (s, k, dx, dy)
	s, view.k, dx, dy = best
	view.cx, view.cy = base[0] + dx, base[1] + dy
	return s


def cached_views(path, imgs, pos, uv, tex):
	"""Alinhamento guardado em FORGE_CACHE, se definido."""
	if path and os.path.exists(path):
		out = []
		for c in json.load(open(path)):
			img = imgs[c["i"]][:, ::-1] if c["flip"] else imgs[c["i"]]
			v = View(c["name"], img, pos, up_axis=np.array(c["u"]), right_axis=np.array(c["r"]))
			v.k, v.cx, v.cy = c["k"], c["cx"], c["cy"]
			out.append(v)
		return out
	views = best_views(imgs, pos, uv, tex)
	if path:
		json.dump([dict(name=v.name, i=v.i, flip=v.flip, k=v.k, cx=v.cx, cy=v.cy, r=list(v.r), u=list(v.u)) for v in views], open(path, "w"))
	return views


def best_views(imgs, pos, uv, tex):
	"""Alinha as cinco vistas; decide qual lado é qual e o giro da de cima."""
	def make(name, i, flip=False, **kw):
		v = View(name, imgs[i][:, ::-1] if flip else imgs[i], pos, **kw)
		v.i, v.flip = i, flip
		return v
	out = [make("front", 0), make("back", 3)]
	for v in out:
		align(v, pos, uv, tex)
	sides = []
	for order in ((1, 2), (2, 1)):
		for flip in (False, True):
			vs = [make(n, i, flip) for n, i in zip(("px", "nx"), order)]
			sides.append((sum(align(v, pos, uv, tex) for v in vs), vs))
	out += max(sides, key=lambda s: s[0])[1]
	tops = []
	for r, u in ((X, Y), (-X, -Y), (Y, -X), (-Y, X)):
		v = make("top", 4, up_axis=u, right_axis=r)
		tops.append((align(v, pos, uv, tex), v))
	out.append(max(tops, key=lambda s: s[0])[1])
	return out


def background(img):
	"""O preto ligado à borda do recorte (o preto de dentro do desenho fica)."""
	dark = img.max(2) < 0.085
	bg = np.zeros_like(dark)
	bg[0], bg[-1], bg[:, 0], bg[:, -1] = dark[0], dark[-1], dark[:, 0], dark[:, -1]
	while True:
		g = bg.copy()
		g[1:] |= bg[:-1]
		g[:-1] |= bg[1:]
		g[:, 1:] |= bg[:, :-1]
		g[:, :-1] |= bg[:, 1:]
		g &= dark
		if g.sum() == bg.sum():
			return bg
		bg = g


def sharpen(view, factor=4):
	"""Referência ampliada e realçada, para a amostragem. As cores do contorno
	são estendidas sobre o fundo, para o modelo que passa um pouco do desenho."""
	fg = ~background(view.img)
	pad = 14
	wide = np.pad(view.img, ((pad, pad), (pad, pad), (0, 0)))
	fg = np.pad(fg, pad)
	view.fg = fg
	wide = dilate(wide, fg, rounds=pad)
	grown = fg.copy()
	for _ in range(pad):
		g = grown.copy()
		g[1:] |= grown[:-1]
		g[:-1] |= grown[1:]
		g[:, 1:] |= grown[:, :-1]
		g[:, :-1] |= grown[:, 1:]
		grown = g
	view.grown, view.pad = grown, pad
	im = Image.fromarray((np.clip(wide, 0, 1) * 255).astype(np.uint8))
	im = im.resize((im.width * factor, im.height * factor), Image.LANCZOS)
	im = im.filter(ImageFilter.UnsharpMask(radius=3, percent=90, threshold=2))
	view.big, view.factor = np.asarray(im).astype(np.float32) / 255, factor


def sample(view, p2):
	"""(cor, confiança): 1 dentro do desenho, pouca na margem estendida."""
	img = view.big
	h, w = img.shape[:2]
	q = p2 + view.pad
	x = np.clip(q[:, 0] * view.factor - 0.5, 0, w - 1.001)
	y = np.clip(q[:, 1] * view.factor - 0.5, 0, h - 1.001)
	i, j = x.astype(int), y.astype(int)
	fx, fy = (x - i)[:, None], (y - j)[:, None]
	c = (img[j, i] * (1 - fx) * (1 - fy) + img[j, i + 1] * fx * (1 - fy) + img[j + 1, i] * (1 - fx) * fy + img[j + 1, i + 1] * fx * fy)
	gh, gw = view.fg.shape
	gx, gy = np.clip(q[:, 0].astype(int), 0, gw - 1), np.clip(q[:, 1].astype(int), 0, gh - 1)
	inside = (q[:, 0] >= 0) & (q[:, 0] < gw) & (q[:, 1] >= 0) & (q[:, 1] < gh)
	return c, inside * np.where(view.fg[gy, gx], 1.0, np.where(view.grown[gy, gx], 0.04, 0.0))


def texels(pos, uv, side):
	P = np.zeros((side, side, 3), np.float32)
	N = np.zeros((side, side, 3), np.float32)
	mask = np.zeros((side, side), bool)
	T = np.zeros((side, side), np.int32)
	n = np.cross(pos[:, 1] - pos[:, 0], pos[:, 2] - pos[:, 0])
	n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
	t2 = np.stack((uv[..., 0] * side, (1 - uv[..., 1]) * side), -1)
	for t, ys, xs, w in raster(t2, side, side, None):
		P[ys, xs] = w @ pos[t]
		N[ys, xs] = n[t]
		mask[ys, xs] = True
		T[ys, xs] = t
	return P, N, mask, T


def hashed(a):
	a = a.astype(np.int64)
	h = (a[:, 0] * 73856093) ^ (a[:, 1] * 19349663) ^ (a[:, 2] * 83492791)
	return ((h ^ (h >> 13)) * 1274126177 % 1000003) / 1000003


def noise(p, cell):
	q = p / cell
	base = np.floor(q)
	f = q - base
	f = f * f * (3 - 2 * f)
	out = 0
	for c in np.ndindex(2, 2, 2):
		c = np.array(c)
		out = out + hashed(base + c) * np.prod(np.where(c, f, 1 - f), axis=1)
	return out


def plates(p, n, red, colors):
	"""Painel limpo para o que a prancha não mostra: placas com junta, filete
	claro e rebites, em ferro ou vermelho (cores tiradas da prancha)."""
	axis = np.abs(n).argmax(1)
	u = np.where(axis == 0, p[:, 1], p[:, 0])
	v = np.where(axis == 2, p[:, 1], p[:, 2])
	W, H = 1.7, 1.2
	row = np.floor(v / H)
	u = u + (row % 2) * W / 2
	du = np.minimum(u % W, W - u % W)
	dv = np.minimum(v % H, H - v % H)
	edge = np.minimum(du, dv)
	tone = 0.88 + 0.24 * hashed(np.stack((np.floor(u / W), row, axis), 1))
	tone *= 0.86 + 0.28 * noise(p, 0.45) + 0.1 * (noise(p, 0.12) - 0.5)
	col = np.where(red[:, None], colors[1], colors[0]) * tone[:, None]
	col[edge < 0.05] *= 0.4
	col[(edge >= 0.05) & (edge < 0.1)] *= 1.3
	rivet = (np.abs(du - 0.2) < 0.055) & (np.abs(dv - 0.2) < 0.055)
	col[rivet] = col[rivet] * 0.5 + np.array((0.45, 0.34, 0.18))
	return col


def palette(views):
	"""Cores medianas do ferro e do vermelho nas vistas do prédio."""
	px = np.concatenate([v.img[~background(v.img)] for v in views])
	r, g, b = px.T
	lum = px.mean(1)
	red = (r > 1.6 * g) & (r > 0.22) & (r < 0.7)
	iron = (np.abs(r - b) < 0.07) & (lum > 0.14) & (lum < 0.5)
	return np.median(px[iron], 0), np.median(px[red], 0)


def dilate(img, mask, rounds=8):
	mask = mask.copy()
	img = np.where(mask[..., None], img, 0)
	for _ in range(rounds):
		acc = np.zeros_like(img)
		cnt = np.zeros(mask.shape, np.float32)
		for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
			acc += np.roll(np.roll(img, dy, 0), dx, 1)
			cnt += np.roll(np.roll(mask, dy, 0), dx, 1)
		grow = ~mask & (cnt > 0)
		img = np.where(grow[..., None], acc / np.maximum(cnt, 1)[..., None], img)
		mask |= grow
	return img


def paint(name, pos, uv, views, scene):
	"""Textura do modelo (pos, uv); scene: todos os triângulos que escondem.
	Cada texel usa uma vista só (a que o olha mais de frente); o que nenhuma
	mostra de frente vira painel liso."""
	side = SIDE.get(name, 2048)
	P, N, mask, T = texels(pos, uv, side)
	p, n, tri = P[mask], N[mask], T[mask]
	col = np.zeros((len(p), 3), np.float32)
	got = np.zeros(len(p), bool)
	cache = []
	for v in views:
		_, zb = render(v, scene, None, v.img, res=3.0)
		p2 = v.project(p)
		c, sure = sample(v, p2)
		face = n @ v.d
		iy = np.clip((p2[:, 1] * 3).astype(int), 0, zb.shape[0] - 1)
		ix = np.clip((p2[:, 0] * 3).astype(int), 0, zb.shape[1] - 1)
		cache.append((c.astype(np.float32), sure, face, p @ v.d - zb[iy, ix]))
	# visto de frente; depois o fundo de recuos
	for hide, facing, dim in ((-0.6, 0.62, 1.0), (-2.5, 0.7, 0.85)):
		best = np.zeros(len(p))
		for c, sure, face, depth in cache:
			w = face * ((face > facing) & (depth >= hide) & (sure > 0))
			w = np.where(sure >= 1, w, w * 0.8)
			better = ~got & (w > best)
			col[better] = c[better] * dim
			best[better] = w[better]
		got |= best > 0
	# um triângulo quase todo sem desenho fica inteiro liso (nada de retalho)
	count = np.bincount(tri, minlength=len(pos))
	cover = np.bincount(tri, got, len(pos)) / np.maximum(count, 1)
	got &= cover[tri] > 0.4
	# vermelho ou ferro: a cor que a vista mais de frente daria àquele triângulo
	best = np.full(len(p), -9.0)
	guess = np.zeros((len(p), 3), np.float32)
	for c, sure, face, depth in cache:
		w = np.where(sure >= 1, face, -9.0)
		better = w > best
		guess[better] = c[better]
		best[better] = w[better]
	reddish = (guess[:, 0] > 1.5 * guess[:, 1]) & (guess[:, 0] > 0.18)
	share = np.bincount(tri, reddish, len(pos)) / np.maximum(count, 1)
	rest = ~got
	col[rest] = plates(p[rest], n[rest], share[tri][rest] > 0.45, palette(views))
	# a prancha é escura: clareia os meios-tons para o detalhe aparecer no jogo
	col = np.clip(col ** 0.72 * 1.06, 0, 1)
	img = np.zeros((side, side, 3), np.float32)
	img[mask] = col
	print("  %s: %.0f%% das pranchas, o resto painel liso" % (name, 100 * got.mean()))
	return dilate(img, mask)


def save(img, path):
	Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path)


def write_maps(name, img):
	base = os.path.join(MOD, "art/textures/skins/structural/mechanicus", name)
	save(img, base + ".png")
	# o relevo pintado antigo não casa com o desenho: fica o da geometria (normais lisas)
	save(np.broadcast_to(np.array((0.5, 0.5, 1.0)), (64, 64, 3)), base + "_norm.png")
	lum = img @ np.array((0.299, 0.587, 0.114))
	spec = 0.05 + 0.5 * np.clip((lum - 0.22) / 0.55, 0, 1)
	Image.fromarray((spec * 255).astype(np.uint8)).convert("RGB").resize((1024, 1024), Image.LANCZOS).save(base + "_spec.png")


def original(name, tmp, offset=(0, 0, 0)):
	"""Malha e cor do modelo antes da repintura (para alinhar as vistas)."""
	def show(rel):
		return subprocess.run(["git", "-C", MOD, "show", "%s:%s" % (ORIGINAL, rel)], capture_output=True, check=True).stdout
	dae = os.path.join(tmp, name + ".dae")
	with open(dae, "wb") as f:
		f.write(show("art/meshes/structural/mechanicus/%s.dae" % name))
	pos, uv = load_mesh(dae, offset)
	tex = np.asarray(Image.open(io.BytesIO(show("art/textures/skins/structural/mechanicus/%s.png" % name))).convert("RGB")).astype(np.float32) / 255
	return pos, uv, tex


def main():
	refs, only = sys.argv[1], sys.argv[2:]
	report = json.load(open(os.path.join(HERE, "export_report.json"), encoding="utf-8"))
	meshes = os.path.join(MOD, "art/meshes/structural/mechanicus")
	for sheet, names in SHEETS.items():
		if only and not set(only) & set(names):
			continue
		rows = cut_sheet(os.path.join(refs, sheet + ".png"))
		for name, imgs in zip(names, rows):
			if only and name not in only:
				continue
			with tempfile.TemporaryDirectory() as tmp:
				pos, uv = load_mesh(os.path.join(meshes, name + ".dae"))
				opos, ouv, otex = original(name, tmp)
				scene, gun = pos, None
				if name == "cognis_defence_platform":
					# a torre faz parte do desenho: entra nas vistas com a base
					mount = report["mechanicus_%s_gun" % name]["mount"]
					gpos, guv = load_mesh(os.path.join(meshes, name + "_gun.dae"), mount)
					gopos, gouv, gotex = original(name + "_gun", tmp, mount)
					gun = (gpos, guv)
					scene = np.concatenate((pos, gpos))
					# os dois num atlas lado a lado, só para o alinhamento
					h = max(otex.shape[0], gotex.shape[0])
					both = np.zeros((h, otex.shape[1] + gotex.shape[1], 3), np.float32)
					both[h - otex.shape[0]:, :otex.shape[1]] = otex
					both[h - gotex.shape[0]:, otex.shape[1]:] = gotex
					scale = lambda q, t, x0: np.stack(((q[..., 0] * t.shape[1] + x0) / both.shape[1], q[..., 1] * t.shape[0] / h), -1)
					ouv = np.concatenate((scale(ouv, otex, 0), scale(gouv, gotex, otex.shape[1])))
					opos, otex = np.concatenate((opos, gopos)), both
				cache = os.environ.get("FORGE_CACHE")
				views = cached_views(cache and os.path.join(cache, name + ".json"), imgs, opos, ouv, otex)
				for v in views:
					sharpen(v)
				write_maps(name, paint(name, pos, uv, views, scene))
				if gun:
					write_maps(name + "_gun", paint(name + "_gun", gun[0], gun[1], views, scene))


if __name__ == "__main__":
	main()
