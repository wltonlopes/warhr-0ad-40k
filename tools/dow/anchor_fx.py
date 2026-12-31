#!/usr/bin/env python3
"""Efeitos sem malha com peças anexadas (chamado no fim de gen_dow.py).

O motor só desenha as peças (<props>) de um actor que tem malha: num actor só de
partículas, ou só de mancha no chão (<decal>), elas são ignoradas em silêncio
(fumaça, faíscas e fogo de explosões, tempestades, laser orbital...). Aqui cada
actor desses ganha a âncora de 2 cm de heat_ray.py, e as partículas ou a mancha
que eram dele viram mais uma peça:
  partículas  art/actors/particle/<arquivo>.xml (criado se faltar)
  mancha      <actor>_decal.xml, ao lado do original

Pode rodar de novo à vontade: quem já tem malha não muda.
Uso (na pasta do mod):  python3 tools/dow/anchor_fx.py
"""
import glob
import os
import re

import heat_ray

MOD = heat_ray.MOD
ROOT = os.path.join(MOD, "art", "actors")
XML = '<?xml version="1.0" encoding="utf-8"?>\n'
HEADER = "<!-- Gerado por tools/dow/anchor_fx.py. -->\n"
PROP = '        <prop actor="%s" attachpoint="root"/>\n'
NOTE = "<!-- A malha é só uma âncora de 2 cm: sem ela o motor não desenha as peças (tools/dow/anchor_fx.py). -->\n"


def write(rel, text):
	path = os.path.join(ROOT, rel)
	os.makedirs(os.path.dirname(path), exist_ok=True)
	with open(path, "w", encoding="utf-8") as f:
		f.write(text)


def fix(rel, text):
	"""O texto novo do actor (grava também a peça nova, se faltar)."""
	extra = ""
	particles = re.search(r'[ \t]*<particles file="([^"]+)"\s*/>\n', text)
	decal = re.search(r"[ \t]*<decal [^>]*/>\n", text)
	if particles:
		name = "particle/" + particles.group(1)
		if not os.path.isfile(os.path.join(ROOT, name)):
			write(name, XML + HEADER + '<actor version="1">\n  <group>\n    <variant name="Base">\n      <particles file="%s"/>\n'
				"    </variant>\n  </group>\n  <material>basic_trans.xml</material>\n</actor>\n" % particles.group(1))
		extra = PROP % name
		text = text.replace(particles.group(0), "")
	elif decal:
		name = rel[:-4] + "_decal.xml"
		write(name, re.sub(r"[ \t]*<props>.*?</props>\n", "", text, flags=re.S).replace("<actor ", HEADER + "<actor ", 1))
		extra = PROP % name
		text = re.sub(r"[ \t]*<textures>.*?</textures>\n", "", text.replace(decal.group(0), ""), flags=re.S)
	text = re.sub(r"[ \t]*<castshadow\s*/>\n", "", text)
	text = re.sub(r"[ \t]*<props>\n", lambda m: heat_ray.ANCHOR + m.group(0) + extra, text, count=1)
	text = re.sub(r"([ \t]*</props>\n)", lambda m: m.group(0) + heat_ray.TEXTURES, text, count=1)
	text = re.sub(r"<material>[^<]*</material>", "<material>basic_glow_norm_spec.xml</material>", text)
	return text.replace("<actor ", NOTE + "<actor ", 1)


def main():
	changed = []
	for path in sorted(glob.glob(os.path.join(ROOT, "**", "*.xml"), recursive=True)):
		text = open(path, encoding="utf-8").read()
		if "<mesh" in text or not re.search(r'<prop actor="[^"]', text):
			continue
		rel = os.path.relpath(path, ROOT)
		if text.count("<variant") != 1:
			print("anchor_fx: %s tem várias variantes, fica como está" % rel)
			continue
		write(rel, fix(rel, text))
		changed.append(rel)
	print("anchor_fx: %d efeitos com âncora" % len(changed))
	return changed


if __name__ == "__main__":
	main()
