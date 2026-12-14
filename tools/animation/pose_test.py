#!/usr/bin/env python3
"""Confere uma malha com esqueleto numa animação, sem abrir o jogo: calcula a
pele como o jogo (osso animado x inversa da pose de ligação da malha, ossos
casados pelo nome) e grava um .obj por quadro, para ver no Blender.

Uso:  python3 tools/animation/pose_test.py <malha.dae> <animação.dae> <saída> [quadro ...]
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dae_rig import Rig  # noqa: E402

NS = "{http://www.collada.org/2005/11/COLLADASchema}"


def triangles(rig):
	tri = rig.root.find(".//" + NS + "triangles")
	stride = 1 + max(int(i.get("offset")) for i in tri.findall(NS + "input"))
	idx = np.array(tri.find(NS + "p").text.split(), int).reshape(-1, stride)
	vertex_offset = int(next(i.get("offset") for i in tri.findall(NS + "input") if i.get("semantic") == "VERTEX"))
	return idx[:, vertex_offset].reshape(-1, 3)


def main():
	mesh_path, anim_path, out = sys.argv[1:4]
	frames = [int(f) for f in sys.argv[4:]] or [0]
	mesh, anim = Rig(mesh_path), Rig(anim_path)
	skin = mesh.skin()
	faces = triangles(mesh)
	# Ossos da malha -> ossos da animação, pelo nome.
	names = {nid: mesh.joints[nid]["name"] for nid in mesh.joints}
	missing = sorted({names[n] for n in skin["names"] if n and names[n] not in anim.by_name})
	if missing:
		print("ossos sem animação:", missing)
	os.makedirs(out, exist_ok=True)
	for f in frames:
		world = anim.world(anim.frame_locals(f))
		by_mesh = {nid: world[anim.by_name[names[nid]]] for nid in mesh.joints if names[nid] in anim.by_name}
		pos = mesh.skinned(skin, by_mesh)
		path = os.path.join(out, "frame_%03d.obj" % f)
		with open(path, "w") as g:
			for p in pos:
				g.write("v %.4f %.4f %.4f\n" % tuple(p))
			for a, b, c in faces:
				g.write("f %d %d %d\n" % (a + 1, b + 1, c + 1))
		lo, hi = pos.min(0), pos.max(0)
		print(path, "caixa", np.round(lo, 2), np.round(hi, 2))


if __name__ == "__main__":
	main()
