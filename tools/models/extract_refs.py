#!/usr/bin/env python3
"""Extrai os pacotes de refs/ usados pelas civs do mod para uma pasta de
trabalho. Pacotes já extraídos e não alterados são pulados.

Cada .zip vira uma pasta própria (nome do zip, só com letras, números e _).
Pacotes .rar também. Os arquivos internos (source/*.zip e source/*.rar) são abertos em
<pasta>/inner. Os .rar são lidos com a libarchive do sistema
(libarchive.so.13), sem precisar de unrar.

Os arquivos do Poser (.pp2, .cr2) viram .obj + .mtl ao lado (poser_to_obj.py).

Os arquivos de refs/ não são alterados.

Uso (na pasta do mod):
  python3 tools/models/extract_refs.py <pasta de trabalho> [pacote.zip ...]
Depois:
  blender -b --python tools/models/export_models.py -- <pasta de trabalho>
"""
import ctypes
import os
import re
import sys
import zipfile

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
REF = os.path.join(MOD, "refs")

# Pacotes de cada civ (os outros de refs/ ficam para as próximas civs).
PACKAGES = {
	"imperial_guard": [
		"guardia.zip", "imperskaya-guardia.zip", "death-korps-of-krieg-20.zip",
		"40k-lasgun.zip", "lasgun-alsace.zip",
		"leman-russ-battle-tank-prototype.zip", "chimera.zip", "imperial-guard-valkyrie-vtol-carrier.zip",
		"barracks.zip", "bunker.zip", "turret.zip", "wh40k-athedral-draft.zip", "bsp-colossal-gothic-cathedral.zip",
		"warhammer-40k-drop-pod.zip", "lucisus-escape-pod-green-variant.zip",
	],
	"tau": [
		"7rwfpxmd785c-Tau-fire-warrior.zip", "achv2c0eegao-projet-building-tau.zip", "xv8-crisis-battlesuits.zip",
	],
	"necrons": [
		"necron-build.zip", "necron-lord-low-poly.zip", "monolit.zip", "tomb-spyder.zip", "onic-orb.zip",
	],
	"space_marines": [
		"novos/space-marine(1).zip", "novos/heavy-flammer-warhammer-40k.zip",
	],
	"eldar": [
		"novos/eldars-bulding.zip", "dark-eldars.zip",
		"58-runtime-warrior-de.rar", "79-runtime-wych-sucubus-dark-eldar.rar", "92-runtime-yvraine-dark-eldar.rar",
	],
	"space_marines_more": [
		"bolt-gun-bolter-v2.zip", "dreadnouth.zip", "red-hunters-cataphractii-terminator.zip", "yye9q4mtg8w0-runtime.zip",
	],
	"imperial_more": ["warhammer40k-modular-kantrael-pattern-lasgun.zip"],
	"chaos": [
		"buld-chaos.zip", "zombie.zip",
		"tripo_convert_5aadccb2-1eed-41d4-8a05-18c5c6553196.zip", "tripo_convert_71fd91c1-a2e2-49d5-af5c-a4e4359fac2e.zip",
		"tripo_convert_84259097-29f7-4597-9d65-6e5ea6dc20ae.zip", "tripo_convert_89d1087d-ffa8-42dc-bcc7-cb0dcf373418.zip",
	],
}


def inside(dst, name):
	out = os.path.realpath(os.path.join(dst, name))
	return out if out.startswith(os.path.realpath(dst) + os.sep) else None


def unzip(src, dst):
	with zipfile.ZipFile(src) as z:
		for info in z.infolist():
			out = inside(dst, info.filename)
			if not out:
				print("  ignorado (fora do destino):", info.filename)
				continue
			if info.is_dir():
				os.makedirs(out, exist_ok=True)
				continue
			os.makedirs(os.path.dirname(out), exist_ok=True)
			with z.open(info) as f, open(out, "wb") as g:
				while True:
					chunk = f.read(1 << 22)
					if not chunk:
						break
					g.write(chunk)


def unrar(src, dst):
	la = ctypes.CDLL("libarchive.so.13")
	la.archive_read_new.restype = ctypes.c_void_p
	la.archive_entry_pathname_utf8.restype = ctypes.c_char_p
	la.archive_entry_pathname.restype = ctypes.c_char_p
	la.archive_error_string.restype = ctypes.c_char_p
	la.archive_read_data.restype = ctypes.c_ssize_t
	a = ctypes.c_void_p(la.archive_read_new())
	la.archive_read_support_filter_all(a)
	la.archive_read_support_format_all(a)
	if la.archive_read_open_filename(a, src.encode(), 65536) != 0:
		sys.exit("%s: %s" % (src, la.archive_error_string(a)))
	entry = ctypes.c_void_p()
	buf = ctypes.create_string_buffer(1 << 20)
	while la.archive_read_next_header(a, ctypes.byref(entry)) == 0:
		name = (la.archive_entry_pathname_utf8(entry) or la.archive_entry_pathname(entry)).decode("utf-8", "replace")
		out = inside(dst, name)
		kind = la.archive_entry_filetype(entry)
		if not out or kind not in (0o040000, 0o100000):
			print("  ignorado:", name)
			continue
		if kind == 0o040000:
			os.makedirs(out, exist_ok=True)
			continue
		os.makedirs(os.path.dirname(out), exist_ok=True)
		bad = None
		with open(out, "wb") as g:
			while True:
				n = la.archive_read_data(a, buf, len(buf))
				if n < 0:
					bad = la.archive_error_string(a)
					break
				if n == 0:
					break
				g.write(buf.raw[:n])
		if bad:
			# Arquivo estragado dentro do pacote (erro de CRC): fica de fora.
			print("  estragado, ignorado:", name, bad)
			os.remove(out)
	la.archive_read_free(a)


def nested(folder, dst, depth=0):
	"""Abre os .zip/.rar que estiverem em folder (e os que saírem deles)."""
	for name in sorted(os.listdir(folder)):
		path = os.path.join(folder, name)
		ext = name.lower().rsplit(".", 1)[-1]
		if not os.path.isfile(path) or ext not in ("zip", "rar"):
			continue
		out = dst if depth == 0 else os.path.join(dst, name.rsplit(".", 1)[0])
		os.makedirs(out, exist_ok=True)
		print("  +", name)
		(unzip if ext == "zip" else unrar)(path, out)
		if depth == 0:
			nested(out, out, 1)


def main():
	if len(sys.argv) < 2:
		sys.exit(__doc__)
	work = os.path.abspath(sys.argv[1])
	names = sys.argv[2:] or [n for civ in PACKAGES.values() for n in civ]
	for name in names:
		path = os.path.join(REF, name)
		if not os.path.isfile(path):
			print("faltando:", path)
			continue
		dst = os.path.join(work, re.sub(r"[^A-Za-z0-9]", "_", name.rsplit(".", 1)[0]))
		if os.path.isdir(dst) and os.path.getmtime(dst) >= os.path.getmtime(path):
			continue
		print(name, "->", dst)
		os.makedirs(dst, exist_ok=True)
		(unrar if name.lower().endswith(".rar") else unzip)(path, dst)
		src = os.path.join(dst, "source")
		if os.path.isdir(src):
			os.makedirs(os.path.join(dst, "inner"), exist_ok=True)
			nested(src, os.path.join(dst, "inner"))
		# Poser (.pp2/.cr2): .obj + .mtl ao lado (poser_to_obj.py).
		poser = [os.path.join(base, n) for base, _, files in os.walk(dst) for n in files if n.lower().endswith((".pp2", ".cr2"))]
		if poser:
			sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
			import poser_to_obj
			for path in sorted(poser):
				try:
					poser_to_obj.convert(path)
				except (SystemExit, OSError) as e:
					print("  sem geometria:", os.path.basename(path), e)
		os.utime(dst)


if __name__ == "__main__":
	main()
