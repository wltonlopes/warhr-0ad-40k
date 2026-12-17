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
	lo, hi = em.bounds([char])
	size = hi - lo
	if "height" in cfg:
		k = cfg["height"] / size.z
	else:
		k = cfg["length"] / max(size.x, size.y)
	char.data.transform(Matrix.Translation(Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))))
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
	side = min(1024, 1 << (max(src.size) - 1).bit_length())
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


def build_armature(char, cfg, name):
	lo, hi = em.bounds([char])
	data = bpy.data.armatures.new(name)
	arm = bpy.data.objects.new(name, data)
	bpy.context.scene.collection.objects.link(arm)
	em.select([arm])
	bpy.ops.object.mode_set(mode="EDIT")
	for bname, parent, head, tail in cfg["bones"]:
		b = data.edit_bones.new(name + "_" + bname)
		b.head, b.tail = frac(lo, hi, head), frac(lo, hi, tail)
		if (b.tail - b.head).length < 1e-3:
			b.tail = b.head + Vector((0, 0.3, 0))
		if parent:
			b.parent = data.edit_bones[name + "_" + parent]
	bpy.ops.object.mode_set(mode="OBJECT")
	# pesos: cada vértice inteiro num osso (a primeira caixa que o contém)
	groups = {bname: char.vertex_groups.new(name=name + "_" + bname) for bname, _, _, _ in cfg["bones"]}
	boxes = [(frac(lo, hi, a), frac(lo, hi, b), bone) for a, b, bone in cfg["parts"]]
	count = {}
	for v in char.data.vertices:
		bone = "body"
		for p0, p1, bn in boxes:
			if all(p0[i] <= v.co[i] <= p1[i] for i in range(3)):
				bone = bn
				break
		groups[bone].add([v.index], 1.0, "REPLACE")
		count[bone] = count.get(bone, 0) + 1
	log("   vértices por osso:", ", ".join("%s %d" % kv for kv in sorted(count.items())))
	char.parent = arm
	mod = char.modifiers.new("Armature", "ARMATURE")
	mod.object = arm
	return arm


def shape(kind, t, phase):
	x = 2 * math.pi * (t + phase)
	if kind == "sin":
		return math.sin(x)
	if kind == "sin2":
		return math.sin(2 * x)
	if kind == "lift":
		return max(0.0, math.sin(x))
	if kind == "ramp":
		return min(1.0, t * 1.15) ** 1.5
	if kind == "pulse":
		return math.sin(math.pi * min(1.0, t * 1.0)) if t < 1 else 0.0
	if kind == "const":
		return 1.0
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
		return '%s<bone name="%s_%s">\n%s%s</bone>\n' % (pad, name, b, inner, pad)

	def tgt(b, d):
		pad = "  " * d
		inner = "".join(tgt(k, d + 1) for k in kids.get(b, []))
		return '%s<bone name="%s_%s">\n%s  <target>%s_%s</target>\n%s%s</bone>\n' % (pad, name, b, pad, name, b, inner, pad)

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
	bpy.ops.wm.collada_export(**kw)
	# sem caminhos absolutos da máquina no .dae (só o nome do arquivo)
	import re
	txt = open(path, encoding="utf-8").read()
	txt = re.sub(r"<init_from>(?:file://)?/[^<]*/([^/<]+)</init_from>", r"<init_from>\1</init_from>", txt)
	open(path, "w", encoding="utf-8").write(txt)


def build(name, cfg):
	bpy.ops.wm.read_factory_settings(use_empty=True)
	char = import_model(os.path.join(WORK, cfg["src"]))
	char.name = name
	place(char, cfg)
	before = em.tri_count(char)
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
	bm.to_mesh(char.data)
	bm.free()
	texture(char, cfg, name)
	lo, hi = em.bounds([char])
	log("   %d -> %d tris, caixa %s %s" % (before, em.tri_count(char), [round(c, 2) for c in lo], [round(c, 2) for c in hi]))
	arm = build_armature(char, cfg, name)
	skeleton_xml(cfg, name)
	export_dae(os.path.join(MOD, "art", "meshes", "skeletal", cfg["civ"], name + ".dae"), [arm, char])
	scene = bpy.context.scene
	scene.render.fps = FPS
	for anim_name, spec in cfg["anims"].items():
		act, frames = make_action(arm, name, anim_name, spec, cfg)
		scene.frame_start, scene.frame_end = 0, frames
		export_dae(os.path.join(MOD, "art", "animation", "creature", name, anim_name + ".dae"), [arm, char], anim=True)
		log("   animação %s: %d quadros" % (anim_name, frames))
	lo, hi = em.bounds([char])
	return {"min": [round(c, 3) for c in lo], "max": [round(c, 3) for c in hi]}


def main():
	for name, cfg in CREATURES.items():
		if ONLY and name not in ONLY:
			continue
		log("=====", name)
		build(name, cfg)


main()
