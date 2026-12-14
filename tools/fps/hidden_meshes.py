#!/usr/bin/env python3
"""Malhas "ocultas" dos avatares em primeira pessoa: copia cada malha com
esqueleto listada em tools/hidden_meshes.json (gerado por gen_content.py),
mantendo ossos e pesos (as animações continuam valendo), e reduz cada bloco de
triângulos a um único triângulo degenerado (área zero: nada é desenhado).
Saída: art/meshes/skeletal/fps_hidden/*.dae.  Uso: python3 tools/hidden_meshes.py"""
import json, os, re, shutil
MOD = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # warhr/tools/fps -> warhr
OUT = os.path.join(MOD, "art/meshes/skeletal/fps_hidden")
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)


def collapse(m):
    tag, attrs, inner = m.group(1), m.group(2), m.group(3)
    stride = max(int(o) for o in re.findall(r'<input[^>]*offset="(\d+)"', inner)) + 1
    p = re.search(r"<p>(.*?)</p>", inner, re.S)
    first = p.group(1).split()[:stride]
    inner = inner[:p.start()] + "<p>" + " ".join(first * 3) + "</p>" + inner[p.end():]
    inner = re.sub(r"<vcount>.*?</vcount>", "<vcount>3</vcount>", inner, flags=re.S)
    attrs = re.sub(r'count="\d+"', 'count="1"', attrs)
    return f"<{tag}{attrs}>{inner}</{tag}>"


for mesh in json.load(open(os.path.join(MOD, "tools/fps/hidden_meshes.json"))):
    s = open(os.path.join(MOD, "art/meshes", mesh), encoding="utf-8").read()
    s = re.sub(r"<(triangles|polylist)(\s[^>]*)>(.*?)</\1>", collapse, s, flags=re.S)
    name = mesh.replace("skeletal/", "").replace("/", "_").replace(".dae", "_hidden.dae")
    open(os.path.join(OUT, name), "w", encoding="utf-8").write(s)
    print("ok", name)
