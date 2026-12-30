"""Faces perdidas do cenário: o jogo só desenha a frente das faces, e uma face
com a normal para dentro some (o prédio fica com buracos).

A pergunta é a do jogo: de que lado cada face é VISTA? A malha é desenhada de
VIEWS câmeras acima do chão, sem descartar o verso, e então:
  - vista só pelo verso: a face é virada;
  - vista pelos dois lados (chapa fina, caixa aberta): ganha um verso;
  - nunca vista (miolo escondido, fundo no chão): sai, é triângulo à toa.
Mesma regra de tools/models/fix_faces.py, mas em numpy puro e rápida.

Serve de biblioteca (scenery_refine.py) e conserta .dae no lugar, com o mesmo
UV e a mesma textura:
  python3 tools/dow/dae_faces.py <malha.dae relativa a art/meshes> [...]
"""
import os
import re
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")   # várias peças em paralelo
import numpy as np

import ascension_models as am

SIZE = 360
VIEWS = [(az + el, el) for el in (12, 30, 50, 70) for az in range(0, 360, 30)] + [(0, 89)]
MIN_PIXELS = 3


def pixels(xy):
	"""(triângulo, x, y) dos pixels dentro de cada triângulo 2D, linha a linha."""
	xy = xy.astype(np.float32)
	y0, y1 = np.ceil(xy[..., 1].min(1)).astype(np.int32), np.floor(xy[..., 1].max(1)).astype(np.int32)
	n = np.maximum(y1 - y0 + 1, 0)
	t = np.repeat(np.arange(len(xy), dtype=np.int32), n)
	y = y0[t] + (np.arange(len(t), dtype=np.int32) - np.repeat((np.cumsum(n) - n).astype(np.int32), n))
	left, right = np.full(len(t), np.inf, np.float32), np.full(len(t), -np.inf, np.float32)
	for i in range(3):
		p, q = xy[:, i], xy[:, (i + 1) % 3]
		dy = q[:, 1] - p[:, 1]
		slope = np.where(dy == 0, 0, (q[:, 0] - p[:, 0]) / np.where(dy == 0, 1, dy))
		x = (p[:, 0] - slope * p[:, 1])[t] + slope[t] * y
		on = (dy != 0)[t] & (np.minimum(p[:, 1], q[:, 1])[t] <= y) & (y <= np.maximum(p[:, 1], q[:, 1])[t])
		left, right = np.where(on, np.minimum(left, x), left), np.where(on, np.maximum(right, x), right)
	full = np.isfinite(left)
	t, y, a = t[full], y[full], np.ceil(left[full] - 1e-3).astype(np.int32)
	n = np.maximum(np.floor(right[full] + 1e-3).astype(np.int32) - a + 1, 0)
	x = np.repeat(a, n) + (np.arange(n.sum(), dtype=np.int32) - np.repeat((np.cumsum(n) - n).astype(np.int32), n))
	return np.repeat(t, n), x, np.repeat(y, n)


def depth_map(xy, z, size, ids=False):
	"""Mapa (size x size) do maior z por pixel e, com ids, de qual triângulo."""
	e0, e1 = xy[:, 1] - xy[:, 0], xy[:, 2] - xy[:, 0]
	den = e0[:, 0] * e1[:, 1] - e0[:, 1] * e1[:, 0]
	good = np.flatnonzero(np.abs(den) > 1e-6)
	t, x, y = pixels(xy[good])
	inside = (x >= 0) & (x < size) & (y >= 0) & (y < size)
	t, x, y = good[t[inside]], x[inside], y[inside]
	den = np.where(np.abs(den) > 1e-6, den, 1)
	d1, d2 = z[:, 1] - z[:, 0], z[:, 2] - z[:, 0]
	gx, gy = (d1 * e1[:, 1] - d2 * e0[:, 1]) / den, (d2 * e0[:, 0] - d1 * e1[:, 0]) / den
	c = z[:, 0] - gx * xy[:, 0, 0] - gy * xy[:, 0, 1]
	depth = gx.astype(np.float32)[t] * x + gy.astype(np.float32)[t] * y + c.astype(np.float32)[t]
	pix = y * size + x
	zb = np.full(size * size, -np.inf, np.float32)
	np.maximum.at(zb, pix, depth)
	if not ids:
		return zb.reshape(size, size)
	who = np.full(size * size, -1)
	near = depth >= zb[pix]
	who[pix[near]] = t[near]
	return who


def raster(T, fwd, size=SIZE):
	"""Triângulo visível em cada pixel (-1 = fundo), câmera ortográfica."""
	right = np.cross(fwd, [0.0, 0.0, 1.0])
	right /= np.linalg.norm(right)
	up = np.cross(right, fwd)
	xy = np.stack([T @ right, T @ up], -1)
	xy = (xy - xy.reshape(-1, 2).min(0)) / (np.ptp(xy.reshape(-1, 2), axis=0).max() * 1.01) * (size - 1)
	return depth_map(xy, -(T @ fwd), size, True)


def seen(T):
	"""Pixels em que cada triângulo aparece de frente e de verso."""
	n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
	front, back = np.zeros(len(T), int), np.zeros(len(T), int)
	for az, el in VIEWS:
		a, e = np.radians(az), np.radians(el)
		fwd = np.array([np.cos(e) * np.sin(a), np.cos(e) * np.cos(a), -np.sin(e)])
		ids = raster(T, fwd)
		count = np.bincount(ids[ids >= 0], minlength=len(T))
		facing = n @ fwd < 0
		front += np.where(facing, count, 0)
		back += np.where(facing, 0, count)
	return front, back


def repair(T, hidden=True):
	"""(índices dos triângulos que ficam, viradas, com verso) para a malha T."""
	front, back = seen(T)
	flip = (back >= MIN_PIXELS) & (front < MIN_PIXELS)
	# uns poucos pixels de verso são frestas entre triângulos, não um lado visível
	both = (back >= MIN_PIXELS) & (front >= MIN_PIXELS) & ((back > .03 * front) | (back > 20))
	return (front + back > 0) if hidden else np.ones(len(T), bool), flip, both


def single(T):
	"""Um de cada par de triângulos colados (frente e verso já feitos antes)."""
	V = np.round(T, 3)
	V = np.take_along_axis(V, np.lexsort(V.transpose(2, 0, 1), axis=1)[..., None], 1).reshape(len(T), -1)
	return np.sort(np.unique(V, axis=0, return_index=True)[1])


def weld(p, f):
	_, first, inv = np.unique(np.round(p, 4), axis=0, return_index=True, return_inverse=True)
	return p[first], inv.reshape(-1)[f]


def fix_file(mesh):
	"""Conserta um .dae no lugar; mantém UV (todos os conjuntos), textura e pontos."""
	path = os.path.join(am.MOD, "art", "meshes", mesh)
	text = open(path, encoding="utf-8").read()
	tri = re.search(r'(<triangles[^>]*count=")(\d+)("[^>]*>)(.*?)<p>([^<]*)</p>', text, re.S)
	inputs = {(m[0], m[2]): int(m[1]) for m in (
		(re.search(r'semantic="(\w+)"', i)[1], re.search(r'offset="(\d+)"', i)[1], re.search(r'source="#([^"]+)"', i)[1]) for i in re.findall(r"<input[^>]*>", tri[4]))}
	wide = max(inputs.values()) + 1
	idx = np.array(tri[5].split(), int).reshape(-1, 3, wide)

	def floats(sid):
		m = re.search(r'<source id="%s"[^>]*>\s*<float_array[^>]*>([^<]*)</float_array>' % re.escape(sid), text)
		return np.array(m[1].split(), float)
	(vertex, vo), = [(s, o) for (kind, s), o in inputs.items() if kind == "VERTEX"]
	(normal, no), = [(s, o) for (kind, s), o in inputs.items() if kind == "NORMAL"]
	pid = re.search(r'<vertices id="%s">.*?source="#([^"]+)"' % re.escape(vertex), text, re.S)[1]
	p = floats(pid).reshape(-1, 3)
	good = np.linalg.norm(np.cross(p[idx[:, 1, vo]] - p[idx[:, 0, vo]], p[idx[:, 2, vo]] - p[idx[:, 0, vo]]), axis=1) > 1e-7
	idx = idx[good]
	idx = idx[single(p[idx[:, :, vo]])]
	keep, flip, both = repair(p[idx[:, :, vo]])
	idx[flip] = idx[flip][:, ::-1]
	idx, both = idx[keep], both[keep]
	wp, wf = weld(p, idx[:, :, vo])
	nor = am.corner_normals(wp, wf)
	twin = idx[both][:, ::-1]
	idx, nor = np.concatenate([idx, twin]), np.concatenate([nor, -nor[both][:, ::-1]])
	nn, ni = np.unique(np.round(nor.reshape(-1, 3), 3), axis=0, return_inverse=True)
	idx[:, :, no] = ni.reshape(-1, 3)
	text = text[:tri.start()] + "%s%d%s%s<p>%s</p>" % (tri[1], len(idx), tri[3], tri[4], " ".join(map(str, idx.ravel()))) + text[tri.end():]
	m = re.search(r'<source id="%s"[^>]*>.*?</source>' % re.escape(normal), text, re.S)
	block = re.sub(r'(<float_array[^>]*count=")\d+("[^>]*>)[^<]*', lambda k: k[1] + str(nn.size) + k[2] + " ".join("%.4g" % v for v in nn.ravel()), m[0])
	block = re.sub(r'(<accessor[^>]*count=")\d+', lambda k: k[1] + str(len(nn)), block)
	text = text[:m.start()] + block + text[m.end():]
	open(path, "w", encoding="utf-8").write(text)
	print("%s: %d -> %d triângulos (%d viradas, %d ganharam verso, %d escondidas fora)" % (
		mesh, int(tri[2]), len(idx), flip.sum(), both.sum(), (~keep).sum()), flush=True)


if __name__ == "__main__":
	for mesh in sys.argv[1:]:
		fix_file(mesh)
