#!/usr/bin/env python3
"""Procura triângulos que esticam numa animação (peso misturado entre ossos
que se afastam): para cada quadro, a maior aresta de cada triângulo dividida
pela aresta no repouso. Mostra os piores com a posição no repouso em frações
da caixa do modelo (como "rigid" e "drop_boxes" em rig_infantry.py: x 0 = lado
direito do personagem, y 0 = frente, z 0 = pés) e o osso principal de cada
vértice.

Uso (na pasta do mod):
  python3 tools/animation/stretch_check.py <malha.dae> <animação> [<animação> ...] [--top N]
  (animação como no actor: biped/assault_rifle/relax/jog_1.dae)
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import psa_pose  # noqa: E402  (relança com LD_LIBRARY_PATH se faltar)


def bone_names(dae=None):
	"""Ossos na ordem do .pmd: a do esqueleto padrão "Biped" do jogo
	(art/skeletons/biped.xml), percorrido em profundidade."""
	import glob
	import xml.etree.ElementTree as ET
	import zipfile
	z = zipfile.ZipFile(sorted(glob.glob("/snap/0ad/*/binaries/data/mods/public/public.zip"))[-1])
	root = ET.fromstring(z.read("art/skeletons/biped.xml"))
	std = next(s for s in root.iter("standard_skeleton") if s.get("id") == "Biped")
	return [b.get("name") for b in std.iter("bone")]


def skinned(m, states, f):
	anim = [psa_pose.quat_matrix(s[:3], s[3:]) for s in states[f]]
	skin = [anim[b] @ np.linalg.inv(m["bind"][b]) if b < len(anim) else np.eye(4) for b in range(len(m["bind"]))]
	p4 = np.c_[m["pos"], np.ones(len(m["pos"]))]
	pos = np.zeros((len(p4), 3))
	for k in range(4):
		w = m["weights"][:, k]
		for b in np.unique(m["bones"][w > 0, k]):
			sel = (w > 0) & (m["bones"][:, k] == b)
			pos[sel] += w[sel, None] * (p4[sel] @ skin[b].T)[:, :3]
	return pos


def edges(p, faces):
	return np.max([np.linalg.norm(p[faces[:, i]] - p[faces[:, (i + 1) % 3]], axis=1) for i in range(3)], axis=0)


def main():
	args = [a for a in sys.argv[1:]]
	top = 6
	if "--top" in args:
		i = args.index("--top")
		top = int(args[i + 1])
		del args[i:i + 2]
	if len(args) < 2:
		sys.exit(__doc__)
	mesh, anims = args[0], args[1:]
	m = psa_pose.pmd_of(mesh)
	names = bone_names(mesh)
	rest = m["pos"]
	# Eixos do jogo (X, Y para cima, frente em -Z) -> Blender (X, Z, Y), frente
	# em -Y: frações da caixa como em rig_infantry.py.
	blender = np.c_[rest[:, 0], rest[:, 2], rest[:, 1]]
	lo, hi = blender.min(0), blender.max(0)
	frac = (blender - lo) / (hi - lo)
	main_bone = [names[m["bones"][v][np.argmax(m["weights"][v])]] if m["bones"][v][np.argmax(m["weights"][v])] < len(names) else "?"
		for v in range(len(rest))]
	base = edges(rest, m["faces"])
	size = np.linalg.norm(hi - lo)
	for anim in anims:
		states = psa_pose.read_psa(psa_pose.animation_bytes(anim))
		worst = np.zeros(len(m["faces"]))
		for f in range(0, len(states), max(1, len(states) // 12)):
			e = edges(skinned(m, states, f), m["faces"])
			# Esticar só conta quando a aresta fica grande para o modelo.
			worst = np.maximum(worst, np.where(e > 0.06 * size, e / np.maximum(base, 1e-4), 1.0))
		bad = np.argsort(-worst)[:top]
		print("== %s: %d triângulos esticam mais de 3x" % (anim, int((worst > 3).sum())))
		for t in bad:
			if worst[t] <= 1.5:
				break
			vs = m["faces"][t]
			print("   x%.1f" % worst[t], "  ".join("%s %s" % (tuple(np.round(frac[v], 2)), main_bone[v]) for v in vs))


if __name__ == "__main__":
	main()
