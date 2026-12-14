"""Junta as imagens de uma pasta (as de preview_models.py) numa folha só.

Uso:  python3 tools/models/contact_sheet.py <pasta> <saida.png> [filtro]
"""
import glob
import os
import sys

from PIL import Image, ImageDraw

folder, out = sys.argv[1], sys.argv[2]
pattern = sys.argv[3] if len(sys.argv) > 3 else "*"
files = sorted(f for f in glob.glob(os.path.join(folder, pattern + ".png")) if os.path.abspath(f) != os.path.abspath(out))
cols, w, h = 5, 320, 240
rows = (len(files) + cols - 1) // cols
sheet = Image.new("RGB", (cols * w, rows * (h + 18)), "white")
draw = ImageDraw.Draw(sheet)
for i, f in enumerate(files):
	x, y = (i % cols) * w, (i // cols) * (h + 18)
	sheet.paste(Image.open(f).convert("RGB").resize((w, h)), (x, y + 18))
	draw.text((x + 4, y + 3), os.path.basename(f)[:-4], fill="black")
sheet.save(out)
print(out, len(files))
