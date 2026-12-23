#!/usr/bin/env python3
"""Une texturas idênticas (mesmo conteúdo, nomes diferentes) num só arquivo.

Peças tiradas do mesmo kit (prédios Tiranídeos, Leman Russ/Basilisk/Thunderbolt,
Barracuda/Hammerhead, criaturas do mesmo atlas...) saem dos geradores com cópias
byte a byte da mesma textura. Este script escolhe uma cópia canônica, reescreve
as referências (actors, templates, GUI, mapas, tools/models/export_report.json)
e apaga as outras.

Só apaga uma cópia quando TODAS as menções ao nome dela são caminhos literais que
ele próprio reescreveu: um nome montado no código (ex.: "emblems/" + civ + ".png")
mantém o arquivo. Os geradores (gen_dow, gen_maps, gen_content) chamam run() no
fim, então as cópias que eles recriam somem de novo.

Uso (na pasta do mod):
  python3 tools/dedup_textures.py            # mostra o que faria
  python3 tools/dedup_textures.py --apply    # reescreve e apaga
"""
import hashlib
import json
import os
import re
import sys

MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = "art/textures/"
# Pastas cujas texturas só são citadas por caminho literal. Emblemas, retratos e
# sprites de campanha ficam de fora: a GUI monta esses nomes em tempo de jogo.
SCOPE = ("skins/", "ui/session/icons/special/", "ui/pregame/", "ui/w40k/")
CORPUS = ("art/actors", "art/variants", "art/particles", "art/terrains", "art/materials",
          "simulation", "maps", "gui")
EXTRA = ("tools/models/export_report.json",)
TEXT_EXT = (".xml", ".json", ".js", ".txt", ".cfg", ".pmp")


def md5(path):
	h = hashlib.md5()
	with open(path, "rb") as f:
		for chunk in iter(lambda: f.read(1 << 20), b""):
			h.update(chunk)
	return h.hexdigest()


def groups():
	by = {}
	for sub in SCOPE:
		for root, _, files in os.walk(os.path.join(MOD, TEX, sub)):
			for n in files:
				if n.endswith((".png", ".dds", ".jpg")):
					p = os.path.join(root, n)
					by.setdefault((os.path.getsize(p), md5(p)), []).append(os.path.relpath(p, os.path.join(MOD, TEX)))
	return [sorted(set(v)) for v in by.values() if len(set(v)) > 1]


def corpus():
	out = {}
	paths = list(EXTRA)
	for d in CORPUS:
		for root, _, files in os.walk(os.path.join(MOD, d)):
			paths += [os.path.relpath(os.path.join(root, n), MOD) for n in files if n.endswith(TEXT_EXT)]
	for p in paths:
		full = os.path.join(MOD, p)
		if os.path.isfile(full):
			try:
				with open(full, encoding="utf-8") as f:
					out[p] = f.read()
			except UnicodeDecodeError:
				pass
	return out


def refs(rel, texts, index):
	"""Menções literais a rel: [(arquivo, sufixo citado, raiz)]; e quantas vezes o nome aparece."""
	base = os.path.basename(rel)
	found = []
	parts = rel.split("/")
	for name in index.get(base, ()):
		text = texts[name]
		for i in range(len(parts) - 1):
			suffix = "/".join(parts[i:])
			n = len(re.findall(r"(?<![\w/.\-])%s(?![\w/.\-])" % re.escape(suffix), text))
			found += [(name, suffix, "/".join(parts[:i]) + "/")] * n
	# O nome solto (sem pasta) pode ser montado ou citado de outro jeito: bloqueia.
	# Caminhos que terminam no mesmo nome mas apontam para outro arquivo (ex.: o
	# mapa ao/<nome>.png) não contam.
	bare = 0
	for name in index.get(base, ()):
		for m in re.finditer(r"([\w/.\-]*)%s(?![\w.\-])" % re.escape(base), texts[name]):
			if m.group(1) == "":
				bare += 1
	return found, len(found) + bare


ALIASES = os.path.join(MOD, "tools", "texture_aliases.json")


def run(apply=True, log=print):
	"""Os geradores voltam a escrever o nome antigo (ex.: o actor do Basilisk cita
	vehicle/imperial/basilisk.png) sem recriar o arquivo: tools/texture_aliases.json
	guarda cada fusão (cópia -> canônica) para corrigir essas referências depois."""
	aliases = json.load(open(ALIASES)) if os.path.isfile(ALIASES) else {}
	texts = corpus()
	index = {}
	found = groups()
	names = {os.path.basename(r) for g in found for r in g} | {os.path.basename(r) for r in aliases}
	for name, text in texts.items():
		for b in names:
			if b in text:
				index.setdefault(b, []).append(name)
	saved = 0
	removed = []
	changed = {}
	for g in found:
		info = {r: refs(r, texts, index) for r in g}
		movable = [r for r in g if info[r][0] and len(info[r][0]) == info[r][1]]
		roots = {root for r in movable for (_, _, root) in info[r][0]}
		# A canônica tem de estar sob todas as raízes de onde as cópias são citadas.
		cands = [r for r in g if all(r.startswith(root) for root in roots)]
		if not cands:
			continue
		known = [r for r in cands if r in aliases.values()]
		canon = known[0] if known else sorted(cands, key=lambda r: (r not in movable, -len(info[r][0]), r))[0]
		drop = [r for r in movable if r != canon]
		for r in drop:
			for name, suffix, root in info[r][0]:
				new = canon[len(root):]
				text = changed.get(name, texts[name])
				changed[name] = re.sub(r"(?<![\w/.\-])%s(?![\w/.\-])" % re.escape(suffix), new, text)
			saved += os.path.getsize(os.path.join(MOD, TEX, r))
			removed.append(r)
			aliases[r] = canon
			log("  %s -> %s (%d refs)" % (r, canon, len(info[r][0])))
	# Fusões antigas: a cópia já não existe, mas o nome pode ter voltado a ser citado.
	fixed = 0
	for old, canon in sorted(aliases.items()):
		if old in removed or os.path.isfile(os.path.join(MOD, TEX, old)):
			if old not in removed:
				del aliases[old]  # o arquivo voltou com outro conteúdo: é textura própria
			continue
		if not os.path.isfile(os.path.join(MOD, TEX, canon)):
			continue
		for name, suffix, root in refs(old, texts, index)[0]:
			if not canon.startswith(root):
				log("  AVISO: %s citado de %s fora de %s" % (old, name, root))
				continue
			text = changed.get(name, texts[name])
			changed[name] = re.sub(r"(?<![\w/.\-])%s(?![\w/.\-])" % re.escape(suffix), canon[len(root):], text)
			fixed += 1
	if fixed:
		log("  %d referências a texturas já unidas corrigidas" % fixed)
	if apply:
		with open(ALIASES, "w", encoding="utf-8") as f:
			json.dump(aliases, f, indent=1, sort_keys=True)
			f.write("\n")
		for name, text in changed.items():
			with open(os.path.join(MOD, name), "w", encoding="utf-8") as f:
				f.write(text)
		for r in removed:
			os.remove(os.path.join(MOD, TEX, r))
	log("texturas duplicadas %s: %d arquivos, %.1f MB; %d arquivos de texto reescritos"
	    % ("removidas" if apply else "a remover", len(removed), saved / 2**20, len(changed)))
	return removed


if __name__ == "__main__":
	run(apply="--apply" in sys.argv)
