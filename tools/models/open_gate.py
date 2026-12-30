#!/usr/bin/env python3
"""Abre o vão do Portal da colmeia (art/meshes/props/hive/hive_gate.dae).

O modelo Tripo3D é maciço: um painel liso tapa o arco na frente e outro atrás,
e as unidades atravessavam uma parede. Aqui os dois painéis saem, a frente
ganha o recorte do arco de trás e o miolo vira um túnel com a pedra do portal.
Rode de novo se tripo_kits.py regravar a malha (numa já aberta não faz nada).

Uso (na pasta do mod):  python3 tools/models/open_gate.py
"""
import os
import xml.etree.ElementTree as ET

import numpy as np

MOD = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DAE = os.path.join(MOD, "art", "meshes", "props", "hive", "hive_gate.dae")
URI = "http://www.collada.org/2005/11/COLLADASchema"
NS = "{%s}" % URI


def panel(tris, sign):
	"""Triângulos do painel: planos, voltados para sign em y e tapando o meio."""
	n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
	n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
	flat = (n[:, 1] * sign > 0.999) & (np.ptp(tris[:, :, 1], axis=1) < 0.05) & (np.abs(tris[:, :, 0]).max(1) < 8.5) & (tris[:, :, 2].max(1) < 16)
	# o plano que cobre o centro do vão ao nível do chão
	seed = [i for i in np.where(flat)[0] if tris[i, :, 2].min() < 0.05 and np.ptp(tris[i, :, 0]) > 10]
	if not seed:
		return np.array([], int)
	return np.where(flat & (np.abs(tris[:, :, 1].mean(1) - tris[seed[0], :, 1].mean()) < 0.05))[0]


def main():
	ET.register_namespace("", URI)
	tree = ET.parse(DAE)
	root = tree.getroot()
	arrays = {}
	for s in root.iter(NS + "source"):
		a = s.find(NS + "float_array")
		if a is not None and "mesh-" in s.get("id"):
			acc = s.find(NS + "technique_common/" + NS + "accessor")
			arrays[s.get("id").rsplit("mesh-", 1)[1]] = [a, acc, np.array(a.text.split(), float).reshape(-1, int(acc.get("stride")))]
	pos, nor = arrays["positions"][2], arrays["normals"][2]
	uvs = [arrays["map-0"][2], arrays["map-1"][2]]
	node = next(root.iter(NS + "triangles"))
	idx = np.array(node.find(NS + "p").text.split(), int).reshape(-1, 3, 3)
	tris = pos[idx[:, :, 0]]
	front, back = panel(tris, -1), panel(tris, 1)
	if not len(front) or not len(back):
		print("vão já aberto")
		return
	yf, yb = tris[front][:, :, 1].mean(), tris[back][:, :, 1].mean()
	fx, fz = tris[front][:, :, 0], tris[front][:, :, 2]
	# contorno do arco: os vértices do painel de trás, da esquerda para a direita
	pts = np.unique(tris[back].reshape(-1, 3)[:, [0, 2]].round(5), axis=0)
	arch = sorted((tuple(p) for p in pts), key=lambda p: -np.arctan2(p[1], p[0]))

	# pedra: o maior triângulo da parede de trás dá a textura; oclusão neutra dele
	area = np.linalg.norm(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), axis=1)
	area[np.concatenate([front, back])] = 0
	area[tris[:, :, 2].min(1) < 1] = 0
	area[np.abs(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])[:, 1]) < 0.9 * area] = 0
	stone = idx[int(area.argmax()), :, 2]
	corner = uvs[0][stone]
	ao = uvs[1][stone].mean(0)

	P, N, U, V, new = [], [], [], [], []

	def stone_uv(a, b):
		"""(a, b) em 0..1 -> dentro do triângulo de pedra."""
		w = np.array([0.1 + 0.4 * a, 0.1 + 0.4 * b])
		return corner[0] * (1 - w.sum()) + corner[1] * w[0] + corner[2] * w[1]

	def tri(points, normal, uv):
		a, b, c = (np.array(p, float) for p in points)
		if np.cross(b - a, c - a) @ np.array(normal) < 0:
			points, uv = [points[0], points[2], points[1]], [uv[0], uv[2], uv[1]]
		row = []
		for p, t in zip(points, uv):
			row.append([len(pos) + len(P), len(nor) + len(N), len(uvs[0]) + len(U)])
			P.append(p); N.append(normal); U.append(t); V.append(ao)
		new.append(row)

	x0, x1, top = fx.min(), fx.max(), fz.max()
	L, R, l0, r0 = (x0, top), (x1, top), (x0, 0.0), (x1, 0.0)
	k = len(arch) // 2
	plate = [(l0, arch[0], arch[1]), (l0, arch[1], L)]
	plate += [(L, arch[i], arch[i + 1]) for i in range(1, k)] + [(L, arch[k], R)]
	plate += [(R, arch[i], arch[i + 1]) for i in range(k, len(arch) - 2)] + [(R, arch[-2], r0), (r0, arch[-2], arch[-1])]
	for t in plate:
		tri([(x, yf, z) for x, z in t], (0, -1, 0), [stone_uv((x - x0) / (x1 - x0), z / top) for x, z in t])
	length = np.concatenate([[0], np.cumsum([np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(arch, arch[1:])])])
	length /= length[-1]
	for i, (a, b) in enumerate(zip(arch, arch[1:])):
		n = np.array([b[1] - a[1], 0, a[0] - b[0]], float)     # para dentro do vão
		n /= np.linalg.norm(n)
		q = [(a[0], yf, a[1]), (b[0], yf, b[1]), (b[0], yb, b[1]), (a[0], yb, a[1])]
		t = [stone_uv(length[i], 0), stone_uv(length[i + 1], 0), stone_uv(length[i + 1], 0.5), stone_uv(length[i], 0.5)]
		tri([q[0], q[1], q[2]], tuple(n), [t[0], t[1], t[2]])
		tri([q[0], q[2], q[3]], tuple(n), [t[0], t[2], t[3]])

	keep = np.delete(idx, np.concatenate([front, back]), axis=0)
	idx = np.concatenate([keep, np.array(new)])
	for key, extra in (("positions", P), ("normals", N), ("map-0", U), ("map-1", V)):
		a, acc, data = arrays[key]
		data = np.concatenate([data, np.array(extra, float)])
		a.text = " ".join("%.7g" % v for v in data.ravel())
		a.set("count", str(data.size))
		acc.set("count", str(len(data)))
	node.set("count", str(len(idx)))
	node.find(NS + "p").text = " ".join(map(str, idx.ravel()))
	tree.write(DAE, encoding="utf-8", xml_declaration=True)
	print("vão aberto: %d triângulos fora, %d novos" % (len(front) + len(back), len(new)))


if __name__ == "__main__":
	main()
