#!/usr/bin/env python3
"""Auditoria dos arquivos do mod: o que nada mais usa e quanto pesa.

Um arquivo de arte está "em uso" quando o caminho dele (relativo à pasta que
o jogo usa como raiz: art/meshes, art/textures/skins, art/actors, ...)
aparece em algum arquivo de texto do jogo: actors, variants, partículas,
templates, mapas, GUI e scripts (tools/ e refs/ não contam: são fontes).
Remover um actor sem uso pode deixar a malha e a textura dele sem uso também,
então a busca se repete até parar de mudar.

Uso (na pasta do mod):
  python3 tools/asset_audit.py                 relatório (tamanhos, órfãos por pasta)
  python3 tools/asset_audit.py --scope structural [--delete]
      só os prédios (malhas, texturas, actors e retratos de estruturas); com
      --delete apaga os órfãos e tira do tools/models/export_report.json as
      entradas cujas malhas sumiram.
"""
import json
import os
import re
import sys
from collections import defaultdict

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
TEXT = (".xml", ".json", ".js", ".txt", ".cfg", ".rnc", ".pmp")
CORPUS_DIRS = ["art/actors", "art/variants", "art/particles", "art/terrains", "art/materials", "simulation", "maps", "gui", "shaders", "audio"]
# pasta -> raiz contra a qual o jogo resolve o caminho
ROOTS = [("art/meshes/", ""), ("art/textures/skins/", ""), ("art/textures/ui/session/portraits/", ""), ("art/textures/ui/", ""),
	("art/textures/terrain/", ""), ("art/textures/particles/", ""), ("art/textures/", ""), ("art/actors/", ""),
	("art/variants/", ""), ("art/animation/", ""), ("art/skeletons/", ""), ("audio/", "")]
SCOPES = {"structural": ["art/meshes/structural/", "art/textures/skins/structural/", "art/actors/structures/",
	"art/textures/ui/session/portraits/structures/"]}


def rel_key(path):
	for root, _ in ROOTS:
		if path.startswith(root):
			return path[len(root):]
	return path


def walk(top):
	for base, _, files in os.walk(os.path.join(MOD, top)):
		for f in files:
			yield os.path.relpath(os.path.join(base, f), MOD)


def corpus(skip):
	"""Texto de todos os arquivos que referenciam arte, menos os de skip."""
	out = []
	for top in CORPUS_DIRS:
		for p in walk(top):
			if p in skip or not p.endswith(TEXT):
				continue
			data = open(os.path.join(MOD, p), "rb").read()
			out.append(data.decode("utf-8", "ignore"))
	return "\n".join(out)


def used(key, text, stem_ok):
	if key in text:
		return True
	# actors/animações às vezes são citados sem a extensão; .dae de animação
	# e .cached.psa são o mesmo arquivo para o jogo
	stem = re.sub(r"(\.cached)?\.(xml|dae|psa|png|dds|ogg)$", "", key)
	return stem_ok and len(stem) > 6 and stem in text


def orphans(prefixes):
	cands = [p for top in sorted({p.split("/")[0] + "/" + p.split("/")[1] for p in prefixes}) for p in walk(top)
		if any(p.startswith(x) for x in prefixes)]
	dead = set()
	while True:
		text = corpus(dead)
		new = {p for p in cands if p not in dead and not used(rel_key(p), text, p.startswith(("art/actors/", "art/animation/")))}
		# só os .dae e as texturas de cima; os mapas ao (ao/) e _norm/_spec seguem a textura base
		if not new:
			return sorted(dead)
		dead |= new


def size(paths):
	return sum(os.path.getsize(os.path.join(MOD, p)) for p in paths)


def human(n):
	for u in ("B", "KB", "MB", "GB"):
		if n < 1024:
			return "%.1f %s" % (n, u)
		n /= 1024
	return "%.1f TB" % n


def report():
	rows = defaultdict(lambda: [0, 0])
	ext = defaultdict(lambda: [0, 0])
	for top in ("art", "audio", "simulation", "maps", "gui", "tools"):
		for p in walk(top):
			n = os.path.getsize(os.path.join(MOD, p))
			key = "/".join(p.split("/")[:3]) if p.startswith("art/") else p.split("/")[0]
			rows[key][0] += 1
			rows[key][1] += n
			e = p.rsplit(".", 1)[-1].lower() if "." in p else "-"
			ext[e][0] += 1
			ext[e][1] += n
	print("%-40s %8s %10s" % ("pasta", "arquivos", "tamanho"))
	for k, (c, n) in sorted(rows.items(), key=lambda kv: -kv[1][1]):
		print("%-40s %8d %10s" % (k, c, human(n)))
	print("\n%-10s %8s %10s" % ("extensão", "arquivos", "tamanho"))
	for k, (c, n) in sorted(ext.items(), key=lambda kv: -kv[1][1])[:15]:
		print("%-10s %8d %10s" % (k, c, human(n)))


def main():
	args = sys.argv[1:]
	if "--scope" not in args:
		report()
		return
	scope = args[args.index("--scope") + 1]
	dead = orphans(SCOPES[scope])
	by = defaultdict(list)
	for p in dead:
		by["/".join(p.split("/")[:4])].append(p)
	for k, ps in sorted(by.items()):
		print("%-55s %5d arquivos %10s" % (k, len(ps), human(size(ps))))
	print("total: %d arquivos, %s" % (len(dead), human(size(dead))))
	if "--list" in args:
		print("\n".join(dead))
	if "--delete" in args:
		for p in dead:
			os.remove(os.path.join(MOD, p))
		path = os.path.join(MOD, "tools/models/export_report.json")
		rep = json.load(open(path, encoding="utf-8"))
		gone = [k for k, v in rep.items() if "mesh" in v and not os.path.isfile(os.path.join(MOD, "art/meshes", v["mesh"]))]
		for k in gone:
			del rep[k]
		with open(path, "w", encoding="utf-8") as f:
			json.dump(rep, f, indent="\t", sort_keys=True)
		print("apagados: %d arquivos; export_report.json: %d entradas sem malha removidas" % (len(dead), len(gone)))


if __name__ == "__main__":
	main()
