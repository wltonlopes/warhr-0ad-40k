#!/usr/bin/env python3
"""Recolore as texturas trazidas do warhr para as variantes do 40K (Caos,
capitão dos Astartes, comissário, Esfolado necron, Shas'O, Orks...).
Gera art/textures/skins/skeletal/w40k/*.png.  Uso: python3 tools/recolor.py"""
import os, numpy as np
from PIL import Image

MOD = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # warhr/tools/fps -> warhr
SK = os.path.join(MOD, "art/textures/skins/skeletal")
OUT = os.path.join(SK, "w40k"); os.makedirs(OUT, exist_ok=True)

def rgb2hsv(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx = a.max(-1); mn = a.min(-1); d = mx - mn
    h = np.zeros_like(mx)
    m = d > 1e-6
    rm = m & (mx == r); gm = m & (mx == g) & ~rm; bm = m & ~rm & ~gm
    h[rm] = ((g - b)[rm] / d[rm]) % 6
    h[gm] = (b - r)[gm] / d[gm] + 2
    h[bm] = (r - g)[bm] / d[bm] + 4
    h = h / 6.0
    s = np.where(mx > 1e-6, d / np.maximum(mx, 1e-6), 0)
    return h, s, mx

def hsv2rgb(h, s, v):
    i = np.floor(h * 6).astype(int) % 6
    f = h * 6 - np.floor(h * 6)
    p, q, t = v * (1 - s), v * (1 - f * s), v * (1 - (1 - f) * s)
    out = np.zeros(h.shape + (3,))
    for k, (R, G, B) in enumerate([(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)]):
        m = i == k
        out[m] = np.stack([R[m], G[m], B[m]], -1)
    return out

def recolor(src, dst, rules, tint=None):
    a = np.asarray(Image.open(os.path.join(SK, src)).convert("RGB")).astype(float) / 255
    h, s, v = rgb2hsv(a)
    for (h0, h1, smin), (nh, ns, vmul) in rules:
        m = (s >= smin) & ((h >= h0) & (h <= h1) if h0 <= h1 else ((h >= h0) | (h <= h1)))
        h = np.where(m, nh, h)
        s = np.where(m, np.clip(s * ns, 0, 1), s)
        v = np.where(m, np.clip(v * vmul, 0, 1), v)
    out = hsv2rgb(h, s, v)
    if tint is not None:                       # leve banho de cor (sujeira, ferrugem)
        t = np.array(tint[:3]) / 255
        out = out * (1 - tint[3]) + out * t * tint[3] * 1.6
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, dst))
    print("gerado", dst)

BLUE, RED, GREEN = (0.53, 0.72, 0.18), (0.94, 0.06, 0.25), (0.17, 0.42, 0.22)
ANY = (0.0, 1.0, 0.0)          # qualquer matiz (para banhos de cor em texturas cinzentas)
PURPLE = (0.70, 0.90, 0.15)
OLIVE = (0.02, 0.20, 0.10)

# ---- Caos ----
# Fuzileiro do Caos (Portadores da Palavra): azul -> carmim escuro.
recolor("marines/marine_mk7.png", "chaos_marine.png", [(BLUE, (0.985, 1.0, 0.72))], tint=(90, 40, 30, 0.2))
# Berserker de Khorne: vermelho vivo com latão.
recolor("marines/marine_mk7.png", "khorne_berserker.png", [(BLUE, (0.0, 1.25, 1.05))], tint=(170, 120, 60, 0.15))
# Exterminador do Caos (Legião Negra): vermelho -> negro, ouro fica.
recolor("marines/cataphractii_terminator.png", "chaos_terminator.png", [(RED, (0.0, 0.08, 0.42))])
# Cultista: casacos de Krieg tingidos de vermelho-ferrugem, sujos.
recolor("imperial/krieg_guardsman.png", "chaos_cultist.png", [(OLIVE, (0.99, 0.85, 0.85))], tint=(120, 50, 40, 0.3))
# Brutamontes infernal (Helbrute): Dreadnought cinzento banhado de sangue.
recolor("marines/dreadnought.png", "chaos_helbrute.png", [], tint=(170, 40, 35, 0.55))
# Profanador (Defiler): colosso de bronze e vermelho.
recolor("imperial/imperial_heavy_mech.png", "chaos_defiler.png", [(BLUE, (0.99, 0.9, 0.8))], tint=(150, 70, 40, 0.5))
# Príncipe-demônio: púrpura -> carmim.
recolor("chaos/chaos_daemon.png", "chaos_daemon_prince.png", [(PURPLE, (0.985, 1.0, 1.0))])

# ---- Imperium ----
# Capitão dos Astartes (armadura de exterminador dourada).
recolor("marines/cataphractii_terminator.png", "marine_captain.png", [(RED, (0.11, 0.85, 1.35))])
# Comissário: sobretudo negro.
recolor("imperial/krieg_guardsman.png", "imperial_commissar.png", [(OLIVE, (0.0, 0.1, 0.5))])

# ---- Necrons ----
# Esfolado: brilho verde -> vermelho, metal enferrujado.
recolor("necron/necron_warrior.png", "necron_flayed.png", [(GREEN, (0.0, 1.0, 1.0)), ((0.2, 0.45, 0.5), (0.0, 1.0, 1.0))], tint=(150, 80, 60, 0.3))
# Senhor Supremo: brilho verde -> dourado.
recolor("necron/necron_lord.png", "necron_overlord.png", [((0.2, 0.45, 0.3), (0.13, 1.0, 1.2))], tint=(190, 160, 90, 0.2))

# ---- T'au ----
# Shas'O: traje de batalha escuro, azul-ardósia.
recolor("tau/tau_battlesuit.png", "tau_shaso.png", [], tint=(90, 120, 160, 0.5))

# ---- Orks ----
recolor("imperial/imperial_battle_mech.png", "ork_deff_dread.png", [(BLUE, (0.12, 0.9, 0.9))], tint=(150, 110, 50, 0.55))
# Modelo Ork (Tripo, tools/rig/rig_infantry.py): armadura vermelha dos Evil
# Sunz no original; cores de clã para os garotos e os meganobs.
recolor("orks/ork_boy.png", "ork_boy_goff.png", [(RED, (0.0, 0.05, 0.35))])
recolor("orks/ork_boy.png", "ork_boy_badmoon.png", [(RED, (0.13, 1.0, 1.6))])
recolor("orks/ork_boy.png", "ork_boy_deathskull.png", [(RED, (0.58, 0.9, 1.1))])
recolor("orks/ork_warboss.png", "ork_meganob.png", [(RED, (0.0, 0.05, 0.35))])

# ---- Eldar (Asuryani) ----
# Guerreiro de Aspecto (Tripo): vermelho dos Dragões de Fogo no original; a cor
# de cada Templo de Aspecto.
recolor("eldar/eldar_aspect_warrior.png", "eldar_dire_avenger.png", [(RED, (0.62, 1.0, 1.25))])
recolor("eldar/eldar_aspect_warrior.png", "eldar_banshee.png", [(RED, (0.09, 0.18, 2.3))])
recolor("eldar/eldar_aspect_warrior.png", "eldar_scorpion.png", [(RED, (0.33, 0.9, 0.85))])
recolor("eldar/eldar_aspect_warrior.png", "eldar_reaper.png", [(RED, (0.0, 0.05, 0.3))])
recolor("eldar/eldar_aspect_warrior.png", "eldar_guardian.png", [(RED, (0.40, 0.75, 1.1))])
recolor("eldar/eldar_aspect_warrior.png", "eldar_autarch.png", [(RED, (0.12, 0.9, 1.6))])
# Senhor Espectral: o mech imperial em osso-espectral (marfim) com detalhes azuis.
recolor("imperial/imperial_battle_mech.png", "eldar_wraithlord.png", [(BLUE, (0.6, 0.8, 1.1))], tint=(225, 215, 190, 0.55))
