"""Grupos de vértices de uma folha de armas para tools/fps/rig/tripo_weapons.py.

Carrega o OBJ da folha como o tripo_weapons.load() (mesma ordem de vértices),
separa as ilhas soltas e junta as que se sobrepõem no eixo da folha (x: armas
lado a lado; z: armas empilhadas), com folga de GAP da extensão. Grava o JSON
no formato de armas_clusters.json (id, box, nverts, islands, verts), os grupos
em ordem crescente no eixo. Ilhas pequenas (< MIN_VERTS) entram no grupo mais
perto.

Uso (Blender 2.80, na pasta do mod):
  env -u PYTHONPATH blender -b --python tools/fps/rig/sheet_clusters.py -- <pasta da folha> <saída.json> x|z [folga]
"""
import glob
import json
import os
import sys

import bmesh
import bpy
from mathutils import Matrix

GAP = 0.01
MIN_VERTS = 40


def main():
	args = sys.argv[sys.argv.index("--") + 1:]
	src, out, axis = args[:3]
	gap = float(args[3]) if len(args) > 3 else GAP
	k = "xyz".index(axis)
	bpy.ops.wm.read_factory_settings(use_empty=True)
	bpy.ops.import_scene.obj(filepath=glob.glob(os.path.join(src, "*.obj"))[0], axis_forward="-Z", axis_up="Y", split_mode="OFF")
	o = [x for x in bpy.context.scene.objects if x.type == "MESH"][0]
	o.data.transform(o.matrix_world)
	o.matrix_world = Matrix()
	bm = bmesh.new()
	bm.from_mesh(o.data)
	# ilhas pela posição (o OBJ repete os vértices nas costuras do UV)
	key = {v.index: tuple(round(c, 5) for c in v.co) for v in bm.verts}
	parent = {}

	def find(a):
		while parent.setdefault(a, a) != a:
			parent[a] = parent[parent[a]]
			a = parent[a]
		return a
	for f in bm.faces:
		ks = [key[v.index] for v in f.verts]
		for b in ks[1:]:
			parent[find(b)] = find(ks[0])
	isl = {}
	for v in bm.verts:
		isl.setdefault(find(key[v.index]), []).append(v.index)
	co = {v.index: v.co.copy() for v in bm.verts}
	ext = max(c[k] for c in co.values()) - min(c[k] for c in co.values())
	items = sorted(([min(co[i][k] for i in vs), max(co[i][k] for i in vs), vs] for vs in isl.values()), key=lambda b: b[0])
	big = [b for b in items if len(b[2]) >= MIN_VERTS]
	groups = []
	for b in big:
		if groups and b[0] < groups[-1][1] + gap * ext:
			groups[-1][1] = max(groups[-1][1], b[1])
			groups[-1][2] = groups[-1][2] + b[2]
			groups[-1][3] += 1
		else:
			groups.append([b[0], b[1], list(b[2]), 1])
	for b in items:
		if len(b[2]) < MIN_VERTS:
			c = (b[0] + b[1]) / 2
			min(groups, key=lambda g: 0 if g[0] <= c <= g[1] else min(abs(c - g[0]), abs(c - g[1])))[2].extend(b[2])
	res = []
	for i, (a, b, vs, n) in enumerate(groups):
		box = [min(co[j][0] for j in vs), min(co[j][2] for j in vs), max(co[j][0] for j in vs), max(co[j][2] for j in vs)]
		res.append({"id": i, "box": box, "nverts": len(vs), "islands": n, "verts": sorted(vs)})
		print("@@ grupo %d: %d vértices, %d ilhas, x %.2f..%.2f z %.2f..%.2f" % (i, len(vs), n, box[0], box[2], box[1], box[3]))
	json.dump(res, open(out, "w"), indent=1)


main()
