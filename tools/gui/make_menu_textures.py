#!/usr/bin/env python3
"""Gera as texturas do menu principal (tema gótico do Warhammer 40.000).

Uso, na pasta do mod:
    python3 tools/gui/make_menu_textures.py <imagem_de_fundo.png>

Saída:
    art/textures/ui/pregame/backgrounds/warhr_battle.png  fundo (2048x1024, esticado;
        o BackgroundHandler mostra na proporção original guardada em background.js)
    art/textures/ui/pregame/warhr/*.png                   vinheta, painel, botões, logo
"""
import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

MOD = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BG_DIR = os.path.join(MOD, "art/textures/ui/pregame/backgrounds")
UI_DIR = os.path.join(MOD, "art/textures/ui/pregame/warhr")

GOLD = (201, 160, 72)
GOLD_LIGHT = (248, 222, 150)
GOLD_DARK = (110, 78, 28)
CRIMSON = (120, 14, 12)
IRON = (22, 20, 20)

FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/urw-base35/C059-Bold.otf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
]


def font(size):
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def background(src):
    img = Image.open(src).convert("RGB")
    print("fundo: %dx%d, proporção %.4f" % (img.width, img.height, img.width / img.height))
    img.resize((2048, 1024), Image.LANCZOS).save(os.path.join(BG_DIR, "warhr_battle.png"))


def vignette():
    """Escurece as bordas, mais à esquerda (atrás do menu), com um tom de brasa embaixo."""
    w, h = 512, 256
    img = Image.new("RGBA", (w, h))
    px = img.load()
    for y in range(h):
        v = y / (h - 1)
        for x in range(w):
            u = x / (w - 1)
            d = math.hypot((u - 0.55) * 1.25, (v - 0.45) * 1.1)
            a = max(0.0, d - 0.35) * 1.6
            a += max(0.0, 0.32 - u) * 1.6           # coluna do menu
            a += max(0.0, v - 0.80) * 1.5           # rodapé
            a += max(0.0, 0.10 - v) * 2.0           # topo
            a = min(a, 0.92)
            r = int(30 * max(0.0, v - 0.6) / 0.4)  # brasa avermelhada no rodapé
            px[x, y] = (r, 0, 0, int(255 * a))
    img.save(os.path.join(UI_DIR, "vignette.png"))


def noise(w, h, seed, blur):
    rnd = random.Random(seed)
    n = Image.new("L", (w, h))
    n.putdata([rnd.randint(0, 255) for _ in range(w * h)])
    # embrulha antes de borrar para continuar emendando sem costura
    big = Image.new("L", (w * 3, h * 3))
    for i in range(3):
        for j in range(3):
            big.paste(n, (i * w, j * h))
    return big.filter(ImageFilter.GaussianBlur(blur)).crop((w, h, 2 * w, 2 * h))


def panel():
    """Chapa de ferro escuro, escovada na vertical, emendável."""
    w = h = 256
    fine = noise(w, h, 1, 0.8)
    streak = noise(w, h, 2, 2).resize((w, 8)).resize((w, h), Image.BILINEAR)
    blotch = noise(w, h, 3, 18)
    img = Image.new("RGB", (w, h))
    px = img.load()
    f, s, b = fine.load(), streak.load(), blotch.load()
    for y in range(h):
        for x in range(w):
            k = 0.55 * f[x, y] / 255 + 0.25 * s[x, y] / 255 + 0.20 * b[x, y] / 255
            k = 0.65 + 0.7 * (k - 0.5)
            rust = max(0.0, b[x, y] / 255 - 0.55) * 1.6
            px[x, y] = (int(IRON[0] * k + 28 * rust), int(IRON[1] * k + 10 * rust), int(IRON[2] * k + 4 * rust))
    img.save(os.path.join(UI_DIR, "panel.png"))


def button(name, top, bottom, border, glow):
    w, h = 256, 32
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / (h - 1)
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        d.line([(0, y), (w, y)], fill=c + (240,))
    grain = noise(w, h, 7, 0.6).point(lambda v: int(v * 0.12))
    img = Image.composite(Image.new("RGBA", (w, h), (0, 0, 0, 255)), img, grain)
    d = ImageDraw.Draw(img)
    if glow:
        g = Image.new("L", (w, h))
        ImageDraw.Draw(g).ellipse((w * 0.15, h * 0.2, w * 0.85, h * 1.4), fill=110)
        g = g.filter(ImageFilter.GaussianBlur(10))
        img = Image.composite(Image.new("RGBA", (w, h), glow + (255,)), img, g)
        d = ImageDraw.Draw(img)
    d.rectangle((0, 0, w - 1, h - 1), outline=border + (255,))
    d.rectangle((2, 2, w - 3, h - 3), outline=GOLD_DARK + (180,))
    d.line([(3, 3), (w - 4, 3)], fill=(255, 235, 190, 50))
    # pontas de flecha góticas nas laterais
    for cx, sgn in ((9, 1), (w - 10, -1)):
        d.polygon([(cx - 4 * sgn, h // 2), (cx, h // 2 - 5), (cx + 4 * sgn, h // 2), (cx, h // 2 + 5)],
                  fill=border + (255,))
    img.save(os.path.join(UI_DIR, name))


def logo():
    w, h = 512, 256
    text = Image.new("L", (w, h))
    d = ImageDraw.Draw(text)
    def fit(s, size, maxw):
        while size > 10 and d.textlength(s, font=font(size)) > maxw:
            size -= 2
        return font(size)

    def centered(s, f, y):
        box = d.textbbox((0, 0), s, font=f)
        d.text(((w - (box[2] - box[0])) / 2 - box[0], y - box[1]), s, font=f, fill=255)
        return box[2] - box[0], box[3] - box[1]

    centered("WARHAMMER", fit("WARHAMMER", 84, w - 40), 40)
    tw, th = centered("40.000", font(52), 146)
    y = 146 + th // 2
    a, b = (w - tw) // 2 - 16, (w + tw) // 2 + 16
    d.rectangle((50, y - 2, a - 10, y + 2), fill=255)
    d.rectangle((b + 10, y - 2, w - 50, y + 2), fill=255)
    d.polygon([(a - 10, y - 6), (a + 2, y), (a - 10, y + 6)], fill=255)
    d.polygon([(b + 10, y - 6), (b - 2, y), (b + 10, y + 6)], fill=255)

    # gradiente dourado com bisel
    grad = Image.new("RGB", (w, h))
    gd = ImageDraw.Draw(grad)
    for y in range(h):
        t = (y % 128) / 127
        c = GOLD_LIGHT if t < 0.35 else GOLD
        k = 1.0 - 0.45 * abs(t - 0.35)
        gd.line([(0, y), (w, y)], fill=tuple(int(v * k) for v in c))
    emboss = text.filter(ImageFilter.GaussianBlur(1.5)).filter(ImageFilter.EMBOSS)
    grad = ImageChops.multiply(grad, Image.merge("RGB", [emboss.point(lambda v: min(255, v * 2))] * 3))

    shadow = text.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(4))
    outline = text.filter(ImageFilter.MaxFilter(5))
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out = Image.composite(Image.new("RGBA", (w, h), CRIMSON + (255,)), out, shadow.point(lambda v: int(v * 0.85)))
    out = Image.composite(Image.new("RGBA", (w, h), (12, 8, 6, 255)), out, outline)
    out = Image.composite(grad.convert("RGBA"), out, text)
    out.save(os.path.join(UI_DIR, "logo.png"))


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    os.makedirs(BG_DIR, exist_ok=True)
    os.makedirs(UI_DIR, exist_ok=True)
    background(sys.argv[1])
    vignette()
    panel()
    button("button.png", (46, 38, 34), (14, 11, 10), GOLD_DARK, None)
    button("button_over.png", (92, 22, 16), (30, 6, 5), GOLD, (190, 60, 20))
    button("button_pressed.png", (140, 34, 18), (60, 10, 6), GOLD_LIGHT, (255, 120, 40))
    button("button_disabled.png", (34, 32, 32), (18, 18, 18), (70, 66, 60), None)
    logo()


if __name__ == "__main__":
    main()
