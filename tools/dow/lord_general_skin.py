"""Textura do Lord General (herói da Guarda Imperial, tools/dow/factions.py):
a malha do Comissário com o sobretudo preto trocado pelo verde-oliva de Cádia
e o vermelho puxado para o carmim; dourado, pele e metal ficam.

Grava art/textures/skins/skeletal/imperial/imperial_lord_general.png.
Uso (na pasta do mod): python3 tools/dow/lord_general_skin.py
"""
import colorsys
import os

import numpy as np
from PIL import Image

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(MOD, "art/textures/skins/skeletal/imperial/imperial_commissar.png")
DST = os.path.join(MOD, "art/textures/skins/skeletal/imperial/imperial_lord_general.png")

a = np.asarray(Image.open(SRC).convert("RGB"), float) / 255
mx, mn = a.max(2), a.min(2)
sat = (mx - mn) / np.maximum(mx, 1e-4)
lum = a @ np.array((0.299, 0.587, 0.114))
hue = np.vectorize(lambda r, g, b: colorsys.rgb_to_hsv(r, g, b)[0])(a[..., 0], a[..., 1], a[..., 2])
# preto/cinza pouco saturado e escuro -> verde-oliva (tecido do sobretudo)
coat = np.clip((0.32 - sat) / 0.12, 0, 1) * np.clip((0.42 - lum) / 0.12, 0, 1)
olive = np.array((0.36, 0.37, 0.25))
a = a * (1 - coat[..., None]) + (olive * (0.22 + 1.5 * lum[..., None])) * coat[..., None]
# vermelho -> carmim mais escuro (faixa e forro)
red = np.clip((sat - 0.35) / 0.15, 0, 1) * (((hue < 0.03) | (hue > 0.95)).astype(float)) * np.clip((0.5 - lum) / 0.1, 0, 1)
a = a * (1 - red[..., None]) + (a * np.array((0.8, 0.55, 0.6))) * red[..., None]
Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(DST)
print("gravado", DST)
