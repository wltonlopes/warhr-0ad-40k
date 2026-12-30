"""Reduz os triângulos de uma malha com esqueleto (.dae) já exportada, sem mexer
no resto: ossos, pose, textura e animações ficam como estão.

Lê posições, UV e pesos do arquivo, reduz no Blender (Decimate, que leva junto
UV e pesos), confere a cor da textura sobre a superfície nova e repete poupando
os trechos em que o desenho (emblemas, letras) saiu do lugar. Depois refaz as
normais com as arestas vivas e regrava só esses trechos.
Serve para malhas de uma geometria só, como as de rig_creature.py. Rode de novo
se o rig regravar a malha; numa já reduzida não faz nada.

Uso (na pasta do mod):
  blender -b -P tools/models/slim_mesh.py -- <saída> <triângulos> <malha.dae> [...]
<saída>: pasta onde gravar ("." grava por cima, na pasta de origem).
"""
import os
import re
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

PASSES = 5      # reduções tentadas; fica a de desenho mais fiel dentro do limite
SMOOTH = np.cos(np.radians(45))      # como o smooth=45 de rig_creature.py


def numbers(text, kind=float):
	return np.array(text.split(), kind)


def source(text, suffix):
	m = re.search(r'<source id="[^"]*%s">\s*<float_array[^>]*>([^<]*)</float_array>.*?</source>' % re.escape(suffix), text, re.S)
	return m, numbers(m.group(1))


def put_source(text, suffix, data):
	"""Troca os valores de uma <source> e as contagens dela."""
	m, _ = source(text, suffix)
	block = m.group(0)
	block = re.sub(r'(<float_array[^>]*count=")\d+("[^>]*>)[^<]*', lambda k: k.group(1) + str(data.size) + k.group(2) + " ".join("%.7g" % v for v in data.ravel()), block)
	block = re.sub(r'(<accessor[^>]*count=")\d+', lambda k: k.group(1) + str(len(data)), block)
	return text[:m.start()] + block + text[m.end():]


def corner_normals(p, f):
	n = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
	area = np.linalg.norm(n, axis=1)
	n /= np.maximum(area, 1e-12)[:, None]
	# soldado: a costura de UV não pode quebrar o sombreado
	_, weld = np.unique(np.round(p, 5), axis=0, return_inverse=True)
	weld = weld.reshape(-1)[f]
	around = [[] for _ in range(weld.max() + 1)]
	for i, tri in enumerate(weld):
		for v in tri:
			around[v].append(i)
	out = np.empty((len(f), 3, 3))
	for i, tri in enumerate(weld):
		for c, v in enumerate(tri):
			near = np.array(around[v])
			near = near[n[near] @ n[i] > SMOOTH]
			s = (n[near] * area[near, None]).sum(0) if len(near) else n[i]
			out[i, c] = s / max(np.linalg.norm(s), 1e-12)
	return out


def texture(path):
	"""Cor da textura da malha: função uv -> rgb (0 a 1)."""
	img = bpy.data.images.load(os.path.abspath(path).replace("/art/meshes/", "/art/textures/skins/")[:-4] + ".png")
	w, h = img.size
	px = np.empty(w * h * 4, np.float32)
	img.pixels.foreach_get(px)
	px = px.reshape(h, w, 4)[:, :, :3].copy()
	bpy.data.images.remove(img)
	return lambda uv: px[(uv[:, 1] % 1 * h).astype(int) % h, (uv[:, 0] % 1 * w).astype(int) % w]


def read_mesh(low):
	low.calc_loop_triangles()
	p = np.array([v.co[:] for v in low.vertices])
	f = np.array([t.vertices[:] for t in low.loop_triangles])
	t = np.empty(len(low.loops) * 2)
	low.uv_layers[0].data.foreach_get("uv", t)
	return p, f, t.reshape(-1, 2)[np.array([t.loops[:] for t in low.loop_triangles])]


def compare(p, f, t, points, color, colors):
	"""Distância e diferença de cor de cada ponto original à superfície nova."""
	tree = BVHTree.FromPolygons(p.tolist(), f.tolist())
	hit = [tree.find_nearest(q) for q in points.tolist()]
	near, face = np.array([h[0][:] for h in hit]), np.array([h[2] for h in hit])
	a, b, c = (p[f[face, i]] for i in range(3))
	area = lambda x, y, z: np.linalg.norm(np.cross(y - x, z - x), axis=1)
	w = np.stack([area(near, b, c), area(near, c, a), area(near, a, b)], 1)
	w /= np.maximum(w.sum(1), 1e-12)[:, None]
	return np.array([h[3] for h in hit]), np.abs(color((t[face] * w[:, :, None]).sum(1)) - colors).max(1)


def slim(path, out, target):
	text = open(path, encoding="utf-8").read()
	pos = source(text, "-mesh-positions")[1].reshape(-1, 3)
	uv = source(text, "-mesh-map-0")[1].reshape(-1, 2)
	tri = re.search(r'(<triangles[^>]*count=")(\d+)("[^>]*>.*?<p>)([^<]*)(</p>)', text, re.S)
	idx = numbers(tri.group(4), int).reshape(-1, 3, 3)
	if len(idx) <= target * 1.05:
		print("SLIM", os.path.basename(path), len(idx), "já reduzida")
		return
	vw = re.search(r'(<vertex_weights count=")(\d+)(".*?<vcount>)([^<]*)(</vcount>\s*<v>)([^<]*)(</v>)', text, re.S)
	counts, pairs = numbers(vw.group(4), int), numbers(vw.group(6), int).reshape(-1, 2)
	weights = source(text, "-skin-weights")[1]

	mesh = bpy.data.meshes.new("m")
	mesh.from_pydata(pos.tolist(), [], idx[:, :, 0].tolist())
	layer = mesh.uv_layers.new(name="uv")
	layer.data.foreach_set("uv", uv[idx[:, :, 2]].ravel())
	if len(mesh.polygons) != len(idx):
		raise SystemExit("faces perdidas em " + path)
	obj = bpy.data.objects.new("m", mesh)
	bpy.context.scene.collection.objects.link(obj)
	bones = [obj.vertex_groups.new(name=str(i)) for i in range(pairs[:, 0].max() + 1)]
	for v, chunk in enumerate(np.split(pairs, np.cumsum(counts)[:-1])):
		for b, w in chunk:
			bones[b].add([v], float(weights[w]), "REPLACE")
	mod = obj.modifiers.new("d", "DECIMATE")
	mod.ratio = target / len(idx)
	mod.use_collapse_triangulate = True
	color = texture(path)
	tri_v, tri_t = idx[:, :, 0], uv[idx[:, :, 2]]
	points, colors = pos[tri_v].mean(1), color(tri_t.mean(1))
	keep = obj.vertex_groups.new(name="keep")
	mod.vertex_group = keep.name
	guard, best = np.zeros(len(pos)), None
	for step in range(PASSES):
		# no Decimate, peso 0 é intocável e peso 1 é livre
		keep.add(np.flatnonzero(guard == 0).tolist(), 1.0, "REPLACE")
		keep.add(np.flatnonzero(guard).tolist(), 0.0, "REPLACE")
		obj.update_tag()
		low = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
		p, f, t = read_mesh(low)
		dist, dc = compare(p, f, t, points, color, colors)
		bad = dc > 0.2
		dist = dist / np.ptp(pos, axis=0).max() * 100
		print("  passo %d: %d tri, desenho fora do lugar em %.2f%%, desvio 99%% %.2f%% máx %.2f%%" % (step, len(f), bad.mean() * 100, np.percentile(dist, 99), dist.max()))
		if best is None or (bad.mean() < best[0] and len(f) <= target * 1.02):
			best = (bad.mean(), low, p, f, t, dist)
		guard[tri_v[bad].ravel()] = 1
	_, low, p, f, t, dist = best

	nn, ni = np.unique(np.round(corner_normals(p, f), 4).reshape(-1, 3), axis=0, return_inverse=True)
	tt, ti = np.unique(np.round(t, 6).reshape(-1, 2), axis=0, return_inverse=True)
	new = np.stack([f.ravel(), ni.reshape(-1), ti.reshape(-1)], 1)
	table, vcount, v = [], [], []
	for vert in low.vertices:
		g = sorted(((e.group, e.weight) for e in vert.groups if e.weight > 0.01 and e.group != keep.index), key=lambda e: -e[1])[:4]
		total = sum(w for _, w in g)
		if not g:
			raise SystemExit("vértice sem osso em " + path)
		vcount.append(len(g))
		for b, w in g:
			v += [b, len(table)]
			table.append(w / total)

	# do fim para o começo: as posições dos trechos anteriores não mudam
	text = text[:vw.start()] + "%s%d%s%s%s%s%s" % (vw.group(1), len(p), vw.group(3), " ".join(map(str, vcount)), vw.group(5), " ".join(map(str, v)), vw.group(7)) + text[vw.end():]
	text = put_source(text, "-skin-weights", np.array(table)[:, None])
	tri = re.search(r'(<triangles[^>]*count=")(\d+)("[^>]*>.*?<p>)([^<]*)(</p>)', text, re.S)
	text = text[:tri.start()] + "%s%d%s%s%s" % (tri.group(1), len(f), tri.group(3), " ".join(map(str, new.ravel())), tri.group(5)) + text[tri.end():]
	text = put_source(text, "-mesh-map-0", tt)
	text = put_source(text, "-mesh-normals", nn)
	text = put_source(text, "-mesh-positions", p)
	dest = path if out == "." else os.path.join(out, os.path.basename(path))
	before = os.path.getsize(path)
	open(dest, "w", encoding="utf-8").write(text)

	print("SLIM %s: %d -> %d triângulos, %.1f -> %.1f MB; desenho fora do lugar em %.2f%%, desvio máximo %.2f%% do tamanho" % (
		os.path.basename(path), len(idx), len(f), before / 1e6, os.path.getsize(dest) / 1e6, best[0] * 100, dist.max()))
	bpy.data.objects.remove(obj)


def main():
	out, target, *paths = sys.argv[sys.argv.index("--") + 1:]
	for path in paths:
		slim(path, out, int(target))


main()
