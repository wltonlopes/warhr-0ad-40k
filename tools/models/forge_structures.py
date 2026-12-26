"""Prédios do Adeptus Mechanicus em low poly de linhas retas, com a pintura
uniforme (no lugar do modo "repack" do tools/models/lowpoly_bake.py).

O atlas do triverse picava cada prédio em milhares de ilhas minúsculas: de
perto a cor era um borrão. Aqui:
  1. a malha baixa sai da original e é endireitada (paredes, pisos e degraus
     quase alinhados aos eixos vão para o plano exato) antes de reduzir;
  2. UV novo, de poucas ilhas grandes, com a cor da original assada nele;
  3. a cor vira material liso (ferro, vermelho de Marte, latão, fornalha,
     plasma, branco dos emblemas) e o detalhe é pintado pela posição no
     prédio: chapas com juntas e rebites, grades da fornalha, anéis do
     plasma, quinas realçadas e fuligem no pé;
  4. relevo (geometria e juntas), brilho e AO como nos outros prédios.

Uso (Blender 2.80, na pasta do mod; <trabalho>/dl_legion/<nome>/ de
tools/models/legion_kits.py):
  env -u PYTHONPATH blender -b --python tools/models/forge_structures.py -- <trabalho>/dl_legion nome[:gun] ...
"""
import glob
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tripo_structures as TS  # noqa: E402

_src = open(os.path.join(HERE, "lowpoly_bake.py"), encoding="utf-8").read()
LB = {"__file__": os.path.join(HERE, "lowpoly_bake.py"), "__name__": "lowpoly_bake"}
exec(compile(_src[:_src.index("\ndef main():")], "lowpoly_bake.py", "exec"), LB)
MOD = TS.MOD
log = LB["log"]
SIDE = 2048


def straighten(o, angle=20.0, reach=0.3, rounds=4):
	"""Linhas retas: as faces vizinhas viradas quase para o mesmo eixo formam
	um pano, e os vértices do pano vão para o plano dele (média pela área), no
	máximo reach metros. Onde panos de eixos diferentes se encontram, a quina
	fica viva."""
	bm = bmesh.new()
	bm.from_mesh(o.data)
	bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.004)
	cos = math.cos(math.radians(angle))
	for _ in range(rounds):
		bm.normal_update()
		bm.faces.ensure_lookup_table()
		kind = {}
		for f in bm.faces:
			n = f.normal
			k = max(range(3), key=lambda i: abs(n[i]))
			if abs(n[k]) >= cos:
				kind[f] = (k, n[k] > 0)
		seen, moves = set(), {}
		for f in kind:
			if f in seen:
				continue
			axis = kind[f][0]
			group, stack = [], [f]
			seen.add(f)
			while stack:
				g = stack.pop()
				group.append(g)
				for e in g.edges:
					for h in e.link_faces:
						# o degrau (mesma direção, outro plano) não entra no pano
						if h not in seen and kind.get(h) == kind[f] and abs(h.calc_center_median()[axis] - g.calc_center_median()[axis]) < reach:
							seen.add(h)
							stack.append(h)
			area = sum(g.calc_area() for g in group)
			if area < 0.15:
				continue
			plane = sum(g.calc_center_median()[axis] * g.calc_area() for g in group) / area
			for g in group:
				for v in g.verts:
					if abs(v.co[axis] - plane) <= reach:
						moves.setdefault((v, axis), []).append((plane, area))
		for (v, axis), ps in moves.items():
			v.co[axis] = max(ps, key=lambda p: p[1])[0]
	bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.004)
	bm.to_mesh(o.data)
	bm.free()
	o.data.update()


def make_low(high, target):
	low = high.copy()
	low.data = high.data.copy()
	bpy.context.scene.collection.objects.link(low)
	for layer in list(low.data.uv_layers):
		low.data.uv_layers.remove(layer)
	low.data.materials.clear()
	bpy.context.view_layer.objects.active = low

	def apply(kind, **kw):
		m = low.modifiers.new("m", kind)
		for k, v in kw.items():
			setattr(m, k, v)
		bpy.ops.object.modifier_apply(modifier=m.name)

	straighten(low)
	apply("DECIMATE", decimate_type="DISSOLVE", angle_limit=math.radians(4.0))
	apply("TRIANGULATE")
	mid = len(low.data.polygons)
	if mid > target:
		apply("DECIMATE", ratio=target / mid, use_collapse_triangulate=True)
	straighten(low, angle=14.0, reach=0.18, rounds=2)
	apply("TRIANGULATE")
	TS.clean_mesh(low)
	# a limpeza pode juntar triângulos degenerados em polígonos: triângulos de novo
	bm = bmesh.new()
	bm.from_mesh(low.data)
	bmesh.ops.triangulate(bm, faces=bm.faces[:])
	bm.to_mesh(low.data)
	bm.free()
	log("endireitada: %d -> %d triângulos" % (mid, len(low.data.polygons)))
	for p in low.data.polygons:
		p.use_smooth = True
	low.data.use_auto_smooth = True
	low.data.auto_smooth_angle = math.radians(32)
	return low


# ------------------------------------------------------------------ pintura
def texel_maps(o, side):
	"""Por texel do UV: posição, normal da face e distância (m) à quina viva
	mais próxima; linha 0 embaixo."""
	me = o.data
	uv = me.uv_layers[0].data
	bm = bmesh.new()
	bm.from_mesh(me)
	bm.faces.ensure_lookup_table()
	sharp = {e for e in bm.edges if (len(e.link_faces) != 2 or e.calc_face_angle(0.0) > math.radians(65)) and e.calc_length() > 1.1}
	pos = np.zeros((side, side, 3), np.float32)
	nor = np.zeros((side, side, 3), np.float32)
	edge = np.full((side, side), 9.0, np.float32)
	mask = np.zeros((side, side), bool)
	for f, poly in zip(bm.faces, me.polygons):
		t = np.array([uv[i].uv[:] for i in poly.loop_indices], float) * side
		p = np.array([me.vertices[i].co[:] for i in poly.vertices], float)
		x0, y0 = np.maximum(np.floor(t.min(0)).astype(int) - 1, 0)
		x1, y1 = np.minimum(np.ceil(t.max(0)).astype(int) + 1, side - 1)
		a, b, c = t
		den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
		if abs(den) < 1e-9 or x1 < x0 or y1 < y0:
			continue
		xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
		l1 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / den
		l2 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / den
		l3 = 1 - l1 - l2
		m = (l1 >= -0.02) & (l2 >= -0.02) & (l3 >= -0.02)
		if not m.any():
			continue
		P = l1[m][:, None] * p[0] + l2[m][:, None] * p[1] + l3[m][:, None] * p[2]
		yy, xx = (ys[m] - 0.5).astype(int), (xs[m] - 0.5).astype(int)
		pos[yy, xx] = P
		nor[yy, xx] = f.normal[:]
		mask[yy, xx] = True
		d = np.full(len(P), 9.0)
		for e in f.edges:
			if e in sharp:
				q, r = np.array(e.verts[0].co[:]), np.array(e.verts[1].co[:])
				k = r - q
				s = np.clip((P - q) @ k / max(k @ k, 1e-9), 0, 1)
				d = np.minimum(d, np.linalg.norm(P - q - s[:, None] * k, axis=1))
		edge[yy, xx] = d
	bm.free()
	return pos, nor, edge, mask


def box(a, r):
	"""Média (2r+1) x (2r+1)."""
	for ax in (0, 1):
		c = np.cumsum(np.insert(np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in range(a.ndim)], mode="edge"), 0, 0, axis=ax), axis=ax, dtype=np.float64)
		n = a.shape[ax]
		a = (np.take(c, range(2 * r + 2, 2 * r + 2 + n), axis=ax) - np.take(c, range(1, n + 1), axis=ax)) / (2 * r + 1)
	return a.astype(np.float32)


def noise(p, scale, seed):
	q = p * scale
	i = np.floor(q).astype(np.int64)
	f = q - i
	f = f * f * (3 - 2 * f)
	out = 0
	for dx in (0, 1):
		for dy in (0, 1):
			for dz in (0, 1):
				h = ((i[..., 0] + dx) * 73856093) ^ ((i[..., 1] + dy) * 19349663) ^ ((i[..., 2] + dz) * 83492791) ^ (seed * 2654435761)
				h = (h ^ (h >> 13)) * 1274126177
				w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
				out = out + w * (((h ^ (h >> 16)) & 0xFFFF) / 65535.0)
	return out


IRON, RED, BRASS, GLOW, BLUE, WHITE, STEEL = range(7)
PALETTE = np.array(((0.33, 0.315, 0.31), (0.64, 0.12, 0.08), (0.72, 0.52, 0.22), (1.0, 0.55, 0.13), (0.22, 0.72, 0.90),
	(0.88, 0.84, 0.74), (0.42, 0.405, 0.39)), np.float32)


def classify(C, mask):
	"""Material de cada texel pela cor assada, depois uniformizado pela maioria
	em volta (some o mosqueado)."""
	mx, mn = C.max(2), C.min(2)
	sat = (mx - mn) / np.maximum(mx, 1e-4)
	d = np.maximum(mx - mn, 1e-4)
	r, g, b = C[..., 0], C[..., 1], C[..., 2]
	hue = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) / 6.0
	cls = np.zeros(mx.shape, np.int8)
	red = ((hue < 0.035) | (hue > 0.93)) & (sat > 0.55) & (mx > 0.22)
	cls[red] = RED
	cls[(hue >= 0.055) & (hue < 0.16) & (sat > 0.35) & (mx > 0.36)] = BRASS
	cls[(hue >= 0.035) & (hue < 0.15) & (sat > 0.7) & (mx > 0.75)] = GLOW
	cls[(hue > 0.47) & (hue < 0.66) & (sat > 0.4) & (mx > 0.3)] = BLUE
	cls[(mx > 0.40) & (sat < 0.28)] = STEEL
	cls[(mx > 0.70) & (sat < 0.22)] = WHITE
	score = np.stack([box((cls == k).astype(np.float32) * mask, 6) for k in range(7)])
	# o branco (emblemas, traços finos) não é engolido pela maioria
	score[STEEL] *= 0.7
	score[BRASS] *= 0.8
	out = np.where(score.max(0) > 0, score.argmax(0), IRON)
	# o branco (emblemas, traços finos) fica exatamente como na pintura
	out[cls == WHITE] = WHITE
	return out


def paint(C, pos, nor, edge, mask):
	cls = classify(C, mask)
	lum = C @ np.array((0.299, 0.587, 0.114), np.float32)
	low = box(lum * mask, 14) / np.maximum(box(mask.astype(np.float32), 14), 1e-3)
	fine = np.clip((lum - box(lum * mask, 4) / np.maximum(box(mask.astype(np.float32), 4), 1e-3)), -0.2, 0.2)
	# eixos do pano: u ao longo da parede, v para cima (ou y nos telhados)
	ax = np.abs(nor).argmax(2)
	u = np.where(ax == 0, pos[..., 1], pos[..., 0])
	v = np.where(ax == 2, pos[..., 1], pos[..., 2])
	flat = ax == 2

	def seam(x, step, width=0.035):
		f = np.mod(x, step)
		return np.minimum(f, step - f) < width

	row_h, plate_w = 1.15, 1.9
	row = np.floor(v / row_h)
	u2 = u + np.mod(row, 2) * plate_w / 2
	joint = seam(v, row_h) | seam(u2, plate_w)
	lip = (seam(v - 0.06, row_h, 0.025) | seam(u2 - 0.06, plate_w, 0.025)) & ~joint
	du = np.minimum(np.mod(u2 - 0.2, plate_w), plate_w - np.mod(u2 - 0.2, plate_w))
	du2 = np.minimum(np.mod(u2 + 0.2, plate_w), plate_w - np.mod(u2 + 0.2, plate_w))
	dv = np.minimum(np.mod(v - 0.2, row_h), row_h - np.mod(v - 0.2, row_h))
	dv2 = np.minimum(np.mod(v + 0.2, row_h), row_h - np.mod(v + 0.2, row_h))
	rd = np.minimum(np.hypot(du, dv), np.minimum(np.hypot(du2, dv), np.minimum(np.hypot(du, dv2), np.hypot(du2, dv2))))
	rivet, rivet_dark = rd < 0.055, (rd >= 0.055) & (rd < 0.085)
	cell = np.stack((np.floor(u2 / plate_w), row, ax.astype(np.float32)), axis=-1)
	tone = 0.90 + 0.20 * noise(cell, 1.0, 3)
	grime = noise(pos, 0.9, 7) * 0.6 + noise(pos, 3.3, 11) * 0.4

	out = PALETTE[cls].copy()
	# sombra larga da pintura original (volumes) sem o borrão fino
	out *= np.clip(1.0 + 0.6 * (low - 0.22), 0.88, 1.22)[..., None]
	plates = (cls == IRON) | (cls == RED)
	out[plates] *= (tone * (0.92 + 0.16 * grime))[plates][:, None]
	out[plates & joint] *= 0.62
	out[plates & lip] *= 1.22
	out[plates & rivet_dark] *= 0.68
	out[plates & rivet] = out[plates & rivet] * 0.4 + np.array((0.36, 0.30, 0.22), np.float32)
	brass = cls == BRASS
	out[brass] *= (0.85 + 0.3 * grime)[brass][:, None]
	out[brass & seam(u, 0.42, 0.04) & ~flat] *= 0.62
	out[brass & seam(v, 0.7, 0.03)] *= 0.7
	# fornalha: grade escura sobre o fogo, mais clara no meio de cada vão
	glow = cls == GLOW
	heat = 1.0 - np.abs(np.mod(u, 0.36) / 0.36 - 0.5) * 2
	out[glow] = (np.array((0.85, 0.30, 0.05), np.float32) + heat[glow][:, None] * np.array((0.15, 0.45, 0.20), np.float32))
	out[glow & (seam(u, 0.36, 0.05) | seam(v, 0.9, 0.04))] *= 0.22
	blue = cls == BLUE
	wave = 0.5 + 0.5 * np.cos(v * 2 * math.pi / 0.34)
	out[blue] *= (0.62 + 0.5 * wave + 0.2 * noise(pos, 2.0, 5))[blue][:, None]
	white = cls == WHITE
	out[white] = np.clip(C[white] * 1.15, 0, 1)
	# um resto do desenho original (entalhes) e quinas vivas realçadas
	out[~white & ~glow] += (fine * 0.35)[~white & ~glow][:, None]
	rim = (edge < 0.06) & ~glow & ~blue & ~white
	metal = np.array((0.66, 0.52, 0.30), np.float32)
	out[rim] = out[rim] * 0.5 + metal * 0.5
	out[(edge >= 0.06) & (edge < 0.1) & ~glow & ~blue & ~white] *= 0.82
	# fuligem no pé e escorridos nas paredes
	soot = np.clip(1.0 - pos[..., 2] / 3.0, 0, 1) * 0.25
	streak = np.clip(noise(np.stack((u * 3.0, v * 0.25, ax.astype(np.float32)), axis=-1), 1.0, 17) - 0.55, 0, 1) * np.where(flat, 0.0, 0.35)
	out[~glow] *= (1.0 - soot - streak * (1 - soot))[~glow][:, None]
	height = np.where(plates & joint, 0.0, np.where(plates & rivet, 1.0, 0.6))
	return np.clip(out, 0, 1), height.astype(np.float32)


def dilate(img, mask, rounds=8):
	mask = mask.copy()
	img = np.where(mask[..., None], img, 0)
	for _ in range(rounds):
		acc = np.zeros_like(img)
		cnt = np.zeros(mask.shape, np.float32)
		for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
			acc += np.roll(np.roll(img, dy, 0), dx, 1)
			cnt += np.roll(np.roll(mask, dy, 0), dx, 1)
		grow = ~mask & (cnt > 0)
		img = np.where(grow[..., None], acc / np.maximum(cnt, 1)[..., None], img)
		mask |= grow
	return img


def build(name, folder, part=None):
	high, civ, size = LB["load_high"](name, folder)
	mount, out = None, name
	if name in TS.GUNS:
		part = part or "base"
		mount = TS.split_gun(high, TS.GUNS[name], part)
		if part == "gun":
			out += "_gun"
	target, side = LB["TARGET"][out][:2]
	tex_img = bpy.data.images.load(glob.glob(os.path.join(folder, "*basecolor*"))[0])
	low = make_low(high, target)
	TS.fix_inside_out(low)
	LB["unwrap"](low)
	skins = os.path.join(MOD, "art/textures/skins")
	rel = "structural/%s/%s" % (civ, out)
	LB["emission_material"](high, tex_img, False)
	color = LB["bake"](high, low, "color", side)
	C = LB["arr"](color)[..., :3].copy()
	geo = LB["arr"](LB["bake"](high, low, "normal", 1024, color=False))[..., :3]
	pos, nor, edge, mask = texel_maps(low, side)
	if os.environ.get("FORGE_DUMP"):
		np.savez(os.path.join(os.environ["FORGE_DUMP"], out + ".npz"), C=C, pos=pos, nor=nor, edge=edge, mask=mask)
	painted, height = paint(C, pos, nor, edge, mask)
	TS.write_png(os.path.join(skins, rel + ".png"), dilate(painted, mask))
	# relevo: o da geometria mais as juntas e rebites pintados; altura plana
	h = box(dilate(np.repeat(height[..., None], 3, axis=2), mask)[..., 0], 1)
	f = side // 1024
	if f > 1:
		h = h.reshape(1024, f, 1024, f).mean(axis=(1, 3))
	dy, dx = np.gradient(h)
	n = LB["resize"](geo, 1024) * 2 - 1
	n = n + np.dstack((-dx * 1.6, dy * 1.6, np.zeros_like(dx)))
	n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
	TS.write_png(os.path.join(skins, rel + "_norm.png"), np.dstack((n * 0.5 + 0.5, np.ones(n.shape[:2]))))
	# brilho: latão e quinas mais, o resto pouco
	lum = painted @ np.array((0.299, 0.587, 0.114), np.float32)
	spec = np.clip(0.05 + 0.55 * np.clip((lum - 0.2) / 0.5, 0, 1), 0, 1)
	TS.write_png(os.path.join(skins, rel + "_spec.png"), LB["resize"](np.repeat(dilate(np.repeat(spec[..., None], 3, axis=2), mask)[..., :1], 3, axis=2), min(side, 1024)))
	LB["high_ao"](high)
	LB["emission_material"](high, None, True)
	ao = LB["arr"](LB["bake"](high, low, "ao", 1024, color=False))
	TS.write_png(os.path.join(skins, "structural/%s/ao/%s.png" % (civ, out)), np.repeat(ao[..., :1], 3, axis=2))
	bpy.data.objects.remove(high)
	low.data.uv_layers.new(name="ao")
	low.data.uv_layers[0].active_render = True
	low.data.materials.clear()
	mat = bpy.data.materials.new(out)
	mat.use_nodes = True
	node = mat.node_tree.nodes.new("ShaderNodeTexImage")
	tex_abs = os.path.join(skins, rel + ".png")
	node.image = bpy.data.images.load(tex_abs)
	mat.node_tree.links.new(node.outputs["Color"], mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
	low.data.materials.append(mat)
	low.name = out
	bpy.ops.object.select_all(action="DESELECT")
	low.select_set(True)
	bpy.context.view_layer.objects.active = low
	mesh_rel = "structural/%s/%s.dae" % (civ, out)
	mesh_abs = os.path.join(MOD, "art/meshes", mesh_rel)
	bpy.ops.wm.collada_export(filepath=mesh_abs, selected=True, apply_modifiers=True, triangulate=True, use_texture_copies=False)
	text = open(mesh_abs, encoding="utf-8").read().replace(tex_abs, os.path.relpath(tex_abs, os.path.dirname(mesh_abs)))
	open(mesh_abs, "w", encoding="utf-8").write(text)
	if text.count("<triangles") != 1 or 'set="1"' not in text:
		sys.exit("%s: precisa de um bloco <triangles> e de dois UVs" % mesh_abs)
	pts = [v.co for v in low.data.vertices]
	lo = [round(min(p[i] for p in pts), 3) for i in range(3)]
	hi = [round(max(p[i] for p in pts), 3) for i in range(3)]
	tris = sum(len(p.vertices) - 2 for p in low.data.polygons)
	log("%s: %d triângulos, textura %d" % (out, tris, side))
	entry = {"mesh": mesh_rel, "texture": rel + ".png", "norm": rel + "_norm.png", "spec": rel + "_spec.png",
		"ao": "structural/%s/ao/%s.png" % (civ, out), "min": lo, "max": hi, "tris": tris, "baked": True}
	if part == "gun":
		entry["mount"] = mount
	return "%s_%s" % (civ, out), entry


def main():
	args = sys.argv[sys.argv.index("--") + 1:]
	work = os.path.abspath(args[0])
	for arg in args[1:]:
		name, _, part = arg.partition(":")
		key, entry = build(name, os.path.join(work, name), part or None)
		import fcntl
		with open(TS.REPORT + ".lock", "w") as lock:
			fcntl.flock(lock, fcntl.LOCK_EX)
			report = json.load(open(TS.REPORT, encoding="utf-8"))
			entry["tris_original"] = report.get(key, {}).get("tris_original", entry["tris"])
			report[key] = entry
			with open(TS.REPORT, "w", encoding="utf-8") as f:
				json.dump(report, f, indent="\t", sort_keys=True)


main()
