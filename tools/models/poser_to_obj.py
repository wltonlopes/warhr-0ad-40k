#!/usr/bin/env python3
"""Converte arquivos do Poser (.pp2 de props, .cr2 de personagens) em .obj +
.mtl, para o Blender abrir (export_models.py).

  .pp2: a geometria vem embutida (bloco geomCustom, com linhas v/vt/f/usemtl
        como num .obj);
  .cr2: a geometria fica num .obj à parte (figureResFile), que é copiado.

As texturas vêm dos blocos "material <nome> { ... textureMap "<caminho>" }",
com o caminho do Poser (":Runtime:Textures:...") convertido para a pasta
Runtime do pacote. O .obj sai ao lado do original, com o mesmo nome.

Uso:  python3 tools/models/poser_to_obj.py <arquivo.pp2|.cr2> [...]
"""
import os
import re
import sys


def runtime_root(path):
	parts = os.path.abspath(path).split(os.sep)
	low = [p.lower() for p in parts]
	return os.sep.join(parts[:len(low) - low[::-1].index("runtime")])


def find_nocase(root, parts):
	"""Caminho dentro de root, sem ligar para maiúsculas (pacotes do Windows)."""
	here = root
	for part in parts:
		path = os.path.join(here, part)
		if not os.path.exists(path):
			names = os.listdir(here) if os.path.isdir(here) else []
			path = next((os.path.join(here, n) for n in names if n.lower() == part.lower()), path)
		here = path
	return here


def poser_path(root, text):
	"""":Runtime:Textures:a:b.jpg" -> <root>/Textures/a/b.jpg."""
	text = text.strip().strip('"')
	parts = [p for p in text.split(":") if p]
	if parts and parts[0].lower() == "runtime":
		parts = parts[1:]
	return find_nocase(root, parts)


def materials(text, root):
	"""Material -> textura (o primeiro textureMap que não for NO_MAP)."""
	out = {}
	for m in re.finditer(r"\n\s*material\s+(\S+)\s*\{", text):
		depth, i = 1, m.end()
		while depth and i < len(text):
			depth += {"{": 1, "}": -1}.get(text[i], 0)
			i += 1
		block = text[m.end():i]
		tex = re.search(r'textureMap\s+("[^"]+")', block)
		if tex and m.group(1) not in out:
			path = poser_path(root, tex.group(1))
			if os.path.isfile(path):
				out[m.group(1)] = path
	return out


def convert(path):
	text = open(path, encoding="latin-1").read()
	root = runtime_root(path)
	base = os.path.splitext(path)[0]
	mats = materials(text, root)
	keep = ("v", "vt", "vn", "f", "usemtl", "g", "s")
	geom = re.search(r"geomCustom\s*\{(.*?)\n\s*\}", text, re.S)
	body = []
	if geom:
		body = [l.strip() for l in geom.group(1).splitlines() if l.strip().split(" ", 1)[0] in keep]
	# Figura (.cr2): a geometria fica num .obj à parte (figureResFile). Alguns
	# .cr2 também trazem um geomCustom pequeno (um acessório): fica a maior
	# das duas. Caminho do Poser ou do Windows (":Runtime:...", "K:\\tau\\x.obj"):
	# o .obj é procurado pelo nome, na pasta do .cr2.
	res = re.search(r"figureResFile\s+([^\r\n]+)", text)
	if res:
		name = re.split(r"[:\\/]", res.group(1).strip().strip('"'))[-1]
		obj = find_nocase(os.path.dirname(path), [name])
		if os.path.isfile(obj):
			lines = [l.strip() for l in open(obj, encoding="latin-1") if l.split(" ", 1)[0] in keep]
			if len(lines) > len(body):
				body = lines
	if not body:
		sys.exit("%s: sem geometria (geomCustom ou figureResFile)" % path)
	mtl = base + ".mtl"
	with open(mtl, "w", encoding="utf-8") as g:
		for name, tex in sorted(mats.items()):
			g.write("newmtl %s\nKd 1 1 1\nmap_Kd %s\n\n" % (name, tex))
	with open(base + ".obj", "w", encoding="utf-8") as g:
		g.write("mtllib %s\n" % os.path.basename(mtl))
		g.write("\n".join(body) + "\n")
	print("%s: %d linhas, %d materiais com textura" % (os.path.basename(base) + ".obj", len(body), len(mats)))


if __name__ == "__main__":
	if len(sys.argv) < 2:
		sys.exit(__doc__)
	for p in sys.argv[1:]:
		convert(p)
