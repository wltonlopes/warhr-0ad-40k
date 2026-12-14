#!/usr/bin/env python3
"""Traz do mars_wars (e do modern_wars, de onde veio o port) a arte e o
áudio que os arquivos deste mod citam.

As mecânicas (simulation/components, helpers, GUI) foram copiadas do
mars_wars; este script completa o que elas e os templates usam: actors,
malhas, texturas, variantes, animações, partículas, materiais, ícones e sons.

Começa nos templates, scripts e actors deste mod, segue as referências
(actor -> malha/textura/prop/variante/animação/partícula, grupo de som ->
arquivos .ogg...) e copia cada arquivo que:
  - não existe neste mod,
  - não existe no jogo base (public.zip), e
  - existe no mars_wars ou, se não, no modern_wars (SOURCES, nessa ordem).
Repete até não achar mais nada. O que não existe em lugar nenhum é listado
no fim ("FALTA"): são referências quebradas a corrigir à mão.

Rode de novo sempre que um template ou actor novo citar algo do mars_wars.

Uso (na pasta do mod):
  python3 tools/mars_port/sync_assets.py            copia
  python3 tools/mars_port/sync_assets.py --check    só lista
"""
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MARS = os.path.normpath(os.path.join(MOD, "..", "mars_wars"))
SOURCES = [MARS, os.path.normpath(os.path.join(MOD, "..", "modern_wars"))]


def origin(p):
	"""A primeira pasta de SOURCES que tem o arquivo p (ou None)."""
	return next((s for s in SOURCES if os.path.isfile(os.path.join(s, p))), None)
CHECK = "--check" in sys.argv


def find_public_zip():
	# .../snap/0ad/<rev>/.local/share/0ad/mods/<mod> -> /snap/0ad/<rev>/binaries/...
	m = re.search(r"/snap/0ad/(\d+)/", MOD)
	candidates = ["/usr/share/games/0ad/mods/public/public.zip", "/usr/share/0ad/data/mods/public/public.zip"]
	if m:
		candidates.insert(0, "/snap/0ad/%s/binaries/data/mods/public/public.zip" % m.group(1))
	for path in candidates:
		if os.path.isfile(path):
			return path
	sys.exit("public.zip do jogo base não encontrado")


def vanilla_files():
	out = subprocess.run(["unzip", "-Z1", find_public_zip()], capture_output=True, text=True, check=True).stdout
	return {re.sub(r"\.cached\.(dds|xmb|pmd|psa)$", "", line) for line in out.splitlines()}


VANILLA = vanilla_files()
copied, missing, seen = [], set(), set()

# Sufixos que o jogo resolve sozinho.
PHENOTYPES = ("male", "female")
LANGS = ("english", "greek", "latin")


def expand(path):
	"""{phenotype}, {lang} e {civ} viram as alternativas possíveis."""
	paths = [path]
	if "{phenotype}" in path:
		paths = [p.replace("{phenotype}", ph) for p in paths for ph in PHENOTYPES]
	if "{lang}" in path:
		paths = [p.replace("{lang}", lang) for p in paths for lang in LANGS]
	return [p for p in paths if "{" not in p]


def want(path, source, optional=False):
	"""Garante que path (relativo à raiz do mod) existe; devolve True se existe."""
	for p in expand(path):
		if p in seen:
			continue
		seen.add(p)
		here = os.path.join(MOD, p)
		there = os.path.join(origin(p) or MARS, p)
		if os.path.isfile(here):
			follow(p)
		elif p in VANILLA:
			pass
		elif os.path.isfile(there):
			copied.append(p)
			if not CHECK:
				os.makedirs(os.path.dirname(here), exist_ok=True)
				shutil.copy2(there, here)
			follow(p, there if CHECK else here)
		elif not optional:
			missing.add((p, source))


def parse(full):
	try:
		return ET.parse(full).getroot()
	except ET.ParseError:
		# Alguns arquivos têm texto antes da declaração XML ou "&" soltos.
		text = open(full, encoding="utf-8", errors="replace").read()
		text = re.sub(r"&(?!amp;|lt;|gt;|quot;|apos;|#)", "&amp;", text[text.find("<"):])
		try:
			return ET.fromstring(re.sub(r"^<\?xml[^>]*\?>", "", text))
		except ET.ParseError:
			return None


def follow(path, full=None):
	full = full or os.path.join(MOD, path)
	if path.startswith("art/actors/"):
		root = parse(full)
		if root is None:
			return
		for e in root.iter("mesh"):
			want("art/meshes/" + e.text.strip(), path)
		for e in root.iter("texture"):
			want("art/textures/skins/" + e.get("file"), path)
		for e in root.iter("prop"):
			if e.get("actor"):
				want("art/actors/" + e.get("actor"), path)
		for e in root.iter("variant"):
			if e.get("file"):
				want("art/variants/" + e.get("file"), path)
		for e in root.iter("animation"):
			if e.get("file"):
				want("art/animation/" + e.get("file"), path)
		for e in root.iter("particles"):
			want("art/particles/" + e.get("file"), path)
		for e in root.iter("decal"):
			pass
		for e in root.iter("material"):
			if e.text:
				want("art/materials/" + e.text.strip(), path)
	elif path.startswith("art/variants/"):
		root = parse(full)
		if root is None:
			return
		if root.get("file"):
			want("art/variants/" + root.get("file"), path)
		for e in root.iter("variant"):
			if e.get("file"):
				want("art/variants/" + e.get("file"), path)
		for e in root.iter("animation"):
			if e.get("file"):
				want("art/animation/" + e.get("file"), path)
		for e in root.iter("prop"):
			if e.get("actor"):
				want("art/actors/" + e.get("actor"), path)
		for e in root.iter("mesh"):
			want("art/meshes/" + e.text.strip(), path)
		for e in root.iter("texture"):
			want("art/textures/skins/" + e.get("file"), path)
	elif path.startswith("art/particles/"):
		root = parse(full)
		if root is None:
			return
		for e in root.iter("texture"):
			if e.text:
				want(e.text.strip(), path)
	elif path.startswith("art/materials/"):
		root = parse(full)
		if root is None:
			return
		for e in root.iter("shader"):
			pass
	elif path.startswith("audio/") and path.endswith(".xml"):
		root = parse(full)
		if root is None:
			return
		folder = (root.findtext("Path") or "").strip()
		for e in root.iter("Sound"):
			if e.text:
				want(os.path.join(folder, e.text.strip()), path)
	elif path.startswith("simulation/templates/"):
		follow_template(path, full)
	elif path.endswith(".js"):
		follow_script(path, full)


SOUND_TAGS = None


def follow_template(path, full):
	root = parse(full)
	if root is None:
		return
	for parent in (root.get("parent") or "").split("|"):
		if parent:
			want_template(parent, path)
	for e in root.iter():
		text = (e.text or "").strip()
		if not text:
			continue
		tag = e.tag
		if tag == "Icon":
			# Formações usam session/icons; entidades de special/ (mísseis,
			# cargas) nunca mostram retrato, então o ícone delas é opcional.
			if "/templates/formations/" in path:
				want("art/textures/ui/session/icons/" + text, path)
			else:
				want("art/textures/ui/session/portraits/" + text, path, optional="/templates/special/" in path)
		elif tag.endswith(("Actor", "ActorName")):
			want("art/actors/" + text, path)
		elif tag == "Lang":
			# Falas: audio/voice/<lang>/ inteira (os grupos usam {lang} e {phenotype}).
			# (Lang pode listar vários idiomas; os deste mod, português e
			# espanhol, são gerados por tools/voices/gen_voices.py.)
			for lang in text.split():
				for src in SOURCES:
					voices = os.path.join(src, "audio", "voice", lang)
					for base, _, files in os.walk(voices):
						for name in sorted(files):
							want(os.path.relpath(os.path.join(base, name), src), path)
		elif tag in ("Template", "CargoTemplate", "LeaderTemplate", "SpawnTemplate", "MineTemplate", "FireTemplate"):
			want_template(text, path)
		elif tag in ("Entities", "MemberTemplates", "MemberRoles", "Battalion", "Formations"):
			for token in text.split():
				name = token.split(":")[0]
				if "{" not in name and not name.startswith("-"):
					want_template(name, path, optional=tag == "Entities")
		elif tag in ("MainTexture", "MainTextureMask"):
			want("art/textures/selection/" + text, path)
		elif text.endswith(".xml") and "/" in text and " " not in text:
			# Grupos de som (SoundGroups, ImpactSound, MoveSound...) e actors soltos.
			if origin("audio/" + text) or "audio/" + text in VANILLA \
					or os.path.isfile(os.path.join(MOD, "audio", text)) or "{" in text:
				want("audio/" + text, path, optional="{" in text)
			else:
				want("art/actors/" + text, path, optional=True)


def want_template(name, source, optional=False):
	# Os mixins são citados só pelo nome (o jogo procura em templates/mixins/).
	for folder in [MOD] + SOURCES:
		if os.path.isfile(os.path.join(folder, "simulation", "templates", "mixins", name + ".xml")):
			name = "mixins/" + name
			break
	want("simulation/templates/" + name + ".xml", source, optional)


def follow_script(path, full):
	text = open(full, encoding="utf-8", errors="replace").read()
	for s in set(re.findall(r"[\"']([A-Za-z0-9_/{}.\-]+\.(?:xml|png|ogg|json))[\"']", text)):
		if s.endswith(".xml"):
			for prefix in ("art/actors/", "audio/", "art/particles/", "simulation/templates/"):
				want(prefix + s, path, optional=True)
			want(s, path, optional=True)
		elif s.endswith(".png"):
			for prefix in ("art/textures/ui/", "art/textures/ui/session/portraits/", "art/textures/ui/session/icons/",
					"art/textures/ui/session/portraits/technologies/", "art/textures/skins/", "art/textures/"):
				want(prefix + s, path, optional=True)
		else:
			want(s, path, optional=True)
			want("audio/" + s, path, optional=True)
	for s in set(re.findall(r"[\"']((?:special|units|structures|gaia)/[A-Za-z0-9_/]+)[\"']", text)):
		want_template(s, path, optional=True)


def follow_gui_xml(path, full):
	text = open(full, encoding="utf-8", errors="replace").read()
	for s in set(re.findall(r"texture=\"([^\"]+\.(?:png|dds))\"", text)):
		want("art/textures/ui/" + s, path, optional=True)
	for s in set(re.findall(r"stretched:(?:[a-z]+:)?([A-Za-z0-9_/.\-]+\.png)", text)):
		want("art/textures/ui/" + s, path, optional=True)


def main():
	if not os.path.isdir(MARS):
		sys.exit("mars_wars não encontrado em " + MARS)
	for folder in ("simulation", "gui", "gamesettings", "maps", "art/actors", "art/variants", "art/particles", "audio"):
		for base, _, files in os.walk(os.path.join(MOD, folder)):
			for name in sorted(files):
				full = os.path.join(base, name)
				rel = os.path.relpath(full, MOD)
				if rel in seen:
					continue
				seen.add(rel)
				if name.endswith(".xml") and rel.startswith("gui/"):
					follow_gui_xml(rel, full)
				elif name.endswith((".xml", ".js")):
					follow(rel, full)
				elif name.endswith(".json"):
					follow_script(rel, full)
	size = sum(os.path.getsize(os.path.join(origin(p) or MOD, p)) for p in copied)
	for p in sorted(copied):
		print("copiado" if not CHECK else "copiaria", p)
	print("%d arquivos (%.1f MB) %s do mars_wars/modern_wars" % (len(copied), size / 1e6, "a copiar" if CHECK else "copiados"))
	for p, source in sorted(missing):
		print("FALTA", p, "<-", source)


if __name__ == "__main__":
	main()
