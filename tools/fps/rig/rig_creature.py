"""Criaturas e máquinas que não são bípedes (escaravelho, Destruidor flutuante,
Dragão do Vácuo, tanque-aranha): esqueleto próprio, peças rígidas e animações
geradas aqui mesmo.

Para cada modelo de CREATURES:
  1. importa o arquivo (pasta de trabalho, como rig_infantry.py), gira com
     "matrix" até a frente ficar em -Y, põe o chão em z = 0 (ou "lift") e a
     escala pedida ("height" ou "length", em unidades do jogo);
  2. textura: "tex_file" com os UVs do arquivo (Tripo, Sketchfab) ou, sem UV
     (.stl), projeção em cubo de uma textura repetida ("tile");
  3. cria os ossos de "bones" (frações da caixa do modelo, como "rigid" em
     rig_infantry.py: x 0 = lado direito, y 0 = frente, z 0 = chão) e prende
     cada vértice inteiro no osso da primeira caixa de "parts" que o contém
     (as peças são rígidas: patas, asas, canhão);
  4. grava art/meshes/skeletal/<civ>/<nome>.dae, a textura em
     art/textures/skins/skeletal/<civ>/<nome>.png, o esqueleto em
     art/skeletons/<nome>.xml (nomes de osso com o prefixo do modelo) e uma
     animação por entrada de "anims" em art/animation/creature/<nome>/<anim>.dae.

Animações (procedurais, quadros a 30 por segundo):
  "frames", "loop" e "keys": lista de (osso, tipo, eixo, amplitude, fase, forma)
    tipo "rot" gira o osso em volta da cabeça dele (graus, eixo do mundo
    "x"/"y"/"z" ou "out": o eixo horizontal que aponta para fora do corpo,
    para levantar uma pata); "move" desloca (unidades do jogo, eixo do mundo).
    forma: "sin" (onda), "lift" (só a metade de subida da onda), "ramp"
    (vai de 0 a 1 ao longo da animação, para a morte), "pulse" (sobe e volta
    uma vez).

Uso (na pasta do mod):
  blender -b --python tools/fps/rig/rig_creature.py -- <trabalho> [modelo ...]
"""
import importlib.util
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("export_models", os.path.join(HERE, "export_models.py"))
em = importlib.util.module_from_spec(spec)
spec.loader.exec_module(em)
MOD, WORK, ONLY = em.MOD, em.WORK, em.ONLY
FPS = 30


def rot_z(deg):
	return Matrix.Rotation(math.radians(deg), 4, "Z")


def log(*a):
	print("@@", *a, flush=True)


# ------------------------------------------------------------ animações
def gait(legs, swing, lift, frames, bob=0.0, body="body"):
	"""Passo alternado: legs = [(osso, fase 0..1)]; a pata que vai para a
	frente sobe (lift), a de apoio fica no chão."""
	keys = []
	for bone, phase in legs:
		keys.append((bone, "rot", "z_side", swing, phase, "sin"))
		keys.append((bone, "rot", "out", lift, phase + 0.25, "lift"))
	if bob:
		keys.append((body, "move", "z", bob, 0.0, "sin2"))
	return {"frames": frames, "loop": True, "keys": keys}


SCARAB_LEGS = [("leg_FR", 0.0), ("leg_ML", 0.0), ("leg_BR", 0.0), ("leg_FL", 0.5), ("leg_MR", 0.5), ("leg_BL", 0.5)]
TANK_LEGS = [("leg_FR", 0.0), ("leg_BL", 0.0), ("leg_FL", 0.5), ("leg_BR", 0.5)]


def _scarab_anims():
	walk = gait(SCARAB_LEGS, 22, 18, 16, bob=0.04)
	idle = {"frames": 60, "loop": True, "keys": [("body", "move", "z", 0.025, 0.0, "sin"),
		("claw_R", "rot", "x", 8, 0.0, "sin"), ("claw_L", "rot", "x", 8, 0.5, "sin")]}
	# Construir/consertar: as garras batem alternadas, o corpo acompanha.
	build = {"frames": 20, "loop": True, "keys": [("claw_R", "rot", "x", 28, 0.0, "sin"), ("claw_L", "rot", "x", 28, 0.5, "sin"),
		("body", "rot", "x", 4, 0.0, "sin2")]}
	attack = {"frames": 18, "loop": False, "keys": [("claw_R", "rot", "x", -40, 0.0, "pulse"), ("claw_L", "rot", "x", -40, 0.0, "pulse"),
		("body", "move", "y", -0.25, 0.0, "pulse")]}
	death = {"frames": 30, "loop": False, "keys": [("body", "rot", "y", 160, 0.0, "ramp"), ("body", "move", "z", 0.35, 0.0, "pulse")]
		+ [(b, "rot", "out", 50, 0.0, "ramp") for b, _ in SCARAB_LEGS]}
	return {"idle": idle, "walk": walk, "build": build, "attack": attack, "death": death}


def _hover_anims(lean=8, bob=0.18, gun=None, wings=None, tail=None):
	"""Flutuante: sobe e desce devagar; andando inclina para a frente."""
	def extra(speed_wing):
		k = []
		if wings:
			k += [(wings[0], "rot", "y", -speed_wing, 0.0, "sin"), (wings[1], "rot", "y", speed_wing, 0.0, "sin")]
		if tail:
			k += [(t, "rot", "x", 6, i * 0.15, "sin") for i, t in enumerate(tail)]
		return k
	idle = {"frames": 80, "loop": True, "keys": [("body", "move", "z", bob, 0.0, "sin"), ("body", "rot", "y", 2, 0.25, "sin")] + extra(6)}
	walk = {"frames": 40, "loop": True, "keys": [("body", "move", "z", bob * 0.6, 0.0, "sin2"), ("body", "rot", "x", -lean, 0.0, "const")] + extra(12)}
	attack = {"frames": 24, "loop": False, "keys": [("body", "move", "y", 0.3, 0.0, "pulse")]
		+ ([(gun, "rot", "x", -10, 0.0, "pulse")] if gun else []) + extra(10)}
	death = {"frames": 36, "loop": False, "keys": [("body", "rot", "y", 35, 0.0, "ramp"), ("body", "rot", "x", 25, 0.0, "ramp"),
		("body", "move", "z", -1.0, 0.0, "ramp")]}
	return {"idle": idle, "walk": walk, "attack": attack, "death": death}


def _tank_anims():
	walk = gait(TANK_LEGS, 16, 14, 30, bob=0.08)
	idle = {"frames": 90, "loop": True, "keys": [("body", "move", "z", 0.04, 0.0, "sin"), ("turret", "rot", "z", 6, 0.0, "sin")]}
	attack = {"frames": 20, "loop": False, "keys": [("turret", "move", "y", 0.4, 0.0, "pulse"), ("body", "rot", "x", 2, 0.0, "pulse")]}
	death = {"frames": 40, "loop": False, "keys": [("body", "move", "z", -1.2, 0.0, "ramp"), ("body", "rot", "y", 12, 0.0, "ramp")]
		+ [(b, "rot", "out", 35, 0.0, "ramp") for b, _ in TANK_LEGS]}
	return {"idle": idle, "walk": walk, "attack": attack, "death": death}


# ------------------------------------------------------------ modelos
# bones: (nome, pai, cabeça, cauda) em frações da caixa; o primeiro é a raiz.
# parts: (canto, canto, osso), a primeira caixa que contém o vértice vale;
# o que não cair em nenhuma vai para "body".
CREATURES = {}

# Escaravelho Canóptico (Builder Scarabs.zip): o construtor dos Necrons.
# Seis patas, duas garras na frente; frente em -Y no arquivo.
_SC = []
for side, x0, x1, xh in (("R", 0.0, 0.3, 0.3), ("L", 0.7, 1.0, 0.7)):
	for row, y0, y1, yc in (("F", 0.0, 0.42, 0.3), ("M", 0.42, 0.72, 0.6), ("B", 0.72, 1.0, 0.9)):
		_SC.append(("leg_%s%s" % (row, side), "body", (xh, yc, 0.42), (0.0 if side == "R" else 1.0, yc, 0.0), (x0, y0, 0.0), (x1, y1, 0.42)))
CREATURES["necron_scarab"] = {
	"civ": "necron", "src": "dl_scarab/tripo_convert_ddcc0499-5845-4dd1-9c22-dcad2f2151cc.obj",
	"tex_file": "dl_scarab/Builder_Scarabs_basecolor.jpg", "length": 3.2,
	"bones": [("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.42), (0.5, 0.5, 0.8)),
		("claw_R", "body", (0.4, 0.25, 0.42), (0.4, 0.0, 0.15)), ("claw_L", "body", (0.6, 0.25, 0.42), (0.6, 0.0, 0.15))]
		+ [(n, p, h, t) for n, p, h, t, _, _ in _SC],
	"parts": [((0.28, 0.0, 0.0), (0.5, 0.32, 0.45), "claw_R"), ((0.5, 0.0, 0.0), (0.72, 0.32, 0.45), "claw_L")]
		+ [(a, b, n) for n, _, _, _, a, b in _SC],
	"anims": _scarab_anims(),
}

# Destruidor Necron (destroier.zip): tronco de guerreiro sobre a base
# flutuante, canhão gauss pesado. Frente em +Y no arquivo (gira 180).
CREATURES["necron_destroyer"] = {
	"civ": "necron", "src": "dl_destroier/tripo_convert_2de186e6-6b21-4875-a512-c6d69cd8ec52.obj",
	"tex_file": "dl_destroier/destroier_basecolor.jpg", "matrix": rot_z(180), "height": 5.4, "lift": 0.6,
	"bones": [("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.2), (0.5, 0.5, 0.6)),
		("gun", "body", (0.75, 0.55, 0.55), (0.75, 0.0, 0.55))],
	# canhão (depois do giro fica do lado esquerdo e para a frente)
	"parts": [((0.55, 0.0, 0.38), (1.0, 0.62, 0.72), "gun")],
	"anims": _hover_anims(lean=6, bob=0.15, gun="gun"),
}

# Dragão do Vácuo (necron-void-dragon.zip, Sketchfab): C'tan com asas de
# lâminas e cauda de vértebras; voa com a cauda pendurada.
CREATURES["necron_void_dragon"] = {
	"civ": "necron", "src": "dl_voiddragon/inner/model/model.dae",
	"tex_file": "dl_voiddragon/textures/void_dragon_low_albedo.jpeg", "height": 18.0, "lift": 1.5, "tris": 12000,
	"bones": [("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.45, 0.4), (0.5, 0.45, 0.65)),
		("wing_R", "body", (0.42, 0.55, 0.62), (0.05, 0.6, 0.9)), ("wing_L", "body", (0.58, 0.55, 0.62), (0.95, 0.6, 0.9)),
		("tail1", "body", (0.5, 0.55, 0.38), (0.5, 0.65, 0.22)), ("tail2", "tail1", (0.5, 0.65, 0.22), (0.5, 0.8, 0.1)),
		("tail3", "tail2", (0.5, 0.8, 0.1), (0.5, 1.0, 0.0))],
	"parts": [((0.0, 0.5, 0.55), (0.46, 1.0, 1.0), "wing_R"), ((0.54, 0.5, 0.55), (1.0, 1.0, 1.0), "wing_L"),
		((0.0, 0.0, 0.55), (0.3, 1.0, 1.0), "wing_R"), ((0.7, 0.0, 0.55), (1.0, 1.0, 1.0), "wing_L"),
		((0.4, 0.5, 0.0), (0.6, 0.72, 0.36), "tail1"), ((0.35, 0.72, 0.0), (0.65, 0.88, 0.36), "tail2"),
		((0.3, 0.88, 0.0), (0.7, 1.0, 0.36), "tail3")],
	"anims": _hover_anims(lean=10, bob=0.5, wings=("wing_R", "wing_L"), tail=("tail1", "tail2", "tail3")),
}

# Tanque-aranha T'au (tau-walker-tank.zip: só .stl, sem UV nem cor): quatro
# patas e a torre com o canhão. Frente em +X no arquivo (gira -90). Textura de
# placas de metal do próprio pacote, repetida e tingida de ocre T'au.
_TK = []
for side, x0, x1, xh in (("R", 0.0, 0.3, 0.3), ("L", 0.7, 1.0, 0.7)):
	for row, y0, y1, yc in (("F", 0.0, 0.5, 0.2), ("B", 0.5, 1.0, 0.8)):
		_TK.append(("leg_%s%s" % (row, side), "body", (xh, yc, 0.45), (0.0 if side == "R" else 1.0, yc, 0.0), (x0, y0, 0.0), (x1, y1, 0.55)))
CREATURES["tau_walker_tank"] = {
	"civ": "tau", "src": "dl_tautank/inner/T'auTank.stl", "matrix": rot_z(-90), "length": 15.0, "tris": 14000,
	"tile": "dl_tautank/textures/metal_plate_02_diff_4k.jpg", "tile_size": 4.0, "tint": (0.86, 0.6, 0.3),
	"bones": [("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.3), (0.5, 0.5, 0.6)),
		("turret", "body", (0.5, 0.45, 0.62), (0.5, 0.2, 0.62))],
	"parts": [((0.3, 0.0, 0.6), (0.7, 1.0, 1.0), "turret")] + [(a, b, n) for n, _, _, _, a, b in _TK],
	"anims": _tank_anims(),
}
CREATURES["tau_walker_tank"]["bones"] += [(n, p, h, t) for n, p, h, t, _, _ in _TK]


# Squigoth (squigoth.zip, Tripo): squig gigante com presas e uma torre de
# garotos nas costas. Quatro patas grossas (soltas do corpo abaixo de 0,28-0,3
# da altura), a cabeça dá chifradas com as presas. Frente em -Y no arquivo.
SQUIG_LEGS = [("leg_FR", 0.0), ("leg_BL", 0.0), ("leg_FL", 0.5), ("leg_BR", 0.5)]
_SQ = []
for side, x0, x1, xh in (("R", 0.0, 0.42, 0.22), ("L", 0.58, 1.0, 0.78)):
	for row, y0, y1, yc, z1 in (("F", 0.28, 0.55, 0.4, 0.28), ("B", 0.64, 1.0, 0.82, 0.3)):
		_SQ.append(("leg_%s%s" % (row, side), "body", (xh, yc, z1 + 0.06), (xh, yc, 0.0), (x0, y0, 0.0), (x1, y1, z1)))


def _squig_anims():
	walk = gait(SQUIG_LEGS, 14, 10, 36, bob=0.12)
	walk["keys"].append(("head", "rot", "x", 4, 0.0, "sin2"))
	idle = {"frames": 90, "loop": True, "keys": [("body", "move", "z", 0.05, 0.0, "sin"), ("head", "rot", "x", 5, 0.0, "sin"),
		("head", "rot", "z", 6, 0.25, "sin")]}
	# Chifrada: a cabeça joga as presas para cima e o corpo dá um tranco para a frente.
	attack = {"frames": 24, "loop": False, "keys": [("head", "rot", "x", -22, 0.0, "pulse"), ("body", "move", "y", -0.5, 0.0, "pulse"),
		("body", "rot", "x", -3, 0.0, "pulse")]}
	death = {"frames": 45, "loop": False, "keys": [("body", "rot", "y", 70, 0.0, "ramp"), ("body", "move", "z", 0.6, 0.0, "pulse"),
		("head", "rot", "x", 20, 0.0, "ramp")] + [(b, "rot", "out", 40, 0.0, "ramp") for b, _ in SQUIG_LEGS]}
	return {"idle": idle, "walk": walk, "attack": attack, "death": death}


CREATURES["ork_squigoth"] = {
	"civ": "orks", "src": "dl_squigoth/tripo_convert_1dd9e152-6a01-4e33-b3bf-119340c6ed73.obj",
	"tex_file": "dl_squigoth/squigoth_basecolor.jpg", "length": 12.0,
	"bones": [("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.55, 0.35), (0.5, 0.55, 0.7)),
		("head", "body", (0.5, 0.3, 0.45), (0.5, 0.0, 0.35))]
		+ [(n, p, h, t) for n, p, h, t, _, _ in _SQ],
	# patas primeiro (o tronco acima delas fica no corpo); a cabeça com as presas
	"parts": [(a, b, n) for n, _, _, _, a, b in _SQ] + [((0.1, 0.0, 0.1), (0.9, 0.3, 0.72), "head")],
	"anims": _squig_anims(),
}

# Profanador (defiler.zip, Tripo): máquina-demônio do Caos com quatro patas
# nos cantos (pés na frente em 0,2 e atrás em 0,95 da profundidade), duas
# garras na frente e o canhão de batalha em cima. Frente em -Y no arquivo.
DEFILER_LEGS = [("leg_FR", 0.0), ("leg_BL", 0.0), ("leg_FL", 0.5), ("leg_BR", 0.5)]
_DF = []
for side, x0, x1, xh, xf in (("R", 0.0, 0.36, 0.32, 0.15), ("L", 0.64, 1.0, 0.68, 0.85)):
	for row, y0, y1, yh, yf, z1 in (("F", 0.0, 0.48, 0.32, 0.2, 0.38), ("B", 0.68, 1.0, 0.75, 0.95, 0.42)):
		_DF.append(("leg_%s%s" % (row, side), "body", (xh, yh, z1), (xf, yf, 0.0), (x0, y0, 0.0), (x1, y1, z1)))


def _defiler_anims():
	walk = gait(DEFILER_LEGS, 16, 14, 32, bob=0.1)
	walk["keys"] += [("claw_R", "rot", "x", 6, 0.0, "sin"), ("claw_L", "rot", "x", 6, 0.5, "sin")]
	idle = {"frames": 90, "loop": True, "keys": [("body", "move", "z", 0.06, 0.0, "sin"), ("claw_R", "rot", "x", 7, 0.0, "sin"),
		("claw_L", "rot", "x", 7, 0.4, "sin")]}
	# Garras: as duas descem juntas e o corpo dá um tranco para a frente.
	attack = {"frames": 24, "loop": False, "keys": [("claw_R", "rot", "x", -38, 0.0, "pulse"), ("claw_L", "rot", "x", -38, 0.1, "pulse"),
		("body", "move", "y", -0.4, 0.0, "pulse")]}
	# Canhão de batalha: coice do corpo inteiro para trás.
	shoot = {"frames": 20, "loop": False, "keys": [("body", "move", "y", 0.45, 0.0, "pulse"), ("body", "rot", "x", 3, 0.0, "pulse")]}
	death = {"frames": 45, "loop": False, "keys": [("body", "move", "z", -1.4, 0.0, "ramp"), ("body", "rot", "y", 14, 0.0, "ramp")]
		+ [(b, "rot", "out", 40, 0.0, "ramp") for b, _ in DEFILER_LEGS]}
	return {"idle": idle, "walk": walk, "attack": attack, "shoot": shoot, "death": death}


CREATURES["chaos_defiler"] = {
	"civ": "chaos", "src": "dl_defiler/tripo_convert_bb2cd70e-8994-44fa-86ec-37d49bd49cba.obj",
	"tex_file": "dl_defiler/defiler_basecolor.jpg", "length": 11.0,
	"bones": [("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.42), (0.5, 0.5, 0.75)),
		("claw_R", "body", (0.3, 0.32, 0.5), (0.05, 0.05, 0.45)), ("claw_L", "body", (0.7, 0.32, 0.5), (0.95, 0.05, 0.45))]
		+ [(n, p, h, t) for n, p, h, t, _, _ in _DF],
	# garras primeiro (ficam acima das patas da frente), depois as patas
	"parts": [((0.0, 0.0, 0.38), (0.26, 0.42, 0.66), "claw_R"), ((0.74, 0.0, 0.38), (1.0, 0.42, 0.66), "claw_L")]
		+ [(a, b, n) for n, _, _, _, a, b in _DF],
	"anims": _defiler_anims(),
}


# ------------------------------------------------------------ montagem
def frac(lo, hi, f):
	return Vector([lo[i] + f[i] * (hi[i] - lo[i]) for i in range(3)])


def import_model(path):
	before = set(bpy.context.scene.objects)
	if path.endswith(".obj"):
		if bpy.app.version < (3, 2, 0):
			# Blender 2.80 (o do snap): o importador antigo, mesmos eixos (-Z frente, Y em cima).
			bpy.ops.import_scene.obj(filepath=path, split_mode="OFF")
		else:
			bpy.ops.wm.obj_import(filepath=path)
	elif path.endswith(".dae"):
		bpy.ops.wm.collada_import(filepath=path)
	elif path.endswith(".stl"):
		bpy.ops.wm.stl_import(filepath=path)
	new = [o for o in bpy.context.scene.objects if o not in before]
	meshes = [o for o in new if o.type == "MESH"]
	for o in new:
		if o.type != "MESH":
			o.select_set(False)
	em.select(meshes)
	if len(meshes) > 1:
		bpy.context.view_layer.objects.active = meshes[0]
		bpy.ops.object.join()
	char = bpy.context.view_layer.objects.active
	for o in new:
		if o != char and o.name in bpy.data.objects and o.type != "MESH":
			bpy.data.objects.remove(o, do_unlink=True)
	char.parent = None
	em.select([char])
	bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
	return char


def place(char, cfg):
	if "matrix" in cfg:
		char.data.transform(cfg["matrix"])
	if "stretch" in cfg:
		# Estica no comprimento (Y) só o miolo: as pontas (keep de cada lado,
		# as rodas da moto) ficam como estão e seguem o miolo, para não virarem
		# ovais; o todo fica factor vezes mais comprido.
		factor, keep = cfg["stretch"]
		lo, hi = em.bounds([char])
		L = hi.y - lo.y
		m = (factor - 2 * keep) / (1 - 2 * keep)
		a, b = lo.y + keep * L, hi.y - keep * L
		for v in char.data.vertices:
			y = v.co.y
			if y <= a:
				v.co.y = y - (b - a) * (m - 1) / 2
			elif y >= b:
				v.co.y = y + (b - a) * (m - 1) / 2
			else:
				v.co.y = (y - (a + b) / 2) * m + (a + b) / 2
	lo, hi = em.bounds([char])
	size = hi - lo
	if "height" in cfg:
		k = cfg["height"] / size.z
	else:
		k = cfg["length"] / max(size.x, size.y)
	# "pivot": (x, y) em frações da caixa que vira a origem (o centro das
	# pernas, quando o canhão comprido puxa o centro da caixa para a frente).
	px, py = cfg.get("pivot", (0.5, 0.5))
	char.data.transform(Matrix.Translation(Vector((-(lo.x + px * size.x), -(lo.y + py * size.y), -lo.z))))
	char.data.transform(Matrix.Scale(k, 4))
	char.data.transform(Matrix.Translation(Vector((0, 0, cfg.get("lift", 0.0)))))
	char.data.update()


def texture(char, cfg, name):
	"""Textura em potência de dois (até 1024), gravada com o próprio Blender
	(o Python dele não tem PIL)."""
	import numpy as np
	out = os.path.join(MOD, "art", "textures", "skins", "skeletal", cfg["civ"], name + ".png")
	os.makedirs(os.path.dirname(out), exist_ok=True)
	src = bpy.data.images.load(os.path.join(WORK, cfg.get("tile") or cfg["tex_file"]))
	side = min(cfg.get("tex_max", 1024), 1 << (max(src.size) - 1).bit_length())
	src.scale(side, side)
	if cfg.get("tile"):
		px = np.array(src.pixels[:], dtype=np.float32).reshape(side, side, 4)
		px[..., :3] = np.clip(px[..., :3] * np.array(cfg.get("tint", (1, 1, 1)), dtype=np.float32) * 1.25, 0, 1)
		src.pixels[:] = px.ravel()
	src.filepath_raw = out
	src.file_format = "PNG"
	src.save()
	if cfg.get("tile"):
		em.select([char])
		bpy.ops.object.mode_set(mode="EDIT")
		bpy.ops.mesh.select_all(action="SELECT")
		bpy.ops.uv.cube_project(cube_size=cfg.get("tile_size", 4.0), correct_aspect=False, clip_to_bounds=False, scale_to_bounds=False)
		bpy.ops.object.mode_set(mode="OBJECT")
	# um material só, com a textura (o .dae leva o nome do arquivo)
	mat = bpy.data.materials.new(name + "_mat")
	mat.use_nodes = True
	node = mat.node_tree.nodes.new("ShaderNodeTexImage")
	node.image = bpy.data.images.load(out)
	mat.node_tree.links.new(node.outputs[0], mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
	char.data.materials.clear()
	char.data.materials.append(mat)
	return out


# Refino dos veículos (como tools/models/lowpoly_bake.py faz nos prédios): a
# malha reduzida mantém o UV e a textura originais (nítidos), e o relevo da
# malha ALTA, que a redução apaga (rebites, placas, grades, canos finos), é
# assado num mapa normal no UV dela (Cycles, "selected to active"). O material
# vira player_trans_parallax_spec (cor, normal com altura plana e especular).
BAKE_NORM = 2048       # lado do mapa normal assado
BAKE_SPEC = 1024       # especular (suave: não precisa de mais)
BAKE_CAGE = 0.012      # fração do maior lado: até onde os raios saem da malha baixa
BAKE_MARGIN = 8


def bake_relief(low, high, cfg, name, tex_path):
	import bmesh
	sys.path.insert(0, os.path.join(MOD, "tools", "models"))
	import tripo_structures as TS
	# alta com as normais para fora (o relevo assado segue a normal dela)
	bm = bmesh.new()
	bm.from_mesh(high.data)
	bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
	bm.to_mesh(high.data)
	bm.free()
	for p in high.data.polygons:
		p.use_smooth = True
	# cópia da baixa sem o verso novo (mesmo UV da frente: brigaria pelos pixels)
	tmp = low.copy()
	tmp.data = low.data.copy()
	bpy.context.scene.collection.objects.link(tmp)
	bm = bmesh.new()
	bm.from_mesh(tmp.data)
	layer = bm.faces.layers.int.get("verso")
	if layer is not None:
		bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[layer]], context="FACES")
	bm.to_mesh(tmp.data)
	bm.free()
	img = bpy.data.images.new(name + "_norm", BAKE_NORM, BAKE_NORM, alpha=False, float_buffer=False)
	img.colorspace_settings.name = "Non-Color"
	mat = bpy.data.materials.new(name + "_bake")
	mat.use_nodes = True
	node = mat.node_tree.nodes.new("ShaderNodeTexImage")
	node.image = img
	mat.node_tree.nodes.active = node
	tmp.data.materials.clear()
	tmp.data.materials.append(mat)
	if not high.data.materials:
		high.data.materials.append(bpy.data.materials.new(name + "_alta"))
	scene = bpy.context.scene
	scene.render.engine = "CYCLES"
	scene.cycles.device = "CPU"
	scene.cycles.samples = 4
	lo, hi = em.bounds([low])
	cage = BAKE_CAGE * max(hi[i] - lo[i] for i in range(3))
	bpy.ops.object.select_all(action="DESELECT")
	high.select_set(True)
	tmp.select_set(True)
	bpy.context.view_layer.objects.active = tmp
	# verde invertido, como o do jogo (o shader faz y = -y)
	bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT", normal_r="POS_X", normal_g="NEG_Y", normal_b="POS_Z",
		use_selected_to_active=True, cage_extrusion=cage, margin=BAKE_MARGIN, use_clear=True)
	n = np.array(img.pixels[:], dtype=np.float32).reshape(BAKE_NORM, BAKE_NORM, 4)[..., :3] * 2 - 1
	n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
	base = tex_path[:-4]
	# altura plana (alfa 1): o parallax do material não entorta a textura
	TS.write_png(base + "_norm.png", np.dstack((n * 0.5 + 0.5, np.ones(n.shape[:2], dtype=np.float32))))
	# especular da cor (metal claro brilha, tinta forte e sujeira não)
	TS.MAPS_SIZE = BAKE_SPEC
	TS.NORM_SIZE = BAKE_SPEC
	detail = base + "_detail_tmp.png"
	TS.surface_maps(tex_path, detail, base + "_spec.png", 1.0)
	os.remove(detail)
	bpy.data.objects.remove(tmp)
	bpy.data.objects.remove(high)
	log("   relevo da malha alta assado: %s_norm.png (%d), %s_spec.png" % (os.path.basename(base), BAKE_NORM, os.path.basename(base)))


def bone_name(name, b):
	"""Nome do osso no arquivo: <modelo>_<osso>; os pontos de encaixe
	("prop_<ponto>", o attachpoint="<ponto>" dos actors) ficam sem prefixo."""
	return b if b.startswith("prop_") else name + "_" + b


def build_armature(char, cfg, name):
	lo, hi = em.bounds([char])
	# "skin": pesos calculados na malha inteira; pode acrescentar ossos a cfg["bones"]
	skin = dict(cfg["skin"](char.data, lo, hi)) if cfg.get("skin") else None
	data = bpy.data.armatures.new(name)
	arm = bpy.data.objects.new(name, data)
	bpy.context.scene.collection.objects.link(arm)
	em.select([arm])
	bpy.ops.object.mode_set(mode="EDIT")
	for bname, parent, head, tail in cfg["bones"]:
		b = data.edit_bones.new(bone_name(name, bname))
		b.head, b.tail = frac(lo, hi, head), frac(lo, hi, tail)
		if (b.tail - b.head).length < 1e-3:
			b.tail = b.head + Vector((0, 0.3, 0))
		if parent:
			b.parent = data.edit_bones[bone_name(name, parent)]
	bpy.ops.object.mode_set(mode="OBJECT")
	# pesos: cada vértice inteiro num osso (a primeira caixa que o contém)
	groups = {bname: char.vertex_groups.new(name=bone_name(name, bname)) for bname, _, _, _ in cfg["bones"]}
	boxes = [(frac(lo, hi, a), frac(lo, hi, b), bone) for a, b, bone in cfg["parts"]]
	# "blend" (fração do maior lado): perto da junta o vértice divide o peso
	# com o osso vizinho (pai ou filho), para a pele orgânica dobrar sem rasgar.
	radius = cfg.get("blend", 0.0) * max(hi - lo)
	rest = {bname: (frac(lo, hi, head), frac(lo, hi, tail), parent) for bname, parent, head, tail in cfg["bones"]}
	count = {}
	for v in char.data.vertices:
		if skin or cfg.get("weights"):
			# peso contínuo calculado pela própria criatura (creatures_tyranid.py)
			for bn, wt in (skin[v.index] if skin else cfg["weights"](v.co, lo, hi)).items():
				groups[bn].add([v.index], wt, "REPLACE")
				count[bn] = count.get(bn, 0) + 1
			continue
		bone = "body"
		for p0, p1, bn in boxes:
			if all(p0[i] <= v.co[i] <= p1[i] for i in range(3)):
				bone = bn
				break
		count[bone] = count.get(bone, 0) + 1
		w = blend_weights(v.co, bone, cfg, rest, radius) if radius else {bone: 1.0}
		for bn, wt in w.items():
			groups[bn].add([v.index], wt, "REPLACE")
	log("   vértices por osso:", ", ".join("%s %d" % kv for kv in sorted(count.items())))
	char.parent = arm
	mod = char.modifiers.new("Armature", "ARMATURE")
	mod.object = arm
	return arm


def blend_weights(co, bone, cfg, rest, radius):
	"""Peso do osso da peça, dividido perto das juntas: com o pai, perto da
	cabeça do osso; com cada filho, perto da cabeça do filho."""
	def along(bn):
		h, tl, _ = rest[bn]
		d = tl - h
		return (co - h).dot(d.normalized()) if d.length > 1e-6 else 1e9
	w = {bone: 1.0}
	head, tail, parent = rest[bone]
	if parent and parent in rest and rest[parent][2] is not None:
		k = min(1.0, max(0.0, 0.5 + 0.5 * along(bone) / radius))
		if k < 1.0:
			w = {bone: k, parent: 1.0 - k}
	for child, (h, tl, p) in rest.items():
		if p == bone:
			# só o que está na altura da junta do filho (e não de outro galho)
			if (co - h).length > 2.5 * radius:
				continue
			k = min(1.0, max(0.0, 0.5 + 0.5 * along(child) / radius))
			if k > 0.0:
				own = w.get(bone, 0.0) * (1.0 - k)
				w[child] = w.get(child, 0.0) + w.get(bone, 0.0) * k
				w[bone] = own
	return {b: x for b, x in w.items() if x > 1e-3}


def shape(kind, t, phase):
	x = 2 * math.pi * (t + phase)
	if kind == "sin":
		return math.sin(x)
	if kind == "sin2":
		return math.sin(2 * x)
	if kind == "lift":
		return max(0.0, math.sin(x))
	if kind == "pos2":
		# sobe e desce duas vezes por ciclo, sem passar do repouso para baixo
		# (as patas presas ao corpo não entram no chão)
		return 0.5 + 0.5 * math.sin(2 * x)
	if kind == "ramp":
		return min(1.0, t * 1.15) ** 1.5
	if kind == "pulse":
		return math.sin(math.pi * min(1.0, t * 1.0)) if t < 1 else 0.0
	if kind == "const":
		return 1.0
	if kind == "strike":
		# golpe com preparo: recua (até -0,35), bate rápido (1), segura e volta;
		# a fase atrasa (o segundo braço bate depois do primeiro)
		u = min(1.0, max(0.0, t - phase))
		sm = lambda a: a * a * (3 - 2 * a)
		if u < 0.35:
			return -0.35 * sm(u / 0.35)
		if u < 0.5:
			return -0.35 + 1.35 * sm((u - 0.35) / 0.15)
		if u < 0.65:
			return 1.0
		return 1.0 - sm((u - 0.65) / 0.35)
	if kind == "burst":
		# rajada: tremor rápido dentro de um pulso (coice de metralhadora)
		return abs(math.sin(6 * math.pi * t)) * math.sin(math.pi * min(1.0, t))
	return 0.0


def make_action(arm, name, anim_name, spec, cfg):
	frames = spec["frames"]
	act = bpy.data.actions.new("%s_%s" % (name, anim_name))
	arm.animation_data_create()
	arm.animation_data.action = act
	center = Vector((0, 0, 0))
	pbs = arm.pose.bones
	for pb in pbs:
		pb.rotation_mode = "QUATERNION"
	if "fn" in spec:
		return absolute_action(arm, name, spec, pbs), frames
	last = frames if not spec["loop"] else frames
	for f in range(0, last + 1):
		t = f / frames
		for pb in pbs:
			pb.matrix_basis = Matrix.Identity(4)
		bpy.context.view_layer.update()
		# por osso, na ordem da hierarquia (pai antes do filho)
		for pb in sorted(pbs, key=lambda p: len(p.parent_recursive)):
			bname = pb.name[len(name) + 1:]
			ks = [k for k in spec["keys"] if k[0] == bname]
			if not ks:
				continue
			rest = pb.bone.matrix_local
			head = rest.to_translation()
			right = head.x < 0   # lado direito do bicho (x negativo)
			M = Matrix.Identity(4)
			for _, kind, axis, amp, phase, form in ks:
				s = shape(form, t, phase) * amp
				if kind == "move":
					# "move_scale": deslocamentos em metros acompanham a escala do modelo
					s *= cfg.get("move_scale", 1.0)
					M = Matrix.Translation(Vector({"x": (s, 0, 0), "y": (0, s, 0), "z": (0, 0, s)}[axis])) @ M
				else:
					# "out": ângulo positivo levanta a ponta da pata para fora;
					# "z_side": ângulo positivo leva a ponta para a frente (-Y)
					if axis == "out":
						ax = Vector((0, 1, 0)) if right else Vector((0, -1, 0))
					elif axis == "z_side":
						ax = Vector((0, 0, 1)) if right else Vector((0, 0, -1))
					else:
						ax = Vector({"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis])
					R = Matrix.Rotation(math.radians(s), 4, ax)
					M = Matrix.Translation(head) @ R @ Matrix.Translation(-head) @ M
			# M é o movimento no espaço do esqueleto, em volta do repouso do osso
			parent_pose = pb.parent.matrix if pb.parent else Matrix.Identity(4)
			parent_rest = pb.parent.bone.matrix_local if pb.parent else Matrix.Identity(4)
			world = parent_pose @ parent_rest.inverted() @ M @ rest
			pb.matrix = world
			bpy.context.view_layer.update()
		for pb in pbs:
			pb.keyframe_insert("location", frame=f)
			pb.keyframe_insert("rotation_quaternion", frame=f)
	return act, frames


def absolute_action(arm, name, spec, pbs):
	"""Animação calculada quadro a quadro (cinemática inversa): spec["fn"](t,
	cabeças, caudas) devolve, por osso, o deslocamento no espaço do esqueleto
	(matriz aplicada à pose de repouso); o osso que não aparece segue o pai."""
	frames = spec["frames"]
	short = {pb.name: pb.name if pb.name.startswith("prop_") else pb.name[len(name) + 1:] for pb in pbs}
	rest = {short[pb.name]: pb.bone.matrix_local.copy() for pb in pbs}
	heads = {short[pb.name]: pb.bone.head_local.copy() for pb in pbs}
	tails = {short[pb.name]: pb.bone.tail_local.copy() for pb in pbs}
	order = sorted(pbs, key=lambda p: len(p.parent_recursive))
	for f in range(0, frames + 1):
		D = spec["fn"](f / frames, heads, tails)
		delta = {}
		for pb in order:
			b = short[pb.name]
			delta[b] = D.get(b, delta[short[pb.parent.name]] if pb.parent else Matrix.Identity(4))
			pb.matrix = delta[b] @ rest[b]
			bpy.context.view_layer.update()
		for pb in pbs:
			pb.keyframe_insert("location", frame=f)
			pb.keyframe_insert("rotation_quaternion", frame=f)
	return arm.animation_data.action


SKELETON = '''<?xml version="1.0" encoding="utf-8"?>
<!-- Gerado por tools/fps/rig/rig_creature.py (%s). -->
<skeletons>
  <standard_skeleton title="%s" id="%s">
%s  </standard_skeleton>
  <skeleton title="%s" target="%s">
    <identifier>
      <root>%s</root>
    </identifier>
%s  </skeleton>
</skeletons>
'''


def skeleton_xml(cfg, name):
	kids = {}
	for bname, parent, _, _ in cfg["bones"]:
		kids.setdefault(parent, []).append(bname)

	def std(b, d):
		pad = "  " * d
		inner = "".join(std(k, d + 1) for k in kids.get(b, []))
		return '%s<bone name="%s">\n%s%s</bone>\n' % (pad, bone_name(name, b), inner, pad)

	def tgt(b, d):
		pad = "  " * d
		inner = "".join(tgt(k, d + 1) for k in kids.get(b, []))
		return '%s<bone name="%s">\n%s  <target>%s</target>\n%s%s</bone>\n' % (pad, bone_name(name, b), pad, bone_name(name, b), inner, pad)

	root = kids[None][0]
	path = os.path.join(MOD, "art", "skeletons", name + ".xml")
	os.makedirs(os.path.dirname(path), exist_ok=True)
	open(path, "w", encoding="utf-8").write(SKELETON % (name, name, name, std(root, 2), name, name, name + "_" + root, tgt(root, 2)))


def export_dae(path, objs, anim=False):
	os.makedirs(os.path.dirname(path), exist_ok=True)
	em.select(objs)
	kw = dict(filepath=path, selected=True, include_children=False, include_armatures=True, triangulate=True,
		use_texture_copies=False, deform_bones_only=False, apply_modifiers=False)
	if anim:
		kw.update(include_animations=True, include_all_actions=False, export_animation_type_selection="sample",
			sampling_rate=1, keep_keyframes=False)
	else:
		kw.update(include_animations=False)
	# Blender 2.80: sem algumas opções novas (só passa as que o operador tem).
	known = set(bpy.ops.wm.collada_export.get_rna_type().properties.keys())
	bpy.ops.wm.collada_export(**{k: v for k, v in kw.items() if k in known})
	# sem caminhos absolutos da máquina no .dae (só o nome do arquivo)
	import re
	txt = open(path, encoding="utf-8").read()
	txt = re.sub(r"<init_from>(?:file://)?/[^<]*/([^/<]+)</init_from>", r"<init_from>\1</init_from>", txt)
	open(path, "w", encoding="utf-8").write(txt)


# Faces do avesso ou faltando (decimação dos GLBs triverse.ai, cascos de
# tanque abertos): a mesma pergunta de tools/models/fix_faces.py, de que lado
# cada face é VISTA pelas câmeras do jogo. Vista só pelo verso: invertida;
# vista pelos dois lados: ganha a cópia invertida. Nada é apagado (a torre
# gira e mostraria o que estava escondido).
_FF = None
FACE_SHARE = 0.3


def fix_faces(bm, mw):
	global _FF
	import bmesh
	if _FF is None:
		path = os.path.join(MOD, "tools", "models", "fix_faces.py")
		src = open(path, encoding="utf-8").read()
		_FF = {"__file__": path}
		exec(compile(src[:src.index("\nmain()")], "fix_faces.py", "exec"), _FF)
	# orientação coerente antes (normais para fora em cada pedaço fechado);
	# a visibilidade conserta o que sobrar (cascos abertos, placas soltas)
	bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
	bm.faces.ensure_lookup_table()
	faces = list(bm.faces)
	P = np.array([[tuple(mw @ l.vert.co) for l in f.loops] for f in faces])
	front, back = _FF["visibility"](P)
	m = _FF["MIN_PIXELS"]
	# superfícies curvas: na silhueta (vista de raspão) o verso aparece em
	# poucos pixels; só conta o lado que tiver uma parte boa dos pixels
	k = FACE_SHARE
	flip = [faces[i] for i in np.where((back >= m) & (front < k * back))[0]]
	both = [faces[i] for i in np.where((back >= np.maximum(m, k * front)) & (front >= np.maximum(m, k * back)))[0]]
	bmesh.ops.reverse_faces(bm, faces=flip)
	# o verso novo divide o UV com a face da frente: o bake (bake_relief) o deixa
	# de fora (a camada nasce antes: criá-la depois invalida as faces guardadas)
	layer = bm.faces.layers.int.get("verso")
	if layer is None:
		idx = [f.index for f in both]
		layer = bm.faces.layers.int.new("verso")
		bm.faces.ensure_lookup_table()
		both = [bm.faces[i] for i in idx]
	dup = bmesh.ops.duplicate(bm, geom=both)
	dup_faces = [g for g in dup["geom"] if isinstance(g, bmesh.types.BMFace)]
	bmesh.ops.reverse_faces(bm, faces=dup_faces)
	for f in dup_faces:
		f[layer] = 1
	log("   faces: %d invertidas, %d com verso novo (de %d; %d vistas só pela frente)" % (len(flip), len(both), len(faces),
		int(((front >= m) & (back < m)).sum())))


def build(name, cfg):
	bpy.ops.wm.read_factory_settings(use_empty=True)
	char = import_model(os.path.join(WORK, cfg["src"]))
	char.name = name
	place(char, cfg)
	before = em.tri_count(char)
	if cfg.get("faces"):
		# vértices repetidos nas costuras do UV (cada lado da costura tem o
		# seu): soldados antes de reduzir, senão a redução rasga a malha ali
		# e abre frestas; o UV fica nos cantos das faces, não se perde
		import bmesh
		bm = bmesh.new()
		bm.from_mesh(char.data)
		lo, hi = em.bounds([char])
		bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4 * max(hi[i] - lo[i] for i in range(3)))
		bm.to_mesh(char.data)
		bm.free()
	high = None
	if cfg.get("bake"):
		# a malha alta fica para o bake do relevo (bake_relief), na mesma posição
		high = char.copy()
		high.data = char.data.copy()
		high.name = name + "_alta"
		bpy.context.scene.collection.objects.link(high)
	if cfg.get("tris") and before > cfg["tris"]:
		mod = char.modifiers.new("Decimate", "DECIMATE")
		mod.ratio = cfg["tris"] / before
		em.select([char])
		bpy.ops.object.modifier_apply(modifier=mod.name)
	# Só triângulos de verdade: o conversor do jogo recusa arestas e pontos
	# soltos e faces degeneradas (comuns em .stl reduzido).
	import bmesh
	bm = bmesh.new()
	bm.from_mesh(char.data)
	bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])
	bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context="EDGES")
	bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
	bmesh.ops.triangulate(bm, faces=bm.faces[:])
	if cfg.get("faces"):
		fix_faces(bm, char.matrix_world)
	bm.to_mesh(char.data)
	bm.free()
	if cfg.get("smooth"):
		# "smooth": ângulo (graus) do sombreamento suave; sem ele os OBJ sem
		# normais saem facetados (cada triângulo reto), pior depois de reduzir.
		for p in char.data.polygons:
			p.use_smooth = True
		if hasattr(char.data, "use_auto_smooth"):
			char.data.use_auto_smooth = True
			char.data.auto_smooth_angle = math.radians(cfg["smooth"])
	tex_path = texture(char, cfg, name)
	if high is not None:
		bake_relief(char, high, cfg, name, tex_path)
	lo, hi = em.bounds([char])
	log("   %d -> %d tris, caixa %s %s" % (before, em.tri_count(char), [round(c, 2) for c in lo], [round(c, 2) for c in hi]))
	arm = build_armature(char, cfg, name)
	skeleton_xml(cfg, name)
	export_dae(os.path.join(MOD, "art", "meshes", "skeletal", cfg["civ"], name + ".dae"), [arm, char])
	if cfg.get("anim_tris") and em.tri_count(char) > cfg["anim_tris"]:
		# o .dae de animação só interessa pelos ossos: vai com uma malha leve
		# (o modelo do jogo, gravado acima, fica inteiro)
		light = char.copy()
		light.data = char.data.copy()
		bpy.context.scene.collection.objects.link(light)
		full, char = char, light
		em.select([char])
		mod = char.modifiers.new("Leve", "DECIMATE")
		mod.ratio = cfg["anim_tris"] / em.tri_count(char)
		bpy.ops.object.modifier_apply(modifier=mod.name)
		bpy.data.objects.remove(full, do_unlink=True)
	scene = bpy.context.scene
	scene.render.fps = FPS
	for anim_name, spec in cfg["anims"].items():
		act, frames = make_action(arm, name, anim_name, spec, cfg)
		scene.frame_start, scene.frame_end = 0, frames
		export_dae(os.path.join(MOD, "art", "animation", "creature", name, anim_name + ".dae"), [arm, char], anim=True)
		dump_poses(name, anim_name, arm, char, frames)
		log("   animação %s: %d quadros" % (anim_name, frames))
	lo, hi = em.bounds([char])
	return {"min": [round(c, 3) for c in lo], "max": [round(c, 3) for c in hi]}


# ------------------------------------------------------------ Sentinela (IK)
# Sentinela da Guarda (refs/vehicles/imperial/GUARDA_VEICULOS.glb, separado por
# tools/models/glb_split.py): andador de duas pernas de joelho invertido. A
# malha é rígida: cada peça (coxa, canela, pé) inteira num osso, e o andar é
# mecânico, por cinemática inversa: o pé de apoio fica cravado no chão e
# desliza para trás em linha reta enquanto o corpo passa por cima; o outro
# sobe num arco curto, com a ponta do pé erguida, e desce de chapa. Cada
# pisada é um baque: o corpo afunda de uma vez e volta devagar (peso), com
# o balanço lateral para cima da perna de apoio.
SENT_FRAMES = 44
SENT_K = 2.0           # escala do andador (dobro do modelo original de 7,5 m)
SENT_STRIDE = 2.4 * SENT_K   # quanto o pé de apoio corre para trás (m)
SENT_DUTY = 0.62       # fração do ciclo com o pé no chão
SENT_LIFT = 0.55 * SENT_K    # altura do pé no meio do passo (m)


def _rx(deg_or_rad, rad=False):
	return Matrix.Rotation(deg_or_rad if rad else math.radians(deg_or_rad), 4, "X")


def _ang(v):
	return math.atan2(v.z, v.y)


def _pivot(p, R):
	return Matrix.Translation(p) @ R @ Matrix.Translation(-p)


def _smooth(u):
	return u * u * (3 - 2 * u)


def _leg_ik(D, side, H, T, body, ankle_target, foot_pitch):
	"""Duas barras (coxa, canela) no plano y-z, joelho para trás (+Y)."""
	hip_r, knee_r, ankle_r = H["thigh_" + side], H["shin_" + side], H["foot_" + side]
	l1, l2 = (knee_r - hip_r).length, (ankle_r - knee_r).length
	hip = body @ hip_r
	a = Vector((0, ankle_target.y - hip.y, ankle_target.z - hip.z))
	dist = min(max(a.length, abs(l1 - l2) + 1e-3), l1 + l2 - 1e-3)
	base = math.atan2(a.z, a.y)
	off = math.acos((l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist))
	cands = [Vector((hip.x, hip.y + l1 * math.cos(base + sg * off), hip.z + l1 * math.sin(base + sg * off))) for sg in (1, -1)]
	knee = max(cands, key=lambda k: k.y)
	ankle = Vector((hip.x, hip.y + dist * math.cos(base), hip.z + dist * math.sin(base)))
	t1 = _ang(knee - hip) - _ang(knee_r - hip_r)
	t2 = _ang(ankle - knee) - _ang(ankle_r - knee_r)
	D["thigh_" + side] = Matrix.Translation(hip) @ _rx(t1, True) @ Matrix.Translation(-hip_r)
	D["shin_" + side] = Matrix.Translation(knee) @ _rx(t2, True) @ Matrix.Translation(-knee_r)
	D["foot_" + side] = Matrix.Translation(ankle) @ _rx(foot_pitch) @ Matrix.Translation(-ankle_r)


def _body(H, bob=0.0, pitch=0.0, roll=0.0, sway=0.0, back=0.0):
	c = H["body"]
	R = Matrix.Rotation(math.radians(roll), 4, "Y") @ Matrix.Rotation(math.radians(pitch), 4, "X")
	return Matrix.Translation(Vector((sway, back, bob)) * SENT_K) @ _pivot(c, R)


def _thud(tau):
	"""Baque da pisada (tau: fração do ciclo desde a pisada): desce rápido, volta devagar."""
	if tau < 0.035:
		return tau / 0.035
	return math.exp(-(tau - 0.035) / 0.09)


def _sent_walk(t, H, T):
	D = {}
	since = min((t - 0.0) % 0.5, (t - 0.5) % 0.5)
	thud = _thud(since)
	body = _body(H, bob=-0.16 * thud + 0.04, pitch=1.2 * thud, roll=-2.2 * math.sin(2 * math.pi * t),
		sway=-0.10 * math.sin(2 * math.pi * t))
	D["body"] = body
	for side, ph in (("R", 0.0), ("L", 0.5)):
		u = (t + ph) % 1.0
		if u < SENT_DUTY:
			# apoio: do ponto da frente (-Y) para trás, em linha reta, de chapa
			y = -SENT_STRIDE / 2 + SENT_STRIDE * (u / SENT_DUTY)
			z, pitch = 0.0, 0.0
		else:
			w = (u - SENT_DUTY) / (1 - SENT_DUTY)
			y = SENT_STRIDE / 2 - SENT_STRIDE * _smooth(w)
			z = SENT_LIFT * math.sin(math.pi * w) ** 0.8
			pitch = -14 * math.sin(math.pi * min(1.0, w * 1.15))   # ponta para cima, desce de chapa
		_leg_ik(D, side, H, T, body, H["foot_" + side] + Vector((0, y, z)), pitch)
	return D


def _planted(H, T, body, D):
	for side in ("R", "L"):
		_leg_ik(D, side, H, T, body, H["foot_" + side].copy(), 0.0)
	return D


def _sent_idle(t, H, T):
	# Servos parados: um zumbido de ajuste, o corpo sobe e desce pouco.
	body = _body(H, bob=-0.05 + 0.035 * math.sin(2 * math.pi * t), pitch=0.6 * math.sin(2 * math.pi * t + 1.0))
	return _planted(H, T, body, {"body": body})


def _sent_attack(t, H, T):
	# Multilaser: coice seco do canhão e do corpo, pernas firmes.
	k = math.exp(-t * 7) * min(1.0, t * 25)
	body = _body(H, bob=-0.06 * k - 0.05, pitch=-1.6 * k, back=0.12 * k)
	D = _planted(H, T, body, {"body": body})
	D["gun"] = Matrix.Translation(Vector((0, 0.38 * SENT_K * k, 0))) @ body
	return D


def _sent_death(t, H, T):
	# Os joelhos cedem, o corpo despenca para a frente e tomba de lado.
	k = min(1.0, t * 1.25) ** 1.6
	body = _body(H, bob=-1.7 * k, pitch=16 * k, roll=-7 * k, back=-0.3 * k)
	return _planted(H, T, body, {"body": body})


_SENT_LEGS = []
for _side, _x, _x0, _x1 in (("R", 0.22, 0.0, 0.45), ("L", 0.78, 0.55, 1.0)):
	_SENT_LEGS.append((_side, _x, _x0, _x1))
CREATURES["imperial_sentinel_walker"] = {
	"civ": "imperial", "src": "imperial/dl_sentinel/tripo_convert_dl_sentinel.obj",
	"tex_file": "imperial/dl_sentinel/dl_sentinel_basecolor.jpg", "height": 7.5 * SENT_K, "pivot": (0.5, 0.74),
	"bones": [("root", None, (0.5, 0.74, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.72, 0.55), (0.5, 0.72, 0.85)),
		("gun", "body", (0.5, 0.45, 0.6), (0.5, 0.05, 0.6))]
		+ sum([[("thigh_" + sd, "body", (x, 0.655, 0.43), (x, 0.865, 0.31)),
			("shin_" + sd, "thigh_" + sd, (x, 0.865, 0.31), (x, 0.72, 0.07)),
			("foot_" + sd, "shin_" + sd, (x, 0.72, 0.07), (x, 0.55, 0.02))] for sd, x, _, _ in _SENT_LEGS], []),
	# pé, canela e coxa (a primeira caixa vale); o canhão é o que passa da cabine para a frente
	"parts": sum([[((x0, 0.45, 0.0), (x1, 1.0, 0.075), "foot_" + sd), ((x0, 0.55, 0.075), (x1, 1.0, 0.30), "shin_" + sd),
		((x0, 0.55, 0.30), (x1, 0.97, 0.465), "thigh_" + sd)] for sd, _, x0, x1 in _SENT_LEGS], [])
		+ [((0.0, 0.0, 0.5), (1.0, 0.43, 0.72), "gun")],
	"anims": {"idle": {"frames": 90, "loop": True, "fn": _sent_idle}, "walk": {"frames": SENT_FRAMES, "loop": True, "fn": _sent_walk},
		"attack": {"frames": 20, "loop": False, "fn": _sent_attack}, "death": {"frames": 50, "loop": False, "fn": _sent_death}},
}


# ------------------------------------------------------------ montarias T'au
def _xgait(legs, swing, lift, frames, bob=0.0, extra=()):
	"""Passo de bicho de pernas (não de aranha): cada perna balança em volta
	do eixo X (negativo = para a frente) e sobe enquanto avança."""
	keys = []
	for bone, ph in legs:
		keys.append((bone, "rot", "x", swing, ph, "sin"))
		keys.append((bone, "move", "z", lift, ph - 0.25, "lift"))
	if bob:
		keys.append(("body", "move", "z", bob, 0.0, "pos2"))
	return {"frames": frames, "loop": True, "keys": keys + list(extra)}


# Krootox (TAU_UNITS_VEIC_02.glb): besta enorme que anda apoiada nos nós
# dos dedos, com o Kroot e o canhão kroot nas costas. Frente em -Y.
KROOTOX_LEGS = [("arm_R", 0.0), ("leg_L", 0.0), ("arm_L", 0.5), ("leg_R", 0.5)]


def _krootox_anims():
	walk = _xgait(KROOTOX_LEGS, 18, 0.35, 36, bob=0.1, extra=[("head", "rot", "x", 4, 0.1, "sin2"), ("rider", "rot", "x", 3, 0.6, "sin2"),
		("body", "rot", "y", 2.5, 0.0, "sin")])
	idle = {"frames": 100, "loop": True, "keys": [("body", "move", "z", 0.04, 0.0, "sin"), ("head", "rot", "z", 8, 0.0, "sin"),
		("head", "rot", "x", 4, 0.3, "sin"), ("rider", "rot", "z", 5, 0.5, "sin")]}
	shoot = {"frames": 22, "loop": False, "keys": [("rider", "rot", "x", 9, 0.0, "pulse"), ("rider", "move", "y", 0.15, 0.0, "pulse"),
		("body", "move", "y", 0.12, 0.0, "pulse")]}
	attack = {"frames": 26, "loop": False, "keys": [("arm_R", "rot", "x", -55, 0.0, "pulse"), ("arm_L", "rot", "x", -40, 0.1, "pulse"),
		("body", "rot", "x", 6, 0.0, "pulse"), ("head", "rot", "x", -12, 0.0, "pulse")]}
	death = {"frames": 50, "loop": False, "keys": [("body", "rot", "y", 75, 0.0, "ramp"), ("body", "move", "z", 0.4, 0.0, "pulse"),
		("rider", "rot", "y", 30, 0.0, "ramp"), ("head", "rot", "x", 20, 0.0, "ramp")]}
	return {"idle": idle, "walk": walk, "shoot": shoot, "attack": attack, "death": death}


CREATURES["tau_krootox"] = {
	"civ": "tau", "src": "tau/dl_krootox/tripo_convert_dl_krootox.obj", "tex_file": "tau/dl_krootox/dl_krootox_basecolor.jpg",
	# Dobro do tamanho original (pedido do usuário): 7,6 m de altura.
	"height": 7.6, "move_scale": 2.0, "blend": 0.07,
	"bones": [("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.62, 0.38), (0.5, 0.3, 0.5)),
		("head", "body", (0.5, 0.2, 0.48), (0.5, 0.0, 0.42)), ("rider", "body", (0.5, 0.68, 0.6), (0.5, 0.68, 0.95)),
		("arm_R", "body", (0.18, 0.3, 0.55), (0.18, 0.3, 0.03)), ("arm_L", "body", (0.82, 0.3, 0.55), (0.82, 0.3, 0.03)),
		("leg_R", "body", (0.22, 0.85, 0.36), (0.22, 0.88, 0.02)), ("leg_L", "body", (0.78, 0.85, 0.36), (0.78, 0.88, 0.02))],
	"parts": [((0.25, 0.45, 0.62), (0.75, 0.88, 1.0), "rider"), ((0.3, 0.0, 0.28), (0.7, 0.2, 0.62), "head"),
		((0.0, 0.08, 0.0), (0.36, 0.52, 0.62), "arm_R"), ((0.64, 0.08, 0.0), (1.0, 0.52, 0.62), "arm_L"),
		((0.0, 0.66, 0.0), (0.42, 1.0, 0.4), "leg_R"), ((0.58, 0.66, 0.0), (1.0, 1.0, 0.4), "leg_L")],
	"anims": _krootox_anims(),
}

# Knarloc (o mesmo GLB): ave-lagarto bípede dos Kroot, cauda comprida para
# trás. Frente em +Y no arquivo: gira 180 graus. Pernas digitígradas.
KNARLOC_LEGS = [("thigh_R", 0.0), ("thigh_L", 0.5)]


def _knarloc_anims():
	keys = []
	for side, ph in (("R", 0.0), ("L", 0.5)):
		# a canela dobra para trás enquanto a perna avança (passo de ave) e
		# estica de novo antes de pisar
		keys += [("thigh_" + side, "rot", "x", 20, ph, "sin"), ("thigh_" + side, "move", "z", 0.14, ph - 0.25, "lift"),
			("shin_" + side, "rot", "x", 16, ph - 0.25, "lift")]
	walk = {"frames": 26, "loop": True, "keys": keys + [("body", "move", "z", 0.07, 0.0, "pos2"), ("body", "rot", "y", 3, 0.0, "sin"),
		("neck", "rot", "x", -6, 0.0, "sin2"), ("tail1", "rot", "z", 8, 0.0, "sin"), ("tail2", "rot", "z", 12, -0.15, "sin")]}
	idle = {"frames": 90, "loop": True, "keys": [("body", "move", "z", 0.03, 0.0, "sin"), ("neck", "rot", "z", 12, 0.0, "sin"),
		("head", "rot", "x", 8, 0.3, "sin"), ("tail1", "rot", "z", 6, 0.1, "sin"), ("tail2", "rot", "z", 10, 0.0, "sin")]}
	# Bicada: o pescoço dá o bote para a frente e o corpo acompanha.
	attack = {"frames": 20, "loop": False, "keys": [("neck", "rot", "x", 30, 0.0, "pulse"), ("head", "rot", "x", 18, 0.0, "pulse"),
		("body", "move", "y", -0.35, 0.0, "pulse"), ("tail1", "rot", "x", -10, 0.0, "pulse")]}
	death = {"frames": 44, "loop": False, "keys": [("body", "rot", "y", 80, 0.0, "ramp"), ("body", "move", "z", 0.3, 0.0, "pulse"),
		("neck", "rot", "x", -25, 0.0, "ramp"), ("thigh_R", "rot", "x", -30, 0.0, "ramp"), ("thigh_L", "rot", "x", 20, 0.0, "ramp")]}
	return {"idle": idle, "walk": walk, "attack": attack, "death": death}


CREATURES["tau_knarloc"] = {
	"civ": "tau", "src": "tau/dl_knarloc/tripo_convert_dl_knarloc.obj", "tex_file": "tau/dl_knarloc/dl_knarloc_basecolor.jpg",
	# Dobro do tamanho original (pedido do usuário): 11 m do bico à cauda.
	"matrix": rot_z(180), "length": 11.0, "move_scale": 2.0, "blend": 0.08,
	"bones": [("root", None, (0.5, 0.45, 0.0), (0.5, 0.55, 0.0)), ("body", "root", (0.5, 0.48, 0.5), (0.5, 0.28, 0.62)),
		("neck", "body", (0.5, 0.28, 0.62), (0.5, 0.1, 0.8)), ("head", "neck", (0.5, 0.1, 0.8), (0.5, 0.0, 0.75)),
		("tail1", "body", (0.5, 0.56, 0.5), (0.5, 0.76, 0.42)), ("tail2", "tail1", (0.5, 0.76, 0.42), (0.5, 1.0, 0.28)),
		("thigh_R", "body", (0.27, 0.46, 0.46), (0.27, 0.52, 0.22)), ("shin_R", "thigh_R", (0.27, 0.52, 0.22), (0.27, 0.46, 0.02)),
		("thigh_L", "body", (0.73, 0.46, 0.46), (0.73, 0.52, 0.22)), ("shin_L", "thigh_L", (0.73, 0.52, 0.22), (0.73, 0.46, 0.02))],
	"parts": [((0.0, 0.3, 0.0), (0.47, 0.66, 0.22), "shin_R"), ((0.53, 0.3, 0.0), (1.0, 0.66, 0.22), "shin_L"),
		((0.0, 0.32, 0.22), (0.42, 0.62, 0.5), "thigh_R"), ((0.58, 0.32, 0.22), (1.0, 0.62, 0.5), "thigh_L"),
		((0.0, 0.0, 0.55), (1.0, 0.12, 1.0), "head"), ((0.0, 0.12, 0.55), (1.0, 0.3, 1.0), "neck"),
		((0.0, 0.76, 0.0), (1.0, 1.0, 0.62), "tail2"), ((0.0, 0.58, 0.0), (1.0, 0.76, 0.6), "tail1")],
	"anims": _knarloc_anims(),
}


# ------------------------------------------------------------ Tirânidas
# Unidades básicas (refs/vehicles/tyranids/TYRANID_BASIC UNITS.glb, separadas
# e pintadas por tools/models/tyranid_units.py). Frente em +Z no GLB, que o
# importador de OBJ já põe em -Y. Bípedes de pernas digitígradas (joelho para
# trás), foices nos ombros, cauda; o Ravener é serpente da cintura para baixo.
def _tyr_biped_anims(swing=24, lift=0.1, frames=22, bob=0.05, gun=False, build=False, claw=False, heavy=False):
	keys = []
	for side, ph in (("R", 0.0), ("L", 0.5)):
		keys += [("thigh_" + side, "rot", "x", swing, ph, "sin"), ("thigh_" + side, "move", "z", lift, ph - 0.25, "lift"),
			("shin_" + side, "rot", "x", swing * 0.9, ph - 0.25, "lift")]
	sway = [("tail1", "rot", "z", 9, 0.0, "sin"), ("tail2", "rot", "z", 14, -0.15, "sin")]
	if gun:
		arms = [("gun", "rot", "x", 3, 0.0, "sin2")]
	else:
		# as foices balançam contra as pernas (a direita com a perna esquerda)
		arms = [("arm_R", "rot", "x", 12, 0.5, "sin"), ("arm_L", "rot", "x", 12, 0.0, "sin")]
	if claw:
		# segundo par de braços (garras de baixo): balança ao contrário das foices
		arms += [("claw_R", "rot", "x", 9, 0.0, "sin"), ("claw_L", "rot", "x", 9, 0.5, "sin")]
	# Pesados (Carnifex, Senhor do Enxame): o corpo rola de um lado para o outro a cada passo.
	heavy_keys = [("body", "rot", "y", 5, 0.0, "sin"), ("body", "rot", "x", 3, 0.0, "sin2")] if heavy else []
	walk = {"frames": frames, "loop": True, "keys": keys + sway + arms + heavy_keys + [("body", "move", "z", bob, 0.0, "pos2"),
		("body", "rot", "y", 3, 0.0, "sin"), ("head", "rot", "x", -5, 0.0, "sin2")]}
	idle = {"frames": 90, "loop": True, "keys": [("body", "move", "z", bob * 0.3, 0.0, "sin"), ("head", "rot", "z", 12, 0.0, "sin"),
		("head", "rot", "x", 5, 0.3, "sin"), ("tail1", "rot", "z", 7, 0.1, "sin"), ("tail2", "rot", "z", 11, 0.0, "sin")]
		+ ([("gun", "rot", "x", 3, 0.2, "sin")] if gun else [("arm_R", "rot", "x", 6, 0.0, "sin"), ("arm_L", "rot", "x", 6, 0.35, "sin")])
		+ ([("claw_R", "rot", "x", 5, 0.2, "sin"), ("claw_L", "rot", "x", 5, 0.55, "sin")] if claw else [])}
	# Golpe: as duas foices sobem e descem, o corpo dá o bote para a frente.
	attack = {"frames": 20, "loop": False, "keys": [("body", "move", "y", -0.25, 0.0, "pulse"), ("head", "rot", "x", -12, 0.0, "pulse"),
		("tail1", "rot", "x", -10, 0.0, "pulse")]
		+ ([("gun", "rot", "x", -35, 0.0, "pulse")] if gun else [("arm_R", "rot", "x", -75, 0.0, "pulse"), ("arm_L", "rot", "x", -75, 0.0, "pulse")])
		+ ([("claw_R", "rot", "x", -50, 0.0, "pulse"), ("claw_L", "rot", "x", -50, 0.0, "pulse")] if claw else [])}
	# Queda de lado: gira em volta do chão; as pernas dobram.
	death = {"frames": 36, "loop": False, "keys": [("root", "rot", "y", 85, 0.0, "ramp"), ("root", "move", "z", 0.25, 0.0, "pulse"),
		("thigh_R", "rot", "x", -35, 0.0, "ramp"), ("thigh_L", "rot", "x", -20, 0.0, "ramp"), ("head", "rot", "x", 20, 0.0, "ramp"),
		("tail2", "rot", "z", 30, 0.0, "ramp")]
		+ ([("gun", "rot", "x", 30, 0.0, "ramp")] if gun else [("arm_R", "rot", "x", 30, 0.0, "ramp"), ("arm_L", "rot", "x", -20, 0.0, "ramp")])
		+ ([("claw_R", "rot", "x", 25, 0.0, "ramp"), ("claw_L", "rot", "x", -15, 0.0, "ramp")] if claw else [])}
	out = {"idle": idle, "walk": walk, "attack": attack, "death": death}
	if gun:
		# Tiro do perfurador de carne: coice curto da arma e do corpo.
		out["shoot"] = {"frames": 16, "loop": False, "keys": [("gun", "rot", "x", -6, 0.0, "pulse"), ("gun", "move", "y", 0.12, 0.0, "pulse"),
			("body", "move", "y", 0.06, 0.0, "pulse")]}
	if build:
		# Operário: as foices batem alternadas na biomassa, o corpo curvado acompanha.
		out["build"] = {"frames": 24, "loop": True, "keys": [("arm_R", "rot", "x", -40, 0.0, "sin"), ("arm_L", "rot", "x", -40, 0.5, "sin"),
			("body", "rot", "x", 6, 0.0, "sin2"), ("head", "rot", "x", 8, 0.25, "sin2")]}
	return out


def _tyr_biped(src, height, hip, chest, head, snout, leg_x, knee, ankle, tail, tip, parts, arm=None, gun=None, blend=0.06,
		claw=None, cx=0.5, **anim):
	# (src: pasta do modelo em refs/vehicles/tyranids/)
	"""Esqueleto de bípede tirânida em frações da caixa (lado direito em x 0;
	o esquerdo é o espelho). hip, chest, head, snout, knee, ankle, tail, tip: (y, z);
	arm: ((x, y, z) do ombro, (x, y, z) da ponta da foice); claw: o mesmo para o
	segundo par de braços (ossos claw_R/claw_L); gun: (cabeça, cauda);
	cx: x do meio do corpo (o lado esquerdo é o espelho em volta dele)."""
	bones = [("root", None, (cx, hip[0], 0.0), (cx, hip[0] + 0.1, 0.0)),
		("body", "root", (cx,) + hip, (cx,) + chest),
		("head", "body", (cx,) + head, (cx,) + snout),
		("tail1", "body", (cx,) + tail, (cx, (tail[0] + tip[0]) / 2, (tail[1] + tip[1]) / 2)),
		("tail2", "tail1", (cx, (tail[0] + tip[0]) / 2, (tail[1] + tip[1]) / 2), (cx,) + tip)]
	for side, mx in (("R", lambda x: x), ("L", lambda x: 2 * cx - x)):
		bones += [("thigh_" + side, "body", (mx(leg_x), hip[0], hip[1] - 0.03), (mx(leg_x),) + knee),
			("shin_" + side, "thigh_" + side, (mx(leg_x),) + knee, (mx(leg_x),) + ankle)]
		if arm:
			(sx, sy, sz), (tx, ty, tz) = arm
			bones.append(("arm_" + side, "body", (mx(sx), sy, sz), (mx(tx), ty, tz)))
		if claw:
			(sx, sy, sz), (tx, ty, tz) = claw
			bones.append(("claw_" + side, "body", (mx(sx), sy, sz), (mx(tx), ty, tz)))
	if gun:
		bones.append(("gun", "body", gun[0], gun[1]))
	# caixas do lado direito ganham o espelho do lado esquerdo
	full = []
	for a, b, bone in parts:
		full.append((a, b, bone))
		if bone.endswith("_R"):
			full.append(((2 * cx - b[0], a[1], a[2]), (2 * cx - a[0], b[1], b[2]), bone[:-2] + "_L"))
	return {"civ": "tyranids", "src": "tyranids/%s/tripo_convert_%s.obj" % (src, src), "tex_file": "tyranids/%s/%s_basecolor.png" % (src, src),
		"height": height, "blend": blend, "move_scale": height / 2.0, "bones": bones, "parts": full,
		"anims": _tyr_biped_anims(gun=bool(gun), claw=bool(claw), **anim)}


# Hormagaunt: corpo a corpo rápido, duas foices grandes.
CREATURES["tyranid_hormagaunt"] = _tyr_biped("hormagaunt", 3.8, hip=(0.7, 0.5), chest=(0.5, 0.76), head=(0.5, 0.8), snout=(0.15, 0.88),
	leg_x=0.33, knee=(0.77, 0.28), ankle=(0.62, 0.03), tail=(0.78, 0.42), tip=(1.0, 0.0),
	arm=((0.22, 0.5, 0.74), (0.04, 0.2, 0.3)),
	parts=[((0.3, 0.0, 0.79), (0.7, 0.56, 1.0), "head"), ((0.0, 0.0, 0.2), (0.3, 0.62, 0.84), "arm_R"),
		((0.12, 0.38, 0.0), (0.46, 0.82, 0.28), "shin_R"), ((0.14, 0.5, 0.28), (0.46, 0.84, 0.56), "thigh_R"),
		((0.35, 0.86, 0.0), (0.65, 1.0, 0.3), "tail2"), ((0.4, 0.74, 0.06), (0.6, 0.88, 0.48), "tail1")],
	swing=26, frames=18)
# Gaunt Operário (o construtor): o mesmo Hormagaunt, menor, com a animação de obra.
CREATURES["tyranid_worker"] = dict(CREATURES["tyranid_hormagaunt"], height=2.7, move_scale=2.7 / 2.0,
	anims=_tyr_biped_anims(swing=26, frames=18, build=True))
# Termagant: atirador, o perfurador de carne nas duas mãos (a arma e os braços são um osso).
CREATURES["tyranid_termagant"] = _tyr_biped("termagant", 3.6, hip=(0.66, 0.48), chest=(0.55, 0.74), head=(0.55, 0.8), snout=(0.25, 0.86),
	leg_x=0.3, knee=(0.73, 0.26), ankle=(0.64, 0.03), tail=(0.75, 0.4), tip=(1.0, 0.0),
	gun=((0.5, 0.55, 0.7), (0.5, 0.05, 0.56)),
	parts=[((0.3, 0.0, 0.78), (0.7, 0.58, 1.0), "head"), ((0.0, 0.0, 0.42), (1.0, 0.5, 0.77), "gun"),
		((0.1, 0.4, 0.0), (0.46, 0.82, 0.26), "shin_R"), ((0.12, 0.5, 0.26), (0.46, 0.8, 0.52), "thigh_R"),
		((0.35, 0.86, 0.0), (0.65, 1.0, 0.25), "tail2"), ((0.4, 0.72, 0.05), (0.6, 0.86, 0.45), "tail1")],
	swing=22, frames=20)
# Guerreiro: o dobro do tamanho, foices longas até o chão.
CREATURES["tyranid_warrior"] = _tyr_biped("warrior", 7.2, hip=(0.62, 0.46), chest=(0.55, 0.72), head=(0.55, 0.76), snout=(0.1, 0.8),
	leg_x=0.34, knee=(0.72, 0.24), ankle=(0.6, 0.03), tail=(0.72, 0.3), tip=(1.0, 0.02),
	arm=((0.22, 0.42, 0.7), (0.05, 0.12, 0.1)),
	parts=[((0.3, 0.0, 0.76), (0.7, 0.62, 1.0), "head"), ((0.0, 0.0, 0.45), (0.3, 0.6, 0.84), "arm_R"), ((0.0, 0.0, 0.0), (0.3, 0.3, 0.45), "arm_R"),
		((0.0, 0.0, 0.0), (0.21, 0.6, 0.45), "arm_R"),
		((0.2, 0.3, 0.0), (0.47, 0.8, 0.24), "shin_R"), ((0.22, 0.42, 0.24), (0.47, 0.78, 0.5), "thigh_R"),
		((0.35, 0.84, 0.0), (0.65, 1.0, 0.2), "tail2"), ((0.38, 0.7, 0.0), (0.62, 0.84, 0.36), "tail1")],
	swing=20, frames=26, bob=0.08)
# Primo Tirânida (o herói): o Guerreiro, maior.
CREATURES["tyranid_prime"] = dict(CREATURES["tyranid_warrior"], height=8.8, move_scale=4.4)
# --- Bioformas novas (refs/vehicles/tyranids/tyranid_untis_03.glb e
# tyranid_unit_02.glb: Tripo já texturizado, separados por
# tools/models/tyranid_split.py). Frente em +Z no GLB, como as básicas.
# Lictor: caçador alto, foices enormes nos ombros e garras de baixo (o par de
# baixo segura a presa); cauda fina até o chão.
CREATURES["tyranid_lictor"] = dict(_tyr_biped("lictor", 7.8, hip=(0.44, 0.45), chest=(0.45, 0.68), head=(0.45, 0.74), snout=(0.12, 0.78),
	leg_x=0.39, knee=(0.32, 0.24), ankle=(0.5, 0.02), tail=(0.55, 0.4), tip=(0.8, 0.03),
	arm=((0.3, 0.45, 0.78), (0.02, 0.06, 0.52)), claw=((0.34, 0.42, 0.62), (0.29, 0.1, 0.22)),
	parts=[((0.35, 0.0, 0.68), (0.65, 0.95, 1.0), "head"),
		((0.2, 0.0, 0.14), (0.37, 0.36, 0.48), "claw_R"), ((0.26, 0.0, 0.46), (0.36, 0.55, 0.66), "claw_R"),
		((0.0, 0.0, 0.45), (0.31, 0.8, 0.98), "arm_R"),
		((0.3, 0.2, 0.0), (0.46, 1.0, 0.22), "shin_R"), ((0.3, 0.2, 0.22), (0.46, 0.7, 0.46), "thigh_R"),
		((0.46, 0.7, 0.0), (0.54, 1.0, 0.2), "tail2"), ((0.46, 0.5, 0.2), (0.54, 0.75, 0.42), "tail1")],
	swing=22, frames=24, bob=0.06), pivot=(0.5, 0.45))
# Carnifex: monstro pesado e curvado, cabeça baixa na frente, foices de osso
# compridas até o chão, pernas grossas.
CREATURES["tyranid_carnifex"] = dict(_tyr_biped("carnifex", 8.6, hip=(0.66, 0.42), chest=(0.45, 0.66), head=(0.4, 0.52), snout=(0.05, 0.45),
	leg_x=0.33, knee=(0.62, 0.3), ankle=(0.68, 0.02), tail=(0.86, 0.32), tip=(1.0, 0.12),
	arm=((0.22, 0.45, 0.7), (0.04, 0.08, 0.06)),
	parts=[((0.38, 0.0, 0.25), (0.62, 0.45, 0.7), "head"),
		((0.0, 0.0, 0.0), (0.19, 0.75, 0.9), "arm_R"), ((0.12, 0.25, 0.45), (0.3, 0.62, 0.82), "arm_R"),
		((0.19, 0.45, 0.0), (0.46, 0.9, 0.27), "shin_R"), ((0.2, 0.45, 0.27), (0.46, 0.85, 0.5), "thigh_R"),
		((0.36, 0.88, 0.0), (0.68, 1.0, 0.42), "tail2")],
	swing=16, frames=30, bob=0.1, heavy=True), pivot=(0.5, 0.62))
# Senhor do Enxame (herói): o maior dos Tiranos, quatro espadas ósseas (as
# foices de cima e as lâminas de baixo), coroa de espinhos e a cauda enrolada
# no chão à frente. O corpo fica no fundo da caixa e um pouco à direita (a
# cauda puxa a caixa): cx 0.465 e pivô nos pés. Os pés ficam acima do fundo da
# caixa (a cauda vai até o chão): "lift" os põe no chão.
CREATURES["tyranid_swarmlord"] = dict(_tyr_biped("swarmlord", 12.0, hip=(0.72, 0.42), chest=(0.66, 0.7), head=(0.66, 0.86), snout=(0.5, 0.9),
	leg_x=0.35, knee=(0.68, 0.28), ankle=(0.78, 0.13), tail=(0.78, 0.36), tip=(0.4, 0.02), cx=0.465,
	arm=((0.3, 0.62, 0.78), (0.03, 0.5, 0.6)), claw=((0.33, 0.62, 0.68), (0.06, 0.55, 0.22)),
	parts=[((0.31, 0.4, 0.84), (0.62, 0.9, 1.0), "head"),
		((0.0, 0.35, 0.6), (0.27, 0.82, 0.86), "arm_R"),
		((0.0, 0.35, 0.15), (0.24, 0.82, 0.6), "claw_R"), ((0.2, 0.4, 0.42), (0.31, 0.78, 0.6), "claw_R"),
		((0.27, 0.6, 0.1), (0.43, 0.93, 0.3), "shin_R"), ((0.27, 0.6, 0.3), (0.43, 0.9, 0.46), "thigh_R"),
		((0.0, 0.0, 0.0), (1.0, 0.6, 0.12), "tail2"), ((0.2, 0.55, 0.0), (0.75, 1.0, 0.1), "tail2")],
	swing=14, frames=32, bob=0.08, heavy=True), pivot=(0.465, 0.75), lift=-0.13 * 12.0, blend=0.05)


def _ripper_anims():
	walk = gait(RIPPER_LEGS, 26, 20, 12, bob=0.03)
	walk["keys"] += [("tail", "rot", "z", 14, 0.0, "sin"), ("head", "rot", "z", 5, 0.25, "sin")]
	idle = {"frames": 60, "loop": True, "keys": [("body", "move", "z", 0.02, 0.0, "sin"), ("head", "rot", "z", 10, 0.0, "sin"),
		("tail", "rot", "z", 12, 0.2, "sin"), ("leg_FR", "rot", "x", 8, 0.0, "sin"), ("leg_FL", "rot", "x", 8, 0.5, "sin")]}
	# Mordida: o corpo dá o bote, as patas da frente agarram.
	attack = {"frames": 14, "loop": False, "keys": [("body", "move", "y", -0.3, 0.0, "pulse"), ("head", "rot", "x", -18, 0.0, "pulse"),
		("leg_FR", "rot", "x", -35, 0.0, "pulse"), ("leg_FL", "rot", "x", -35, 0.0, "pulse"), ("tail", "rot", "x", 15, 0.0, "pulse")]}
	death = {"frames": 26, "loop": False, "keys": [("body", "rot", "y", 170, 0.0, "ramp"), ("body", "move", "z", 0.3, 0.0, "pulse")]
		+ [(b, "rot", "out", 45, 0.0, "ramp") for b, _ in RIPPER_LEGS]}
	return {"idle": idle, "walk": walk, "attack": attack, "death": death}


# Enxame de Rippers: o vermezinho de seis patas (as da frente são garras
# compridas que vão adiante), carapaça roxa em placas e cauda.
RIPPER_LEGS = [("leg_FR", 0.0), ("leg_ML", 0.0), ("leg_BR", 0.0), ("leg_FL", 0.5), ("leg_MR", 0.5), ("leg_BL", 0.5)]
_RP = []
for side, mx in (("R", lambda x: x), ("L", lambda x: 1.0 - x)):
	for row, head, tip, a, b in (("F", (0.36, 0.3, 0.45), (0.1, 0.0, 0.15), (0.0, 0.0, 0.0), (0.38, 0.3, 0.6)),
			("M", (0.38, 0.38, 0.4), (0.05, 0.36, 0.0), (0.0, 0.3, 0.0), (0.37, 0.43, 0.5)),
			("B", (0.4, 0.5, 0.4), (0.15, 0.56, 0.0), (0.0, 0.43, 0.0), (0.39, 0.66, 0.5))):
		ax, bx = sorted((mx(a[0]), mx(b[0])))
		_RP.append(("leg_%s%s" % (row, side), (mx(head[0]),) + head[1:], (mx(tip[0]),) + tip[1:], (ax, a[1], a[2]), (bx, b[1], b[2])))
CREATURES["tyranid_ripper"] = {
	"civ": "tyranids", "src": "tyranids/ripper/tripo_convert_ripper.obj", "tex_file": "tyranids/ripper/ripper_basecolor.png",
	"length": 2.6, "blend": 0.05, "move_scale": 1.0,
	"bones": [("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.55, 0.35), (0.5, 0.35, 0.6)),
		("head", "body", (0.5, 0.35, 0.55), (0.5, 0.05, 0.45)), ("tail", "body", (0.5, 0.72, 0.35), (0.5, 1.0, 0.1))]
		+ [(n, "body", h, tp) for n, h, tp, _, _ in _RP],
	"parts": [((0.38, 0.0, 0.25), (0.62, 0.38, 1.0), "head"), ((0.3, 0.72, 0.0), (0.7, 1.0, 0.6), "tail")]
		+ [(a, b, n) for n, _, _, a, b in _RP],
	"anims": _ripper_anims(),
}

# Mina de Esporos: bolsa flutuante cheia de ácido, talo em cima e tentáculos
# pendurados embaixo; sobe e desce no ar e estoura no inimigo (ZZ_SporeMine.js).
CREATURES["tyranid_spore_mine"] = {
	"civ": "tyranids", "src": "tyranids/spore_mine/tripo_convert_spore_mine.obj", "tex_file": "tyranids/spore_mine/spore_mine_basecolor.png",
	"height": 2.6, "lift": 0.9, "blend": 0.05, "move_scale": 1.0,
	"bones": [("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.35), (0.5, 0.5, 0.75)),
		("stalk", "body", (0.5, 0.45, 0.75), (0.45, 0.25, 1.0)), ("tendril", "body", (0.5, 0.5, 0.35), (0.5, 0.5, 0.0))],
	"parts": [((0.3, 0.0, 0.78), (0.7, 1.0, 1.0), "stalk"), ((0.15, 0.0, 0.0), (0.85, 1.0, 0.33), "tendril")],
	"anims": _hover_anims(lean=6, bob=0.22, tail=["tendril"]),
}

def _ravener_anims():
	sway = [("spine1", "rot", "z", 7, 0.0, "sin"), ("spine2", "rot", "z", -9, 0.15, "sin"), ("chest", "rot", "z", 6, 0.3, "sin"),
		("head", "rot", "z", -6, 0.4, "sin"), ("tail", "rot", "z", 18, -0.2, "sin"), ("body", "rot", "z", 5, 0.0, "sin")]
	walk = {"frames": 24, "loop": True, "keys": sway + [("body", "move", "z", 0.06, 0.0, "pos2"), ("spine2", "rot", "x", 5, 0.0, "sin2"),
		("arm_R", "rot", "x", 10, 0.0, "sin"), ("arm_L", "rot", "x", 10, 0.5, "sin")]}
	idle = {"frames": 90, "loop": True, "keys": [("spine1", "rot", "x", 3, 0.0, "sin"), ("spine2", "rot", "z", 6, 0.2, "sin"),
		("head", "rot", "z", 12, 0.0, "sin"), ("tail", "rot", "z", 10, 0.1, "sin"), ("arm_R", "rot", "x", 6, 0.0, "sin"),
		("arm_L", "rot", "x", 6, 0.4, "sin")]}
	attack = {"frames": 20, "loop": False, "keys": [("spine1", "rot", "x", 10, 0.0, "pulse"), ("spine2", "rot", "x", 15, 0.0, "pulse"),
		("arm_R", "rot", "x", -75, 0.0, "pulse"), ("arm_L", "rot", "x", -75, 0.0, "pulse"), ("head", "rot", "x", -10, 0.0, "pulse")]}
	death = {"frames": 40, "loop": False, "keys": [("spine1", "rot", "x", 55, 0.0, "ramp"), ("spine2", "rot", "x", 25, 0.0, "ramp"),
		("chest", "rot", "y", 25, 0.0, "ramp"), ("arm_R", "rot", "x", 30, 0.0, "ramp"), ("arm_L", "rot", "x", 20, 0.0, "ramp"),
		("tail", "rot", "z", 15, 0.0, "ramp")]}
	return {"idle": idle, "walk": walk, "attack": attack, "death": death}


# Ravener: tronco de guerreiro sobre a cauda de serpente enrolada no chão.
_RV = [("root", None, (0.5, 0.55, 0.0), (0.5, 0.65, 0.0)), ("body", "root", (0.5, 0.6, 0.02), (0.5, 0.6, 0.14)),
	("spine1", "body", (0.5, 0.6, 0.14), (0.5, 0.62, 0.42)), ("spine2", "spine1", (0.5, 0.62, 0.42), (0.5, 0.55, 0.66)),
	("chest", "spine2", (0.5, 0.55, 0.66), (0.5, 0.42, 0.82)), ("head", "chest", (0.5, 0.45, 0.82), (0.5, 0.15, 0.86)),
	("arm_R", "chest", (0.3, 0.45, 0.78), (0.04, 0.2, 0.55)), ("arm_L", "chest", (0.7, 0.45, 0.78), (0.96, 0.2, 0.55)),
	("tail", "body", (0.5, 0.8, 0.05), (0.5, 1.0, 0.12))]
CREATURES["tyranid_ravener"] = {
	"civ": "tyranids", "src": "tyranids/ravener/tripo_convert_ravener.obj", "tex_file": "tyranids/ravener/ravener_basecolor.png",
	"height": 6.4, "blend": 0.06, "move_scale": 3.2, "bones": _RV,
	"parts": [((0.3, 0.0, 0.76), (0.7, 0.62, 1.0), "head"), ((0.0, 0.0, 0.45), (0.31, 0.7, 1.0), "arm_R"),
		((0.69, 0.0, 0.45), (1.0, 0.7, 1.0), "arm_L"), ((0.0, 0.0, 0.62), (1.0, 1.0, 1.0), "chest"),
		((0.0, 0.0, 0.4), (1.0, 1.0, 0.62), "spine2"), ((0.0, 0.0, 0.15), (1.0, 1.0, 0.4), "spine1"),
		((0.0, 0.8, 0.0), (1.0, 1.0, 0.15), "tail")],
	"anims": _ravener_anims(),
}


def dump_poses(name, anim_name, arm, char, frames):
	"""RIG_DUMP=<pasta>: grava a malha deformada em 4 quadros da animação
	(<pasta>/<nome>/<anim>_<quadro>.obj, com os UVs) para conferir a deformação."""
	out = os.environ.get("RIG_DUMP")
	if not out:
		return
	folder = os.path.join(out, name)
	os.makedirs(folder, exist_ok=True)
	scene = bpy.context.scene
	for k in range(4):
		f = int(round(k * frames / 4))
		scene.frame_set(f)
		dg = bpy.context.evaluated_depsgraph_get()
		me = char.evaluated_get(dg).to_mesh()
		uvl = me.uv_layers.active.data
		with open(os.path.join(folder, "%s_%02d.obj" % (anim_name, k)), "w") as fh:
			for v in me.vertices:
				fh.write("v %.5f %.5f %.5f\n" % (v.co.x, v.co.z, -v.co.y))
			n = 0
			for p in me.polygons:
				ids = []
				for li in p.loop_indices:
					fh.write("vt %.5f %.5f\n" % tuple(uvl[li].uv))
					n += 1
					ids.append("%d/%d" % (me.loops[li].vertex_index + 1, n))
				fh.write("f %s\n" % " ".join(ids))
		char.evaluated_get(dg).to_mesh_clear()



# ------------------------------------------------------------ Legiões do Caos
# Kits triverse.ai de 2026-12-22 (peças em dl_legion/, tools/models/legion_kits.py).
# Frente em +Z no GLB, que o importador de OBJ põe em -Y.
def _legion_src(piece):
	return dict(src="dl_legion/%s/%s.obj" % (piece, piece), tex_file="dl_legion/%s/%s_basecolor.jpg" % (piece, piece))


# Lord Invocatus (World Eaters) no Juggernaut de Khorne: a besta de bronze anda
# nas quatro patas, a cabeça dá chifradas e o cavaleiro balança o machado.
JUGGER_LEGS = [("leg_FR", 0.0), ("leg_BL", 0.0), ("leg_FL", 0.5), ("leg_BR", 0.5)]


def _juggernaut_anims():
	walk = _xgait(JUGGER_LEGS, 20, 0.3, 30, bob=0.12, extra=[("head", "rot", "x", 5, 0.1, "sin2"), ("rider", "rot", "x", 4, 0.6, "sin2"),
		("body", "rot", "y", 2, 0.0, "sin")])
	idle = {"frames": 90, "loop": True, "keys": [("body", "move", "z", 0.05, 0.0, "sin"), ("head", "rot", "z", 7, 0.0, "sin"),
		("rider", "rot", "z", 5, 0.4, "sin")]}
	attack = {"frames": 26, "loop": False, "keys": [("head", "rot", "x", -25, 0.0, "pulse"), ("body", "move", "y", -0.6, 0.0, "pulse"),
		("rider", "rot", "x", -14, 0.1, "pulse"), ("rider", "rot", "z", 18, 0.15, "pulse")]}
	death = {"frames": 50, "loop": False, "keys": [("body", "rot", "y", 75, 0.0, "ramp"), ("body", "move", "z", 0.5, 0.0, "pulse"),
		("rider", "rot", "y", 35, 0.0, "ramp"), ("head", "rot", "x", 20, 0.0, "ramp")]}
	return {"idle": idle, "walk": walk, "attack": attack, "death": death}


_JG = []
for side, x0, x1, xh in (("R", 0.0, 0.42, 0.25), ("L", 0.58, 1.0, 0.75)):
	for row, y0, y1, yc in (("F", 0.12, 0.5, 0.33), ("B", 0.55, 0.95, 0.75)):
		_JG.append(("leg_%s%s" % (row, side), "body", (xh, yc, 0.42), (xh, yc, 0.0), (x0, y0, 0.0), (x1, y1, 0.36)))
CREATURES["we_invocatus"] = dict(_legion_src("we_invocatus"), civ="chaos", tris=7000, height=9.0, move_scale=2.2, blend=0.07,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.6, 0.45), (0.5, 0.3, 0.55)),
		("head", "body", (0.5, 0.2, 0.5), (0.5, 0.0, 0.45)), ("rider", "body", (0.5, 0.5, 0.66), (0.5, 0.5, 1.0))]
		+ [(n, p, h, t) for n, p, h, t, _, _ in _JG],
	# cavaleiro (acima de 0,66 no meio), cabeça na frente, depois as patas
	parts=[((0.2, 0.25, 0.66), (0.8, 0.8, 1.0), "rider"), ((0.2, 0.0, 0.3), (0.8, 0.16, 0.66), "head")]
		+ [(a, b, n) for n, _, _, _, a, b in _JG],
	anims=_juggernaut_anims())

# Mutalith Vortex Beast (Thousand Sons): besta de Tzeentch de chifres
# enormes, anda nas quatro patas com garras e dá o bote com o bico.
MUTALITH_LEGS = [("leg_FR", 0.0), ("leg_BL", 0.0), ("leg_FL", 0.5), ("leg_BR", 0.5)]
_MT = []
for side, x0, x1, xh in (("R", 0.0, 0.4, 0.22), ("L", 0.6, 1.0, 0.78)):
	for row, y0, y1, yc in (("F", 0.05, 0.42, 0.25), ("B", 0.45, 0.85, 0.65)):
		_MT.append(("leg_%s%s" % (row, side), "body", (xh, yc, 0.4), (xh, yc, 0.0), (x0, y0, 0.0), (x1, y1, 0.34)))


def _mutalith_anims():
	walk = _xgait(MUTALITH_LEGS, 22, 0.35, 32, bob=0.1, extra=[("head", "rot", "x", 5, 0.1, "sin2"), ("body", "rot", "y", 3, 0.0, "sin")])
	idle = {"frames": 100, "loop": True, "keys": [("body", "move", "z", 0.06, 0.0, "sin"), ("head", "rot", "z", 10, 0.0, "sin"),
		("head", "rot", "x", 5, 0.3, "sin")]}
	attack = {"frames": 24, "loop": False, "keys": [("head", "rot", "x", 28, 0.0, "pulse"), ("body", "move", "y", -0.6, 0.0, "pulse"),
		("leg_FR", "rot", "x", -40, 0.05, "pulse"), ("leg_FL", "rot", "x", -30, 0.15, "pulse")]}
	# Feitiço do vórtice: a besta empina e abre os chifres para a Disformidade.
	shoot = {"frames": 30, "loop": False, "keys": [("body", "rot", "x", -10, 0.0, "pulse"), ("head", "rot", "x", -18, 0.0, "pulse")]}
	death = {"frames": 50, "loop": False, "keys": [("body", "rot", "y", 80, 0.0, "ramp"), ("body", "move", "z", 0.4, 0.0, "pulse"),
		("head", "rot", "x", 25, 0.0, "ramp")] + [(b, "rot", "x", 30, 0.0, "ramp") for b, _ in MUTALITH_LEGS]}
	return {"idle": idle, "walk": walk, "attack": attack, "shoot": shoot, "death": death}


CREATURES["ts_mutalith"] = dict(_legion_src("ts_mutalith"), civ="chaos", tris=7000, length=10.0, move_scale=2.0, blend=0.07,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.55, 0.4), (0.5, 0.3, 0.55)),
		("head", "body", (0.5, 0.18, 0.45), (0.5, 0.0, 0.4))]
		+ [(n, p, h, t) for n, p, h, t, _, _ in _MT],
	parts=[((0.25, 0.0, 0.3), (0.75, 0.14, 0.7), "head")] + [(a, b, n) for n, _, _, _, a, b in _MT],
	anims=_mutalith_anims())


# Foetid Bloat-drone (Death Guard): máquina-demônio inchada que flutua sob
# dois rotores (giram sempre) e cospe o lança-pragas.
def _drone_anims():
	anims = _hover_anims(lean=7, bob=0.25)
	spin = [("rotor_R", "rot", "z", 360, 0.0, "ramp"), ("rotor_L", "rot", "z", -360, 0.0, "ramp")]
	for k in ("idle", "walk", "attack"):
		anims[k]["keys"] = anims[k]["keys"] + spin
	anims["idle"]["frames"] = anims["walk"]["frames"] = 24
	anims["attack"]["frames"] = 24
	return anims


CREATURES["dg_bloat_drone"] = dict(_legion_src("dg_bloat_drone"), civ="chaos", tris=5000, height=6.0, lift=3.0,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.3), (0.5, 0.5, 0.7)),
		("rotor_R", "body", (0.2, 0.5, 0.92), (0.2, 0.5, 1.0)), ("rotor_L", "body", (0.8, 0.5, 0.92), (0.8, 0.5, 1.0))],
	parts=[((0.0, 0.0, 0.88), (0.38, 1.0, 1.0), "rotor_R"), ((0.62, 0.0, 0.88), (1.0, 1.0, 1.0), "rotor_L")],
	anims=_drone_anims())


# Plagueburst Crawler (Death Guard): tanque de esteiras com o morteiro de
# praga em cima; anda sacudindo e dá o coice do morteiro.
def _crawler_anims():
	idle = {"frames": 90, "loop": True, "keys": [("body", "move", "z", 0.03, 0.0, "sin")]}
	walk = {"frames": 24, "loop": True, "keys": [("body", "move", "z", 0.06, 0.0, "sin2"), ("body", "rot", "x", 1.2, 0.0, "sin"),
		("body", "rot", "y", 0.8, 0.25, "sin")]}
	attack = {"frames": 24, "loop": False, "keys": [("mortar", "move", "y", 0.6, 0.0, "pulse"), ("mortar", "rot", "x", 6, 0.0, "pulse"),
		("body", "rot", "x", -2, 0.05, "pulse")]}
	death = {"frames": 40, "loop": False, "keys": [("body", "move", "z", -1.2, 0.0, "ramp"), ("body", "rot", "y", 10, 0.0, "ramp"),
		("mortar", "rot", "x", 25, 0.0, "ramp")]}
	return {"idle": idle, "walk": walk, "attack": attack, "death": death}


CREATURES["dg_crawler"] = dict(_legion_src("dg_crawler"), civ="chaos", tris=7000, length=12.0,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.2), (0.5, 0.5, 0.6)),
		("mortar", "body", (0.5, 0.55, 0.62), (0.5, 0.2, 0.95))],
	parts=[((0.3, 0.0, 0.62), (0.7, 0.62, 1.0), "mortar")],
	anims=_crawler_anims())


# Veículos antigravitacionais dos Dark Eldar (2026-12-22): Raider (transporte
# com a tripulação a bordo), Ravager (plataforma de lanças escuras) e a nave
# Raven. Flutuam (lift), inclinam ao andar; frente em -Y como os outros.
def _skiff(piece, length, lift, lean, bob, tris):
	return dict(_legion_src(piece), civ="dark_eldar", length=length, lift=lift, tris=tris,
		bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.3), (0.5, 0.5, 0.7))],
		parts=[], anims=_hover_anims(lean=lean, bob=bob))


CREATURES["de_raider"] = _skiff("de_raider", 14.0, 2.5, 5, 0.2, 7000)
CREATURES["de_ravager"] = _skiff("de_ravager", 14.0, 2.5, 5, 0.2, 7000)
CREATURES["de_raven"] = _skiff("de_raven", 15.0, 9.0, 10, 0.4, 6000)


# Talos (modelado em tools/models/drukhari_engines.py, com a textura de
# paleta .png em vez do .jpg dos kits).
def _engine_src(piece):
	return dict(src="dl_legion/%s/%s.obj" % (piece, piece), tex_file="dl_legion/%s/%s_basecolor.png" % (piece, piece))


# Reaver Jetbike (jetbike.glb, com o piloto): voa baixo, deita para a frente
# na corrida e passa rasgando com as lâminas (avança e balança de lado).
# Escala: o piloto sentado (~0,85 da altura do GLB) no tamanho de um Eldar.
def _reaver_anims():
	anims = _hover_anims(lean=12, bob=0.08)
	anims["walk"]["frames"] = 24
	anims["walk"]["keys"] = anims["walk"]["keys"] + [("body", "rot", "y", 4, 0.0, "sin")]
	anims["attack"] = {"frames": 20, "loop": False, "keys": [("body", "move", "y", -0.8, 0.0, "pulse"), ("body", "rot", "y", 22, 0.1, "pulse"),
		("body", "rot", "x", -8, 0.0, "pulse")]}
	anims["shoot"] = {"frames": 20, "loop": False, "keys": [("body", "move", "y", 0.15, 0.0, "pulse"), ("body", "rot", "x", 3, 0.0, "pulse")]}
	return anims


CREATURES["de_reaver"] = dict(_legion_src("de_reaver"), civ="dark_eldar", length=6.7, lift=0.8, tris=6000,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.3), (0.5, 0.5, 0.7))],
	parts=[], anims=_reaver_anims())


# Seeker de Slaanesh (Emperor's Children, seekers.glb): a montaria esguia de
# língua comprida corre nas quatro patas com a Daemonette em cima, que golpeia
# com as garras. Caixa: patas da frente em y 0..0,33, as de trás em 0,55..1,
# todas abaixo de z 0,42; cabeça baixa na frente; a cavaleira acima de 0,62.
SEEKER_LEGS = [("leg_FR", 0.0), ("leg_BL", 0.0), ("leg_FL", 0.5), ("leg_BR", 0.5)]
_SK = []
for side, x0, x1, xh in (("R", 0.0, 0.5, 0.3), ("L", 0.5, 1.0, 0.7)):
	for row, y0, y1, yc in (("F", 0.0, 0.33, 0.2), ("B", 0.55, 1.0, 0.72)):
		_SK.append(("leg_%s%s" % (row, side), "body", (xh, yc, 0.45), (xh, yc, 0.0), (x0, y0, 0.0), (x1, y1, 0.42)))


def _seeker_anims():
	walk = _xgait(SEEKER_LEGS, 30, 0.35, 18, bob=0.15, extra=[("head", "rot", "x", 6, 0.1, "sin2"), ("rider", "rot", "x", 5, 0.6, "sin2"),
		("tail", "rot", "z", 14, 0.0, "sin")])
	idle = {"frames": 80, "loop": True, "keys": [("body", "move", "z", 0.04, 0.0, "sin"), ("head", "rot", "z", 10, 0.0, "sin"),
		("tail", "rot", "z", 12, 0.3, "sin"), ("rider", "rot", "z", 5, 0.5, "sin")]}
	attack = {"frames": 22, "loop": False, "keys": [("head", "rot", "x", -20, 0.0, "pulse"), ("body", "move", "y", -0.5, 0.0, "pulse"),
		("rider", "rot", "x", -15, 0.1, "pulse"), ("rider", "rot", "z", 20, 0.15, "pulse")]}
	death = {"frames": 45, "loop": False, "keys": [("body", "rot", "y", 80, 0.0, "ramp"), ("body", "move", "z", 0.4, 0.0, "pulse"),
		("rider", "rot", "y", 30, 0.0, "ramp"), ("head", "rot", "x", 25, 0.0, "ramp")] + [(b, "rot", "x", 25, 0.0, "ramp") for b, _ in SEEKER_LEGS]}
	return {"idle": idle, "walk": walk, "attack": attack, "death": death}


CREATURES["ec_seeker"] = dict(_legion_src("ec_seeker"), civ="chaos", tris=9000, smooth=70, tex_max=2048, height=6.8, move_scale=2.0, blend=0.06,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.6, 0.45), (0.5, 0.3, 0.5)),
		("head", "body", (0.5, 0.22, 0.5), (0.5, 0.0, 0.45)), ("rider", "body", (0.5, 0.5, 0.62), (0.5, 0.5, 1.0)),
		("tail", "body", (0.5, 0.88, 0.45), (0.5, 1.0, 0.3))]
		+ [(n, p, h, t) for n, p, h, t, _, _ in _SK],
	parts=[((0.38, 0.88, 0.2), (0.62, 1.0, 0.7), "tail"), ((0.0, 0.3, 0.62), (1.0, 0.75, 1.0), "rider"),
		((0.2, 0.0, 0.42), (0.8, 0.22, 0.65), "head")] + [(a, b, n) for n, _, _, _, a, b in _SK],
	anims=_seeker_anims())


# Talos: a Máquina de Dor anda pesada nas duas pernas curtas, balança as
# garras de foice e corta com as duas de cima para baixo. Caixa do modelo:
# ombros em x 0,24/0,76 e z 0,72; quadris em x 0,38/0,62 e z 0,4.
TALOS_LEGS = [("leg_R", 0.0), ("leg_L", 0.5)]


def _talos_anims():
	walk = _xgait(TALOS_LEGS, 22, 0.25, 30, bob=0.1, extra=[("arm_R", "rot", "x", 10, 0.5, "sin"), ("arm_L", "rot", "x", 10, 0.0, "sin"),
		("body", "rot", "y", 3, 0.0, "sin")])
	idle = {"frames": 90, "loop": True, "keys": [("body", "move", "z", 0.05, 0.0, "sin"), ("arm_R", "rot", "x", 6, 0.0, "sin"),
		("arm_L", "rot", "x", 6, 0.35, "sin"), ("body", "rot", "z", 4, 0.2, "sin")]}
	attack = {"frames": 24, "loop": False, "keys": [("arm_R", "rot", "x", -55, 0.0, "pulse"), ("arm_L", "rot", "x", -55, 0.12, "pulse"),
		("body", "rot", "x", 10, 0.05, "pulse"), ("body", "move", "y", -0.4, 0.05, "pulse")]}
	# Canhão de estilhaços dos ferrões: o corpo dá o tranco para trás.
	shoot = {"frames": 20, "loop": False, "keys": [("body", "rot", "x", -5, 0.0, "pulse"), ("body", "move", "y", 0.2, 0.0, "pulse")]}
	death = {"frames": 50, "loop": False, "keys": [("body", "rot", "x", 70, 0.0, "ramp"), ("body", "move", "z", -0.6, 0.0, "ramp"),
		("arm_R", "rot", "y", -30, 0.0, "ramp"), ("arm_L", "rot", "y", 30, 0.0, "ramp"), ("leg_R", "rot", "x", -40, 0.0, "ramp"),
		("leg_L", "rot", "x", -25, 0.0, "ramp")]}
	return {"idle": idle, "walk": walk, "attack": attack, "shoot": shoot, "death": death}


CREATURES["de_talos"] = dict(_engine_src("de_talos"), civ="dark_eldar", height=8.0, move_scale=3.2, blend=0.06, tris=4000,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.6, 0.4), (0.5, 0.6, 0.75)),
		("arm_R", "body", (0.24, 0.6, 0.72), (0.1, 0.2, 0.3)), ("arm_L", "body", (0.76, 0.6, 0.72), (0.9, 0.2, 0.3)),
		("leg_R", "body", (0.38, 0.65, 0.4), (0.34, 0.65, 0.0)), ("leg_L", "body", (0.62, 0.65, 0.4), (0.66, 0.65, 0.0))],
	parts=[((0.0, 0.0, 0.0), (0.26, 1.0, 1.0), "arm_R"), ((0.74, 0.0, 0.0), (1.0, 1.0, 1.0), "arm_L"),
		((0.26, 0.0, 0.0), (0.5, 1.0, 0.3), "leg_R"), ((0.5, 0.0, 0.0), (0.74, 1.0, 0.3), "leg_L")],
	anims=_talos_anims())


# Triarch Stalker dos Necrons ("necron tripod.glb"): andador de duas pernas
# bifurcadas com o canhão de calor e o piloto no alto. Caixa: as pernas abaixo
# de z 0,55 (quadris em x 0,25/0,75); o canhão e os cabos acima de 0,72.
STALKER_LEGS = [("leg_R", 0.0), ("leg_L", 0.5)]


def _stalker_anims():
	walk = _xgait(STALKER_LEGS, 18, 0.45, 32, bob=0.15, extra=[("gun", "rot", "z", 4, 0.0, "sin"), ("body", "rot", "y", 3, 0.0, "sin")])
	idle = {"frames": 100, "loop": True, "keys": [("body", "move", "z", 0.06, 0.0, "sin"), ("gun", "rot", "z", 14, 0.0, "sin"),
		("gun", "rot", "x", 3, 0.3, "sin")]}
	# Raio térmico: o canhão dá o coice e o corpo afunda um pouco nas pernas.
	shoot = {"frames": 24, "loop": False, "keys": [("gun", "move", "y", 0.5, 0.0, "pulse"), ("gun", "rot", "x", -5, 0.0, "pulse"),
		("body", "move", "z", -0.15, 0.05, "pulse")]}
	death = {"frames": 50, "loop": False, "keys": [("body", "move", "z", -2.5, 0.0, "ramp"), ("body", "rot", "y", 25, 0.0, "ramp"),
		("leg_R", "rot", "y", -35, 0.0, "ramp"), ("leg_L", "rot", "y", 35, 0.0, "ramp"), ("gun", "rot", "x", 30, 0.0, "ramp")]}
	return {"idle": idle, "walk": walk, "attack": shoot, "shoot": shoot, "death": death}


CREATURES["nc_triarch_stalker"] = dict(_legion_src("nc_triarch_stalker"), civ="necron", tris=7000, height=11.0, move_scale=3.0, blend=0.05,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.58), (0.5, 0.5, 0.75)),
		("gun", "body", (0.5, 0.5, 0.78), (0.5, 0.0, 0.85)),
		("leg_R", "body", (0.25, 0.5, 0.56), (0.1, 0.5, 0.0)), ("leg_L", "body", (0.75, 0.5, 0.56), (0.9, 0.5, 0.0))],
	parts=[((0.0, 0.0, 0.72), (1.0, 1.0, 1.0), "gun"), ((0.0, 0.0, 0.0), (0.5, 1.0, 0.55), "leg_R"),
		((0.5, 0.0, 0.0), (1.0, 1.0, 0.55), "leg_L")],
	anims=_stalker_anims())


# Lote de 2026-12-23 (peças de tools/models/legion_kits.py com o AO da malha
# inteira na cor, tools/models/kit_ao.py).
# Tanques de esteiras das Sororitas: Immolator (torre de lança-chamas gêmeos
# com o pináculo gótico) e Exorcist (o órgão de mísseis). Andam sacudindo; a
# arma dá o coice.
def _gun_tank_anims(gun, kick=0.5, tilt=5):
	idle = {"frames": 90, "loop": True, "keys": [("body", "move", "z", 0.03, 0.0, "sin"), (gun, "rot", "z", 5, 0.0, "sin")]}
	walk = {"frames": 24, "loop": True, "keys": [("body", "move", "z", 0.06, 0.0, "sin2"), ("body", "rot", "x", 1.2, 0.0, "sin"),
		("body", "rot", "y", 0.8, 0.25, "sin")]}
	attack = {"frames": 24, "loop": False, "keys": [(gun, "move", "y", kick, 0.0, "pulse"), (gun, "rot", "x", tilt, 0.0, "pulse"),
		("body", "rot", "x", -1.5, 0.05, "pulse")]}
	death = {"frames": 40, "loop": False, "keys": [("body", "rot", "y", 12, 0.0, "ramp"), ("body", "move", "z", -0.4, 0.0, "ramp"),
		(gun, "rot", "x", 20, 0.0, "ramp")]}
	return {"idle": idle, "walk": walk, "attack": attack, "death": death}


CREATURES["sor_immolator"] = dict(_legion_src("sor_immolator"), civ="sororitas", tris=7000, smooth=45, tex_max=2048, length=10.5,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.2), (0.5, 0.5, 0.6)),
		("turret", "body", (0.5, 0.5, 0.62), (0.5, 0.1, 0.85))],
	parts=[((0.22, 0.0, 0.62), (0.78, 0.75, 1.0), "turret")],
	anims=_gun_tank_anims("turret"))
CREATURES["sor_exorcist"] = dict(_legion_src("sor_exorcist"), civ="sororitas", tris=7000, smooth=45, tex_max=2048, length=11.0,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.2), (0.5, 0.5, 0.6)),
		("organ", "body", (0.5, 0.5, 0.6), (0.5, 0.5, 1.0))],
	parts=[((0.2, 0.15, 0.6), (0.8, 0.85, 1.0), "organ")],
	anims=_gun_tank_anims("organ", kick=-0.3, tilt=-4))
# Raider e Reaver novos (raider.glb com o mastro e a vela; jetbike_darkeldar.glb)
# e o Hellion na prancha de voo (alien_warrior(1).glb): flutuam baixo; o
# Hellion se inclina e golpeia com a glaive de lado, como o Reaver.
CREATURES["de_raider"] = dict(_skiff("de_raider", 13.0, 2.5, 5, 0.2, 7000), smooth=50, tex_max=2048)
CREATURES["de_reaver"] = dict(CREATURES["de_reaver"], smooth=50)
CREATURES["de_hellion"] = dict(_legion_src("de_hellion"), civ="dark_eldar", height=4.6, lift=1.0, tris=6000, smooth=50,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.3), (0.5, 0.5, 0.7))],
	parts=[], anims=_reaver_anims())
# Tiger Shark dos T'au (tau_heavy_starship.glb): bombardeiro pesado, voa alto.
CREATURES["tau_tiger_shark"] = dict(_skiff("tau_tiger_shark", 16.0, 9.0, 8, 0.4, 7000), civ="tau", smooth=50, tex_max=2048)
# Riptide XV104 (tau_av104.glb): traje gigante de braços baixos, canhão de
# íons no braço direito e o escudo no esquerdo; anda pesado nas duas pernas
# (as do Talos). Caixa: braços fora de x 0,22..0,78; pernas abaixo de z 0,42.
CREATURES["tau_riptide"] = dict(_legion_src("tau_riptide"), civ="tau", height=9.5, move_scale=3.4, blend=0.06, tris=8000, smooth=45,
	tex_max=2048,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.42), (0.5, 0.5, 0.75)),
		("arm_R", "body", (0.2, 0.5, 0.75), (0.08, 0.3, 0.3)), ("arm_L", "body", (0.8, 0.5, 0.75), (0.92, 0.3, 0.3)),
		("leg_R", "body", (0.36, 0.5, 0.42), (0.32, 0.5, 0.0)), ("leg_L", "body", (0.64, 0.5, 0.42), (0.68, 0.5, 0.0))],
	parts=[((0.0, 0.0, 0.0), (0.22, 1.0, 0.82), "arm_R"), ((0.78, 0.0, 0.0), (1.0, 1.0, 0.82), "arm_L"),
		((0.22, 0.0, 0.0), (0.5, 1.0, 0.42), "leg_R"), ((0.5, 0.0, 0.0), (0.78, 1.0, 0.42), "leg_L")],
	anims=_talos_anims())


# Adeptus Mechanicus, segundo lote (2026-12-23, GLBs triverse.ai do usuário):
# Leman Russ da forja (torre e canhão: caixa x 0,25..0,75 acima do casco em
# z 0,53), Hell Stalker (transporte com a lâmina de trator; a torreta pequena
# no alto) e o Cathedral Tank (a catedral sobre esteiras: os pináculos do alto
# dão o coice). Andador do Omnissiah: duas pernas abaixo de z 0,47 e o canhão
# no braço direito (x < 0,27). Aetos: a nave de ataque, voa alto.
CREATURES["am_leman_russ"] = dict(_legion_src("am_leman_russ"), civ="mechanicus", tris=7000, smooth=45, tex_max=2048, length=9.5,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.2), (0.5, 0.5, 0.5)),
		("turret", "body", (0.5, 0.6, 0.55), (0.5, 0.0, 0.62))],
	parts=[((0.25, 0.0, 0.53), (0.75, 0.86, 1.0), "turret")],
	anims=_gun_tank_anims("turret", kick=0.6, tilt=5))
CREATURES["am_hell_stalker"] = dict(_legion_src("am_hell_stalker"), civ="mechanicus", tris=7000, smooth=45, tex_max=2048, length=10.0,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.2), (0.5, 0.5, 0.6)),
		("turret", "body", (0.5, 0.42, 0.7), (0.5, 0.25, 0.78))],
	parts=[((0.36, 0.25, 0.68), (0.64, 0.56, 1.0), "turret")],
	anims=_gun_tank_anims("turret", kick=0.3, tilt=4))
CREATURES["am_cathedral_tank"] = dict(_legion_src("am_cathedral_tank"), civ="mechanicus", tris=9000, smooth=45, tex_max=2048, length=13.0,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.2), (0.5, 0.5, 0.6)),
		("spire", "body", (0.5, 0.5, 0.72), (0.5, 0.5, 1.0))],
	parts=[((0.3, 0.15, 0.74), (0.7, 0.85, 1.0), "spire")],
	anims=_gun_tank_anims("spire", kick=-0.15, tilt=-2))
CREATURES["am_omnissiah"] = dict(_legion_src("am_omnissiah"), civ="mechanicus", tris=7000, smooth=45, tex_max=2048, height=6.0,
	move_scale=1.8, blend=0.05,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.48), (0.5, 0.5, 0.8)),
		("gun", "body", (0.24, 0.5, 0.6), (0.1, 0.0, 0.6)),
		("leg_R", "body", (0.32, 0.5, 0.47), (0.2, 0.5, 0.0)), ("leg_L", "body", (0.68, 0.5, 0.47), (0.8, 0.5, 0.0))],
	parts=[((0.0, 0.0, 0.47), (0.27, 0.62, 0.72), "gun"), ((0.0, 0.0, 0.0), (0.5, 1.0, 0.46), "leg_R"),
		((0.5, 0.0, 0.0), (1.0, 1.0, 0.46), "leg_L")],
	anims=_stalker_anims())
CREATURES["am_aetos"] = dict(_skiff("am_aetos", 10.0, 7.0, 9, 0.4, 6000), civ="mechanicus", smooth=50, tex_max=2048)


# Super unidades de 2026-12-24 (GLBs triverse.ai do usuário, peças de
# tools/models/legion_kits.py). Stompa dos Orks: o gigante de sucata anda
# gingando nas pernas curtas sob a saia de chapas; o braço direito (x < 0,2) é
# a metralhadora gigante (supa-gatler) e o esquerdo a garra.
STOMPA_LEGS = [("leg_R", 0.0), ("leg_L", 0.5)]


def _stompa_anims():
	walk = _xgait(STOMPA_LEGS, 14, 0.35, 40, bob=0.18, extra=[("body", "rot", "y", 4, 0.0, "sin"), ("gun", "rot", "x", 5, 0.0, "sin"),
		("claw", "rot", "x", -5, 0.0, "sin")])
	idle = {"frames": 110, "loop": True, "keys": [("body", "move", "z", 0.06, 0.0, "sin"), ("gun", "rot", "z", 8, 0.0, "sin"),
		("claw", "rot", "x", 6, 0.4, "sin"), ("body", "rot", "z", 3, 0.2, "sin")]}
	# Rajada da supa-gatler: o braço treme com o coice e o corpo afunda.
	shoot = {"frames": 24, "loop": False, "keys": [("gun", "move", "y", 0.45, 0.0, "pulse"), ("gun", "rot", "x", -6, 0.0, "pulse"),
		("body", "move", "z", -0.12, 0.05, "pulse"), ("body", "rot", "z", -3, 0.0, "pulse")]}
	# Garrada: o braço esquerdo desce em arco e o tronco gira junto.
	melee = {"frames": 30, "loop": False, "keys": [("claw", "rot", "x", -55, 0.0, "pulse"), ("body", "rot", "z", 10, 0.0, "pulse"),
		("body", "move", "y", -0.3, 0.05, "pulse")]}
	death = {"frames": 60, "loop": False, "keys": [("body", "move", "z", -3.0, 0.0, "ramp"), ("body", "rot", "y", 22, 0.0, "ramp"),
		("body", "rot", "x", 12, 0.0, "ramp"), ("gun", "rot", "x", 35, 0.0, "ramp"), ("claw", "rot", "x", 25, 0.0, "ramp")]}
	return {"idle": idle, "walk": walk, "attack": shoot, "shoot": shoot, "melee": melee, "death": death}


CREATURES["ork_stompa"] = dict(_legion_src("ork_stompa"), civ="orks", tris=9000, smooth=45, tex_max=2048, height=13.0, move_scale=3.2, blend=0.05,
	faces=True,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.12), (0.5, 0.5, 0.7)),
		("gun", "body", (0.2, 0.5, 0.62), (0.08, 0.0, 0.5)), ("claw", "body", (0.8, 0.5, 0.62), (0.92, 0.0, 0.5)),
		("leg_R", "body", (0.35, 0.5, 0.12), (0.35, 0.5, 0.0)), ("leg_L", "body", (0.65, 0.5, 0.12), (0.65, 0.5, 0.0))],
	parts=[((0.0, 0.0, 0.2), (0.2, 1.0, 0.7), "gun"), ((0.8, 0.0, 0.2), (1.0, 1.0, 0.7), "claw"),
		((0.1, 0.0, 0.0), (0.5, 1.0, 0.09), "leg_R"), ((0.5, 0.0, 0.0), (0.9, 1.0, 0.09), "leg_L")],
	anims=_stompa_anims())
# Baneblade da Guarda: o tanque superpesado (torre principal com o canhão
# Baneblade no meio do casco, z acima de 0,66; y até 0,62 pega o cano).
CREATURES["ig_baneblade"] = dict(_legion_src("ig_baneblade"), civ="imperial", tris=9000, smooth=45, tex_max=2048, length=15.0, faces=True,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.2), (0.5, 0.5, 0.6)),
		("turret", "body", (0.5, 0.48, 0.68), (0.5, 0.0, 0.76))],
	parts=[((0.34, 0.0, 0.66), (0.66, 0.62, 1.0), "turret")],
	anims=_gun_tank_anims("turret", kick=0.8, tilt=4))
# Necrons: a Doomsday Ark (o modelo vem curto e alto: esticado 2x no
# comprimento, pedido do usuário; a ponta em -Z do arquivo é a proa, gira
# 180 graus) e a Annihilation Barge (o crescente com a torre tesla). Voam baixo.
CREATURES["nc_doomsday_ark"] = dict(_legion_src("nc_doomsday_ark"), civ="necron", tris=8000, smooth=50, tex_max=2048, length=17.0, lift=1.4,
	faces=True, matrix=Matrix.Scale(2.0, 4, (0.0, 1.0, 0.0)),
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.3), (0.5, 0.5, 0.7))],
	parts=[], anims=_hover_anims(lean=3, bob=0.15))
CREATURES["nc_annihilation_barge"] = dict(_legion_src("nc_annihilation_barge"), civ="necron", tris=7000, smooth=50, tex_max=2048, length=9.0,
	lift=1.2, faces=True,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.3), (0.5, 0.5, 0.7))],
	parts=[], anims=_hover_anims(lean=5, bob=0.15))


# Feras dos mapas (gaia/w40k/fauna; 2026-12-24). Enslaver: o parasita
# psíquico flutua com os tentáculos pendurados (abaixo de z 0,55) balançando.
def _float_beast_anims(tent, wings=None, flap=0):
	sway = [(t, "rot", "x", 9, i * 0.2, "sin") for i, t in enumerate(tent)] + [(t, "rot", "y", 5, 0.3 + i * 0.2, "sin") for i, t in enumerate(tent)]
	flaps = [(wings[0], "rot", "y", -flap, 0.0, "sin"), (wings[1], "rot", "y", flap, 0.0, "sin")] if wings else []
	idle = {"frames": 40 if wings else 90, "loop": True, "keys": [("body", "move", "z", 0.25, 0.0, "sin"), ("body", "rot", "z", 4, 0.25, "sin")] + sway + flaps}
	walk = {"frames": 30 if wings else 50, "loop": True, "keys": [("body", "move", "z", 0.15, 0.0, "sin2"), ("body", "rot", "x", -8, 0.0, "const")]
		+ sway + flaps}
	# Golpe psíquico: o corpo se ergue e lança para a frente; os tentáculos abrem.
	attack = {"frames": 26, "loop": False, "keys": [("body", "move", "y", -0.4, 0.0, "pulse"), ("body", "rot", "x", 14, 0.0, "pulse")]
		+ [(t, "rot", "x", -30, 0.0, "pulse") for t in tent] + flaps}
	death = {"frames": 44, "loop": False, "keys": [("body", "move", "z", -2.2, 0.0, "ramp"), ("body", "rot", "y", 60, 0.0, "ramp"),
		("body", "rot", "x", 30, 0.0, "ramp")] + [(t, "rot", "x", 35, 0.0, "ramp") for t in tent]}
	return {"idle": idle, "walk": walk, "attack": attack, "death": death}


CREATURES["fauna_enslaver"] = dict(_legion_src("fauna_enslaver"), civ="gaia", tris=6000, smooth=60, tex_max=1024, height=7.0, lift=1.5,
	move_scale=2.0, blend=0.08,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.6), (0.5, 0.5, 0.95)),
		("arm_R", "body", (0.3, 0.5, 0.68), (0.0, 0.5, 0.45)), ("arm_L", "body", (0.7, 0.5, 0.68), (1.0, 0.5, 0.45)),
		("tent", "body", (0.5, 0.5, 0.58), (0.5, 0.5, 0.0))],
	parts=[((0.0, 0.0, 0.3), (0.3, 1.0, 0.75), "arm_R"), ((0.7, 0.0, 0.3), (1.0, 1.0, 0.75), "arm_L"),
		((0.0, 0.0, 0.0), (1.0, 1.0, 0.56), "tent")],
	anims=_float_beast_anims(["tent", "arm_R", "arm_L"]))
# Psychneuein: o inseto psíquico que voa (asas acima de z 0,62 nos lados).
CREATURES["fauna_psychneuein"] = dict(_legion_src("fauna_psychneuein"), civ="gaia", tris=6000, smooth=60, tex_max=1024, height=4.5, lift=3.0,
	move_scale=2.0, blend=0.06,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.45), (0.5, 0.2, 0.6)),
		("wing_R", "body", (0.4, 0.4, 0.68), (0.0, 0.5, 1.0)), ("wing_L", "body", (0.6, 0.4, 0.68), (1.0, 0.5, 1.0)),
		("claws", "body", (0.5, 0.3, 0.5), (0.5, 0.3, 0.0))],
	parts=[((0.0, 0.0, 0.66), (0.42, 1.0, 1.0), "wing_R"), ((0.58, 0.0, 0.66), (1.0, 1.0, 1.0), "wing_L"),
		((0.0, 0.0, 0.0), (1.0, 0.75, 0.42), "claws")],
	anims=_float_beast_anims(["claws"], wings=("wing_R", "wing_L"), flap=28))
# Grox: o gado-lagarto das colônias, quatro patas pesadas (frente em y 0,3..0,46,
# trás em 0,76..0,9, abaixo de z 0,3); o sapo-latidor, o mesmo passo, agachado.
GROX_LEGS = [("arm_R", 0.0), ("leg_L", 0.0), ("arm_L", 0.5), ("leg_R", 0.5)]


def _grox_anims(swing=16, lift=0.25, frames=34, bob=0.06):
	walk = _xgait(GROX_LEGS, swing, lift, frames, bob=bob, extra=[("head", "rot", "x", 4, 0.1, "sin2"), ("body", "rot", "y", 2, 0.0, "sin")])
	idle = {"frames": 110, "loop": True, "keys": [("body", "move", "z", 0.03, 0.0, "sin"), ("head", "rot", "z", 10, 0.0, "sin"),
		("head", "rot", "x", 6, 0.3, "sin")]}
	attack = {"frames": 24, "loop": False, "keys": [("head", "rot", "x", -18, 0.0, "pulse"), ("body", "move", "y", -0.4, 0.0, "pulse"),
		("arm_R", "rot", "x", -20, 0.0, "pulse"), ("arm_L", "rot", "x", -20, 0.05, "pulse")]}
	death = {"frames": 44, "loop": False, "keys": [("body", "rot", "y", 80, 0.0, "ramp"), ("body", "move", "z", 0.3, 0.0, "pulse"),
		("head", "rot", "x", 20, 0.0, "ramp")]}
	return {"idle": idle, "walk": walk, "attack": attack, "death": death}


def _quad(piece, length, front, back, belly, head_z, swing=16, lift=0.25, frames=34, bob=0.06):
	f0, f1 = front
	b0, b1 = back
	fm, bm = (f0 + f1) / 2, (b0 + b1) / 2
	return dict(_legion_src(piece), civ="gaia", tris=6000, smooth=60, tex_max=1024, length=length, move_scale=length / 4.0, blend=0.07,
		bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.6, belly + 0.1), (0.5, 0.3, belly + 0.25)),
			("head", "body", (0.5, f0, head_z), (0.5, 0.0, head_z)),
			("arm_R", "body", (0.25, fm, belly + 0.05), (0.25, fm, 0.0)), ("arm_L", "body", (0.75, fm, belly + 0.05), (0.75, fm, 0.0)),
			("leg_R", "body", (0.25, bm, belly + 0.05), (0.25, bm, 0.0)), ("leg_L", "body", (0.75, bm, belly + 0.05), (0.75, bm, 0.0))],
		parts=[((0.0, 0.0, belly * 0.5), (1.0, f0 - 0.02, 1.0), "head"),
			((0.0, f0 - 0.04, 0.0), (0.38, f1 + 0.04, belly), "arm_R"), ((0.62, f0 - 0.04, 0.0), (1.0, f1 + 0.04, belly), "arm_L"),
			((0.0, b0 - 0.04, 0.0), (0.38, b1 + 0.04, belly), "leg_R"), ((0.62, b0 - 0.04, 0.0), (1.0, b1 + 0.04, belly), "leg_L")],
		anims=_grox_anims(swing, lift, frames, bob))


CREATURES["fauna_grox"] = _quad("fauna_grox", 7.0, (0.3, 0.46), (0.76, 0.92), 0.28, 0.45)
CREATURES["fauna_barking_toad"] = _quad("fauna_barking_toad", 3.6, (0.22, 0.42), (0.62, 0.95), 0.3, 0.5, swing=12, lift=0.12, frames=28, bob=0.08)


# Lote de 2026-12-25 (GLBs triverse.ai do usuário). Moto dos Space Marines:
# esticada no comprimento (pedido do usuário) só entre as rodas, que ficam
# redondas e giram; anda sacudindo e o bolter gêmeo dá o coice no guidão.
# Rodas: frente (y 0) e trás, abaixo de z 0,55, no miolo da largura.
def _bike_anims(wheels=("wheel_F", "wheel_B")):
	spin = [(w, "rot", "x", 360, 0.0, "ramp") for w in wheels]
	idle = {"frames": 60, "loop": True, "keys": [("body", "move", "z", 0.02, 0.0, "sin"), ("body", "rot", "y", 0.8, 0.0, "sin")]}
	walk = {"frames": 16, "loop": True, "keys": [("body", "move", "z", 0.04, 0.0, "sin2"), ("body", "rot", "x", 1.0, 0.0, "sin"),
		("body", "rot", "y", 1.5, 0.25, "sin")] + spin}
	attack = {"frames": 16, "loop": False, "keys": [("body", "move", "y", 0.15, 0.0, "pulse"), ("body", "rot", "x", 1.5, 0.0, "pulse")]}
	death = {"frames": 36, "loop": False, "keys": [("body", "rot", "y", 85, 0.0, "ramp"), ("body", "move", "z", 0.25, 0.0, "pulse"),
		("body", "move", "x", 0.6, 0.0, "ramp")]}
	return {"idle": idle, "walk": walk, "attack": attack, "death": death}


_BIKE_STRETCH = (1.4, 0.33)
_BW = 0.34 / _BIKE_STRETCH[0]  # comprimento da roda, fração da moto esticada
CREATURES["sm_bike"] = dict(_legion_src("sm_bike"), civ="marines", tris=7000, smooth=45, tex_max=2048, length=8.5, faces=True,
	stretch=_BIKE_STRETCH, move_scale=1.4,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.3), (0.5, 0.5, 0.7)),
		("wheel_F", "body", (0.5, _BW / 2, 0.27), (0.62, _BW / 2, 0.27)), ("wheel_B", "body", (0.5, 1 - _BW / 2, 0.27), (0.62, 1 - _BW / 2, 0.27)),
		# ponto do piloto (attachpoint "rider") no banco, atrás da carenagem
		("prop_rider", "body", (0.5, 0.72, 0.62), (0.5, 0.72, 0.62))],
	parts=[((0.28, 0.0, 0.0), (0.72, _BW, 0.55), "wheel_F"), ((0.28, 1 - _BW, 0.0), (0.72, 1.0, 0.55), "wheel_B")],
	anims=_bike_anims())
# Jetbike dos Eldar: voa baixo e deita na corrida, como a Reaver dos Dark Eldar.
CREATURES["el_jetbike"] = dict(_legion_src("el_jetbike"), civ="eldar", length=7.0, lift=1.0, tris=6000, smooth=50, tex_max=2048, faces=True,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.3), (0.5, 0.5, 0.7)),
		("prop_rider", "body", (0.5, 0.64, 0.56), (0.5, 0.64, 0.56))],
	parts=[], anims=_reaver_anims())
# Deff Dread dos Orks: andador blindado e pesado, todo rígido (cada peça
# inteira num osso, sem mistura de pesos: nada entorta). Mecânico como a
# Sentinela: coxa, canela e pé por cinemática inversa, o pé de apoio cravado
# no chão enquanto o corpo passa por cima, o outro sobe pouco e desce de
# chapa; cada pisada é um baque (o corpo afunda de uma vez e volta devagar,
# os braços sacodem). Os braços giram nos eixos dos ombros: para atirar, o
# braço-arma direito (a big shoota) vira para a frente, para o inimigo, e
# treme no coice; no corpo a corpo os dois braços recuam e batem, a garra
# esquerda depois. Caixa (frações): pés abaixo de z 0,09, canelas até 0,245,
# coxas até 0,40 (x 0,29..0,45 e 0,55..0,71); quadris em z 0,40, joelhos em
# 0,245, tornozelos em 0,09; ombros em x 0,22/0,78, z 0,7.
DD_FRAMES = 48
DD_STRIDE = 1.5      # quanto o pé de apoio corre para trás (m)
DD_DUTY = 0.62
DD_LIFT = 0.35
DD_CROUCH = -0.12    # o corpo um pouco abaixado: os joelhos dobram


def _dd_leg(D, side, H, body, ankle_target, foot_pitch):
	"""Coxa e canela no plano y-z, joelho para a frente (-Y)."""
	hip_r, knee_r, ankle_r = H["thigh_" + side], H["shin_" + side], H["foot_" + side]
	l1, l2 = (knee_r - hip_r).length, (ankle_r - knee_r).length
	hip = body @ hip_r
	a = Vector((0, ankle_target.y - hip.y, ankle_target.z - hip.z))
	dist = min(max(a.length, abs(l1 - l2) + 1e-3), l1 + l2 - 1e-3)
	base = math.atan2(a.z, a.y)
	off = math.acos((l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist))
	cands = [Vector((hip.x, hip.y + l1 * math.cos(base + sg * off), hip.z + l1 * math.sin(base + sg * off))) for sg in (1, -1)]
	knee = min(cands, key=lambda k: k.y)
	ankle = Vector((hip.x, hip.y + dist * math.cos(base), hip.z + dist * math.sin(base)))
	t1 = _ang(knee - hip) - _ang(knee_r - hip_r)
	t2 = _ang(ankle - knee) - _ang(ankle_r - knee_r)
	D["thigh_" + side] = Matrix.Translation(hip) @ _rx(t1, True) @ Matrix.Translation(-hip_r)
	D["shin_" + side] = Matrix.Translation(knee) @ _rx(t2, True) @ Matrix.Translation(-knee_r)
	D["foot_" + side] = Matrix.Translation(ankle) @ _rx(foot_pitch) @ Matrix.Translation(-ankle_r)


def _dd_body(H, bob=0.0, pitch=0.0, roll=0.0, sway=0.0, back=0.0, yaw=0.0):
	R = Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(roll), 4, "Y") @ Matrix.Rotation(math.radians(pitch), 4, "X")
	return Matrix.Translation(Vector((sway, back, bob + DD_CROUCH))) @ _pivot(H["body"], R)


def _dd_arms(D, H, body, yaw_R=0.0, yaw_L=0.0, pitch_R=0.0, pitch_L=0.0, kick_R=0.0, hand_R=0.0, claw=0.0):
	"""Braços rígidos girando nos ombros: yaw (eixo vertical, + = para a
	frente nos dois lados), pitch (eixo de frente, + = para baixo); kick_R
	recua a arma ao longo do cano; claw abre/fecha a garra (antebraço)."""
	for side, yaw, pitch, sg in (("R", yaw_R, pitch_R, 1), ("L", yaw_L, pitch_L, -1)):
		sh = H["arm_" + side]
		R = Matrix.Rotation(math.radians(sg * yaw), 4, "Z") @ Matrix.Rotation(math.radians(-sg * pitch), 4, "Y")
		M = body @ _pivot(sh, R)
		if side == "R" and kick_R:
			M = Matrix.Translation(Vector((kick_R * math.cos(math.radians(yaw)), kick_R * math.sin(math.radians(yaw)), 0))) @ M
		D["arm_" + side] = M
		el = H["hand_" + side]
		Rh = Matrix.Rotation(math.radians(hand_R if side == "R" else -claw), 4, "Z" if side == "R" else "X")
		D["hand_" + side] = M @ _pivot(el, Rh)


def _dd_walk(t, H, T):
	D = {}
	since = min(t % 0.5, (t - 0.5) % 0.5)
	thud = _thud(since)
	body = _dd_body(H, bob=-0.14 * thud, pitch=1.0 * thud, roll=-2.0 * math.sin(2 * math.pi * t), sway=-0.08 * math.sin(2 * math.pi * t),
		yaw=2.0 * math.sin(2 * math.pi * t))
	D["body"] = body
	for side, ph in (("R", 0.0), ("L", 0.5)):
		u = (t + ph) % 1.0
		if u < DD_DUTY:
			y, z, pitch = -DD_STRIDE / 2 + DD_STRIDE * (u / DD_DUTY), 0.0, 0.0
		else:
			w = (u - DD_DUTY) / (1 - DD_DUTY)
			y = DD_STRIDE / 2 - DD_STRIDE * _smooth(w)
			z = DD_LIFT * math.sin(math.pi * w) ** 0.8
			pitch = -8 * math.sin(math.pi * min(1.0, w * 1.15))
		_dd_leg(D, side, H, body, H["foot_" + side] + Vector((0, y, z)), pitch)
	# braços: balanço curto no eixo do ombro ao contrário das pernas, e o
	# tranco de cada pisada (descem e voltam)
	sw = 6 * math.sin(2 * math.pi * t)
	_dd_arms(D, H, body, yaw_R=sw, yaw_L=-sw, pitch_R=3 * thud, pitch_L=3 * thud)
	return D


def _dd_planted(H, body, D):
	for side in ("R", "L"):
		_dd_leg(D, side, H, body, H["foot_" + side].copy(), 0.0)
	return D


def _dd_idle(t, H, T):
	# Motor ligado: o casco vibra pouco, a big shoota procura alvo (gira
	# devagar no ombro) e a garra abre e fecha.
	w = math.sin(2 * math.pi * t)
	body = _dd_body(H, bob=0.012 * math.sin(2 * math.pi * 6 * t), yaw=1.5 * w)
	D = _dd_planted(H, body, {"body": body})
	_dd_arms(D, H, body, yaw_R=8 * math.sin(2 * math.pi * t + 0.6), claw=10 * max(0.0, math.sin(4 * math.pi * t)))
	return D


def _dd_shoot(t, H, T):
	# Big shoota: o braço direito vira para a frente (para o inimigo) e
	# fica; a rajada sacode o braço ao longo do cano e o casco recua.
	burst = shape("burst", t, 0)
	body = _dd_body(H, back=0.05 * burst, pitch=-0.8 * burst)
	D = _dd_planted(H, body, {"body": body})
	_dd_arms(D, H, body, yaw_R=82, pitch_R=-2, kick_R=0.18 * burst, hand_R=4 * burst)
	return D


def _dd_attack(t, H, T):
	# Duas pancadas: a big shoota bate primeiro, a garra logo depois (fecha
	# no fim); o casco gira para o lado de cada golpe e avança no tranco.
	r, l = shape("strike", t, 0.0), shape("strike", t, 0.2)
	body = _dd_body(H, yaw=8 * r - 10 * l, pitch=4 * max(r, l), back=-0.3 * max(r, l), bob=-0.06 * max(0.0, max(r, l)))
	D = _dd_planted(H, body, {"body": body})
	_dd_arms(D, H, body, yaw_R=55 * r, yaw_L=60 * l, pitch_R=20 * r, pitch_L=25 * l, claw=25 * max(0.0, l))
	return D


def _dd_death(t, H, T):
	# Os joelhos cedem, o casco despenca para a frente e os braços caem.
	k = min(1.0, t * 1.2) ** 1.6
	body = _dd_body(H, bob=-1.6 * k, pitch=22 * k, roll=-6 * k, back=-0.4 * k)
	D = _dd_planted(H, body, {"body": body})
	_dd_arms(D, H, body, pitch_R=30 * k, pitch_L=35 * k)
	return D


_DD = []
for _sd, _hx, _x0, _x1, _tx0, _tx1 in (("R", 0.37, 0.2, 0.5, 0.29, 0.45), ("L", 0.63, 0.5, 0.8, 0.55, 0.71)):
	_DD.append((_sd, _hx, _x0, _x1, _tx0, _tx1))
CREATURES["ork_deff_dread"] = dict(_legion_src("ork_deff_dread"), civ="orks", height=7.5, move_scale=2.6, blend=0.0, tris=7000, smooth=45,
	tex_max=2048, faces=True,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.52, 0.42), (0.5, 0.52, 0.8)),
		("arm_R", "body", (0.22, 0.52, 0.7), (0.1, 0.52, 0.68)), ("arm_L", "body", (0.78, 0.52, 0.7), (0.9, 0.52, 0.68)),
		("hand_R", "arm_R", (0.1, 0.52, 0.68), (0.0, 0.45, 0.64)), ("hand_L", "arm_L", (0.9, 0.52, 0.68), (1.0, 0.4, 0.64))]
		+ sum([[("thigh_" + sd, "body", (hx, 0.52, 0.40), (hx, 0.52, 0.245)), ("shin_" + sd, "thigh_" + sd, (hx, 0.52, 0.245), (hx, 0.52, 0.09)),
			("foot_" + sd, "shin_" + sd, (hx, 0.52, 0.09), (hx, 0.2, 0.02))] for sd, hx, _, _, _, _ in _DD], []),
	parts=[((0.0, 0.0, 0.4), (0.1, 1.0, 1.0), "hand_R"), ((0.9, 0.0, 0.4), (1.0, 1.0, 1.0), "hand_L"),
		((0.1, 0.0, 0.4), (0.21, 1.0, 1.0), "arm_R"), ((0.79, 0.0, 0.4), (0.9, 1.0, 1.0), "arm_L")]
		+ sum([[((x0, 0.0, 0.0), (x1, 1.0, 0.09), "foot_" + sd), ((x0, 0.0, 0.09), (x1, 1.0, 0.245), "shin_" + sd),
			((tx0, 0.0, 0.245), (tx1, 1.0, 0.40), "thigh_" + sd)] for sd, _, x0, x1, tx0, tx1 in _DD], []),
	anims={"idle": {"frames": 90, "loop": True, "fn": _dd_idle}, "walk": {"frames": DD_FRAMES, "loop": True, "fn": _dd_walk},
		"shoot": {"frames": 24, "loop": False, "fn": _dd_shoot}, "attack": {"frames": 40, "loop": False, "fn": _dd_attack},
		"death": {"frames": 50, "loop": False, "fn": _dd_death}})


# Super unidades de 2026-12-25 (GLBs triverse.ai do usuário). Andadores
# blindados (Paragon Warsuit das Sororitas, Ta'unar Supremacy dos T'au): como
# o Deff Dread, peças rígidas (blend 0), pernas por cinemática inversa com o
# pé de apoio cravado e um baque a cada pisada; os braços giram nos eixos dos
# ombros, baixados na marcha e virados os dois para a frente, para o inimigo,
# no tiro (coice ao longo dos canos). P: stride/lift/crouch (m), arm_down
# (graus que os braços descem em repouso), thud (afundada da pisada, m).
def _mech_body(H, P, bob=0.0, pitch=0.0, roll=0.0, sway=0.0, back=0.0, yaw=0.0):
	R = Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(roll), 4, "Y") @ Matrix.Rotation(math.radians(pitch), 4, "X")
	return Matrix.Translation(Vector((sway, back, bob + P["crouch"]))) @ _pivot(H["body"], R)


def _mech_arms(D, H, body, yaw=(0.0, 0.0), pitch=(0.0, 0.0), kick=(0.0, 0.0)):
	for side, yw, pt, kk, sg in (("R", yaw[0], pitch[0], kick[0], 1), ("L", yaw[1], pitch[1], kick[1], -1)):
		R = Matrix.Rotation(math.radians(sg * yw), 4, "Z") @ Matrix.Rotation(math.radians(-sg * pt), 4, "Y")
		M = body @ _pivot(H["arm_" + side], R)
		if kk:
			a = math.radians(yw)
			M = Matrix.Translation(Vector((sg * kk * math.cos(a), kk * math.sin(a), 0))) @ M
		D["arm_" + side] = M
		D["hand_" + side] = M


def _mech_anims(P):
	def planted(body, D):
		for side in ("R", "L"):
			_dd_leg(D, side, H_[0], body, H_[0]["foot_" + side].copy(), 0.0)
		return D
	H_ = [None]
	dn = P["arm_down"]

	def walk(t, H, T):
		H_[0] = H
		D = {}
		since = min(t % 0.5, (t - 0.5) % 0.5)
		thud = _thud(since)
		s = math.sin(2 * math.pi * t)
		body = _mech_body(H, P, bob=-P["thud"] * thud, pitch=1.0 * thud, roll=-1.5 * s, sway=-0.06 * P["k"] * s, yaw=1.5 * s)
		D["body"] = body
		for side, ph in (("R", 0.0), ("L", 0.5)):
			u = (t + ph) % 1.0
			if u < DD_DUTY:
				y, z, fp = -P["stride"] / 2 + P["stride"] * (u / DD_DUTY), 0.0, 0.0
			else:
				w = (u - DD_DUTY) / (1 - DD_DUTY)
				y = P["stride"] / 2 - P["stride"] * _smooth(w)
				z = P["lift"] * math.sin(math.pi * w) ** 0.8
				fp = -8 * math.sin(math.pi * min(1.0, w * 1.15))
			_dd_leg(D, side, H, body, H["foot_" + side] + Vector((0, y, z)), fp)
		sw = 5 * s
		_mech_arms(D, H, body, yaw=(sw + 8, -sw + 8), pitch=(dn + 3 * thud, dn + 3 * thud))
		return D

	def idle(t, H, T):
		H_[0] = H
		w = math.sin(2 * math.pi * t)
		body = _mech_body(H, P, bob=0.01 * P["k"] * math.sin(2 * math.pi * 5 * t), yaw=1.2 * w)
		D = planted(body, {"body": body})
		_mech_arms(D, H, body, yaw=(10 + 6 * math.sin(2 * math.pi * t + 0.6), 10 + 6 * math.sin(2 * math.pi * t + 2.2)), pitch=(dn, dn))
		return D

	def shoot(t, H, T):
		H_[0] = H
		b1, b2 = shape("burst", t, 0), shape("burst", t, 0.12)
		body = _mech_body(H, P, back=0.04 * P["k"] * max(b1, b2), pitch=-0.6 * max(b1, b2))
		D = planted(body, {"body": body})
		_mech_arms(D, H, body, yaw=(P["aim"], P["aim"]), pitch=(-2, -2), kick=(0.1 * P["k"] * b1, 0.1 * P["k"] * b2))
		return D

	def melee(t, H, T):
		H_[0] = H
		r, l = shape("strike", t, 0.0), shape("strike", t, 0.2)
		body = _mech_body(H, P, yaw=8 * r - 10 * l, pitch=3 * max(r, l), back=-0.15 * P["k"] * max(r, l))
		D = planted(body, {"body": body})
		_mech_arms(D, H, body, yaw=(10 + 55 * r, 10 + 55 * l), pitch=(dn - 30 * r, dn - 30 * l))
		return D

	def death(t, H, T):
		H_[0] = H
		k = min(1.0, t * 1.2) ** 1.6
		body = _mech_body(H, P, bob=-P["fall"] * k, pitch=22 * k, roll=-6 * k, back=-0.2 * P["k"] * k)
		D = planted(body, {"body": body})
		_mech_arms(D, H, body, pitch=(dn + 20 * k, dn + 25 * k))
		return D

	return {"idle": {"frames": 90, "loop": True, "fn": idle}, "walk": {"frames": P["frames"], "loop": True, "fn": walk},
		"attack": {"frames": 30, "loop": False, "fn": shoot}, "shoot": {"frames": 30, "loop": False, "fn": shoot},
		"melee": {"frames": 40, "loop": False, "fn": melee}, "death": {"frames": 50, "loop": False, "fn": death}}


def _mech(piece, civ, height, sh, arm_x, hip_x, hip, knee, ankle, P, tris=14000):
	"""Andador de duas pernas: sh = (x, z) do ombro direito; arm_x = fim do
	braço direito em x (o esquerdo espelhado); hip_x = (x0, x1) da perna
	direita; hip/knee/ankle = alturas (frações)."""
	k = height / 7.5
	P = dict(dict(stride=1.5 * k, lift=0.35 * k, crouch=-0.1 * k, thud=0.12 * k, fall=1.6 * k, k=k, frames=int(48 * k ** 0.5), aim=80), **P)
	hx = (hip_x[0] + hip_x[1]) / 2
	legs = [("R", hx, hip_x[0], hip_x[1]), ("L", 1 - hx, 1 - hip_x[1], 1 - hip_x[0])]
	sx, sz = sh
	return dict(_legion_src(piece), civ=civ, height=height, move_scale=2.6 * k ** 0.5, blend=0.0, tris=tris, smooth=45, tex_max=2048,
		faces=True, bake=True,
		bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, hip), (0.5, 0.5, sz)),
			("arm_R", "body", (sx, 0.5, sz), (arm_x, 0.5, sz)), ("arm_L", "body", (1 - sx, 0.5, sz), (1 - arm_x, 0.5, sz)),
			("hand_R", "arm_R", (arm_x, 0.5, sz), (0.0, 0.5, sz)), ("hand_L", "arm_L", (1 - arm_x, 0.5, sz), (1.0, 0.5, sz))]
			+ sum([[("thigh_" + sd, "body", (x, 0.5, hip), (x, 0.5, knee)), ("shin_" + sd, "thigh_" + sd, (x, 0.5, knee), (x, 0.5, ankle)),
				("foot_" + sd, "shin_" + sd, (x, 0.5, ankle), (x, 0.2, 0.02))] for sd, x, _, _ in legs], []),
		# braços: tudo fora dos ombros acima da cintura; pés, canelas e coxas
		parts=[((0.0, 0.0, hip + 0.08), (sx - 0.03, 1.0, 1.0), "arm_R"), ((1 - sx + 0.03, 0.0, hip + 0.08), (1.0, 1.0, 1.0), "arm_L")]
			+ sum([[((x0 - 0.03, 0.0, 0.0), (x1 + 0.03, 1.0, ankle), "foot_" + sd), ((x0, 0.0, ankle), (x1, 1.0, knee), "shin_" + sd),
				((x0, 0.0, knee), (x1, 1.0, hip), "thigh_" + sd)] for sd, _, x0, x1 in legs], []),
		anims=_mech_anims(P))


# Paragon Warsuit: braços abertos em z 0,7 (ombros em x 0,3/0,7), pernas em
# x 0,28..0,45 e 0,55..0,72; quadril 0,47, joelho 0,25, tornozelo 0,07. O
# tabardo vermelho entre as pernas fica no corpo.
CREATURES["sor_paragon"] = _mech("sor_paragon", "sororitas", 8.5, (0.3, 0.7), 0.14, (0.28, 0.45), 0.47, 0.25, 0.07, dict(arm_down=55))
# Ta'unar Supremacy: o traje gigante; braços em z 0,72 (ombros 0,3/0,7), as
# casamatas de mísseis no alto ficam no corpo; pernas x 0,3..0,45.
CREATURES["tau_taunar"] = _mech("tau_taunar", "tau", 16.0, (0.3, 0.72), 0.14, (0.3, 0.45), 0.45, 0.25, 0.06, dict(arm_down=50, aim=78),
	tris=16000)


# T'au (2026-12-27, pranchas em refs/fichas/): malhas e texturas originais,
# sem redução (50 mil triângulos, textura 2048; a Broadside 4096 com o canhão).
# Os trajes XV8 e XV88 são andadores rígidos; as casamatas de mísseis da
# Broadside (acima dos ombros, para dentro) ficam no corpo.
CREATURES["tau_xv8"] = dict(_mech("tau_xv8", "tau", 8.0, (0.33, 0.66), 0.14, (0.29, 0.45), 0.47, 0.25, 0.08, dict(arm_down=50, aim=78),
	tris=60000), bake=False)
CREATURES["tau_broadside"] = dict(_mech("tau_broadside_rg", "tau", 9.0, (0.29, 0.68), 0.14, (0.27, 0.45), 0.47, 0.25, 0.08,
	dict(arm_down=35, aim=80), tris=60000), bake=False, tex_max=4096)


def _ethereal_anims():
	"""O Etéreo desliza sereno: o manto é uma peça só com o corpo e os braços
	(com as mangas) giram inteiros nos ombros, sem esticar nada."""
	def arms(D, H, body, down, fwd):
		for side, sg, k in (("R", 1, 0), ("L", -1, 1)):
			R = Matrix.Rotation(math.radians(sg * fwd[k]), 4, "Z") @ Matrix.Rotation(math.radians(-sg * down[k]), 4, "Y")
			D["arm_" + side] = body @ _pivot(H["arm_" + side], R)
		return D

	def pose(H, bob=0.0, pitch=0.0, roll=0.0, yaw=0.0, back=0.0, down=(16, 16), fwd=(10, 10)):
		R = Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(roll), 4, "Y") @ Matrix.Rotation(math.radians(pitch), 4, "X")
		body = Matrix.Translation(Vector((0, back, bob))) @ _pivot(H["body"], R)
		return arms({"body": body}, H, body, down, fwd)

	def idle(t, H, T):
		w = math.sin(2 * math.pi * t)
		return pose(H, bob=0.05 * w, yaw=2 * w, down=(16 + 3 * w, 16 + 3 * w))

	def walk(t, H, T):
		step = math.sin(4 * math.pi * t)
		sway = math.sin(2 * math.pi * t)
		return pose(H, bob=0.09 * abs(step), pitch=3, roll=1.8 * sway, yaw=2 * sway, down=(18, 18), fwd=(8 + 5 * sway, 8 - 5 * sway))

	def cast(t, H, T):
		k = shape("strike", t, 0.0)
		return pose(H, bob=0.3 * k, pitch=-4 * k, down=(16 - 22 * k, 16 - 6 * k), fwd=(10 + 55 * k, 10 + 20 * k))

	def death(t, H, T):
		k = min(1.0, t * 1.2) ** 1.8
		return pose(H, bob=-0.5 * k, pitch=78 * k, back=-0.6 * k, down=(16 + 14 * k, 16 + 14 * k))

	return {"idle": {"frames": 90, "loop": True, "fn": idle}, "walk": {"frames": 36, "loop": True, "fn": walk},
		"attack": {"frames": 36, "loop": False, "fn": cast}, "death": {"frames": 45, "loop": False, "fn": death}}


CREATURES["tau_ethereal"] = dict(_legion_src("tau_ethereal"), civ="tau", height=5.6, move_scale=1.6, blend=0.035, tris=60000,
	smooth=45, tex_max=2048, faces=True,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.3), (0.5, 0.5, 0.72)),
		("arm_R", "body", (0.37, 0.5, 0.72), (0.1, 0.5, 0.72)), ("arm_L", "body", (0.63, 0.5, 0.72), (0.9, 0.5, 0.72))],
	parts=[((0.0, 0.0, 0.2), (0.335, 1.0, 0.77), "arm_R"), ((0.665, 0.0, 0.2), (1.0, 1.0, 0.77), "arm_L")],
	anims=_ethereal_anims())
# Skyray (mísseis buscadores) e Drone Harbinger: antigravitacionais, flutuam baixo.
CREATURES["tau_skyray"] = dict(_skiff("tau_skyray", 13.0, 1.0, 4, 0.15, 60000), civ="tau", smooth=45, tex_max=2048, faces=True)
CREATURES["tau_harbinger"] = dict(_skiff("tau_harbinger", 15.0, 1.0, 3, 0.15, 60000), civ="tau", smooth=45, tex_max=2048, faces=True)


# Aeronaves T'au: o Orca (desembarque, pousa) e o Manta (paira e bombardeia).
# lift 0: a altura de voo vem da simulação (ReinforcementDelivery/GunshipSupport).
CREATURES["tau_orca"] = dict(_skiff("tau_orca", 22.0, 0.0, 0, 0.1, 60000), civ="tau", smooth=45, tex_max=2048, faces=True)
CREATURES["tau_manta"] = dict(_skiff("tau_manta", 38.0, 0.0, 2, 0.35, 60000), civ="tau", smooth=45, tex_max=2048, faces=True)

# Saem daqui com 50 mil triângulos; depois de regravar uma delas, reduza com
# tools/models/slim_mesh.py (16000), que poupa emblemas e letras da textura.
for _k in ("tau_xv8", "tau_broadside", "tau_ethereal", "tau_skyray", "tau_harbinger", "tau_orca", "tau_manta"):
	CREATURES[_k]["anim_tris"] = 800


# Seraptek Heavy Construct dos Necrons: aranha de quatro patas para os cantos
# (abaixo de z 0,5), dois arcos-braços em cima (x < 0,35 / > 0,65 acima de
# z 0,55) e o canhão no espinhaço verde. Mecânica: pernas rígidas, passo
# curto e pesado, o corpo dá o baque.
_SR = []
for side, x0, x1, xh, xf in (("R", 0.0, 0.4, 0.38, 0.05), ("L", 0.6, 1.0, 0.62, 0.95)):
	for row, y0, y1, yh, yf in (("F", 0.0, 0.42, 0.38, 0.05), ("B", 0.58, 1.0, 0.62, 0.95)):
		_SR.append(("leg_%s%s" % (row, side), "body", (xh, yh, 0.45), (xf, yf, 0.0), (x0, y0, 0.0), (x1, y1, 0.5)))


def _seraptek_anims():
	walk = gait(TANK_LEGS, 12, 10, 44, bob=0.0)
	walk["keys"] += [("body", "move", "z", -0.12, 0.0, "sin2"), ("arm_R", "rot", "x", 3, 0.0, "sin"),
		("arm_L", "rot", "x", 3, 0.5, "sin")]
	idle = {"frames": 90, "loop": True, "keys": [("body", "move", "z", 0.04, 0.0, "sin"), ("arm_R", "rot", "x", 4, 0.0, "sin"),
		("arm_L", "rot", "x", 4, 0.4, "sin")]}
	shoot = {"frames": 26, "loop": False, "keys": [("body", "move", "y", 0.5, 0.0, "pulse"), ("body", "rot", "x", -2.5, 0.0, "pulse"),
		("arm_R", "rot", "x", -8, 0.05, "pulse"), ("arm_L", "rot", "x", -8, 0.05, "pulse")]}
	melee = {"frames": 32, "loop": False, "keys": [("arm_R", "rot", "x", -45, 0.0, "strike"), ("arm_L", "rot", "x", -45, 0.2, "strike"),
		("body", "move", "y", -0.5, 0.05, "pulse")]}
	death = {"frames": 50, "loop": False, "keys": [("body", "move", "z", -2.0, 0.0, "ramp"), ("body", "rot", "y", 10, 0.0, "ramp"),
		("arm_R", "rot", "x", 30, 0.0, "ramp"), ("arm_L", "rot", "x", 30, 0.0, "ramp")]
		+ [(b, "rot", "out", 35, 0.0, "ramp") for b, _ in TANK_LEGS]}
	return {"idle": idle, "walk": walk, "attack": shoot, "shoot": shoot, "melee": melee, "death": death}


CREATURES["nc_seraptek"] = dict(_legion_src("nc_seraptek"), civ="necron", height=12.0, move_scale=3.0, blend=0.0, tris=14000, smooth=45,
	tex_max=2048, faces=True, bake=True,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.45), (0.5, 0.5, 0.7)),
		("arm_R", "body", (0.38, 0.5, 0.6), (0.15, 0.5, 1.0)), ("arm_L", "body", (0.62, 0.5, 0.6), (0.85, 0.5, 1.0))]
		+ [(n, p, h, t) for n, p, h, t, _, _ in _SR],
	parts=[((0.0, 0.0, 0.55), (0.36, 1.0, 1.0), "arm_R"), ((0.64, 0.0, 0.55), (1.0, 1.0, 1.0), "arm_L")]
		+ [(a, b, n) for n, _, _, _, a, b in _SR],
	anims=_seraptek_anims())


# Hierofante (bio-titã Tyranid): quatro patas enormes para os cantos (abaixo
# de z 0,52, fora do miolo x 0,42..0,58), os dois braços-canhão abertos em
# z 0,55..0,72 (x < 0,3 / > 0,7). Orgânico: um pouco de mistura de pesos.
_HF = []
for side, x0, x1, xh, xf in (("R", 0.0, 0.42, 0.38, 0.08), ("L", 0.58, 1.0, 0.62, 0.92)):
	for row, y0, y1, yh, yf in (("F", 0.0, 0.5, 0.4, 0.1), ("B", 0.5, 1.0, 0.6, 0.92)):
		_HF.append(("leg_%s%s" % (row, side), "body", (xh, yh, 0.5), (xf, yf, 0.0), (x0, y0, 0.0), (x1, y1, 0.52)))


def _hierophant_anims():
	walk = gait(TANK_LEGS, 12, 10, 50, bob=0.25)
	walk["keys"] += [("cannon_R", "rot", "x", 4, 0.0, "sin"), ("cannon_L", "rot", "x", 4, 0.5, "sin"), ("body", "rot", "y", 2, 0.0, "sin")]
	idle = {"frames": 100, "loop": True, "keys": [("body", "move", "z", 0.12, 0.0, "sin"), ("cannon_R", "rot", "z", 5, 0.0, "sin"),
		("cannon_L", "rot", "z", -5, 0.3, "sin")]}
	# Bio-canhões: os dois braços viram para a frente e dão o coice.
	shoot = {"frames": 30, "loop": False, "keys": [("cannon_R", "rot", "z", 35, 0.0, "pulse"), ("cannon_L", "rot", "z", -35, 0.0, "pulse"),
		("cannon_R", "move", "y", 0.5, 0.15, "pulse"), ("cannon_L", "move", "y", 0.5, 0.25, "pulse"), ("body", "move", "y", 0.3, 0.15, "pulse")]}
	melee = {"frames": 34, "loop": False, "keys": [("leg_FR", "rot", "x", -25, 0.0, "strike"), ("leg_FL", "rot", "x", -25, 0.2, "strike"),
		("body", "rot", "x", -5, 0.0, "pulse")]}
	death = {"frames": 60, "loop": False, "keys": [("body", "move", "z", -4.0, 0.0, "ramp"), ("body", "rot", "y", 15, 0.0, "ramp"),
		("cannon_R", "rot", "x", 25, 0.0, "ramp"), ("cannon_L", "rot", "x", 25, 0.0, "ramp")]
		+ [(b, "rot", "out", 40, 0.0, "ramp") for b, _ in TANK_LEGS]}
	return {"idle": idle, "walk": walk, "attack": shoot, "shoot": shoot, "melee": melee, "death": death}


CREATURES["ty_hierophant"] = dict(_legion_src("ty_hierophant"), civ="tyranids", height=18.0, move_scale=3.6, blend=0.05, tris=14000, smooth=60,
	tex_max=2048, faces=True, bake=True,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.5), (0.5, 0.5, 0.85)),
		("cannon_R", "body", (0.32, 0.4, 0.63), (0.0, 0.1, 0.63)), ("cannon_L", "body", (0.68, 0.4, 0.63), (1.0, 0.1, 0.63))]
		+ [(n, p, h, t) for n, p, h, t, _, _ in _HF],
	parts=[((0.0, 0.0, 0.54), (0.3, 1.0, 0.74), "cannon_R"), ((0.7, 0.0, 0.54), (1.0, 1.0, 0.74), "cannon_L")]
		+ [(a, b, n) for n, _, _, _, a, b in _HF],
	anims=_hierophant_anims())


# Ordinatus dos Mecânicos: a plataforma de esteiras com o canhão gigante em
# cima (z acima de 0,7, da frente até y 0,75); anda devagar, o canhão dá o
# coice e o casco inteiro recua.
CREATURES["am_ordinatus"] = dict(_legion_src("am_ordinatus"), civ="mechanicus", tris=14000, smooth=45, tex_max=2048, length=15.0, faces=True,
	bake=True,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.5, 0.2), (0.5, 0.5, 0.6)),
		("cannon", "body", (0.5, 0.6, 0.78), (0.5, 0.0, 0.85))],
	parts=[((0.25, 0.0, 0.7), (0.75, 0.78, 1.0), "cannon")],
	anims=_gun_tank_anims("cannon", kick=1.0, tilt=3))

# Onager Dunecrawler e Sydonian Dragoon (GLBs de 2026-12-26): máquinas de
# pernas rígidas (blend 0), por cinemática inversa de duas barras em 3D: o pé
# de apoio fica cravado, cada pisada é um baque no casco.
def _ik3(D, H, upper, lower, end, body, target):
	"""Coxa (upper) e canela (lower) até target; end: cauda da canela (a ponta
	do pé). O joelho dobra para o mesmo lado da pose de repouso; as peças só
	giram (sem torcer: o plano da perna gira junto)."""
	hip_r, knee_r, end_r = H[upper], H[lower], end
	l1, l2 = (knee_r - hip_r).length, (end_r - knee_r).length
	hip = body @ hip_r
	a = target - hip
	dist = min(max(a.length, abs(l1 - l2) + 1e-3), l1 + l2 - 1e-3)
	d = a.normalized()
	d_r = (end_r - hip_r).normalized()
	pole_r = knee_r - hip_r
	pole_r -= d_r * pole_r.dot(d_r)
	p = pole_r - d * pole_r.dot(d)
	p.normalize()
	cos = (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist)
	knee = hip + (d * cos + p * math.sqrt(max(0.0, 1 - cos * cos))) * l1
	tip = hip + d * dist

	def frame(u, n):
		x = u.normalized()
		z = (n - x * n.dot(x)).normalized()
		return Matrix((x, z.cross(x), z)).transposed()

	n_r, n = d_r.cross(pole_r), d.cross(p)
	for bone, h0, t0, h1, t1 in ((upper, hip_r, knee_r, hip, knee), (lower, knee_r, end_r, knee, tip)):
		R = frame(t1 - h1, n) @ frame(t0 - h0, n_r).transposed()
		D[bone] = Matrix.Translation(h1) @ R.to_4x4() @ Matrix.Translation(-h0)
	return tip


def _am_step(u, duty, stride, lift):
	"""(y, z, fase no ar) do pé na fração u do passo: apoio e depois o voo."""
	if u < duty:
		return -stride / 2 + stride * (u / duty), 0.0, 0.0
	w = (u - duty) / (1 - duty)
	return stride / 2 - stride * _smooth(w), lift * math.sin(math.pi * w) ** 0.8, w


def _am_body(H, bob=0.0, pitch=0.0, roll=0.0, sway=0.0, back=0.0, yaw=0.0):
	R = Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(roll), 4, "Y") @ Matrix.Rotation(math.radians(pitch), 4, "X")
	return Matrix.Translation(Vector((sway, back, bob))) @ _pivot(H["body"], R)


# 2026-12-26: 50% maior que o primeiro (7,5 m); os deslocamentos acompanham.
ON_K = 1.5


def _onager_anims():
	# pares em diagonal: FR+BL, depois FL+BR
	legs = (("FR", 0.0), ("BL", 0.0), ("FL", 0.5), ("BR", 0.5))

	def stand(D, H, T, body, move=None):
		for leg, _ in legs:
			tip = T["shin_" + leg].copy()
			if move:
				tip += move(leg, tip)
			_ik3(D, H, "thigh_" + leg, "shin_" + leg, T["shin_" + leg], body, tip)
		return D

	def turret(D, H, body, yaw=0.0, kick=0.0):
		M = body @ _pivot(H["turret"], Matrix.Rotation(math.radians(yaw), 4, "Z"))
		D["turret"] = M
		D["gun"] = M @ Matrix.Translation(Vector((0, kick, 0)))

	def walk(t, H, T):
		since = min(t % 0.5, (t - 0.5) % 0.5)
		thud = _thud(since)
		s = math.sin(2 * math.pi * t)
		body = _am_body(H, bob=-0.14 * ON_K * thud, roll=1.2 * s, pitch=0.8 * thud, yaw=1.0 * s)
		D = {"body": body}
		for leg, ph in legs:
			y, z, _ = _am_step((t + ph) % 1.0, 0.64, 1.3 * ON_K, 0.6 * ON_K)
			_ik3(D, H, "thigh_" + leg, "shin_" + leg, T["shin_" + leg], body, T["shin_" + leg] + Vector((0, y, z)))
		turret(D, H, body)
		return D

	def idle(t, H, T):
		body = _am_body(H, bob=0.012 * ON_K * math.sin(2 * math.pi * 6 * t))
		D = stand({"body": body}, H, T, body)
		turret(D, H, body, yaw=16 * math.sin(2 * math.pi * t))
		return D

	def shoot(t, H, T):
		# o coice sobe de uma vez no tiro (0,4) e volta devagar
		k = _thud(t - 0.4) if t >= 0.4 else 0.0
		body = _am_body(H, back=0.22 * ON_K * k, pitch=-3.0 * k, bob=-0.08 * ON_K * k)
		D = stand({"body": body}, H, T, body)
		turret(D, H, body, kick=0.55 * ON_K * k)
		return D

	def death(t, H, T):
		k = min(1.0, t * 1.2) ** 1.6
		body = _am_body(H, bob=-2.0 * ON_K * k, pitch=8 * k, roll=-9 * k)
		# as pernas escorregam para fora
		D = stand({"body": body}, H, T, body, lambda leg, tip: Vector((1 if tip.x > 0 else -1, 1 if tip.y > 0 else -1, 0)) * (0.6 * ON_K * k))
		turret(D, H, body, yaw=25 * k)
		return D

	return {"idle": {"frames": 90, "loop": True, "fn": idle}, "walk": {"frames": 48, "loop": True, "fn": walk},
		"attack": {"frames": 30, "loop": False, "fn": shoot}, "shoot": {"frames": 30, "loop": False, "fn": shoot},
		"death": {"frames": 50, "loop": False, "fn": death}}


_ON = []
for _sd, _mx in (("R", lambda x: x), ("L", lambda x: 1.0 - x)):
	for _row, _hy, _ky, _ty in (("F", 0.45, 0.36, 0.15), ("B", 0.66, 0.76, 0.98)):
		_ON.append((_row + _sd, _mx, _hy, _ky, _ty))


def _onager_parts():
	parts = []
	for leg, mx, hy, ky, ty in _ON:
		y0, y1 = (0.0, 0.55) if leg[0] == "F" else (0.55, 1.0)
		for x0, x1, z1, bone in ((0.0, 0.245, 0.47, "shin_"), (0.245, 0.39, 0.46, "thigh_")):
			a, b = sorted((mx(x0), mx(x1)))
			parts.append(((a, y0, 0.0), (b, y1, z1), bone + leg))
	return parts + [((0.36, 0.0, 0.66), (0.64, 0.31, 0.84), "gun"), ((0.33, 0.0, 0.69), (0.67, 1.0, 1.0), "turret")]


CREATURES["am_onager"] = dict(_legion_src("am_onager"), civ="mechanicus", height=7.5 * ON_K, move_scale=2.6, blend=0.0, tris=11000, smooth=45,
	tex_max=2048, faces=True, bake=True,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.56, 0.4), (0.5, 0.56, 0.69)),
		("turret", "body", (0.5, 0.56, 0.69), (0.5, 0.56, 0.9)), ("gun", "turret", (0.5, 0.31, 0.75), (0.5, 0.02, 0.75))]
		+ sum([[("thigh_" + leg, "body", (mx(0.37), hy, 0.28), (mx(0.26), ky, 0.42)),
			("shin_" + leg, "thigh_" + leg, (mx(0.26), ky, 0.42), (mx(0.03), ty, 0.0))] for leg, mx, hy, ky, ty in _ON], []),
	parts=_onager_parts(), anims=_onager_anims())


# Sydonian Dragoon: andador de pernas longas (joelho para trás) com o
# cavaleiro Skitarii e a lança taser.
def _dragoon_anims():
	def legs(D, H, T, body, move):
		for side, ph in (("R", 0.0), ("L", 0.5)):
			off, pitch = move(ph)
			ankle = H["foot_" + side] + off
			tip = _ik3(D, H, "thigh_" + side, "shin_" + side, H["foot_" + side], body, ankle)
			D["foot_" + side] = Matrix.Translation(tip) @ _rx(pitch) @ Matrix.Translation(-H["foot_" + side])
		return D

	def top(D, H, body, rider=0.0, rider_yaw=0.0, head=0.0):
		R = Matrix.Rotation(math.radians(rider_yaw), 4, "Z") @ Matrix.Rotation(math.radians(rider), 4, "X")
		D["rider"] = body @ _pivot(H["rider"], R)
		D["head"] = body @ _pivot(H["head"], Matrix.Rotation(math.radians(head), 4, "Z"))

	def planted(D, H, T, body):
		return legs(D, H, T, body, lambda ph: (Vector(), 0.0))

	def walk(t, H, T):
		since = min(t % 0.5, (t - 0.5) % 0.5)
		thud = _thud(since)
		s = math.sin(2 * math.pi * t)
		body = _am_body(H, bob=-0.16 * thud - 0.1, pitch=1.5 * thud, roll=-2.0 * s, sway=-0.1 * s, yaw=2.0 * s)

		def move(ph):
			y, z, w = _am_step((t + ph) % 1.0, 0.6, 2.2, 0.75)
			return Vector((0, y, z)), 12 * math.sin(math.pi * w)

		D = legs({"body": body}, H, T, body, move)
		top(D, H, body, rider=2.0 * thud, rider_yaw=-1.5 * s)
		return D

	def idle(t, H, T):
		w = math.sin(2 * math.pi * t)
		body = _am_body(H, bob=-0.05 + 0.012 * math.sin(2 * math.pi * 5 * t), yaw=1.0 * w)
		D = planted({"body": body}, H, T, body)
		top(D, H, body, rider_yaw=7 * math.sin(2 * math.pi * t + 1.0), head=14 * w)
		return D

	def charge(t, H, T):
		# recua, o andador dá o bote e a lança desce na estocada
		k = shape("strike", t, 0.0)
		body = _am_body(H, back=-0.55 * k, pitch=7 * k, bob=-0.1 - 0.25 * max(0.0, k))
		D = planted({"body": body}, H, T, body)
		top(D, H, body, rider=9 * k)
		return D

	def death(t, H, T):
		k = min(1.0, t * 1.2) ** 1.6
		body = _am_body(H, bob=-2.6 * k, pitch=24 * k, roll=-14 * k, back=-0.4 * k)
		D = planted({"body": body}, H, T, body)
		top(D, H, body, rider=18 * k, head=20 * k)
		return D

	return {"idle": {"frames": 90, "loop": True, "fn": idle}, "walk": {"frames": 36, "loop": True, "fn": walk},
		"attack": {"frames": 34, "loop": False, "fn": charge}, "death": {"frames": 50, "loop": False, "fn": death}}


_DR = [("R", 0.34, 0.27, 0.19, 0.0, 0.43), ("L", 0.66, 0.73, 0.81, 0.57, 1.0)]
CREATURES["am_dragoon"] = dict(_legion_src("am_dragoon"), civ="mechanicus", height=7.5, move_scale=2.6, blend=0.0, tris=9000, smooth=45,
	tex_max=2048, faces=True, bake=True,
	bones=[("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0)), ("body", "root", (0.5, 0.62, 0.52), (0.5, 0.62, 0.68)),
		("rider", "body", (0.5, 0.64, 0.72), (0.5, 0.64, 0.95)), ("head", "body", (0.5, 0.47, 0.64), (0.5, 0.33, 0.64))]
		+ sum([[("thigh_" + sd, "body", (hx, 0.60, 0.51), (kx, 0.71, 0.34)), ("shin_" + sd, "thigh_" + sd, (kx, 0.71, 0.34), (fx, 0.62, 0.11)),
			("foot_" + sd, "shin_" + sd, (fx, 0.62, 0.11), (fx, 0.42, 0.02))] for sd, hx, kx, fx, _, _ in _DR], []),
	# pé, canela e coxa de cada lado (o estandarte entre as pernas fica no
	# corpo); o cavaleiro com a lança numa peça só; a cabeça do andador na frente
	parts=sum([[((x0, 0.0, 0.0), (x1, 1.0, 0.13), "foot_" + sd), ((x0, 0.45, 0.13), (x1, 1.0, 0.335), "shin_" + sd),
		((x0, 0.45, 0.335), (x1, 1.0, 0.49), "thigh_" + sd)] for sd, _, _, _, x0, x1 in _DR], [])
		+ [((0.0, 0.0, 0.725), (1.0, 1.0, 1.0), "rider"), ((0.25, 0.0, 0.55), (0.75, 0.42, 0.725), "head")],
	anims=_dragoon_anims())


# Tanques e máquinas das Sororitas e dos Mecânicos: faces do avesso consertadas.
for _k in ("sor_immolator", "sor_exorcist", "am_leman_russ", "am_hell_stalker", "am_cathedral_tank", "am_omnissiah", "am_aetos"):
	CREATURES[_k] = dict(CREATURES[_k], faces=True)
# Veículos refinados (bake_relief): o relevo da malha alta num mapa normal e
# um pouco mais de triângulos na silhueta. Só os que têm a malha alta na pasta
# de trabalho (dl_legion/<nome>/<nome>.obj, tools/models/legion_kits.py).
for _k, _tris in (("ig_baneblade", 12000), ("ork_stompa", 12000), ("nc_doomsday_ark", 10000), ("nc_annihilation_barge", 9000)):
	CREATURES[_k] = dict(CREATURES[_k], bake=True, tris=_tris)


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import creatures_tyranid  # noqa: E402
creatures_tyranid.register(globals())
import creatures_tzeentch  # noqa: E402
creatures_tzeentch.register(globals())
import creatures_chaos  # noqa: E402
creatures_chaos.register(globals())


def main():
	for name, cfg in CREATURES.items():
		if ONLY and name not in ONLY:
			continue
		log("=====", name)
		build(name, cfg)


main()
