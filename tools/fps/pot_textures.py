#!/usr/bin/env python3
"""O motor exige texturas com lados em potência de 2. Redimensiona (sem manter a
proporção: a interface estica a imagem no tamanho do objeto) os PNG da interface.
Uso: python3 tools/pot_textures.py"""
import glob, os
from PIL import Image
MOD = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # warhr/tools/fps -> warhr
pot = lambda n: 1 << max(0, (n - 1).bit_length())
for f in glob.glob(os.path.join(MOD, "art/textures/ui/**/*.png"), recursive=True):
    im = Image.open(f)
    w, h = im.size
    W, H = min(2048, pot(w)), min(2048, pot(h))
    if (w, h) != (W, H):
        im.resize((W, H), Image.LANCZOS).save(f)
        print("redimensionado", os.path.relpath(f, MOD), (w, h), "->", (W, H))
