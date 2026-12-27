#!/usr/bin/env python3
"""Monta o canhão de trilho (tau_railgun.glb) sob o antebraço direito da XV88
Broadside, num atlas 4096 (as duas texturas lado a lado, sem reduzir a da
Broadside). Depois de legion_kits.py e antes do rig_creature.py.

Uso (na pasta do mod): python3 tools/models/tau_broadside_rail.py <trabalho>
"""
import os
import sys

import numpy as np
from PIL import Image

# centro do canhão no espaço do GLB (frente +Z, direita do traje -X) e escala
CENTRE = np.array((-0.70, 0.095, 0.02))
SCALE = 0.55


def read(folder, name):
	v, t, f = [], [], []
	for line in open(os.path.join(folder, name, name + ".obj")):
		p = line.split()
		if not p:
			continue
		if p[0] == "v":
			v.append([float(x) for x in p[1:4]])
		elif p[0] == "vt":
			t.append([float(x) for x in p[1:3]])
		elif p[0] == "f":
			f.append([int(x.split("/")[0]) - 1 for x in p[1:4]])
	return np.array(v), np.array(t), np.array(f), Image.open(os.path.join(folder, name, name + "_basecolor.jpg")).convert("RGB")


def main():
	folder = os.path.join(sys.argv[1], "dl_legion")
	bv, bt, bf, bimg = read(folder, "tau_broadside")
	rv, rt, rf, rimg = read(folder, "tau_railgun")
	rv = rv - (rv.max(0) + rv.min(0)) / 2
	rv[:, [0, 2]] *= -1          # meia-volta: a boca para fora do braço direito
	rv = rv * SCALE + CENTRE
	atlas = Image.new("RGB", (4096, 4096))
	atlas.paste(bimg.resize((2048, 2048), Image.LANCZOS), (0, 0))
	atlas.paste(rimg.resize((2048, 2048), Image.LANCZOS), (2048, 0))
	# UV do OBJ: v = 0 embaixo; as duas texturas ficam na metade de cima
	bt = bt * 0.5 + (0.0, 0.5)
	rt = rt * 0.5 + (0.5, 0.5)
	v, t = np.concatenate((bv, rv)), np.concatenate((bt, rt))
	f = np.concatenate((bf, rf + len(bv)))
	name = "tau_broadside_rg"
	out = os.path.join(folder, name)
	os.makedirs(out, exist_ok=True)
	atlas.save(os.path.join(out, name + "_basecolor.jpg"), quality=95)
	with open(os.path.join(out, name + ".mtl"), "w") as m:
		m.write("newmtl m\nmap_Kd %s_basecolor.jpg\n" % name)
	with open(os.path.join(out, name + ".obj"), "w") as o:
		o.write("mtllib %s.mtl\nusemtl m\n" % name)
		o.writelines("v %.6f %.6f %.6f\n" % tuple(x) for x in v)
		o.writelines("vt %.6f %.6f\n" % tuple(x) for x in t)
		o.writelines("f %d/%d %d/%d %d/%d\n" % (a, a, b, b, c, c) for a, b, c in f + 1)
	print(name, len(f), "triângulos")


if __name__ == "__main__":
	main()
