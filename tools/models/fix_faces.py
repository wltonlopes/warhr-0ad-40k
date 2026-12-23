"""Conserta faces do avesso num .dae de malha fixa (prédio, cenário).

O jogo só desenha a frente das faces: uma face com a normal para dentro some e
o prédio fica com buracos (vê-se o chão através dele). O Tripo3D deixa várias
assim, e nem o recalc_face_normals do Blender nem um teste de raios acertam
nessas malhas abertas (escadas e plataformas com camadas sobrepostas).

Aqui a pergunta é a do jogo: de que lado cada face é VISTA. A malha é
desenhada (z-buffer com o número da face, sem descartar o verso) de VIEWS
posições de câmera acima do chão, em volta do prédio, como a câmera do jogo;
cada pixel que sobra conta um "visto pela frente" ou "visto pelo verso" para
a sua face. Então:
  - vista só pelo verso: a face é invertida;
  - vista pelos dois lados: ganha uma cópia invertida (passa a ter verso);
  - as outras ficam como estão (nunca some uma face que já aparecia).

--floor: põe uma laje de piso (FLOOR_Z acima do chão, cobrindo a planta) por
baixo do prédio: os pátios sem chão deixam de mostrar o terreno. A cor é a do
maior piso para cima do próprio prédio; no UV do AO a laje ganha um canto livre.

Grava o .dae no lugar (mesmos UVs, os dois conjuntos: cor e AO) e refaz o AO
dele com tools/models/mesh_ao.py, porque o AO das faces viradas foi assado do
lado errado.

Uso (na pasta do mod):
  env -u PYTHONPATH blender -b --python tools/models/fix_faces.py -- <malha.dae relativa a art/meshes> [<ao.png relativo a art/textures/skins>] [--floor]
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SIZE = 640                 # pixels de cada vista
VIEWS = [(az, el) for el in (20, 40, 60) for az in range(0, 360, 30)] + [(0, 89)]
MIN_PIXELS = 2             # pixels para contar como "vista" daquele lado
FLOOR_Z = 0.15             # altura da laje de --floor
FLOOR_INSET = 0.04         # a laje fica esta fração para dentro do contorno da base
FLOOR_LOW = 0.6            # vértices abaixo desta altura formam o contorno da base


def raster(P, fwd, size):
	"""Número da face visível em cada pixel (-1 = fundo)."""
	right = np.cross(fwd, [0.0, 0.0, 1.0])
	right /= np.linalg.norm(right)
	up = np.cross(right, fwd)
	X, Y, Z = P @ right, P @ up, P @ fwd
	lo = np.array([X.min(), Y.min()])
	span = max(X.max() - lo[0], Y.max() - lo[1]) * 1.02
	xs_all = (X - lo[0]) / span * (size - 1)
	ys_all = (size - 1) - (Y - lo[1]) / span * (size - 1)
	zb = np.full((size, size), np.inf)
	ids = np.full((size, size), -1, np.int64)
	for t in range(len(P)):
		xs, ys = xs_all[t], ys_all[t]
		x0, x1 = int(max(0, math.floor(xs.min()))), int(min(size - 1, math.ceil(xs.max())))
		y0, y1 = int(max(0, math.floor(ys.min()))), int(min(size - 1, math.ceil(ys.max())))
		if x1 < x0 or y1 < y0:
			continue
		(ax, ay), (bx, by), (cx, cy) = zip(xs, ys)
		d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
		if abs(d) < 1e-9:
			continue
		gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
		w1 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / d
		w2 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / d
		w3 = 1 - w1 - w2
		inside = (w1 >= -1e-6) & (w2 >= -1e-6) & (w3 >= -1e-6)
		z = w1 * Z[t, 0] + w2 * Z[t, 1] + w3 * Z[t, 2]
		sub = zb[y0:y1 + 1, x0:x1 + 1]
		upd = inside & (z < sub)
		sub[upd] = z[upd]
		ids[y0:y1 + 1, x0:x1 + 1][upd] = t
	return ids


def visibility(P):
	"""(pixels vistos pela frente, pelo verso) de cada face, somados nas vistas."""
	n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
	n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
	front = np.zeros(len(P), np.int64)
	back = np.zeros(len(P), np.int64)
	for az, el in VIEWS:
		a, e = math.radians(az), math.radians(el)
		fwd = np.array([math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), -math.sin(e)])
		ids = raster(P, fwd, SIZE)
		seen = ids[ids >= 0]
		facing = (n[seen] @ -fwd) > 0
		front += np.bincount(seen[facing], minlength=len(P))
		back += np.bincount(seen[~facing], minlength=len(P))
	return front, back


def add_floor(bm, mw):
	"""Laje sob o prédio: cor do maior piso, canto livre no UV do AO."""
	uv_layers = list(bm.loops.layers.uv.values())
	inv = mw.inverted()
	pts = [mw @ v.co for v in bm.verts]
	up = max((f for f in bm.faces if (mw.to_3x3() @ f.normal).z > 0.9), key=lambda f: f.calc_area())
	colour = [sum((l[layer].uv for l in up.loops), up.loops[0][layer].uv * 0) / len(up.loops) for layer in uv_layers[:1]]
	# canto livre no UV do AO: grade 64x64 da ocupação, a célula vazia mais longe das ocupadas
	free = None
	if len(uv_layers) > 1:
		g = 64
		occ = np.zeros((g, g), bool)
		for f in bm.faces:
			for l in f.loops:
				u, v = l[uv_layers[1]].uv
				occ[min(g - 1, max(0, int(v * g))), min(g - 1, max(0, int(u * g)))] = True
		from_occ = np.argwhere(occ)
		best = None
		for y, x in np.argwhere(~occ):
			d = np.min(np.abs(from_occ - (y, x)).max(axis=1))
			if best is None or d > best[0]:
				best = (d, x, y)
		d, x, y = best
		free = [((x + a) / g, (y + b) / g) for a, b in ((0.2, 0.2), (0.8, 0.2), (0.8, 0.8), (0.2, 0.8))]
	# contorno: fecho convexo dos vértices junto ao chão, um pouco para dentro
	low = sorted({(round(p.x, 3), round(p.y, 3)) for p in pts if p.z < FLOOR_LOW})
	def cross(o_, a, b):
		return (a[0] - o_[0]) * (b[1] - o_[1]) - (a[1] - o_[1]) * (b[0] - o_[0])
	hull = []
	for seq in (low, low[::-1]):
		part = []
		for q in seq:
			while len(part) >= 2 and cross(part[-2], part[-1], q) <= 0:
				part.pop()
			part.append(q)
		hull += part[:-1]
	cx = sum(q[0] for q in hull) / len(hull)
	cy = sum(q[1] for q in hull) / len(hull)
	corners = [(cx + (x - cx) * (1 - FLOOR_INSET), cy + (y - cy) * (1 - FLOOR_INSET)) for x, y in hull]
	from mathutils import Vector
	verts = [bm.verts.new(inv @ Vector((x, y, FLOOR_Z))) for x, y in corners]
	face = bm.faces.new(verts)
	for i, l in enumerate(face.loops):
		l[uv_layers[0]].uv = colour[0]
		if free:
			# o polígono inteiro dentro do canto livre do AO (projeção da planta)
			x, y = (l.vert.co.x - min(c[0] for c in corners)), (l.vert.co.y - min(c[1] for c in corners))
			w = max(max(c[0] for c in corners) - min(c[0] for c in corners), max(c[1] for c in corners) - min(c[1] for c in corners))
			(u0, v0), (u1, v1) = free[0], free[2]
			l[uv_layers[1]].uv = (u0 + (u1 - u0) * x / w, v0 + (v1 - v0) * y / w)
	if (mw.to_3x3() @ face.normal).z < 0:
		face.normal_flip()
	return face


def main():
	args = sys.argv[sys.argv.index("--") + 1:]
	dae = os.path.join(MOD, "art/meshes", args[0])
	bpy.ops.wm.read_factory_settings(use_empty=True)
	bpy.ops.wm.collada_import(filepath=dae)
	o = next(x for x in bpy.context.scene.objects if x.type == "MESH")
	bpy.context.view_layer.objects.active = o
	for x in bpy.context.scene.objects:
		x.select_set(x == o)
	bm = bmesh.new()
	bm.from_mesh(o.data)
	bmesh.ops.triangulate(bm, faces=bm.faces[:])
	bm.faces.ensure_lookup_table()
	mw = o.matrix_world
	P = np.array([[tuple(mw @ l.vert.co) for l in f.loops] for f in bm.faces])
	front, back = visibility(P)
	flip = [bm.faces[i] for i in np.where((back >= MIN_PIXELS) & (front < MIN_PIXELS))[0]]
	both = [bm.faces[i] for i in np.where((back >= MIN_PIXELS) & (front >= MIN_PIXELS))[0]]
	bmesh.ops.reverse_faces(bm, faces=flip)
	dup = bmesh.ops.duplicate(bm, geom=both)
	bmesh.ops.reverse_faces(bm, faces=[g for g in dup["geom"] if isinstance(g, bmesh.types.BMFace)])
	if "--floor" in args:
		add_floor(bm, mw)
		bmesh.ops.triangulate(bm, faces=bm.faces[:])
	total = len(bm.faces)
	bm.to_mesh(o.data)
	bm.free()
	o.data.update()
	print("@@ %s: %d faces invertidas, %d ganharam verso, %d faces agora" % (args[0], len(flip), len(both), total), flush=True)
	bpy.ops.wm.collada_export(filepath=dae, selected=True, apply_modifiers=True, triangulate=True, use_texture_copies=False)
	text = open(dae, encoding="utf-8").read()
	if text.count("<triangles") != 1 or 'set="1"' not in text:
		sys.exit("%s: exportou mal (um bloco <triangles> e o UV do AO)" % dae)
	args = [a for a in args if not a.startswith("--")]
	if len(args) > 1:
		sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
		import mesh_ao
		from tripo_structures import write_png, AO_SIZE
		size = max(o.dimensions)
		ao = mesh_ao.bake(dae, AO_SIZE, max(2.5, size * 0.12), True)
		write_png(os.path.join(MOD, "art/textures/skins", args[1]), np.repeat(ao[..., None], 3, axis=2))
		print("@@ AO refeito:", args[1], flush=True)


main()
