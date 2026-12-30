"""Praça da Ascensão: converte os modelos do usuário (GLB, com ou sem Draco) em
peças do jogo, sem Blender.

Prédios, muralha e escadas (PIECES), um modelo por arquivo: lê o GLB, escala em metros, reduz os triângulos, abre um atlas
novo e assa nele a cor e o brilho da malha original (vizinho mais próximo na
superfície), com relevo tirado da luminância.
Kits (KITS), várias peças pequenas lado a lado num arquivo: só separa cada uma,
com a malha e a textura originais (uma textura para o kit inteiro). Grava:
  - art/meshes/props/ascension/<peça>.dae
  - art/textures/skins/props/ascension/<peça ou kit>.png, _norm.png e _spec.png
  - tools/dow/ascension_models.json (medidas, lidas por gen_ascension.py)

Os GLB são procurados em refs/ascension/ e na raiz do mod.

Precisa de: numpy pillow scipy DracoPy xatlas fast-simplification (pip)
Uso (na pasta do mod):  python3 tools/dow/ascension_models.py [peça ou kit ...]
"""
import io
import json
import os
import struct
import sys

import DracoPy
import fast_simplification
import numpy as np
import xatlas
from PIL import Image, ImageFilter
from scipy.spatial import cKDTree

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT_JSON = os.path.join(MOD, "tools", "dow", "ascension_models.json")

# Desnível entre andares, em metros. O pathfinder só barra inclinação acima de
# 1,0 por tile de 4 m: com menos de 4 m, todo barranco seria caminho.
LEVEL = 6.0

# peça: arquivo, escala (x, altura, fundo), triângulos, lado da textura.
#   origin: ponto do modelo (x, y, z do GLB) que vira a origem da peça, e
#   base: altura da base do modelo em relação ao chão da origem;
#   crop: só os triângulos com x acima deste valor;
#   flames: (x, z) dos pináculos com chama, dos dois lados (pontos prop-flame_N).
# As escadas têm a origem no meio da rampa, meio andar acima da rua: o pé dos
# degraus e o patamar caem nas bordas da rampa do terreno (RAMPS).
# A muralha fica no meio do barranco (um tile) e é funda o bastante para cobri-lo.
PIECES = {
	"asc_cathedral": dict(src="cathedral", scale=(36, 36, 36), tris=9000, tex=2048),
	"asc_dome": dict(src="skull_dome_building", scale=(21, 21, 21), tris=9000, tex=2048),
	"asc_rampart": dict(src="fortress_wall", scale=(8.05, 11.6, 25), tris=2200, tex=1024, base=-LEVEL / 2 - 0.2),
	"asc_rampart_half": dict(src="fortress_wall", scale=(8.05, 11.6, 25), tris=1300, tex=1024, base=-LEVEL / 2 - 0.2, crop=0.0),
	"asc_rampart_post": dict(src="fortress_wall", scale=(24, 12.4, 27), tris=500, tex=512, base=-LEVEL / 2 - 0.2, crop=0.86),
	"asc_stairs": dict(src="monumental_staircase", scale=(14.5, LEVEL / 0.779, 12), tris=3600, tex=1024, base=-LEVEL / 2, origin=(0, 0, 0),
		flames=[(0.74, 0.6), (0.68, -0.52)]),
	"asc_stairs_narrow": dict(src="staircase", scale=(8.5, LEVEL / 1.736, 8 / 0.85), tris=2600, tex=1024, base=-LEVEL / 2, origin=(0, 0, -0.025),
		flames=[(0.65, 0.5), (0.62, -0.5)]),
}

# kits: a prancha de frente tem duas fileiras; row é a altura que as separa.
#   peça: (fileira de cima?, x de, x até, escala em metros)
KITS = {
	"asc_kit_imperial": dict(src="imperial asset 3d model", row=0.46, tex=2048, pieces={
		"asc_statue": (True, -0.51, -0.28, 30), "asc_aquila": (True, -0.28, 0.09, 52),
		"asc_banner": (True, 0.09, 0.30, 20), "asc_obelisk": (True, 0.30, 0.51, 26),
		"asc_brazier": (False, -0.51, -0.18, 15), "asc_lamp": (False, -0.18, 0.0, 20),
		"asc_lamp_tower": (False, 0.0, 0.22, 24), "asc_reliquary": (False, 0.22, 0.51, 18),
	}),
	"asc_kit_barrier": dict(src="military barrier 3d model", row=0.088, tex=2048, pieces={
		"asc_sandbags": (True, -0.51, -0.235, 36), "asc_concrete": (True, -0.235, -0.015, 36),
		"asc_metal": (True, -0.015, 0.26, 36), "asc_crates": (True, 0.26, 0.51, 36),
		"asc_sandbags_low": (False, -0.51, -0.235, 36), "asc_concrete_low": (False, -0.235, -0.015, 36),
		"asc_metal_low": (False, -0.015, 0.26, 36), "asc_crate": (False, 0.26, 0.51, 36),
	}),
}


def find(name):
	for folder in ("refs/ascension", "refs/manufactorum", "."):
		path = os.path.join(MOD, folder, name + ".glb")
		if os.path.isfile(path):
			return path
	raise SystemExit("falta o modelo %s.glb (refs/ascension/ ou raiz do mod)" % name)


def load(path):
	data = open(path, "rb").read()
	n = struct.unpack("<I", data[12:16])[0]
	head = json.loads(data[20:20 + n])
	blob = data[20 + n + 8:]

	def view(i):
		v = head["bufferViews"][i]
		o = v.get("byteOffset", 0)
		return blob[o:o + v["byteLength"]]
	prim = head["meshes"][0]["primitives"][0]
	images = [np.asarray(Image.open(io.BytesIO(view(i["bufferView"]))).convert("RGB")) for i in head["images"]]

	def accessor(i):
		a = head["accessors"][i]
		width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]
		kind = {5126: "<f4", 5125: "<u4", 5123: "<u2"}[a["componentType"]]
		return np.frombuffer(view(a["bufferView"]), kind, a["count"] * width, a.get("byteOffset", 0)).reshape(-1, width)
	if "KHR_draco_mesh_compression" not in prim.get("extensions", {}):
		at = prim["attributes"]
		return accessor(at["POSITION"]).astype(float), accessor(prim["indices"]).reshape(-1, 3).astype(int), accessor(at["TEXCOORD_0"]).astype(float), images
	mesh = DracoPy.decode(view(prim["extensions"]["KHR_draco_mesh_compression"]["bufferView"]))
	return np.array(mesh.points, float), np.array(mesh.faces, int), np.array(mesh.tex_coord, float), images


def face_normals(p, f):
	n = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
	area = np.linalg.norm(n, axis=1)
	return n / np.maximum(area, 1e-12)[:, None], area


def simplify(p, f, target):
	# solda as costuras de UV: senão elas travam a redução
	_, first, inv = np.unique(np.round(p, 5), axis=0, return_index=True, return_inverse=True)
	p, f = p[first], inv.reshape(-1)[f]
	f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
	if len(f) > target:
		p, f = fast_simplification.simplify(p.astype(np.float32), f.astype(np.int32), target_count=target, agg=4)
	p, f = np.asarray(p, float), np.asarray(f, int)
	return p, f[face_normals(p, f)[1] > 1e-6]


def corner_normals(p, f, limit=0.77):
	"""Normal por canto: média das faces vizinhas a menos de ~40 graus (arestas vivas)."""
	n, area = face_normals(p, f)
	around = [[] for _ in range(len(p))]
	for i, tri in enumerate(f):
		for v in tri:
			around[v].append(i)
	out = np.empty((len(f), 3, 3))
	for i, tri in enumerate(f):
		for c, v in enumerate(tri):
			near = np.array(around[v])
			near = near[n[near] @ n[i] > limit]
			s = (n[near] * area[near, None]).sum(0)
			out[i, c] = s / max(np.linalg.norm(s), 1e-12) if len(near) else n[i]
	return out


def bake(p, f, uv, hi_p, hi_f, hi_uv, images, size, reach=None, shade=None):
	"""Cor e brilho da malha original em cada texel do atlas novo.
	reach: peso da normal na busca, em metros; shade(posição): escurece a cor."""
	rng = np.random.default_rng(1)
	hn, area = face_normals(hi_p, hi_f)
	count = 2600000
	pick = rng.choice(len(hi_f), count, p=area / area.sum())
	r = rng.random((count, 2))
	s = np.sqrt(r[:, :1])
	w = np.hstack([1 - s, s * (1 - r[:, 1:]), s * r[:, 1:]])[..., None]
	src = (hi_p[hi_f[pick]] * w).sum(1)
	src_uv = (hi_uv[hi_f[pick]] * w).sum(1) % 1
	# a normal entra na distância: o avesso de uma parede fina não vaza para a frente
	k = reach or np.ptp(hi_p, axis=0).max() * 0.02
	tree = cKDTree(np.hstack([src, hn[pick] * k]))

	n, _ = face_normals(p, f)
	pos, nor, where = [], [], []
	for i, tri in enumerate(uv[:len(f)]):
		t = tri * size
		x0, y0 = np.maximum(np.floor(t.min(0)).astype(int) - 1, 0)
		x1, y1 = np.minimum(np.ceil(t.max(0)).astype(int) + 1, size - 1)
		gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
		q = np.stack([gx.ravel() + 0.5, gy.ravel() + 0.5], 1)
		e0, e1, d = t[1] - t[0], t[2] - t[0], q - t[0]
		den = e0[0] * e1[1] - e0[1] * e1[0]
		if abs(den) < 1e-9:
			continue
		b1 = (d[:, 0] * e1[1] - d[:, 1] * e1[0]) / den
		b2 = (e0[0] * d[:, 1] - e0[1] * d[:, 0]) / den
		# meia folga de texel para cobrir as bordas do triângulo
		tol = 0.75 * max(np.linalg.norm(e0), np.linalg.norm(e1), np.linalg.norm(e1 - e0)) / abs(den)
		ok = (b1 > -tol) & (b2 > -tol) & (b1 + b2 < 1 + tol)
		b1, b2 = b1[ok, None], b2[ok, None]
		pos.append(p[f[i, 0]] * (1 - b1 - b2) + p[f[i, 1]] * b1 + p[f[i, 2]] * b2)
		nor.append(np.repeat(n[i][None], len(b1), 0))
		where.append(gy.ravel()[ok] * size + gx.ravel()[ok])
	pos, nor, where = np.concatenate(pos), np.concatenate(nor), np.concatenate(where)
	_, near = tree.query(np.hstack([pos, nor * k]), workers=3)
	out = []
	for img in images:
		h, wd = img.shape[:2]
		texel = img[(src_uv[near, 1] * (h - 1)).astype(int), (src_uv[near, 0] * (wd - 1)).astype(int)]
		if shade and img is images[0]:
			texel = np.clip(texel * shade(pos)[:, None], 0, 255)
		full = np.zeros((size * size, 3), np.uint8)
		full[where] = texel
		out.append(full.reshape(size, size, 3))
	used = np.zeros(size * size, bool)
	used[where] = True
	# margem: espalha a cor da borda dos recortes pelo resto do atlas (mipmaps)
	from scipy.ndimage import distance_transform_edt
	iy, ix = distance_transform_edt(~used.reshape(size, size), return_distances=False, return_indices=True)
	return [o[iy, ix] for o in out]


def textures(name, base, orm, group="ascension", glow=None):
	"""glow: máscara 0..1 do que tem luz própria (vai no alfa do _spec)."""
	folder = os.path.join(MOD, "art", "textures", "skins", "props", group)
	os.makedirs(folder, exist_ok=True)
	img = Image.fromarray(base)
	img.save(os.path.join(folder, name + ".png"))
	half = max(512, img.width // 2)
	lum = np.asarray(img.convert("L").resize((half, half), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.0)), float) / 255
	gy, gx = np.gradient(lum)
	nrm = np.stack([-gx * 10, gy * 10, np.ones_like(lum)], -1)
	nrm = nrm / np.linalg.norm(nrm, axis=-1, keepdims=True) * 0.5 + 0.5
	Image.fromarray((nrm * 255).astype(np.uint8)).save(os.path.join(folder, name + "_norm.png"))
	# glTF: verde = aspereza, azul = metal
	o = np.asarray(Image.fromarray(orm).resize((half, half), Image.LANCZOS), float) / 255
	spec = np.clip((1 - o[..., 1]) * (0.35 + 0.65 * o[..., 2]) * 0.8 + 0.05, 0, 1)
	layers = [spec] * 3
	if glow is not None:
		small = Image.fromarray((glow * 255).astype(np.uint8)).resize((half, half), Image.LANCZOS)
		layers.append(1 - np.asarray(small, float) / 255)
	Image.fromarray((np.stack(layers, -1) * 255).astype(np.uint8)).save(os.path.join(folder, name + "_spec.png"))


def write_dae(name, p, f, normals, uv, flames=(), group="ascension", tool="ascension_models.py"):
	def source(sid, data, params):
		return ('<source id="%s"><float_array id="%s-array" count="%d">%s</float_array><technique_common>'
			'<accessor source="#%s-array" count="%d" stride="%d">%s</accessor></technique_common></source>') % (
			sid, sid, data.size, " ".join("%.5g" % v for v in data.ravel()), sid, len(data), data.shape[1],
			"".join('<param name="%s" type="float"/>' % c for c in params))
	nn, ni = np.unique(np.round(normals.reshape(-1, 3), 3), axis=0, return_inverse=True)
	tt, ti = np.unique(np.round(uv.reshape(-1, 2), 6), axis=0, return_inverse=True)
	idx = np.stack([f.ravel(), ni.ravel(), ti.ravel()], 1)
	path = os.path.join(MOD, "art", "meshes", "props", group, name + ".dae")
	os.makedirs(os.path.dirname(path), exist_ok=True)
	with open(path, "w", encoding="utf-8") as out:
		out.write("""<?xml version="1.0" encoding="utf-8"?>
<!-- Gerado por tools/dow/%s (modelo do usuário) -->
<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">
<asset><created>2026-12-29T00:00:00</created><modified>2026-12-29T00:00:00</modified><unit name="meter" meter="1"/><up_axis>Z_UP</up_axis></asset>
<library_effects><effect id="m-fx"><profile_COMMON><technique sid="common"><lambert><diffuse><color>0.8 0.8 0.8 1</color></diffuse></lambert></technique></profile_COMMON></effect></library_effects>
<library_materials><material id="m" name="m"><instance_effect url="#m-fx"/></material></library_materials>
<library_geometries><geometry id="g" name="%s"><mesh>
%s
%s
%s
<vertices id="g-v"><input semantic="POSITION" source="#g-p"/></vertices>
<triangles material="m" count="%d"><input semantic="VERTEX" source="#g-v" offset="0"/><input semantic="NORMAL" source="#g-n" offset="1"/><input semantic="TEXCOORD" source="#g-t" offset="2" set="0"/><p>%s</p></triangles>
</mesh></geometry></library_geometries>
<library_visual_scenes><visual_scene id="Scene" name="Scene"><node id="%s" name="%s" type="NODE"><matrix sid="transform">1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1</matrix><instance_geometry url="#g"><bind_material><technique_common><instance_material symbol="m" target="#m"><bind_vertex_input semantic="UVMap" input_semantic="TEXCOORD" input_set="0"/></instance_material></technique_common></bind_material></instance_geometry>%s</node></visual_scene></library_visual_scenes>
<scene><instance_visual_scene url="#Scene"/></scene>
</COLLADA>
""" % (tool, name, source("g-p", p, "XYZ"), source("g-n", nn, "XYZ"), source("g-t", tt, "ST"), len(f), " ".join(map(str, idx.ravel())), name, name, "".join(
			'<node id="prop-flame_%d" name="prop-flame_%d" type="NODE"><matrix sid="transform">1 0 0 %.3f 0 1 0 %.3f 0 0 1 %.3f 0 0 0 1</matrix></node>'
			% ((i, i) + tuple(v)) for i, v in enumerate(flames))))


def build(name):
	o = PIECES[name]
	p, f, uv, images = load(find(o["src"]))
	if "crop" in o:
		f = f[p[f].mean(1)[:, 0] > o["crop"]]
	used = p[np.unique(f)]
	lo, hi = used.min(0), used.max(0)
	origin = np.array(o.get("origin", ((lo[0] + hi[0]) / 2, 0, (lo[2] + hi[2]) / 2)), float)
	origin[1] = lo[1]
	p = (p - origin) * np.array(o["scale"], float)
	p[:, 1] += o.get("base", 0)
	p = np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1)   # Z para cima, frente em -Y (como os outros prédios)
	lp, lf = simplify(p, f, o["tris"])
	flames = []
	for fx, fz in o.get("flames", ()):
		for side in (-1, 1):
			x, y = (side * fx - origin[0]) * o["scale"][0], -(fz - origin[2]) * o["scale"][2]
			near = p[np.hypot(p[:, 0] - x, p[:, 1] - y) < 1.3]
			flames.append(near[near[:, 2].argmax()])
	atlas = xatlas.Atlas()
	atlas.add_mesh(lp.astype(np.float32), lf.astype(np.uint32))
	pack = xatlas.PackOptions()
	pack.resolution, pack.padding, pack.bilinear = o["tex"], 3, True
	atlas.generate(pack_options=pack)
	remap, tris, auv = atlas[0]
	# o empacotador pode passar um pouco do quadrado pedido: reescala para 0..1
	auv = np.asarray(auv, float) * np.array([atlas.width, atlas.height]) / max(atlas.width, atlas.height)
	lf, tuv = np.asarray(remap)[tris].astype(int), auv[tris]
	base, orm = bake(lp, lf, tuv, p, f, uv, images, o["tex"])
	textures(name, base, orm)
	write_dae(name, lp, lf, corner_normals(lp, lf), np.stack([tuv[..., 0], 1 - tuv[..., 1]], -1), flames)
	return {"src": o["src"] + ".glb", "tris": len(lf), "tris_original": len(f), "flames": len(flames),
		"min": lp.min(0).round(3).tolist(), "max": lp.max(0).round(3).tolist()}


def build_kit(kit):
	o = KITS[kit]
	p, f, uv, images = load(find(o["src"]))
	base = np.asarray(Image.fromarray(images[0]).resize((o["tex"],) * 2, Image.LANCZOS))
	# sem mapa de aspereza no arquivo: um só para o kit (meio fosco, metálico no claro)
	textures(kit, base, np.stack([base[..., 0] * 0, 255 - base.min(-1) // 2, base[..., 0] * 0 + 110], -1).astype(np.uint8))
	# ilhas conexas (vértices soldados): cada uma vai inteira para uma peça
	from scipy.sparse import coo_matrix
	from scipy.sparse.csgraph import connected_components
	_, weld = np.unique(np.round(p, 5), axis=0, return_inverse=True)
	wf = weld.reshape(-1)[f]
	n = wf.max() + 1
	island = connected_components(coo_matrix((np.ones(len(f) * 2), (wf[:, [0, 1]].ravel(), wf[:, [1, 2]].ravel())), shape=(n, n)), directed=False)[1][wf[:, 0]]
	corner = p[f][..., :2].reshape(-1, 2)
	lo, hi = np.full((island.max() + 1, 2), np.inf), np.full((island.max() + 1, 2), -np.inf)
	np.minimum.at(lo, np.repeat(island, 3), corner)
	np.maximum.at(hi, np.repeat(island, 3), corner)
	middle = (lo + hi) / 2
	out = {}
	for name, (upper, x0, x1, scale) in o["pieces"].items():
		mx, my = middle[island].T
		part = f[(mx >= x0) & (mx < x1) & ((my > o["row"]) == upper)]
		used, inv = np.unique(part, return_inverse=True)
		q, t = p[used], inv.reshape(-1, 3)
		lo, hi = q.min(0), q.max(0)
		q = (q - [(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]) * scale
		q = np.stack([q[:, 0], -q[:, 2], q[:, 1]], 1)
		tuv = uv[used][t]
		write_dae(name, q, t, corner_normals(q, t), np.stack([tuv[..., 0], 1 - tuv[..., 1]], -1))
		out[name] = {"src": o["src"] + ".glb", "texture": kit, "tris": len(t), "tris_original": len(t),
			"min": q.min(0).round(3).tolist(), "max": q.max(0).round(3).tolist()}
	return out


def main():
	report = json.load(open(OUT_JSON)) if os.path.exists(OUT_JSON) else {}
	for name in sys.argv[1:] or list(PIECES) + list(KITS):
		done = build_kit(name) if name in KITS else {name: build(name)}
		report.update(done)
		for piece, e in done.items():
			print(piece, e, flush=True)
		with open(OUT_JSON, "w") as out:
			json.dump(report, out, indent=1, sort_keys=True)
			out.write("\n")


if __name__ == "__main__":
	main()
