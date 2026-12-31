#!/usr/bin/env python3
"""Sintetiza os sons das armas de energia (nenhum mod tinha): laser, pulso,
gauss, trilho, estilhaço e garras.  Gera audio/attack/weapon/w40k/*.ogg (ffmpeg).
Uso: python3 tools/fps/make_sounds.py [nome...]  (sem nome: todos; sem ffmpeg, usa a libsndfile)"""
import ctypes, os, shutil, subprocess, sys, wave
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

def save_sndfile(path, x):
    """Grava OGG Vorbis pela libsndfile (qualidade 0.5, como o -q:a 5)."""
    class Info(ctypes.Structure):
        _fields_ = [("frames", ctypes.c_int64)] + [(k, ctypes.c_int) for k in ("samplerate", "channels", "format", "sections", "seekable")]
    lib = ctypes.CDLL("libsndfile.so.1")
    lib.sf_open.restype = ctypes.c_void_p
    lib.sf_open.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p]
    lib.sf_command.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
    lib.sf_writef_double.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64]
    lib.sf_close.argtypes = [ctypes.c_void_p]
    info = Info(0, SR, 1, 0x200060, 0, 0)  # SF_FORMAT_OGG | SF_FORMAT_VORBIS
    f = lib.sf_open(path.encode(), 0x20, ctypes.byref(info))
    if not f:
        raise RuntimeError("libsndfile não abriu " + path)
    quality = ctypes.c_double(0.5)
    lib.sf_command(f, 0x1300, ctypes.byref(quality), 8)  # SFC_SET_VBR_ENCODING_QUALITY
    x = np.ascontiguousarray(x, dtype=np.float64)
    lib.sf_writef_double(f, x.ctypes.data, len(x))
    lib.sf_close(f)

def save(name, x, peak=0.85):
    if sys.argv[1:] and name.split("_")[0] not in sys.argv[1:]:
        return
    x = x / (np.max(np.abs(x)) + 1e-9) * peak
    if not shutil.which("ffmpeg"):
        save_sndfile(os.path.join(OUT, name + ".ogg"), x)
        print("som", name)
        return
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

# Espada-serra: o motor acelera, cai de giro ao morder e volta. Quatro variações
# (rotação e hora da mordida), sorteadas pelo grupo chainsword.xml.
def band(x, lo, hi):
    """Passa-faixa de bordas suaves, pela FFT."""
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(np.fft.rfft(x) / ((1 + (lo / np.maximum(f, 1)) ** 4) * (1 + (f / hi) ** 4)), len(x))

def chainsaw(dur, idle, top, bite):
    n = int(dur * SR); t = np.arange(n) / SR
    hz = np.interp(t, [0, 0.13, bite, bite + 0.12, dur - 0.12, dur], [idle, top, top, top * 0.68, top * 0.9, idle])
    hz *= 1 + 0.03 * band(rng.standard_normal(n), 2, 25) / 0.03
    cyc = np.cumsum(hz) / SR
    k = cyc.astype(int); ph = cyc - k
    power = rng.uniform(0.7, 1.0, k[-1] + 2)[k]  # cada explosão do cilindro sai um pouco diferente
    motor = power * (np.exp(-ph * 5) * np.sin(2 * np.pi * ph * 3) + 0.5 * np.exp(-ph * 9) * (1 - 2 * ph))
    exhaust = band(rng.standard_normal(n), 300, 1800) * np.exp(-ph * 4) * power
    teeth = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * cyc * 5))  # elos da corrente
    chain = band(rng.standard_normal(n), 2200, 7000) * (0.35 + 0.65 * teeth)
    cut = np.exp(-((t - bite - 0.13) / 0.14) ** 2)  # a mordida
    metal = sum(np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) for f in (1730, 2610, 3890)) * teeth
    x = motor * 1.1 + exhaust * 1.6 + chain * (0.35 + 1.3 * cut) + metal * 0.10 * cut
    x = np.tanh(band(x, 70, 9000) * 1.5)
    return x * np.minimum(1, t / 0.03) * np.minimum(1, (dur - t) / 0.18) ** 1.5

for i, args in enumerate([(0.85, 60, 128, 0.22), (0.78, 66, 140, 0.18), (0.92, 56, 118, 0.27), (0.8, 62, 133, 0.30)]):
    save("chainsword_%d" % (i + 1), chainsaw(*args), 0.7)

# Raio térmico (Triarch Stalker): estalo da descarga, zumbido grave do feixe
# e o chiado do metal derretendo, que sobra depois que ele apaga.
def heat_ray(dur=1.5, beam=0.75):
    n = int(dur * SR); t = np.arange(n) / SR
    on = np.minimum(1, t / 0.02) * np.where(t < beam, 1, np.exp(-(t - beam) * 14))
    f = 92 * (1 + 0.02 * np.sin(2 * np.pi * 7 * t)); ph = 2 * np.pi * np.cumsum(f) / SR
    hum = sum(np.sin(ph * k + k) / k ** 0.8 for k in range(1, 9)) * (0.8 + 0.2 * np.sin(2 * np.pi * 31 * t))
    whine = np.sin(2 * np.pi * np.cumsum(np.interp(t, [0, 0.1, beam, dur], [2400, 1250, 1100, 500])) / SR)
    crack = band(rng.standard_normal(n), 400, 6000) * np.exp(-t * 26)
    sizzle = band(rng.standard_normal(n), 2500, 9000) * (0.6 + 0.4 * band(rng.standard_normal(n), 5, 40) * 20)
    sizzle *= np.minimum(1, t / 0.1) * np.exp(-np.maximum(0, t - beam) * 4)
    x = np.tanh(hum * 0.45 * on + whine * 0.16 * on + crack * 2.2 + sizzle * 0.45)
    return x * np.minimum(1, (dur - t) / 0.2)

save("heatray", heat_ray(), 0.8)
