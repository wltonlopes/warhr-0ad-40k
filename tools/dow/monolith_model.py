"""Monólito dos Necrons (arma suprema móvel): modelo do usuário (monolito.glb).

  - os tocos de canhão tortos dos cantos são rebatidos para dentro do casco;
  - quatro canhões gauss iguais, modelados aqui, um no centro de cada lado
    (frente, esquerda, trás, direita), com o metal do próprio modelo e o
    miolo verde; a boca de cada um vai para monolith_model.json, de onde
    kit_units.py tira as armas laterais (SideWeapons.js);
  - o resto (redução, atlas, bake, relevo) é de ascension_models.py.

Grava art/meshes/props/necron/nc_monolith.dae, as texturas em
art/textures/skins/props/necron/ e tools/dow/monolith_model.json.
Precisa de: numpy pillow scipy DracoPy xatlas fast-simplification (pip)
Uso (na pasta do mod):  python3 tools/dow/monolith_model.py
"""
import json
import os

import numpy as np
import xatlas
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

import ascension_models as am
import manufactorum_models as mm

NAME, GROUP = "nc_monolith", "necron"
SCALE = 10.0        # metros por unidade do GLB (20 m de largura, 17 m de altura)
HOVER = 0.9         # flutua acima do chão
TRIS, TEX = 7000, 2048
STRIP = 512         # faixa a mais no pé da textura de origem: o metal e o verde dos canhões
HEIGHT = 0.16       # altura do eixo dos canhões (unidades do GLB)
# lado: (direção para fora no chão, em x e y da malha; a frente é -y)
SIDES = {"Front": (0, -1), "Left": (1, 0), "Back": (0, 1), "Right": (-1, 0)}


def flatten_stubs(p):
	"""Canhões tortos do modelo: os vértices que saem do casco voltam ao plano dele."""
	x, y, z = p.T
	wall = 0.655 - (z - 0.05) * 0.65
	side = (z > 0.03) & (z < 0.24) & (y > -0.28) & (y < 0.26) & (np.abs(x) > wall)
	p[side, 0] = (np.sign(x) * wall)[side]
	corner = (z > 0.03) & (z < 0.22) & (np.abs(x) > 0.36) & (np.abs(x) < 0.8)
	p[corner & (y < -0.40), 1] = -0.40
	p[corner & (y > 0.34), 1] = 0.34
	return p


def strip(images):
	"""Junta à textura uma faixa com as duas cores dos canhões; devolve os retângulos (u0, v0, u1, v1)."""
	h, w = images[0].shape[:2]
	base, orm = np.zeros((STRIP, w, 3), np.uint8), np.zeros((STRIP, w, 3), np.uint8)
	# metal: o recorte escuro e uniforme do próprio atlas, com a borda gasta clara das placas do modelo
	lum = images[0].mean(-1)
	cells = lum[:h // STRIP * STRIP, :w // STRIP * STRIP].reshape(h // STRIP, STRIP, -1, STRIP).transpose(0, 2, 1, 3).reshape(h // STRIP, -1, STRIP * STRIP)
	score = cells.std(-1) + 3 * np.abs(cells.mean(-1) - 48)
	i, j = np.unravel_index(score.argmin(), score.shape)
	tile = Image.fromarray(images[0][i * STRIP:(i + 1) * STRIP, j * STRIP:(j + 1) * STRIP])
	ImageDraw.Draw(tile).rectangle([0, 0, STRIP - 1, STRIP - 1], outline=(150, 156, 158), width=22)
	base[:, :STRIP] = np.asarray(tile)
	orm[:, :STRIP] = (0, 120, 170)
	# energia: verde mais claro no meio
	t = np.abs(np.linspace(-1, 1, STRIP))[:, None, None]
	base[:, STRIP:2 * STRIP] = (np.array([170, 255, 110]) * (1 - t) + np.array([50, 205, 25]) * t).astype(np.uint8)
	orm[:, STRIP:2 * STRIP] = (0, 90, 0)
	full, m = h + STRIP, 6
	rects = [((k * STRIP + m) / w, (h + m) / full, ((k + 1) * STRIP - m) / w, (full - m) / full) for k in (0, 1)]
	return [np.vstack([images[0], base]), np.vstack([images[1], orm])], h / full, rects


def box(l, f, z, tip=1.0):
	"""Caixa (lado, frente, altura); tip estreita a ponta da frente."""
	v, cl, cz = [], (l[0] + l[1]) / 2, (z[0] + z[1]) / 2
	for fi, k in ((f[0], 1.0), (f[1], tip)):
		for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
			v.append((cl + (l[a] - cl) * k, fi, cz + (z[b] - cz) * k))
	return v, [(0, 1, 2, 3), (5, 4, 7, 6), (1, 0, 4, 5), (2, 1, 5, 6), (3, 2, 6, 7), (0, 3, 7, 4)]


def rod(r, f, n=8):
	v = [(np.cos(a) * r, fi, np.sin(a) * r) for fi in f for a in np.arange(n) * 2 * np.pi / n + np.pi / n]
	return v, [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)] + [(n, n + a + 1, n + a, n) for a in range(1, n - 1)]


BARREL = 3.6
PARTS = [  # (peça, cor: 0 metal, 1 energia), em metros a partir da parede
	(box((-1.15, 1.15), (-3.0, 0.7), (-1.0, 0.95), 0.86), 0),       # alojamento
	(box((-1.35, 1.35), (-3.0, 1.25), (0.85, 1.2), 0.9), 0),        # capuz
	(box((-0.95, -0.55), (0.4, 3.0), (-0.5, 0.5), 0.6), 0), (box((0.55, 0.95), (0.4, 3.0), (-0.5, 0.5), 0.6), 0),   # hastes
	(rod(0.42, (0.4, 1.3)), 1), (rod(0.25, (1.2, BARREL)), 1),      # núcleo e feixe
]


def cannon(rects):
	pos, uvs = [], []
	for (v, faces), kind in PARTS:
		v, (u0, v0, u1, v1) = np.array(v, float), rects[kind]
		for q in faces:
			a, b, c, d = (v[i] for i in q)
			st = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
			for tri, t in (((a, b, c), (0, 1, 2)), ((a, c, d), (0, 2, 3))):
				if np.linalg.norm(np.cross(tri[1] - tri[0], tri[2] - tri[0])) > 1e-6:
					pos.append(tri)
					uvs.append([st[k] for k in t])
	pos, uvs = np.array(pos), np.array(uvs)
	return pos, uvs


def main():
	p, f, uv, images = am.load(am.find("monolito"))
	p = flatten_stubs(np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1))
	images, k, rects = strip(images)
	uv = uv % 1.0 * [1, k]
	p[:, 2] -= p[:, 2].min()
	axis = (HEIGHT + 0.8654) * SCALE + HOVER
	p = p * SCALE + [0, 0, HOVER]
	lp, lf = am.simplify(p, f, TRIS)

	gun_p, gun_uv = cannon(rects)
	centre = p[f].mean(1)
	add_p, add_uv, muzzles = [], [], {}
	for side, (dx, dy) in SIDES.items():
		out, across = np.array([dx, dy, 0.0]), np.array([-dy, dx, 0.0])
		near = centre[(np.abs(centre @ across) < 1.1) & (np.abs(centre[:, 2] - axis) < 0.9)] @ out
		wall = np.percentile(near[near > near.max() - 2.5], 60)
		q = gun_p[..., :1] * across + gun_p[..., 1:2] * out + gun_p[..., 2:] * [0, 0, 1] + out * wall + [0, 0, axis]
		# (lado, frente, altura) é um sistema canhoto: inverte as faces
		add_p.append(q[:, ::-1])
		add_uv.append(gun_uv[:, ::-1])
		tip = out * (wall + BARREL) + [0, 0, axis]
		muzzles[side] = {"wall": round(float(wall), 2), "muzzle": tip.round(2).tolist()}
	add_p, add_uv = np.concatenate(add_p).reshape(-1, 3), np.concatenate(add_uv).reshape(-1, 2)
	idx = np.arange(len(add_p)).reshape(-1, 3)
	hp, hf, huv = np.vstack([p, add_p]), np.vstack([f, idx + len(p)]), np.vstack([uv, add_uv])
	body = len(lf)
	lp, lf = np.vstack([lp, add_p]), np.vstack([lf, idx + len(lp)])

	atlas = xatlas.Atlas()
	atlas.add_mesh(lp.astype(np.float32), lf.astype(np.uint32))
	pack = xatlas.PackOptions()
	pack.resolution, pack.padding, pack.bilinear = TEX, 3, True
	atlas.generate(pack_options=pack)
	remap, tris, auv = atlas[0]
	auv = np.asarray(auv, float) * np.array([atlas.width, atlas.height]) / max(atlas.width, atlas.height)
	remap = np.asarray(remap)
	faces, tuv = remap[tris].astype(int), auv[tris]
	base, orm = am.bake(lp, faces, tuv, hp, hf, huv, images, TEX, reach=0.25)
	base = np.clip(255 * (base / 255.0) ** 0.85 * 1.05, 0, 255).astype(np.uint8)   # o metal some no escuro do mapa: clareia um pouco
	glow = np.clip(gaussian_filter(mm.glow_mask(base, ("green",)), 1.0) * 1.2, 0, 1)
	am.textures(NAME, base, orm, GROUP, glow)
	# pontos: 0 o cristal do topo, 1 o portal da frente, 2 a energia de trás, 3 embaixo, 4 a 7 as bocas (SIDES)
	points = [(0, 0.6, 14.6), (0, -5.6, 4.2), (0, 5.2, 4.2), (0, 0, 0.4)] + [m["muzzle"] for m in muzzles.values()]
	am.write_dae(NAME, lp, faces, am.corner_normals(lp, faces), np.stack([tuv[..., 0], 1 - tuv[..., 1]], -1), points, GROUP, "monolith_model.py")
	info = {"src": "monolito.glb", "tris": len(faces), "tris_original": len(f), "min": lp.min(0).round(2).tolist(), "max": lp.max(0).round(2).tolist(),
		"cannons": muzzles}
	json.dump(info, open(os.path.join(am.MOD, "tools", "dow", "monolith_model.json"), "w"), indent=1)
	print(info, "canhões:", len(faces) - body)


if __name__ == "__main__":
	main()
