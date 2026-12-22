#!/usr/bin/env python3
"""Separa as criaturas Tirânidas de um GLB do Tripo já texturizado (uma malha
só, com UV e textura, as criaturas empilhadas no eixo Y), como
tools/models/tyranid_units.py faz com o GLB sem textura.

Para cada criatura (de baixo para cima no GLB, nomes na linha de comando):
  - corta a faixa de altura dela e tira as peças soltas pequenas;
  - grava <saída>/<nome>/tripo_convert_<nome>.obj (com os UVs do GLB) e
    <nome>_basecolor.png (a textura do GLB inteira; cada criatura usa a sua
    parte do atlas), que tools/fps/rig/rig_creature.py lê
    (CREATURES["tyranid_*"]).

Uso (na pasta do mod):
  python3 tools/models/tyranid_split.py refs/vehicles/tyranids/tyranid_unit_02.glb refs/vehicles/tyranids spore_mine ripper
  python3 tools/models/tyranid_split.py refs/vehicles/tyranids/tyranid_untis_03.glb refs/vehicles/tyranids swarmlord carnifex lictor
"""
import io
import json
import os
import struct
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tyranid_units import drop_floating  # noqa: E402


def load(path):
	b = open(path, "rb").read()
	n = struct.unpack("<I", b[12:16])[0]
	j = json.loads(b[20:20 + n])
	data = b[20 + n + 8:]

	def acc(i):
		a = j["accessors"][i]
		v = j["bufferViews"][a["bufferView"]]
		k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
		dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[a["componentType"]]
		arr = np.frombuffer(data, dt, count=a["count"] * k, offset=v.get("byteOffset", 0) + a.get("byteOffset", 0))
		return arr.reshape(-1, k) if k > 1 else arr
	p = j["meshes"][0]["primitives"][0]
	img = j["images"][0]
	v = j["bufferViews"][img["bufferView"]]
	start = v.get("byteOffset", 0)
	tex = Image.open(io.BytesIO(data[start:start + v["byteLength"]]))
	return (acc(p["attributes"]["POSITION"]).astype(float), acc(p["attributes"]["TEXCOORD_0"]).astype(float),
		acc(p["indices"]).astype(int).reshape(-1, 3), tex)


def bands(pos, idx, count):
	"""Grupos de triângulos separados por um vão na altura, de baixo para cima."""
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
		sys.exit("só %d faixas no GLB, pedidas %d" % (len(groups), count))
	groups = sorted(groups, key=len, reverse=True)[:count]
	return sorted((np.array(g) for g in groups), key=lambda g: lo[g].min())


def main():
	if len(sys.argv) < 4:
		sys.exit(__doc__)
	src, out, names = sys.argv[1], sys.argv[2], sys.argv[3:]
	pos, uv, idx, tex = load(src)
	for name, tris in zip(names, bands(pos, idx, len(names))):
		f0 = idx[drop_floating(pos, idx[tris], tris)]
		used = np.unique(f0)
		remap = -np.ones(len(pos), int)
		remap[used] = np.arange(len(used))
		p, t, f = pos[used], uv[used], remap[f0]
		folder = os.path.join(out, name)
		os.makedirs(folder, exist_ok=True)
		tex.convert("RGBA").save(os.path.join(folder, "%s_basecolor.png" % name))
		with open(os.path.join(folder, "tripo_convert_%s.obj" % name), "w") as fh:
			fh.write("o %s\n" % name)
			for v in p:
				fh.write("v %.6f %.6f %.6f\n" % tuple(v))
			for c in t:
				fh.write("vt %.6f %.6f\n" % (c[0], 1.0 - c[1]))
			for a, b, c in f + 1:
				fh.write("f %d/%d %d/%d %d/%d\n" % (a, a, b, b, c, c))
		lo, hi = p.min(0), p.max(0)
		print("%-12s %5d tris  altura %.3f  largura %.3f  fundo %.3f" % (name, len(f), hi[1] - lo[1], hi[0] - lo[0], hi[2] - lo[2]))


if __name__ == "__main__":
	main()
