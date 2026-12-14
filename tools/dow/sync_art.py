#!/usr/bin/env python3
"""Traz para o warhr a arte e o som usados pelas facções (tools/dow/factions.py)
que estão nos mods 30000k_fps e 40k_wars: actors, malhas, texturas, variantes,
animações (também as escaladas, .cached.psa), partículas, grupos de som e os
.ogg citados, retratos pintados do 40k_wars, emblemas e músicas.

Resolve as dependências de cada arquivo (um actor cita malhas, texturas,
props, variantes e partículas; uma variante cita animações; um grupo de som
cita .ogg) e copia só o que falta. Arquivos que o warhr já tem ficam como
estão, a não ser que a cópia do outro mod seja diferente e mais nova (os
modelos refeitos no 30000k_fps, como o Krieg do Tripo): esses são trocados e a
versão antiga vai para tools/dow/replaced/.

Uso (na pasta do mod):  python3 tools/dow/sync_art.py
"""
import glob
import json
import os
import re
import shutil
import sys
import zipfile

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MODS = os.path.dirname(MOD)
SOURCES = [os.path.join(MODS, "30000k_fps"), os.path.join(MODS, "40k_wars"), os.path.join(MODS, "mars_wars")]
PUBLIC_ZIP = sorted(glob.glob("/snap/0ad/*/binaries/data/mods/public/public.zip"))[-1]
with zipfile.ZipFile(PUBLIC_ZIP) as _z:
	PUBLIC = set(_z.namelist())

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import factions  # noqa: E402

copied, replaced, missing = [], [], []
seen = set()


def in_public(rel):
	return rel in PUBLIC or any(n.startswith(rel + ".cached") for n in (rel + ".cached.dds", rel + ".cached.xmb", rel + ".cached.psa", rel + ".cached.pmd") if n in PUBLIC)


def variants_of(rel):
	"""O arquivo e as suas versões convertidas (.cached.*) no mesmo lugar."""
	out = []
	for root in [MOD] + SOURCES:
		for path in glob.glob(os.path.join(root, glob.escape(rel)) + "*"):
			name = os.path.relpath(path, root)
			if name == rel or name.startswith(rel + ".cached"):
				out.append(name)
	return sorted(set(out))


def bring(rel):
	"""Garante o arquivo no warhr. Devolve o caminho local ou None."""
	local = os.path.join(MOD, rel)
	found = None
	for name in variants_of(rel) or [rel]:
		src = None
		for root in SOURCES:
			cand = os.path.join(root, name)
			if os.path.isfile(cand):
				src = cand
				break
		dst = os.path.join(MOD, name)
		if src is None:
			if os.path.isfile(dst):
				found = dst
			continue
		if os.path.isfile(dst):
			if open(src, "rb").read() == open(dst, "rb").read() or os.path.getmtime(src) <= os.path.getmtime(dst):
				found = dst
				continue
			back = os.path.join(MOD, "tools", "dow", "replaced", name)
			os.makedirs(os.path.dirname(back), exist_ok=True)
			if not os.path.exists(back):
				shutil.copy2(dst, back)
			replaced.append(name)
		else:
			copied.append(name)
		os.makedirs(os.path.dirname(dst), exist_ok=True)
		shutil.copy2(src, dst)
		found = dst
	if found is None and os.path.isfile(local):
		found = local
	return found


def need(rel, kind):
	"""kind: actor, variant, particle, sound, mesh, texture, anim, image, file."""
	key = (rel, kind)
	if key in seen:
		return
	seen.add(key)
	if in_public(rel):
		return
	path = bring(rel)
	if path is None:
		if not in_public(rel):
			missing.append(rel)
		return
	if kind not in ("actor", "variant", "particle", "sound"):
		return
	try:
		text = open(path, encoding="utf-8", errors="replace").read()
	except OSError:
		return
	if kind in ("actor", "variant"):
		for m in re.findall(r"<mesh>\s*([^<\s]+)\s*</mesh>", text):
			need("art/meshes/" + m, "mesh")
		for m in re.findall(r'<texture[^>]*\bfile="([^"]+)"', text):
			need("art/textures/skins/" + m, "texture")
		for m in re.findall(r'<prop[^>]*\bactor="([^"]+)"', text):
			if m:
				need("art/actors/" + m, "actor")
		for m in re.findall(r'<variant[^>]*\bfile="([^"]+)"', text):
			need("art/variants/" + m, "variant")
		for m in re.findall(r'<particles[^>]*\bfile="([^"]+)"', text):
			need("art/particles/" + m, "particle")
		for m in re.findall(r'<animation[^>]*\bfile="([^"]+)"', text):
			need("art/animation/" + m, "anim")
		for m in re.findall(r"<material>\s*([^<\s]+)\s*</material>", text):
			need("art/materials/" + m, "file")
		for m in re.findall(r'<animation[^>]*\bsound="([^"]+)"', text):
			need("audio/" + m, "sound")
	elif kind == "particle":
		for m in re.findall(r'<texture>\s*([^<\s]+)\s*</texture>', text):
			need(m if m.startswith("art/") else "art/textures/particles/" + m, "texture")
	elif kind == "sound":
		base = re.search(r"<Path>\s*([^<\s]*)\s*</Path>", text)
		base = (base.group(1) if base else "").strip("/")
		if not base.startswith("audio"):
			base = "audio/" + base if base else "audio"
		for m in re.findall(r"<Sound>\s*([^<\s]+)\s*</Sound>", text):
			need(base + "/" + m, "file")
		for m in re.findall(r"<Replacement>\s*([^<\s]+)\s*</Replacement>", text):
			need(base + "/" + m, "file")


def main():
	for rel, kind in factions.art_dependencies():
		need(rel, kind)
	# Retratos pintados do 40k_wars e retratos das classes do 30000k_fps.
	for name in factions.portrait_files():
		need(name, "image")
	# Emblemas, músicas e efeitos extras.
	for rel in factions.EXTRA_FILES:
		if rel.endswith("/"):
			for root in SOURCES:
				for path in glob.glob(os.path.join(root, rel, "**", "*"), recursive=True):
					if os.path.isfile(path):
						need(os.path.relpath(path, root), "file")
		else:
			need(rel, "actor" if rel.startswith("art/actors/") else "sound" if rel.startswith("audio/") and rel.endswith(".xml") else "file")
	print("copiados: %d, trocados: %d (antigos em tools/dow/replaced/), faltando: %d" % (len(copied), len(replaced), len(missing)))
	for name in replaced:
		print("  trocado:", name)
	for name in sorted(set(missing)):
		print("  FALTA:", name)
	json.dump({"copied": copied, "replaced": replaced, "missing": sorted(set(missing))},
		open(os.path.join(MOD, "tools", "dow", "sync_report.json"), "w"), indent=1)


if __name__ == "__main__":
	main()
