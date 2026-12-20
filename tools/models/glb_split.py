#!/usr/bin/env python3
"""Separa um GLB do Tripo com vários modelos empilhados (uma malha só, uma
textura, os modelos um em cima do outro no eixo Y do GLB) em um OBJ por
modelo, no formato que tools/models/tripo_structures.py e
tools/fps/rig/rig_creature.py leem: <saída>/<nome>/tripo_convert_<nome>.obj
e <nome>_basecolor.jpg (a textura inteira, compartilhada).

As peças são separadas pelos vãos vazios na altura: cada intervalo contínuo
de Y com geometria é um modelo. Os nomes vão de baixo para cima.

Uso (na pasta do mod):
  python3 tools/models/glb_split.py ARQUIVO.glb <saída> nome_de_baixo ... nome_de_cima
"""
import io
import json
import os
import struct
import sys

import numpy as np
from PIL import Image


def load(path):
	b = open(path, "rb").read()
	n = struct.unpack("<I", b[12:16])[0]
	j = json.loads(b[20:20 + n])
	o = 20 + n
	bl = struct.unpack("<I", b[o:o + 4])[0]
	data = b[o + 8:o + 8 + bl]

	def acc(i):
		a = j["accessors"][i]
		v = j["bufferViews"][a["bufferView"]]
		k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
		dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[a["componentType"]]
		start = v.get("byteOffset", 0) + a.get("byteOffset", 0)
		arr = np.frombuffer(data, dt, count=a["count"] * k, offset=start)
		return arr.reshape(-1, k) if k > 1 else arr

	p = j["meshes"][0]["primitives"][0]
	pos = acc(p["attributes"]["POSITION"]).astype(float)
	uv = acc(p["attributes"]["TEXCOORD_0"]).astype(float)
	idx = acc(p["indices"]).astype(int).reshape(-1, 3)
	im = j["images"][0]
	v = j["bufferViews"][im["bufferView"]]
	tex = Image.open(io.BytesIO(data[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]))
	return pos, uv, idx, tex


def bands(pos, idx, count):
	"""Agrupa os triângulos pelos intervalos de Y ocupados (os `count` maiores)."""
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
	if len(groups) < count:
		sys.exit("achei %d intervalos, esperava %d" % (len(groups), count))
	# Peças soltas pequenas (um vão no meio de um modelo) vão para o vizinho mais próximo.
	groups.sort(key=len, reverse=True)
	main, extra = groups[:count], groups[count:]
	main.sort(key=lambda g: lo[g].min())
	span = hi.max() - lo.min()
	for g in extra:
		c = (lo[g].min() + hi[g].max()) / 2
		gap = lambda i: min(abs(c - lo[main[i]].min()), abs(c - hi[main[i]].max()))
		best = min(range(count), key=gap)
		# Lasca solta, pequena e longe do modelo (sobra do Tripo): fora, para
		# não esticar a caixa do modelo.
		if len(g) < 0.02 * len(main[best]) and lo[g].min() > hi[main[best]].max() + 0.01 * span:
			print("  descartada: lasca de %d triângulos acima de %d" % (len(g), best))
			continue
		main[best] = main[best] + g
	return [np.array(g) for g in main]


def drop_chips(pos, idx, tris):
	"""Tira as lascas soltas: peças conectadas pequenas (menos de 5% dos
	triângulos ou de 40) fora da caixa de todo o resto do modelo (sobras do Tripo)."""
	f = idx[tris]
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
		ra, rb, rc = find(a), find(b), find(c)
		parent[rb] = ra
		parent[find(rc)] = ra
	comp = np.array([find(vid[t[0]]) for t in f])
	labels, counts = np.unique(comp, return_counts=True)
	keep = np.ones(len(tris), bool)
	for lab, n in zip(labels, counts):
		if n >= max(0.05 * len(tris), 40):
			continue
		mine = comp == lab
		p = pos[f[~mine].reshape(-1)]
		lo, hi = p.min(0), p.max(0)
		pad = 0.02 * (hi - lo).max()
		q = pos[f[mine].reshape(-1)]
		if (q.min(0) > hi + pad).any() or (q.max(0) < lo - pad).any():
			keep[mine] = False
	if not keep.all():
		print("  descartadas: %d triângulos em lascas soltas" % (~keep).sum())
	return tris[keep]


def main():
	if len(sys.argv) < 4:
		sys.exit(__doc__)
	path, out, names = sys.argv[1], sys.argv[2], sys.argv[3:]
	pos, uv, idx, tex = load(path)
	tex = tex.convert("RGB")
	if max(tex.size) > 2048:
		tex = tex.resize((2048, 2048), Image.LANCZOS)
	for name, tris in zip(names, bands(pos, idx, len(names))):
		tris = drop_chips(pos, idx, tris)
		f = idx[tris]
		used = np.unique(f)
		remap = -np.ones(len(pos), int)
		remap[used] = np.arange(len(used))
		folder = os.path.join(out, name)
		os.makedirs(folder, exist_ok=True)
		with open(os.path.join(folder, "tripo_convert_%s.obj" % name), "w") as fh:
			fh.write("o %s\n" % name)
			for p in pos[used]:
				fh.write("v %.6f %.6f %.6f\n" % tuple(p))
			for t in uv[used]:
				fh.write("vt %.6f %.6f\n" % (t[0], 1.0 - t[1]))
			for a, b, c in remap[f] + 1:
				fh.write("f %d/%d %d/%d %d/%d\n" % (a, a, b, b, c, c))
		tex.save(os.path.join(folder, "%s_basecolor.jpg" % name), quality=95)
		lo, hi = pos[used].min(0), pos[used].max(0)
		print("%-16s %5d tris  y %.3f..%.3f  x %.3f z %.3f" % (name, len(tris), lo[1], hi[1], hi[0] - lo[0], hi[2] - lo[2]))


if __name__ == "__main__":
	main()
