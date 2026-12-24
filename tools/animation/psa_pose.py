#!/usr/bin/env python3
"""Confere uma unidade como o jogo a monta, sem abrir o 0 A.D.: converte a
malha (.dae) para .pmd com o conversor do próprio jogo (check_dae.py), aplica
um quadro de uma animação .psa (a pele como o motor calcula: osso animado x
inversa da pose de ligação) e pendura a arma no ponto de encaixe. Grava um
.obj com UV e um .mtl com as texturas (eixos do jogo: Y para cima).

A animação pode ser o caminho como no actor ("biped/infantry/swordsman/
attack_melee_2h_01.dae"): vem do .dae do mod (convertido), do .psa escalado
do mod (scale_anims.py) ou do .psa do jogo base (public.zip).

Uso (na pasta do mod):
  python3 tools/animation/psa_pose.py <malha.dae> <animação> <quadro|fração> <saída.obj>
         [--tex textura.png] [--prop arma.dae|.pmd arma.png [ponto]]
  quadro: número inteiro, ou fração da duração (0.5 = meio da animação).
"""
import glob
import os
import struct
import sys
import zipfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.normpath(os.path.join(HERE, "..", ".."))
GAME = (next(d for d in ["/snap/0ad/current"] + sorted(__import__("glob").glob("/snap/0ad/[0-9]*"), key=lambda p: int(p.rsplit("/", 1)[1]), reverse=True) if __import__("os").path.isfile(d + "/binaries/data/mods/public/public.zip")))
if "binaries/system" not in os.environ.get("LD_LIBRARY_PATH", ""):
	os.environ["LD_LIBRARY_PATH"] = "%s/binaries/system:%s/usr/lib/x86_64-linux-gnu" % (GAME, GAME)
	os.execv(sys.executable, [sys.executable] + sys.argv)
sys.path.insert(0, HERE)
import check_dae  # noqa: E402


class Reader:
	def __init__(self, data, off=0):
		self.d, self.o = data, off

	def get(self, fmt):
		v = struct.unpack_from("<" + fmt, self.d, self.o)
		self.o += struct.calcsize("<" + fmt)
		return v if len(v) > 1 else v[0]

	def string(self):
		n = self.get("I")
		s = self.d[self.o:self.o + n].decode("latin-1")
		self.o += n
		return s


def quat_matrix(t, q):
	x, y, z, w = q
	m = np.eye(4)
	m[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
		[2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
		[2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
	m[:3, 3] = t
	return m


def read_pmd(data):
	"""PSMD: vértices (posição, normal, UVs, 4 ossos + 4 pesos), faces, ossos
	da pose de ligação e pontos de encaixe (nome, posição, rotação, osso)."""
	if data[:4] != b"PSMD":
		sys.exit("não é .pmd")
	r = Reader(data, 4)
	version, _size = r.get("II")
	nv = r.get("I")
	nuv = r.get("I") if version >= 4 else 1
	pos, uv, bones, weights = [], [], [], []
	for _ in range(nv):
		pos.append(r.get("3f"))
		r.get("3f")
		coords = r.get("%df" % (2 * nuv))
		uv.append(coords[:2])
		bones.append(r.get("4B"))
		weights.append(r.get("4f"))
	nf = r.get("I")
	faces = [r.get("3H") for _ in range(nf)]
	nb = r.get("I")
	bind = [quat_matrix(r.get("3f"), r.get("4f")) for _ in range(nb)]
	props = {}
	if version >= 2:
		for _ in range(r.get("I")):
			name = r.string()
			props[name] = (quat_matrix(r.get("3f"), r.get("4f")), r.get("B"))
	return {"pos": np.array(pos), "uv": np.array(uv), "bones": np.array(bones), "weights": np.array(weights),
		"faces": np.array(faces), "bind": bind, "props": props}


def read_psa(data):
	r = Reader(data, 12)
	r.string()
	_frame, nb, nf = r.get("fII")
	states = np.frombuffer(data, "<f4", nb * nf * 7, r.o).reshape(nf, nb, 7)
	return states


def animation_bytes(anim):
	rel = "art/animation/" + anim
	# mod irmão com as animações de fuzil de origem (MARS_WARS muda o caminho)
	for base in (MOD, os.environ.get("MARS_WARS") or os.path.join(MOD, "..", "mars_wars")):
		if os.path.isfile(os.path.join(base, rel)):
			status, data, msgs = check_dae.to_bytes("psa", open(os.path.join(base, rel), "rb").read())
			if status:
				sys.exit("%s: %s" % (anim, msgs))
			return data
		if os.path.isfile(os.path.join(base, rel + ".cached.psa")):
			return open(os.path.join(base, rel + ".cached.psa"), "rb").read()
	z = zipfile.ZipFile(sorted(glob.glob("/snap/0ad/*/binaries/data/mods/public/public.zip"))[-1])
	return z.read(rel + ".cached.psa")


def pmd_of(path):
	if path.endswith(".pmd"):
		return read_pmd(open(path, "rb").read())
	status, data, msgs = check_dae.to_bytes("pmd", open(path, "rb").read())
	if status:
		sys.exit("%s: %s" % (path, msgs))
	return read_pmd(data)


def main():
	args = sys.argv[1:]
	if len(args) < 4:
		sys.exit(__doc__)
	mesh_path, anim, frame, out = args[:4]
	tex = prop = None
	point = "weapon_R"
	i = 4
	while i < len(args):
		if args[i] == "--tex":
			tex = args[i + 1]
			i += 2
		elif args[i] == "--prop":
			prop = (args[i + 1], args[i + 2])
			i += 3
			if i < len(args) and not args[i].startswith("--"):
				point = args[i]
				i += 1
		else:
			sys.exit("argumento desconhecido: " + args[i])
	m = pmd_of(mesh_path)
	states = read_psa(animation_bytes(anim))
	f = int(round(float(frame) * (len(states) - 1))) if "." in frame else min(int(frame), len(states) - 1)
	anim_m = [quat_matrix(s[:3], s[3:]) for s in states[f]]
	if len(anim_m) != len(m["bind"]):
		print("aviso: %d ossos na animação, %d na malha" % (len(anim_m), len(m["bind"])))
	skin = [anim_m[b] @ np.linalg.inv(m["bind"][b]) if b < len(anim_m) else np.eye(4) for b in range(len(m["bind"]))]
	p4 = np.c_[m["pos"], np.ones(len(m["pos"]))]
	pos = np.zeros((len(p4), 3))
	for k in range(4):
		w = m["weights"][:, k]
		used = w > 0
		for b in np.unique(m["bones"][used, k]):
			sel = used & (m["bones"][:, k] == b)
			pos[sel] += w[sel, None] * (p4[sel] @ skin[b].T)[:, :3]
	parts = [("body", pos, m["uv"], m["faces"], tex)]
	if prop:
		local, bone = m["props"][point]
		place = (anim_m[bone] if bone != 255 else np.eye(4)) @ local
		pm = pmd_of(prop[0])
		pp = (np.c_[pm["pos"], np.ones(len(pm["pos"]))] @ place.T)[:, :3]
		parts.append(("weapon", pp, pm["uv"], pm["faces"], prop[1]))
	base = os.path.splitext(out)[0]
	with open(base + ".mtl", "w") as g:
		for name, _, _, _, t in parts:
			g.write("newmtl %s\n" % name + ("map_Kd %s\n" % os.path.abspath(t) if t else "Kd 0.7 0.7 0.7\n"))
	with open(out, "w") as g:
		g.write("mtllib %s\n" % os.path.basename(base + ".mtl"))
		nv = 0
		for name, p, uv, faces, _ in parts:
			g.write("o %s\nusemtl %s\n" % (name, name))
			for v in p:
				g.write("v %.4f %.4f %.4f\n" % tuple(v))
			for t in uv:
				g.write("vt %.5f %.5f\n" % (t[0], t[1]))  # o .pmd já guarda V como o OBJ
			for a, b, c in faces:
				g.write("f %d/%d %d/%d %d/%d\n" % (a + 1 + nv, a + 1 + nv, b + 1 + nv, b + 1 + nv, c + 1 + nv, c + 1 + nv))
			nv += len(p)
	lo, hi = pos.min(0), pos.max(0)
	print("%s quadro %d/%d caixa %s %s" % (out, f, len(states) - 1, np.round(lo, 2), np.round(hi, 2)))


if __name__ == "__main__":
	main()
