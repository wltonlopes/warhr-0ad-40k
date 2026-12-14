#!/usr/bin/env python3
"""Gera as texturas da interface FPS (art/textures/ui/fps/ e o cursor de mira).
Uso: python3 tools/make_ui.py"""
import math, os
from PIL import Image, ImageDraw, ImageFilter

MOD = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # warhr/tools/fps -> warhr
UI = os.path.join(MOD, "art/textures/ui/fps")
CUR = os.path.join(MOD, "art/textures/cursors")
os.makedirs(UI, exist_ok=True); os.makedirs(CUR, exist_ok=True)

def save(im, name, folder=UI):
    im.save(os.path.join(folder, name)); print("gerado", name)

# Mira (cursor 32x32, ponto quente no centro): quatro traços e ponto, com contorno escuro.
def crosshair(color, name, gap=4, length=7):
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = 16
    segs = [((c, c - gap - length), (c, c - gap)), ((c, c + gap), (c, c + gap + length)),
            ((c - gap - length, c), (c - gap, c)), ((c + gap, c), (c + gap + length, c))]
    for a, b in segs: d.line([a, b], fill=(0, 0, 0, 200), width=4)
    d.ellipse((c - 2, c - 2, c + 2, c + 2), fill=(0, 0, 0, 200))
    for a, b in segs: d.line([a, b], fill=color, width=2)
    d.ellipse((c - 1, c - 1, c + 1, c + 1), fill=color)
    save(im, name + ".png", CUR)
    open(os.path.join(CUR, name + ".txt"), "w").write("16 16\n")
crosshair((240, 240, 230, 255), "fps-crosshair")
crosshair((255, 70, 50, 255), "fps-crosshair-enemy")
crosshair((120, 230, 120, 255), "fps-crosshair-ally")

# Marca de acerto (X) e de abate (X vermelho maior)
def hitmark(color, name, size=48, w=3):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = size // 2
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        d.line([(c + sx * 8, c + sy * 8), (c + sx * 18, c + sy * 18)], fill=(0, 0, 0, 180), width=w + 2)
        d.line([(c + sx * 8, c + sy * 8), (c + sx * 18, c + sy * 18)], fill=color, width=w)
    save(im, name)
hitmark((255, 255, 255, 255), "hitmarker.png")
hitmark((255, 60, 40, 255), "killmarker.png", w=4)

# Vinheta de dano (vermelho nas bordas) e de Fúria (dourado)
def vignette(rgb, name, power=2.2, alpha=230):
    W, H = 512, 288
    im = Image.new("RGBA", (W, H))
    px = im.load()
    for y in range(H):
        for x in range(W):
            dx = (x - W / 2) / (W / 2); dy = (y - H / 2) / (H / 2)
            r = min(1, math.sqrt(dx * dx * 0.8 + dy * dy * 1.0))
            a = int(alpha * max(0, (r - 0.45) / 0.55) ** power)
            px[x, y] = (*rgb, a)
    save(im, name)
vignette((170, 0, 0), "vignette_damage.png")
vignette((255, 190, 60), "vignette_fury.png", power=2.6, alpha=170)
vignette((0, 0, 0), "vignette_dark.png", power=1.6, alpha=150)

# Indicador de direção do dano (arco vermelho apontando para cima; a interface gira com 8 variantes)
for i in range(8):
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    ang = -90 + i * 45
    d.arc((28, 28, 228, 228), ang - 22, ang + 22, fill=(220, 20, 10, 230), width=10)
    im = im.filter(ImageFilter.GaussianBlur(1.2))
    save(im, f"damage_dir_{i}.png")

# Marcadores no mundo: objetivo (losango dourado), chefe (caveira estilizada), aliado (chevron verde), destino
def diamond(fill, name, size=40):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = size / 2
    pts = [(c, 3), (size - 4, c), (c, size - 3), (4, c)]
    d.polygon(pts, fill=(0, 0, 0, 160)); d.polygon([(c, 7), (size - 8, c), (c, size - 7), (8, c)], fill=fill)
    d.polygon([(c, 13), (size - 14, c), (c, size - 13), (14, c)], fill=(0, 0, 0, 120))
    save(im, name)
diamond((240, 190, 60, 255), "marker_objective.png")
diamond((230, 50, 40, 255), "marker_boss.png")
diamond((90, 200, 255, 255), "marker_reach.png")
im = Image.new("RGBA", (32, 32), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.polygon([(4, 8), (16, 20), (28, 8), (28, 14), (16, 26), (4, 14)], fill=(0, 0, 0, 170))
d.polygon([(6, 10), (16, 20), (26, 10), (26, 13), (16, 23), (6, 13)], fill=(110, 230, 120, 255))
save(im, "marker_ally.png")

# Painéis: placas de metal escuro com borda bronze
def panel(name, W, H, border=(160, 120, 60), fill=(18, 16, 14, 205)):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cut = 10
    poly = [(cut, 0), (W - 1, 0), (W - 1, H - 1 - cut), (W - 1 - cut, H - 1), (0, H - 1), (0, cut)]
    d.polygon(poly, fill=fill)
    d.line(poly + [poly[0]], fill=(*border, 255), width=2)
    d.line([(cut + 4, 4), (W - 6, 4)], fill=(*border, 90), width=1)
    save(im, name)
panel("panel_wide.png", 512, 128)
panel("panel_small.png", 256, 128)
panel("panel_tall.png", 256, 512)

# Barras
def bar(name, rgb, W=256, H=16):
    im = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(im)
    for y in range(H):
        k = 1.25 - 0.6 * abs(y - H * 0.35) / H
        d.line([(0, y), (W, y)], fill=(min(255, int(rgb[0] * k)), min(255, int(rgb[1] * k)), min(255, int(rgb[2] * k)), 255))
    save(im, name)
bar("bar_health.png", (190, 30, 25)); bar("bar_health_low.png", (255, 40, 20)); bar("bar_boss.png", (150, 20, 120))
bar("bar_ability.png", (230, 170, 50)); bar("bar_reload.png", (220, 220, 220)); bar("bar_back.png", (35, 30, 28))

# Raio do Trovão (emblema da Legio Tonitrus) e emblema de Ursh
def bolt(size=256, color=(235, 190, 70)):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im); s = size / 256
    d.ellipse((8 * s, 8 * s, 248 * s, 248 * s), fill=(25, 20, 18, 255), outline=(160, 120, 60, 255), width=int(6 * s))
    pts = [(150, 24), (70, 140), (122, 140), (96, 232), (190, 104), (136, 104), (172, 24)]
    d.polygon([(x * s, y * s) for x, y in pts], fill=color, outline=(90, 60, 20, 255))
    return im
save(bolt(), "emblem_thunder.png")
im = Image.new("RGBA", (256, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.ellipse((8, 8, 248, 248), fill=(30, 18, 14, 255), outline=(140, 60, 40, 255), width=6)
d.polygon([(128, 30), (220, 200), (36, 200)], outline=(200, 80, 50, 255), width=10)
d.ellipse((98, 110, 158, 170), outline=(200, 80, 50, 255), width=10)
save(im, "emblem_ursh.png")
