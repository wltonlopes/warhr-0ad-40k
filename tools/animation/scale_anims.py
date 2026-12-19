#!/usr/bin/env python3
"""Animações bípedes num tamanho maior (Space Marines, Exterminadores...).

As animações do jogo (.psa) guardam, em cada quadro, a posição e a rotação de
cada osso no espaço do modelo: uma malha maior que o corpo do jogo fica com a
mão longe da arma, a cabeça acima do pescoço etc. Este script copia as
animações que um actor usa, multiplica as posições dos ossos pela escala
(o esqueleto todo cresce a partir do chão) e grava:

  art/animation/biped/<grupo>/<caminho original>.cached.psa
  art/variants/biped/<grupo>/<variante original>.xml   (apontando para elas)

O .psa sai com o nome de cache de arquivo (".dae.cached.psa"), que o jogo
carrega quando não há o .dae ao lado (como as animações do public.zip).

De onde vem cada animação: o .dae do mod (convertido pelo conversor do jogo,
check_dae.py) ou o .psa já convertido do jogo base (public.zip). Andar e
correr têm a velocidade ("speed") multiplicada pela escala: a passada maior
cobre mais chão.

O esqueleto da malha precisa estar na mesma escala: rig_infantry.py com
"anim_scale".

Uso (na pasta do mod):
  python3 tools/animation/scale_anims.py <grupo> <escala> <variante> [...]
  ex.: python3 tools/animation/scale_anims.py astartes 1.25 biped/assault_rifle/relax_1.xml biped/build.xml
"""
import glob
import os
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.normpath(os.path.join(HERE, "..", ".."))
GAME = (next(d for d in ["/snap/0ad/current"] + sorted(__import__("glob").glob("/snap/0ad/[0-9]*"), key=lambda p: int(p.rsplit("/", 1)[1]), reverse=True) if __import__("os").path.isfile(d + "/binaries/data/mods/public/public.zip")))

if "LD_LIBRARY_PATH" not in os.environ or "binaries/system" not in os.environ["LD_LIBRARY_PATH"]:
	# O conversor do jogo precisa das bibliotecas dele.
	os.environ["LD_LIBRARY_PATH"] = "%s/binaries/system:%s/usr/lib/x86_64-linux-gnu" % (GAME, GAME)
	os.execv(sys.executable, [sys.executable] + sys.argv)

sys.path.insert(0, HERE)
import check_dae  # noqa: E402

PUBLIC = zipfile.ZipFile(sorted(glob.glob("/snap/0ad/*/binaries/data/mods/public/public.zip"))[-1])
# Mod irmão com as animações de fuzil de origem (MARS_WARS muda o caminho).
MARS = os.environ.get("MARS_WARS") or os.path.normpath(os.path.join(MOD, "..", "mars_wars"))
# Animações de deslocamento: a velocidade acompanha o tamanho da passada.
MOVING = ("walk", "run")


def read_file(rel):
	"""Arquivo do mod, do mars_wars ou do public.zip (rel a partir de art/)."""
	for base in (MOD, MARS):
		path = os.path.join(base, "art", rel)
		if os.path.isfile(path):
			return open(path, "rb").read()
	try:
		return PUBLIC.read("art/" + rel)
	except KeyError:
		return None


def psa_of(anim):
	"""Bytes .psa da animação (caminho como no actor: biped/.../x.dae)."""
	dae = read_file("animation/" + anim)
	if dae is not None:
		status, data, messages = check_dae.to_bytes("psa", dae)
		if status != 0:
			sys.exit("%s: %s" % (anim, messages))
		return data
	data = read_file("animation/" + anim + ".cached.psa")
	if data is None:
		sys.exit("animação não encontrada: " + anim)
	return data


def scale_psa(data, k):
	"""PSSA v1: nome, duração do quadro, ossos, quadros e, por quadro e osso,
	posição (3 floats) e rotação (4 floats) no espaço do modelo."""
	if data[:4] != b"PSSA":
		sys.exit("não é .psa")
	version, size = struct.unpack_from("<II", data, 4)
	off = 12
	(name_len,) = struct.unpack_from("<I", data, off)
	off += 4 + name_len
	frame_length, bones, frames = struct.unpack_from("<fII", data, off)
	off += 12
	out = bytearray(data)
	for i in range(bones * frames):
		p = off + i * 28
		x, y, z = struct.unpack_from("<fff", data, p)
		struct.pack_into("<fff", out, p, x * k, y * k, z * k)
	if off + bones * frames * 28 != len(data):
		sys.exit("tamanho inesperado do .psa")
	return bytes(out)


def variant_tree(rel):
	data = read_file("variants/" + rel)
	if data is None:
		sys.exit("variante não encontrada: " + rel)
	return ET.ElementTree(ET.fromstring(data))


def scaled_name(group, path):
	"""biped/assault_rifle/x -> biped/<grupo>/assault_rifle/x."""
	return "biped/%s/%s" % (group, path[len("biped/"):] if path.startswith("biped/") else path)


def has_animations(rel):
	root = variant_tree(rel).getroot()
	if root.find("animations") is not None:
		return True
	return bool(root.get("file")) and has_animations(root.get("file"))


def convert_variant(group, k, rel, done, written):
	if rel in done:
		return
	done.add(rel)
	tree = variant_tree(rel)
	root = tree.getroot()
	parent = root.get("file")
	if parent and has_animations(parent):
		convert_variant(group, k, parent, done, written)
		root.set("file", scaled_name(group, parent))
	for a in root.iter("animation"):
		anim = a.get("file")
		target = scaled_name(group, anim)
		if target not in written:
			out = os.path.join(MOD, "art", "animation", target + ".cached.psa")
			os.makedirs(os.path.dirname(out), exist_ok=True)
			open(out, "wb").write(scale_psa(psa_of(anim), k))
			written.add(target)
		a.set("file", target)
		if a.get("name", "").lower() in MOVING and a.get("speed"):
			# O motor anda duração/(speed/100) por ciclo: passada k vezes maior
			# pede o ciclo k vezes mais lento (dividir; multiplicar dava passinhos).
			a.set("speed", "%g" % round(float(a.get("speed")) / k, 2))
	out = os.path.join(MOD, "art", "variants", scaled_name(group, rel))
	os.makedirs(os.path.dirname(out), exist_ok=True)
	text = ET.tostring(root, encoding="unicode")
	header = "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<!-- Gerado por tools/animation/scale_anims.py (%s x %g): não edite à mão. -->\n" % (rel, k)
	open(out, "w", encoding="utf-8").write(header + text + "\n")
	print("  %s -> %s" % (rel, scaled_name(group, rel)))


def main():
	if len(sys.argv) < 4:
		sys.exit(__doc__)
	group, k, variants = sys.argv[1], float(sys.argv[2]), sys.argv[3:]
	done, written = set(), set()
	for rel in variants:
		convert_variant(group, k, rel, done, written)
	print("%s: %d animações na escala %g" % (group, len(written), k))


if __name__ == "__main__":
	main()
