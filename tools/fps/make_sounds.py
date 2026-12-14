#!/usr/bin/env python3
"""Sintetiza os sons das armas de energia (nenhum mod tinha): laser, pulso,
gauss, trilho, estilhaço e garras.  Gera audio/attack/weapon/w40k/*.ogg (ffmpeg).
Uso: python3 tools/make_sounds.py"""
import os, subprocess, wave
import numpy as np

MOD = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # warhr/tools/fps -> warhr
OUT = os.path.join(MOD, "audio/attack/weapon/w40k")
os.makedirs(OUT, exist_ok=True)
SR = 44100
rng = np.random.default_rng(40000)

def env(n, attack=0.004, decay=6.0):
    t = np.arange(n) / SR
    a = np.minimum(1, t / attack)
    return a * np.exp(-t * decay)

def sweep(f0, f1, dur, shape="sin"):
    n = int(dur * SR)
    f = np.geomspace(f0, f1, n)
    ph = 2 * np.pi * np.cumsum(f) / SR
    if shape == "saw":
        return 2 * ((ph / (2 * np.pi)) % 1) - 1
    if shape == "square":
        return np.sign(np.sin(ph))
    return np.sin(ph)

def noise(dur):
    return rng.uniform(-1, 1, int(dur * SR))

def lowpass(x, k):
    y = np.zeros_like(x); acc = 0.0
    for i, v in enumerate(x):
        acc += (v - acc) * k
        y[i] = acc
    return y

def save(name, x):
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.85
    wav = os.path.join(OUT, name + ".wav")
    with wave.open(wav, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "libvorbis", "-q:a", "5",
                    os.path.join(OUT, name + ".ogg")], check=True)
    os.remove(wav)
    print("som", name)

def mix(*parts):
    n = max(len(p) for p in parts)
    out = np.zeros(n)
    for p in parts:
        out[:len(p)] += p
    return out

# Fuzil laser: "piu" agudo e seco.
d = 0.22; n = int(d * SR)
save("lasgun", mix(sweep(2400, 500, d, "saw") * env(n, decay=16) * 0.7, lowpass(noise(d), 0.3) * env(n, decay=40) * 0.5))
# Pistola laser: mais curta e aguda.
d = 0.15; n = int(d * SR)
save("laspistol", sweep(3200, 900, d, "saw") * env(n, decay=24))
# Fuzil de pulso t'au: golpe grave com zumbido de plasma.
d = 0.3; n = int(d * SR)
save("pulse", mix(sweep(900, 140, d, "square") * env(n, decay=12) * 0.5, sweep(160, 60, d) * env(n, decay=9),
                  lowpass(noise(d), 0.15) * env(n, decay=20) * 0.6))
# Fuzil de trilho: estalo supersônico e eco metálico.
d = 0.9; n = int(d * SR)
crack = noise(0.03) * env(int(0.03 * SR), attack=0.0005, decay=60)
save("railgun", mix(crack * 1.5, sweep(4000, 300, d, "saw") * env(n, decay=5) * 0.35, sweep(90, 40, d) * env(n, decay=4)))
# Gauss necron: zumbido elétrico que descasca (modulação em anel).
d = 0.45; n = int(d * SR)
t = np.arange(n) / SR
ring = np.sin(2 * np.pi * 70 * t) * sweep(1800, 400, d)
save("gauss", mix(ring * env(n, decay=7), noise(d) * np.sin(2 * np.pi * 50 * t) ** 2 * env(n, decay=10) * 0.5))
# Fuzil de estilhaços drukhari: chiado rápido.
d = 0.16; n = int(d * SR)
save("splinter", mix(lowpass(noise(d), 0.6) * env(n, attack=0.001, decay=30), sweep(5000, 2500, d) * env(n, decay=35) * 0.3))
# Canhão de explosão/multilaser: disparo pesado de energia.
d = 0.5; n = int(d * SR)
save("multilaser", mix(sweep(1400, 200, d, "saw") * env(n, decay=8) * 0.6, sweep(120, 40, d) * env(n, decay=6), lowpass(noise(d), 0.2) * env(n, decay=12) * 0.4))
# Garras/lâmina demoníaca: rasgo.
d = 0.3; n = int(d * SR)
save("claws", mix(lowpass(noise(d), 0.5) * env(n, attack=0.02, decay=10), sweep(300, 120, d, "saw") * env(n, decay=12) * 0.3))
