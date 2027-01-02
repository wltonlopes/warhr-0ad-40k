"""Helbrute do Caos: o Dreadnought corrompido (modelo do usuário, helbrutes.glb
e a prancha "Ficha Técnica do Helbrute do Caos.png", 2027-01-02), no lugar do
Dreadnought recolorido, em todas as Legiões.

  malha e animações   tools/fps/rig/creatures_chaos.py (rig_creature.py ch_helbrute)
  cores               a textura do modelo é vermelha; COLORS pinta só a chapa
                      vermelha na cor de cada Legião (ouro, osso e ferro ficam)
  retrato             recorte da prancha (portrait())

Gravado por tools/dow/legions.py (assets); a unidade está em factions.py. A
tabela do FPS (tools/fps/w40k_data.py) lê o actor units/tripo/chaos/helbrute.xml.

Uso avulso (retrato; numpy e Pillow): python3 tools/dow/helbrute.py "<prancha.png>"
"""
import os

import numpy as np
from PIL import Image

import chapters as CH

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SKINS = os.path.join(MOD, "art/textures/skins")
NAME = "ch_helbrute"
MODEL = "units/w40k/chaos/helbrute.xml"          # Legião Negra, a campanha e o FPS
SOURCE_MODEL = "units/tripo/chaos/helbrute.xml"
LOADED = "props/units/weapons/ammo/loaded_anchor.xml"
RED = "skeletal/chaos/%s.png" % NAME             # a cor do modelo
BLACK = "legions/black_legion/%s.png" % NAME
# Paleta da prancha: preto (Legião Negra), verde (Nurgle), vermelho (Khorne),
# azul (Tzeentch), roxo (Slaanesh) e o vermelho escuro dos Word Bearers.
COLORS = {"black_legion": (34, 35, 42), "death_guard": (92, 106, 62), "world_eaters": (150, 24, 24), "thousand_sons": (28, 76, 160),
	"emperors_children": (122, 46, 128), "word_bearers": (104, 18, 26)}
PORTRAIT = "art/textures/ui/session/portraits/units/chaos/%s.png" % NAME
SIDE = 1024                                      # lado das cores das Legiões (o relevo fica em 2048)
CROP = (30, 345, 430, 745)                       # o busto com o canhão, na prancha


def texture(lg):
	return "legions/%s/%s.png" % (lg, NAME)


def recolor(img, color):
	return CH.recolor_red(img, color, hue=(17, 6), sat=(0.30, 0.14)).convert("RGB")


def paint(rel, color):
	"""Grava a textura na cor pedida, se faltar ou estiver velha."""
	src, dst = os.path.join(SKINS, RED), os.path.join(SKINS, rel)
	new = max(os.path.getmtime(src), os.path.getmtime(os.path.abspath(__file__)))
	if os.path.isfile(dst) and os.path.getmtime(dst) >= new:
		return
	os.makedirs(os.path.dirname(dst), exist_ok=True)
	recolor(Image.open(src), color).resize((SIDE, SIDE), Image.LANCZOS).save(dst, optimize=True)


def actor():
	import struct_fx as fx
	# fumaça suja das duas chaminés; some na morte (a carcaça não fumega sem fim)
	smoke = fx.particles("ch_helbrute_exhaust", "art/textures/particles/smoke_128b.png", 5, (0.9, 1.7), ((-0.15, 0.15), (0, 0.1), (-0.15, 0.15)),
		((-0.25, 0.25), (1.2, 2.2), (-0.25, 0.25)), (0.5, 0.9), ((0.10, 0.16), (0.09, 0.14), (0.09, 0.14)), growth=0.9, spin=0.5, blend="over")
	smoke = "".join(smoke.replace('attachpoint="root"', 'attachpoint="exhaust_%s"' % s) for s in "RL")

	def variant(name, clip, speed, extra="", props=""):
		return ('\t\t<variant %sname="%s">\n\t\t\t<animations>\n\t\t\t\t<animation %sfile="creature/%s/%s.dae" name="%s" speed="%d"/>\n'
			'\t\t\t</animations>\n%s\t\t</variant>\n') % ('frequency="1" ' if name == "Idle" else "", name, extra, NAME, clip,
			name.capitalize() if name == "death" else name, speed, "\t\t\t<props>\n%s\t\t\t</props>\n" % props if props else "")

	def prop(model, at):
		return '\t\t\t\t<prop actor="%s" attachpoint="%s"/>\n' % (model, at)
	maps = "".join('\t\t\t\t<texture file="%s" name="%s"/>\n' % (f, n) for f, n in (
		(BLACK, "baseTex"), (RED[:-4] + "_norm.png", "normTex"), (RED[:-4] + "_spec.png", "specTex")))
	return ('<?xml version="1.0" encoding="utf-8"?>\n<!-- Gerado por tools/dow/helbrute.py (gen_dow.py): mude lá e rode de novo. -->\n'
		'<!-- Helbrute do Caos (malha de tools/fps/rig/creatures_chaos.py): canhão Reaper e punho. -->\n'
		'<actor version="1">\n\t<castshadow/>\n\t<group>\n\t\t<variant frequency="1" name="Base">\n\t\t\t<mesh>skeletal/chaos/%s.dae</mesh>\n'
		'\t\t\t<props>\n%s\t\t\t</props>\n\t\t\t<textures>\n%s\t\t\t</textures>\n\t\t</variant>\n\t</group>\n\t<group>\n%s\t</group>\n'
		'\t<material>player_trans_parallax_spec.xml</material>\n</actor>\n') % (NAME, smoke, maps, "".join((
			variant("Idle", "idle", 100), variant("Walk", "walk", 15), variant("Run", "walk", 13),
			variant("attack_melee", "attack", 100, 'event="0.5" '),
			# "loaded-muzzle": o projétil nasce na boca do canhão, com o braço
			# mirado (a peça carregada é uma âncora de 2 cm, que não se vê)
			variant("attack_ranged", "shoot", 100, 'event="0.4" load="0.8" ',
				prop(LOADED, "loaded-muzzle") + prop("particle/muzzleflash_1.xml", "muzzle")),
			variant("death", "death", 100, "", '\t\t\t\t<prop attachpoint="exhaust_R"/>\n\t\t\t\t<prop attachpoint="exhaust_L"/>\n' +
				prop("particle/destruction_smoke_small.xml", "root")))))


def portrait(sheet):
	img = Image.open(sheet).convert("RGB").crop(CROP).resize((256, 256), Image.LANCZOS)
	img.save(os.path.join(MOD, PORTRAIT), optimize=True)


def assets(write):
	text = actor()
	for model in (SOURCE_MODEL, MODEL):
		write("art/actors/" + model, text)
	write("art/actors/" + LOADED, '<?xml version="1.0" encoding="utf-8"?>\n<!-- Gerado por tools/dow/helbrute.py (gen_dow.py). -->\n'
		'<!-- Projétil carregado invisível: só marca de onde o tiro sai (attachpoint "loaded-..."). -->\n<actor version="1">\n\t<group>\n'
		'\t\t<variant name="Base">\n\t\t\t<mesh>props/heat_ray/anchor.dae</mesh>\n\t\t\t<textures>\n\t\t\t\t<texture file="props/heat_ray.png" name="baseTex"/>\n\t\t\t</textures>\n\t\t</variant>\n\t</group>\n\t<material>basic_trans.xml</material>\n</actor>\n')
	for lg, color in COLORS.items():
		paint(texture(lg), color)


if __name__ == "__main__":
	import sys
	portrait(sys.argv[1])
