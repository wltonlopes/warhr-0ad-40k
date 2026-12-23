#!/usr/bin/env python3
"""Oclusão ambiente de uma malha .dae (veículo/prédio de malha fixa), sem o
Cycles: para cada canto de triângulo, RAYS raios no hemisfério da normal
contra a própria malha (e o chão em z = 0, se ground) até `distance` metros;
a fração livre vira o tom, pintado no segundo UV (TEXCOORD set 1) do .dae.

O tools/models/tripo_structures.py usa isto no Blender 2.80, cujo bake de AO
sai quase uniforme. Também roda sozinho (python com numpy e PIL):
  python3 tools/models/mesh_ao.py <malha.dae> <ao.png> [tamanho] [--no-ground]
"""
import sys
import xml.etree.ElementTree as ET

import numpy as np

RAYS = 96
NS = "{http://www.collada.org/2005/11/COLLADASchema}"


def read_dae(path):
	"""Posições, normais, UV 1 e os índices por canto do único <triangles>."""
	root = ET.parse(path).getroot()
	mesh = root.find(".//%smesh" % NS)
	src = {s.get("id"): np.array(s.find("%sfloat_array" % NS).text.split(), float).reshape(
		-1, int(s.find(".//%saccessor" % NS).get("stride"))) for s in mesh.findall("%ssource" % NS)}
	verts = mesh.find("%svertices" % NS)
	vpos = verts.find("%sinput[@semantic='POSITION']" % NS).get("source")[1:]
	tri = mesh.find("%striangles" % NS)
	inputs = tri.findall("%sinput" % NS)
	stride = max(int(i.get("offset")) for i in inputs) + 1
	p = np.array(tri.find("%sp" % NS).text.split(), int).reshape(-1, 3, stride)
	out = {}
	for i in inputs:
		sem, off, s = i.get("semantic"), int(i.get("offset")), i.get("source")[1:]
		if sem == "VERTEX":
			out["pos"] = src[vpos][p[:, :, off]]
		elif sem == "NORMAL":
			out["nor"] = src[s][p[:, :, off]]
		elif sem == "TEXCOORD":
			out["uv" + i.get("set", "0")] = src[s][p[:, :, off]][:, :, :2]
	return out


def hemisphere(n):
	"""Direções quase uniformes (espiral de Fibonacci) no hemisfério +z."""
	i = np.arange(n) + 0.5
	z = 1 - i / n
	r = np.sqrt(1 - z * z)
	a = i * np.pi * (3 - np.sqrt(5))
	return np.stack((r * np.cos(a), r * np.sin(a), z), 1)


def corner_ao(pos, nor, distance, ground=True, rays=RAYS):
	"""Fração de raios livres por canto (n_tris, 3). Dentro do Blender usa a
	BVH em C do mathutils (minutos viram segundos); fora dele, numpy puro."""
	try:
		from mathutils.bvhtree import BVHTree  # noqa: F401
	except ImportError:
		return corner_ao_numpy(pos, nor, distance, ground, rays)
	return corner_ao_bvh(pos, nor, distance, ground, rays)


def corner_ao_bvh(pos, nor, distance, ground=True, rays=RAYS):
	"""Mesmos raios do corner_ao_numpy, contra uma BVH (mathutils.bvhtree, os
	dois lados das faces contam, como o det absoluto do Möller-Trumbore), e
	cada canto repetido (mesma posição e normal em triângulos vizinhos) uma vez só."""
	from mathutils import Vector
	from mathutils.bvhtree import BVHTree
	T = len(pos)
	tree = BVHTree.FromPolygons([tuple(v) for v in pos.reshape(-1, 3)], [(3 * t, 3 * t + 1, 3 * t + 2) for t in range(T)], all_triangles=True)
	org = pos.reshape(-1, 3)
	n = nor.reshape(-1, 3)
	n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
	key = np.round(np.hstack((org / max(distance * 1e-4, 1e-6), n * 1e3))).astype(np.int64)
	uniq, back = np.unique(key, axis=0, return_index=False, return_inverse=True)
	back = back.ravel()
	first = np.zeros(len(uniq), np.int64)
	first[back[::-1]] = np.arange(len(back))[::-1]
	H = hemisphere(rays)
	eps = distance * 1e-3
	free_u = np.zeros(len(uniq))
	for k, c in enumerate(first):
		z = n[c]
		t = np.array((1.0, 0, 0)) if abs(z[0]) < 0.9 else np.array((0, 1.0, 0))
		x = np.cross(t, z); x /= np.linalg.norm(x); y = np.cross(z, x)
		ang = (c * 2.399963) % (2 * np.pi)
		x, y = x * np.cos(ang) + y * np.sin(ang), -x * np.sin(ang) + y * np.cos(ang)
		d = H[:, :1] * x + H[:, 1:2] * y + H[:, 2:] * z
		o = org[c] + z * eps
		ov = Vector(o)
		blocked = 0
		for r in range(rays):
			dr = d[r]
			if ground and dr[2] < -1e-6 and 0 < -o[2] / dr[2] < distance:
				blocked += 1
				continue
			dv = Vector(dr)
			# a BVH devolve só o acerto mais perto: um acerto rente (a própria
			# face, abaixo de eps) não conta, e o raio segue dali em diante
			start, left, travelled = ov, distance, 0.0
			for _ in range(4):
				hit = tree.ray_cast(start, dv, left)
				if hit[0] is None:
					break
				if travelled + hit[3] > eps:
					blocked += 1
					break
				step = hit[3] + eps
				start, left, travelled = start + dv * step, left - step, travelled + step
		free_u[k] = 1 - blocked / rays
	return free_u[back].reshape(-1, 3)


def corner_ao_numpy(pos, nor, distance, ground=True, rays=RAYS):
	"""Fração de raios livres por canto (n_tris, 3), em numpy (sem o Blender)."""
	tris = pos  # (T, 3, 3)
	v0, e1, e2 = tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
	org = pos.reshape(-1, 3)
	n = nor.reshape(-1, 3)
	n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
	H = hemisphere(rays)
	free = np.zeros(len(org))
	eps = distance * 1e-3
	for c in range(len(org)):
		# Base ortonormal da normal do canto, com um giro por canto (menos padrão).
		z = n[c]
		t = np.array((1.0, 0, 0)) if abs(z[0]) < 0.9 else np.array((0, 1.0, 0))
		x = np.cross(t, z); x /= np.linalg.norm(x); y = np.cross(z, x)
		ang = (c * 2.399963) % (2 * np.pi)
		x, y = x * np.cos(ang) + y * np.sin(ang), -x * np.sin(ang) + y * np.cos(ang)
		d = H[:, :1] * x + H[:, 1:2] * y + H[:, 2:] * z  # (R, 3)
		o = org[c] + z * eps
		# Möller-Trumbore, raios x triângulos.
		pv = np.cross(d[:, None, :], e2[None])                  # (R, T, 3)
		det = np.einsum("tk,rtk->rt", e1, pv)
		ok = np.abs(det) > 1e-12
		inv = np.where(ok, 1.0 / np.where(ok, det, 1), 0)
		tv = o - v0                                             # (T, 3)
		u = np.einsum("tk,rtk->rt", tv, pv) * inv
		qv = np.cross(tv, e1)                                   # (T, 3)
		v = np.einsum("rk,tk->rt", d, qv) * inv
		dist = np.einsum("tk,tk->t", e2, qv)[None] * inv
		hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (dist > eps) & (dist < distance)
		blocked = hit.any(1)
		if ground:
			# Chão: o raio que desce e chega a z = 0 dentro da distância.
			down = d[:, 2] < -1e-6
			tz = np.where(down, -o[2] / np.where(down, d[:, 2], -1), np.inf)
			blocked |= down & (tz > 0) & (tz < distance)
		free[c] = 1 - blocked.mean()
	return free.reshape(-1, 3)


def raster(uv1, ao, size):
	"""Pinta os triângulos no UV 1 com o AO interpolado; borda dilatada."""
	img = np.zeros((size, size)); wsum = np.zeros((size, size))
	P = uv1 * size  # (T, 3, 2); y do UV para cima
	for t in range(len(P)):
		a, b, c = P[t]
		x0, y0 = np.floor(np.minimum(np.minimum(a, b), c)).astype(int) - 1
		x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 1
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
		m = (l1 >= -0.02) & (l2 >= -0.02) & (l3 >= -0.02)
		val = l1 * ao[t, 0] + l2 * ao[t, 1] + l3 * ao[t, 2]
		img[y0:y1 + 1, x0:x1 + 1][m] += val[m]
		wsum[y0:y1 + 1, x0:x1 + 1][m] += 1
	filled = wsum > 0
	img = np.where(filled, img / np.maximum(wsum, 1), 0)
	# Dilata a borda das ilhas (o filtro da textura não puxa preto).
	for _ in range(8):
		acc = np.zeros_like(img); cnt = np.zeros_like(img)
		for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
			acc += np.roll(np.roll(np.where(filled, img, 0), dy, 0), dx, 1)
			cnt += np.roll(np.roll(filled.astype(float), dy, 0), dx, 1)
		grow = ~filled & (cnt > 0)
		img = np.where(grow, acc / np.maximum(cnt, 1), img)
		filled |= grow
	img[~filled] = 1.0
	return img  # linha 0 = v 0 (embaixo)


def bake(dae, size_px, distance, ground=True):
	"""AO (size_px x size_px, linha 0 embaixo) já clareado como no tripo_structures."""
	m = read_dae(dae)
	ao = corner_ao(m["pos"], m["nor"], distance, ground)
	img = raster(m["uv1"], ao, size_px)
	return np.clip(0.18 + 0.82 * img, 0, 1)


if __name__ == "__main__":
	from PIL import Image
	args = [a for a in sys.argv[1:] if not a.startswith("--")]
	size = int(args[2]) if len(args) > 2 else 1024
	pos = read_dae(args[0])["pos"].reshape(-1, 3)
	extent = (pos.max(0) - pos.min(0)).max()
	a = bake(args[0], size, max(2.5, extent * 0.12), "--no-ground" not in sys.argv)
	Image.fromarray((a[::-1] * 255 + 0.5).astype(np.uint8)).convert("RGB").save(args[1])
