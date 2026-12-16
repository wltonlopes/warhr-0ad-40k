#!/usr/bin/env python3
"""Copia para o 30000k_fps os arquivos de arte/áudio que os actors/sons citados
precisam, procurando nos outros mods (ordem de SOURCES). O que já existe no
jogo base (public.zip) não é copiado.

Uso: python3 tools/collect_assets.py   (na pasta do mod)
"""
import os, re, shutil, sys, zipfile, xml.etree.ElementTree as ET

MOD = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # warhr/tools/fps -> warhr
MODS = os.path.dirname(MOD)
SOURCES = ["warhr", "40k_wars/legacy_3d", "mars_wars", "modern_wars", "40k_wars", "apocalypse_mod", "post_finem_0ad"]
PUBLIC = (next(d for d in [(next(d for d in ["/snap/0ad/current"] + sorted(__import__("glob").glob("/snap/0ad/[0-9]*"), key=lambda p: int(p.rsplit("/", 1)[1]), reverse=True) if __import__("os").path.isfile(d + "/binaries/data/mods/public/public.zip")))] + sorted(__import__("glob").glob("/snap/0ad/[0-9]*"), key=lambda p: int(p.rsplit("/", 1)[1]), reverse=True) if __import__("os").path.isfile(d + "/binaries/data/mods/public/public.zip"))) + "/binaries/data/mods/public/public.zip"
public = set(zipfile.ZipFile(PUBLIC).namelist())

ACTORS = [l.strip() for l in open(os.path.join(MOD, "tools/fps/assets_actors.txt")) if l.strip() and not l.startswith("#")]

done, missing, copied = set(), [], []

def find(vpath):
    """Retorna (origem, caminho real) ou ("public", None) ou (None, None)."""
    own = os.path.join(MOD, vpath)
    if os.path.exists(own) and vpath not in copied:
        return "mod", own
    for s in SOURCES:
        p = os.path.join(MODS, s, vpath)
        if os.path.exists(p):
            return s, p
        folder = os.path.dirname(p)        # só o cache (.dae.cached.psa etc.)
        if os.path.isdir(folder) and any(f.startswith(os.path.basename(p) + ".cached") for f in os.listdir(folder)):
            return s, p
    if vpath in public or any(k in public for k in (vpath + ".cached.pmd", vpath + ".cached.psa", vpath + ".cached.dds")):
        return "public", None
    return None, None

def copy(vpath):
    src, real = find(vpath)
    if src is None:
        missing.append(vpath); return None
    if src in ("public", "mod"):
        return real
    d = os.path.join(MOD, os.path.dirname(vpath))
    os.makedirs(d, exist_ok=True)
    base = os.path.basename(vpath)
    folder = os.path.dirname(real)
    for f in os.listdir(folder):              # o arquivo e os caches (.cached.pmd/.psa/.xmb)
        if f == base or f.startswith(base + "."):
            shutil.copy2(os.path.join(folder, f), os.path.join(d, f))
    copied.append(vpath)
    return os.path.join(MOD, vpath)

def read_xml(path):
    try:
        return ET.parse(path).getroot()
    except Exception as e:
        print("XML inválido:", path, e); return None

def visit_xml_refs(root, kind):
    for el in root.iter():
        t = el.tag
        if t == "mesh" and el.text: yield "art/meshes/" + el.text.strip()
        elif t == "texture" and el.get("file"): yield "art/textures/skins/" + el.get("file")
        elif t == "prop" and el.get("actor"): yield "art/actors/" + el.get("actor")
        elif t == "variant" and el.get("file"): yield "art/variants/" + el.get("file")
        elif t == "animation" and el.get("file"): yield "art/animation/" + el.get("file")
        elif t == "particles" and el.get("file"): yield "art/particles/" + el.get("file")
        elif t == "material" and el.text: yield "art/materials/" + el.text.strip()
        elif t == "Texture" and el.text: yield "art/textures/particles/" + el.text.strip()

def walk(vpath):
    if vpath in done: return
    done.add(vpath)
    real = copy(vpath)
    if not real or not vpath.endswith(".xml"): return
    root = read_xml(real)
    if root is None: return
    if vpath.startswith("audio/"):
        folder = os.path.dirname(vpath)
        path = root.findtext("Path") or ""
        for s in root.iter("Sound"):
            if s.text: walk(os.path.normpath(os.path.join(path.strip() or folder, s.text.strip())))
        return
    for ref in visit_xml_refs(root, vpath):
        walk(os.path.normpath(ref))

for a in ACTORS:
    walk(a)

print("copiados:", len(copied))
for m in sorted(set(missing)):
    print("FALTA:", m)
