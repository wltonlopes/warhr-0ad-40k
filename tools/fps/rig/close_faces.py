#!/usr/bin/env python3
"""Fecha as "faces perdidas" das malhas das unidades.

O motor não desenha o avesso de um triângulo. Capas, asas, estandartes e chapas
de uma face só (ou com a face virada, ou com um buraco que mostra o lado de
dentro) somem quando vistos por trás. Aqui cada malha é vista de vários lados;
os triângulos que aparecem pelo avesso ganham uma cópia virada para esse lado,
com a mesma textura e os mesmos ossos. Os que nunca aparecem pela frente são
só virados. As animações e os pesos não mudam.

Rodar de novo não acrescenta nada ao que já está fechado. Depois de rodar
rig_infantry.py, rig_creature.py ou reweight.py numa malha, rode isto nela.
Uso (na pasta do mod):  python3 tools/fps/rig/close_faces.py [--dry] [malha.dae ...]
Sem malhas: todas as usadas pelos actors de art/actors/units.
"""
import glob
import multiprocessing
import os
import re
import sys

import numpy as np

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
VIEWS = [(yaw, pitch) for pitch in (-0.25, 0.3, 0.9) for yaw in np.arange(8) * np.pi / 4 + pitch]
WIDTH = 220         # pixels de cada vista
SAMPLES = 600000    # pontos sorteados na superfície, reusados em todas as vistas
# Malhas feitas de cascas soltas: em movimento elas se afastam e mostram o lado
# de dentro, então toda peça aberta ganha os dois lados.
SHELLS = ("cataphractii_terminator.dae",)
MIN_SEEN = 0.002    # parte da silhueta (na pior vista) a partir da qual vale mexer


def read(text):
	pid = re.search(r'semantic="POSITION"[^>]*source="#([^"]+)"', text).group(1)
	src = re.search(r'<source[^>]*id="%s".*?</source>' % re.escape(pid), text, re.S).group(0)
	pos = np.array(re.search(r"<float_array[^>]*>([^<]*)", src).group(1).split(), float).reshape(-1, 3)
	blocks = []
	for m in re.finditer(r"<(triangles|polylist)\b.*?</\1>", text, re.S):
		b = m.group(0)
		inputs = {}
		for i in re.findall(r"<input[^>]*>", b):
			inputs.setdefault(re.search(r'semantic="(\w+)"', i).group(1), (int(re.search(r'offset="(\d+)"', i).group(1)), re.search(r'source="#([^"]+)"', i).group(1)))
		width = 1 + max(int(o) for o in re.findall(r'offset="(\d+)"', b))
		vc = re.search(r"<vcount>([^<]*)", b)
		if vc and set(vc.group(1).split()) != {"3"}:
			raise ValueError("polígonos que não são triângulos")
		idx = np.array(re.search(r"<p>([^<]*)", b).group(1).split(), int).reshape(-1, 3, width)
		blocks.append((m.span(), inputs, idx))
	return pos, blocks


def cloud(pos, tris, samples):
	"""Pontos espalhados por igual na superfície, o triângulo de cada um e as normais."""
	a, b, c = (pos[tris[:, i]] for i in range(3))
	n = np.cross(b - a, c - a)
	area = np.linalg.norm(n, axis=1)
	g = np.random.default_rng(0)
	total = np.cumsum(area)
	k = np.searchsorted(total, (np.arange(samples) + g.random(samples)) / samples * total[-1]).clip(0, len(tris) - 1)
	u = g.random((samples, 2))
	flip = u.sum(1) > 1
	u[flip] = 1 - u[flip]
	p = a[k] + (b - a)[k] * u[:, :1] + (c - a)[k] * u[:, 1:]
	return p.astype(np.float32), k.astype(np.int32), n / (area[:, None] + 1e-12)


def look(points, owner, normals, view):
	"""Triângulo visto em cada pixel e, por triângulo, se está de frente (> 0)."""
	cy, sy, cp, sp = np.cos(view[0]), np.sin(view[0]), np.cos(view[1]), np.sin(view[1])
	d, r = np.array([cp * cy, cp * sy, sp]), np.array([-sy, cy, 0])
	p = points @ np.stack([r, np.cross(d, r), d]).T.astype(np.float32)
	lo, hi = p.min(0), p.max(0)
	p -= lo
	p[:, :2] *= (WIDTH - 4) / max((hi - lo)[:2].max(), 1e-9)
	p[:, 2] *= 65535 / max((hi - lo)[2], 1e-9)
	cell = (p[:, 1].astype(np.int32) + 2) * WIDTH + p[:, 0].astype(np.int32) + 2
	order = np.argsort(p[:, 2].astype(np.uint16), kind="stable")
	image = np.full(WIDTH * WIDTH, -1, np.int32)
	image[cell[order]] = owner[order]  # o mais perto é escrito por último
	return image.reshape(WIDTH, WIDTH), normals @ d


def around(mask):
	"""Quantos dos 9 pixels em volta (com ele) estão marcados."""
	m = np.pad(mask.astype(int), 1)
	return sum(m[1 + i:m.shape[0] - 1 + i, 1 + j:m.shape[1] - 1 + j] for i in (-1, 0, 1) for j in (-1, 0, 1))


def two_sided(pos, tris):
	"""Triângulos que já têm outro igual virado para o lado contrário."""
	t = welded(pos)[tris]
	low = t.argmin(1)[:, None]
	turned = np.take_along_axis(t, (low + np.arange(3)) % 3, 1)  # começa no menor: o sentido se mantém
	have = set(map(tuple, turned))
	return np.array([(a, c, b) in have for a, b, c in turned])


def welded(pos):
	size = np.ptp(pos, axis=0).max()
	_, one = np.unique(np.round(pos / (size * 1e-5)).astype(np.int64), axis=0, return_inverse=True)
	return one.ravel()


def open_pieces(pos, tris):
	"""Triângulos das peças soltas que têm borda aberta (cascas)."""
	t = welded(pos)[tris]
	label = np.arange(t.max() + 1)
	while True:
		before = label.copy()
		low = label[t].min(1)
		for i in range(3):
			np.minimum.at(label, t[:, i], low)
		if (label == before).all():
			break
	e = np.sort(np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), axis=1)
	e, n = np.unique(e, axis=0, return_counts=True)
	return np.isin(label[t[:, 0]], label[e[n == 1, 0]])


def lost(pos, tris, views=VIEWS, samples=SAMPLES):
	"""Triângulos vistos pelo avesso, os que só aparecem assim e a pior vista."""
	back, front, worst = np.zeros(len(tris)), np.zeros(len(tris)), 0.0
	seen_from = cloud(pos, tris, samples)
	both = two_sided(pos, tris)
	for v in views:
		image, facing = look(*seen_from, v)
		facing = np.where(both, 1, facing)
		inside = image >= 0
		rear = inside & (np.where(inside, facing[image], 0) < -0.05)
		# pixels soltos são falha da amostragem, não buraco
		solid = rear & (around(rear) >= 7)
		back += np.bincount(image[solid], minlength=len(tris))
		front += np.bincount(image[inside & ~rear], minlength=len(tris))
		worst = max(worst, solid.sum() / max(inside.sum(), 1))
	seen = back >= 3
	return seen, seen & (front == 0) & (back >= 12), worst


def fix(path, write=True):
	name = os.path.relpath(path, os.path.join(MOD, "art", "meshes"))
	try:
		with open(path, encoding="utf-8") as f:
			text = f.read()
		pos, blocks = read(text)
		tris = np.vstack([b[2][:, :, blocks[0][1]["VERTEX"][0]] for b in blocks])
		worst = lost(pos, tris, VIEWS[8::2] + VIEWS[1:8:3], 300000)[2]  # triagem rápida
		shells = os.path.basename(path) in SHELLS
		if worst < MIN_SEEN / 2 and not shells:
			return name, len(tris), 0, 0, worst, ""
		seen, only, worst = lost(pos, tris)
		if shells:  # já fechada: nada a acrescentar
			seen |= open_pieces(pos, tris) & ~two_sided(pos, tris)
			if not seen.any():
				return name, len(tris), 0, 0, worst, ""
		elif worst < MIN_SEEN:
			return name, len(tris), 0, 0, worst, ""
		if any(b[1]["NORMAL"][0] == b[1]["VERTEX"][0] for b in blocks):
			return name, len(tris), 0, 0, worst, "normal junto do vértice: não mexi"
		if not write:
			return name, len(tris), int((seen & ~only).sum()), int(only.sum()), worst, ""
		start, extra, done = 0, {}, []
		for span, inputs, idx in blocks:  # índices novos; as normais viradas entram no fim da lista
			me, turn = seen[start:start + len(idx)], only[start:start + len(idx)]
			start += len(idx)
			col, src = inputs["NORMAL"]
			arr = re.search(r'<source[^>]*id="%s".*?</source>' % re.escape(src), text, re.S).group(0)
			have = int(re.search(r'<accessor[^>]*count="(\d+)"', arr).group(1))
			new = idx[me][:, ::-1].copy()
			used, at = np.unique(new[:, :, col], return_inverse=True)
			first = have + sum(len(e) for e in extra.setdefault(src, []))
			extra[src].append(used)
			new[:, :, col] = first + at.reshape(new.shape[:2])
			done.append((span, np.vstack([idx[~turn], new])))
		for (s, e), idx in reversed(done):
			b = text[s:e]
			b = re.sub(r"<p>[^<]*</p>", lambda _: "<p>" + " ".join(map(str, idx.ravel())) + "</p>", b)
			b = re.sub(r"<vcount>[^<]*</vcount>", lambda _: "<vcount>" + " ".join(["3"] * len(idx)) + "</vcount>", b)
			b = re.sub(r'count="\d+"', 'count="%d"' % len(idx), b, count=1)
			text = text[:s] + b + text[e:]
		for src, lists in extra.items():
			m = re.search(r'<source[^>]*id="%s".*?</source>' % re.escape(src), text, re.S)
			b = m.group(0)
			n = np.array(re.search(r"<float_array[^>]*>([^<]*)", b).group(1).split(), float).reshape(-1, 3)
			add = -n[np.concatenate(lists)]
			total = len(n) + len(add)
			b = re.sub(r"(<float_array[^>]*>[^<]*?)\s*</float_array>", lambda k: k.group(1) + " " + " ".join("%.7g" % v for v in add.ravel()) + "</float_array>", b)
			b = re.sub(r'(<float_array[^>]*count=")\d+', lambda k: k.group(1) + str(total * 3), b)
			b = re.sub(r'(<accessor[^>]*count=")\d+', lambda k: k.group(1) + str(total), b)
			text = text[:m.start()] + b + text[m.end():]
		with open(path, "w", encoding="utf-8") as f:
			f.write(text)
		return name, len(tris), int((seen & ~only).sum()), int(only.sum()), worst, ""
	except Exception as e:  # uma malha estranha não para as outras
		return name, 0, 0, 0, 0.0, "ERRO " + repr(e)


def unit_meshes():
	found = set()
	for actor in glob.glob(os.path.join(MOD, "art", "actors", "units", "**", "*.xml"), recursive=True):
		with open(actor, encoding="utf-8") as f:
			found.update(re.findall(r"<mesh>([^<]+)</mesh>", f.read()))
	paths = (os.path.join(MOD, "art", "meshes", m) for m in sorted(found) if "fps_hidden" not in m and "anchor" not in m)  # âncora de efeito: invisível
	return [p for p in paths if os.path.isfile(p)]


if __name__ == "__main__":
	args = [a for a in sys.argv[1:] if a != "--dry"]
	dry = "--dry" in sys.argv
	jobs = [(os.path.abspath(a), not dry) for a in args] or [(p, not dry) for p in unit_meshes()]
	with multiprocessing.Pool(min(4, os.cpu_count() or 1)) as pool:
		results = pool.starmap(fix, jobs, 1)
	for name, n, two, turned, worst, note in sorted(results, key=lambda r: -r[4]):
		if two or turned or note:
			print("%-58s %6d triângulos, %5d com o outro lado, %4d virados, %.1f%% perdido %s" % (name, n, two, turned, worst * 100, note))
	print("%d malhas vistas, %d %s" % (len(results), sum(1 for r in results if r[2] or r[3]), "a corrigir" if dry else "corrigidas"))
