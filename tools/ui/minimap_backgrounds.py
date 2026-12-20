#!/usr/bin/env python3
"""Fundos redondos do minimapa, um por civ, feitos a partir do emblema dela.

Lê   art/textures/ui/session/portraits/emblems/emblem_<civ>.png
Grava art/textures/ui/session/icons/bkg/background_circle_<civ>.png (512 x 512)

O 0 A.D. desenha esse disco atrás do minimapa (MiniMapPanel.js:
session/icons/bkg/background_circle_<civ>.png). Aqui: placa de metal escuro
tingida com a cor do anel do emblema, o retrato do emblema em baixo-relevo
(dessaturado e escuro), vinheta e uma borda na cor da facção.

Uso (na pasta do mod):  python3 tools/ui/minimap_backgrounds.py [civ ...]
"""
import glob
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(MOD, "art/textures/ui/session/portraits/emblems/emblem_%s.png")
DST = os.path.join(MOD, "art/textures/ui/session/icons/bkg/background_circle_%s.png")
SIZE = 512
SKIP = {"random", "unification_thunder", "unification_ursh"}


def ring_color(img):
	"""Cor média do anel do emblema (raio 0,90 a 0,97)."""
	a = np.asarray(img.convert("RGBA").resize((256, 256)), dtype=np.float32)
	y, x = np.mgrid[0:256, 0:256]
	r = np.hypot(x - 127.5, y - 127.5) / 128
	mask = (r > 0.90) & (r < 0.97) & (a[..., 3] > 200)
	return a[mask][:, :3].mean(axis=0) / 255 if mask.any() else np.array([0.5, 0.5, 0.5])


def noise(rng, size, scale):
	"""Ruído suave (cinza 0..1) somando oitavas."""
	out = np.zeros((size, size), np.float32)
	amp, total = 1.0, 0.0
	s = scale
	while s <= size:
		layer = Image.fromarray((rng.random((s, s)) * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC)
		out += np.asarray(layer, np.float32) / 255 * amp
		total += amp
		amp *= 0.55
		s *= 2
	return out / total


def build(civ, seed):
	emblem = Image.open(SRC % civ).convert("RGBA")
	color = ring_color(emblem)
	rng = np.random.default_rng(seed)

	y, x = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
	c = (SIZE - 1) / 2
	r = np.hypot(x - c, y - c) / (SIZE / 2)

	# Placa: metal escuro, levemente tingido, com manchas e riscos.
	grain = noise(rng, SIZE, 4)
	fine = noise(rng, SIZE, 64)
	scratches = np.asarray(Image.fromarray((rng.random((SIZE, SIZE)) * 255).astype(np.uint8))
		.filter(ImageFilter.GaussianBlur(0.6)).resize((SIZE, SIZE)), np.float32) / 255
	base_lum = 0.10 + 0.07 * grain + 0.04 * fine + 0.02 * (scratches - 0.5)
	tint = 0.55 + 0.45 * color / max(color.max(), 1e-3)
	plate = base_lum[..., None] * tint[None, None, :] * 1.15

	# Retrato do emblema (sem o anel), dessaturado e escuro: baixo-relevo.
	inner = emblem.crop((22, 22, 234, 234)).resize((int(SIZE * 0.84),) * 2, Image.LANCZOS)
	arr = np.asarray(inner, np.float32) / 255
	gray = arr[..., :3] @ np.array([0.30, 0.59, 0.11], np.float32)
	tinted = (0.75 * gray[..., None] + 0.25 * arr[..., :3]) * tint[None, None, :]
	# Relevo: realce das bordas do retrato.
	edges = np.asarray(Image.fromarray((gray * 255).astype(np.uint8)).filter(ImageFilter.EMBOSS), np.float32) / 255 - 0.5
	tinted = np.clip(tinted * 0.42 + edges[..., None] * 0.10, 0, 1)
	portrait = np.zeros_like(plate)
	weight = np.zeros((SIZE, SIZE), np.float32)
	off = (SIZE - inner.size[0]) // 2
	sl = (slice(off, off + inner.size[1]), slice(off, off + inner.size[0]))
	portrait[sl] = tinted
	ri = r[sl] / 0.84
	weight[sl] = np.clip((1.0 - ri) / 0.25, 0, 1) ** 1.5 * arr[..., 3]
	img = plate * (1 - weight[..., None] * 0.85) + portrait * weight[..., None] * 0.85 + plate * weight[..., None] * 0.15 * 0.5

	# Vinheta e luz de cima.
	img *= (1.0 - 0.45 * np.clip(r - 0.35, 0, 1) ** 1.6)[..., None]
	img *= (1.0 + 0.10 * (c - y) / SIZE)[..., None]

	# Borda: aro na cor da facção, com chanfro claro por dentro e sombra.
	ring = np.clip(1 - np.abs(r - 0.955) / 0.022, 0, 1)
	bevel = np.clip(1 - np.abs(r - 0.928) / 0.008, 0, 1)
	shadow = np.clip(1 - np.abs(r - 0.905) / 0.02, 0, 1)
	img = img * (1 - 0.5 * shadow[..., None])
	img = img * (1 - ring[..., None]) + (color * 0.55 * (0.8 + 0.4 * grain[..., None])) * ring[..., None]
	img = img + bevel[..., None] * 0.10 * tint

	alpha = np.clip((1.0 - r) * SIZE / 2 / 1.5, 0, 1)
	out = np.dstack([np.clip(img, 0, 1), alpha])
	Image.fromarray((out * 255).astype(np.uint8), "RGBA").save(DST % civ)
	return color


def main(argv=None):
	civs = (sys.argv[1:] if argv is None else argv) or sorted(
		os.path.basename(p)[len("emblem_"):-4] for p in glob.glob(SRC % "*"))
	for i, civ in enumerate(civs):
		if civ in SKIP:
			continue
		color = build(civ, 1000 + i)
		print("%-28s cor do anel %s" % (civ, " ".join("%.2f" % v for v in color)))


if __name__ == "__main__":
	main()
