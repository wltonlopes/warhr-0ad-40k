"""Exporta a infantaria (personagens inteiros) com o esqueleto bípede do 0 A.D.

O corpo do jogo (tools/models/ref/biped_reference.dae: esqueleto Biped e corpo
m_armor_naked, exportados do Blender, já usados no jogo) serve de molde:

  1. o personagem é importado, reduzido e ganha o atlas de cor, como em
     export_models.py (mesmas funções);
  2. é posto na altura do corpo do jogo, com a frente em -Y e os pés em z = 0;
  3. os braços do esqueleto são girados até a pose do personagem ("pose"):
     a pose T dos modelos de referência, ou pontos medidos no modelo (mão e
     cotovelo) quando ele vem numa pose de combate;
  4. os pesos de cada osso passam do corpo do jogo (já na mesma pose) para o
     personagem, pelo ponto mais próximo da superfície (Data Transfer);
  5. a pose vira a pose de repouso do esqueleto (a pose de ligação do .dae):
     as animações do jogo dão a posição absoluta de cada osso, então o
     personagem segue qualquer animação bípede (biped/...);
  6. grava art/meshes/skeletal/<civ>/<nome>.dae e
     art/textures/skins/skeletal/<civ>/<nome>.png.

Os pontos de encaixe do esqueleto (weapon_R, head, helmet...) continuam lá:
o actor pendura a arma em weapon_R.

Uso (na pasta do mod):
  blender -b --python tools/models/rig_infantry.py -- <trabalho> [modelo ...]
"""
import importlib.util
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("export_models", os.path.join(HERE, "export_models.py"))
em = importlib.util.module_from_spec(spec)
spec.loader.exec_module(em)

MOD, WORK, ONLY, REPORT_PATH = em.MOD, em.WORK, em.ONLY, em.REPORT
REFERENCE = os.path.join(HERE, "ref", "biped_reference.dae")


def rot_z(deg):
	return Matrix.Rotation(math.radians(deg), 4, "Z")


# src     arquivo original (pasta de trabalho); matrix, drop, tex, colors, gain
#         como em export_models.py
# height  altura do personagem em relação ao corpo do jogo (1.0 = mesma altura)
# top     fração da altura da caixa onde fica o alto da cabeça (padrão 1.0;
#         menor quando a arma passa da cabeça)
# center  (x, y) do meio do tronco, em frações da caixa (padrão: o meio dela)
# pose    "T": braços esticados para os lados (pontas dos dedos medidas no
#         modelo); ou {"hand_L": (x, y, z), "elbow_L": ..., "hand_R", "elbow_R"}
# stretch_arms (padrão True) braço e antebraço do esqueleto crescem até o
#         cotovelo e o pulso do personagem (pose_arms()); False só gira
# hip_blend  (padrão True) a linha do meio entre a virilha e a cintura passa
#         aos poucos para o quadril (hip_blend()); False desliga
# rigid_parts (padrão 0,3) peças soltas menores que essa fração da altura vão
#         inteiras com o osso que mais pesa nelas (rigid_parts()); 0 desliga
# split_legs (padrão 0,4) apaga os triângulos que ligam as duas pernas abaixo
#         dessa fração da altura (split_legs()); 0 desliga
# rigid   [((x0, y0, z0), (x1, y1, z1), osso)]: o que estiver na caixa vai
#         inteiro com o osso (arma longa, objeto na mão)
#
# Frações da caixa do modelo já virado: x 0 = -X (lado direito do personagem)
# a 1 = +X (esquerdo); y 0 = frente a 1 = costas; z 0 = pés a 1 = topo.
# with    outros arquivos .obj da mesma cena que entram no corpo (capacete)
# tris    limite de triângulos; atlas: lado da textura
INFANTRY = {
	# Guarda Imperial: soldado da Death Korps of Krieg (pose T), com máscara de
	# gás, capacete, sobretudo, mochila e pá. A arma (lasgun) é um prop.
	"krieg_guardsman": {
		"civ": "imperial", "src": "death_korps_of_krieg_20/inner/source/KriegModel.fbx",
		"height": 1.0, "pose": "T",
		"tex": ["death_korps_of_krieg_20/textures/{m}_baseColor.jpeg"],
		"colors": {"headMat": (0.45, 0.33, 0.27, 1.0), "buttons": (0.35, 0.30, 0.18, 1.0), "stringMat": (0.20, 0.17, 0.12, 1.0),
			"glassMat": (0.10, 0.14, 0.12, 1.0), "respiratorDetailMat": (0.12, 0.12, 0.12, 1.0)},
		"tris": 3500, "atlas": 1024,
	},
}

# Necrons: o Lorde (cajado na mão direita, orbe na esquerda, manto de lâminas
# nas costas), em pose de combate. O mesmo modelo, menor, faz o Guerreiro.
_NECRON_LORD = {
	"civ": "necron", "src": "necron_lord_low_poly/source/necronlordExportable.glb",
	"matrix": rot_z(-90),
	"top": 0.75, "center": (0.6, 0.62),
	"pose": {"hand_R": (0.27, 0.12, 0.51), "elbow_R": (0.35, 0.45, 0.55),
		"hand_L": (0.90, 0.12, 0.50), "elbow_L": (0.82, 0.45, 0.55)},
	# O cajado é inclinado: de (0,05; 1,0) no alto a (0,37; 0,15) embaixo,
	# à frente das pernas (y < 0,35).
	"rigid": [((0.0, 0.0, 0.5), (0.27, 1.0, 1.0), "hand_R"), ((0.15, 0.0, 0.0), (0.42, 0.35, 0.5), "hand_R"),
		((0.86, 0.0, 0.44), (1.0, 0.35, 0.58), "hand_L")],
	"tris": 6000, "atlas": 1024,
}
INFANTRY["necron_lord"] = dict(_NECRON_LORD, height=1.15)
INFANTRY["necron_warrior"] = dict(_NECRON_LORD, height=1.0)

# Tau: o Guerreiro do Fogo do Poser (pose T) com o capacete do Poser (prop à
# parte, já no lugar da cabeça). O oficial (Shas'ui) usa o mesmo corpo com a
# textura e o capacete de oficial. A arma (carabina de pulso) é um prop.
_TAU = "7rwfpxmd785c_Tau_fire_warrior/reupload Tau warrior/Runtime/Libraries/"
_TAU_BUILD = "achv2c0eegao_projet_building_tau/RE-upload BUILding tau/Runtime/Libraries/"
INFANTRY["tau_fire_warrior"] = {
	"civ": "tau", "src": _TAU + "Character/40k/Empire TAU/!Firewarrior soldier Low poly.obj",
	"with": [_TAU_BUILD + "Props/W40K/TAU EMPIRE/casque soldier Tau.obj"],
	"height": 1.0, "pose": "T", "tris": 4000, "atlas": 1024,
}
# Space Marine dos Salamanders (armadura verde, mochila de salto), em pose A
# com os braços para baixo: mão e cotovelo medidos no modelo. A mochila vai
# inteira com o peito. A arma (bolter) é um prop.
# Astartes: 1,25 vez o corpo do jogo, com o esqueleto e as animações na mesma
# escala ("anim_scale"; animações de tools/animation/scale_anims.py, grupo
# "astartes"), para a mão do esqueleto ficar na mão do modelo.
INFANTRY["salamander_marine"] = {
	"civ": "marines", "src": "novos_space_marine_1_/inner/Gltf/Space_marine.gltf",
	"height": 1.25, "anim_scale": 1.25, "center": (0.51, 0.35),
	"pose": {"hand_R": (0.10, 0.38, 0.59), "elbow_R": (0.15, 0.38, 0.69),
		"hand_L": (0.80, 0.40, 0.59), "elbow_L": (0.85, 0.38, 0.69)},
	"rigid": [((0.15, 0.72, 0.53), (0.87, 1.0, 0.95), "chest")],
	"tris": 8000, "atlas": 1024,
}
# Space Marine MK7 (figura do Poser, pose T), mesmo tamanho do Salamander.
_MK7 = "yye9q4mtg8w0_runtime/runtime/Libraries/Character/40K/SPACE MARINE/SM armor mk7/"
INFANTRY["marine_mk7"] = {
	"civ": "marines", "src": _MK7 + "SM armor mk7.obj",
	"height": 1.25, "anim_scale": 1.25, "pose": "T", "tris": 6000, "atlas": 1024,
}
# Exterminador Cataphractii (Red Hunters): braços abertos em A (as manoplas
# são as pontas mais afastadas, como na pose T). Maior que o Astartes.
INFANTRY["cataphractii_terminator"] = {
	"civ": "marines", "src": "red_hunters_cataphractii_terminator/inner/cataphractii_armor_extras.fbx",
	"height": 1.65, "anim_scale": 1.65, "pose": "T",
	"tex": ["red_hunters_cataphractii_terminator/inner/cataphractii_comb (1)_{m}_BaseColor.png"],
	"tris": 6000, "atlas": 1024,
}
# Dreadnought: caminhante com o sarcófago no tronco. Usa o esqueleto bípede
# (anda com as pernas, os braços-arma apontam para a frente), 2 vezes o corpo
# do jogo. O .blend traz um esqueleto próprio, que fica de fora.
INFANTRY["dreadnought"] = {
	"civ": "marines", "src": "dreadnouth/source/dreadnouth_export.blend",
	"height": 2.0, "anim_scale": 2.0, "center": (0.5, 0.45),
	"pose": {"hand_R": (0.10, 0.08, 0.55), "elbow_R": (0.10, 0.40, 0.62),
		"hand_L": (0.90, 0.08, 0.60), "elbow_L": (0.88, 0.45, 0.65)},
	# O sarcófago e os braços-arma não dobram: vão inteiros com o quadril
	# (o peito das animações de fuzil se inclina demais; só as pernas andam).
	"rigid": [((0.0, 0.0, 0.42), (1.0, 1.0, 1.0), "hip")],
	"tex": ["dreadnouth/textures/diffuse.jpg"],
	# Casco inteiriço: as "pontes" entre pernas e braços são casco.
	"split_legs": 0,
	"tris": 6000, "atlas": 1024,
}

# Imperiais: os dois mechs (modelos Tripo), bípedes gigantes.
_BMECH = "tripo_convert_84259097_29f7_4597_9d65_6e5ea6dc20ae/tripo_convert_84259097-29f7-4597-9d65-6e5ea6dc20ae.obj"
INFANTRY["imperial_battle_mech"] = {
	"civ": "imperial", "src": _BMECH,
	"height": 2.6, "anim_scale": 2.6, "center": (0.5, 0.45),
	"pose": {"hand_R": (0.07, 0.35, 0.45), "elbow_R": (0.10, 0.45, 0.60),
		"hand_L": (0.90, 0.35, 0.42), "elbow_L": (0.88, 0.45, 0.60)},
	# Casco inteiriço: as "pontes" entre pernas e braços são casco.
	"split_legs": 0,
	"tris": 7000, "atlas": 1024,
}
# Mech pesado: sem braços (lançador de mísseis e canhão nos ombros): o alto
# do corpo vai inteiro com o peito; só as pernas andam.
INFANTRY["imperial_heavy_mech"] = {
	"civ": "imperial", "src": "tripo_convert_89d1087d_ffa8_42dc_bcc7_cb0dcf373418/tripo_convert_89d1087d-ffa8-42dc-bcc7-cb0dcf373418.obj",
	"height": 2.4, "anim_scale": 2.4, "pose": "T",
	"rigid": [((0.0, 0.0, 0.6), (1.0, 1.0, 1.0), "chest")],
	# Casco inteiriço: as "pontes" entre pernas e braços são casco.
	"split_legs": 0,
	"tris": 7000, "atlas": 1024,
}

# Eldar Sombrios (figuras do Poser, pose T). As armaduras sem .cr2 trazem o
# corpo da figura junto: os materiais delas vêm daqui ("tex"), a pele em cor
# lisa. Um pouco mais altos que o guarda, nas animações do jogo.
_DE = "58_runtime_warrior_de/runtime/"
_DE_LIB = _DE + "Libraries/Character/40K/Eldar/Dark Eldar/"
_DE_TEX = _DE + "textures/!    !!! W40k/!dark eldar warrior/incubus/"
_DE_SKIN = {"*": (0.80, 0.74, 0.70, 1.0), "Eyebrows": (0.1, 0.1, 0.1, 1.0), "Eyelashes": (0.1, 0.1, 0.1, 1.0)}
# O macacão ("combi M3") é pintado sobre o corpo da figura M3: os materiais
# de pele do corpo usam essa textura (a cabeça fica sob o elmo, em cor lisa).
_DE_COMBI = {m: _DE_TEX + "Dark eldar combi M3 diff.jpg" for m in
	("torso", "SkinArm", "SkinForearm", "SkinHand", "SkinHip", "SkinLeg", "SkinNeck", "SkinTorso", "Fingernails")}
# A pintura do guerreiro traz áreas chapadas em verde-limão (marcação do
# autor; a do Íncubo não tem): viram o cinza da armadura.
_DE_RECOLOR = {_DE_TEX + "placa dif.jpg": [((0.73, 1.0, 0.0), 0.35, (0.13, 0.13, 0.15))]}
# A placa da frente do quadril (pendurada na frente das coxas, acima dos
# joelhos) vai inteira com o quadril (as outras peças soltas vão com um osso
# só: rigid_parts).
_DE_RIGID = [((0.42, 0.0, 0.29), (0.58, 0.24, 0.46), "hip")]
INFANTRY["dark_eldar_warrior"] = {
	"civ": "dark_eldar", "src": _DE_LIB + "Dark eldar armor.obj",
	"with": [_DE_LIB + "Warrior dark eldar helmet.obj", _DE_LIB + "glove dark eldar.obj"],
	"tex": [dict(_DE_COMBI, placa=_DE_TEX + "placa dif.jpg",
		Fingers=_DE_TEX + "glove_dark_eldar_color.jpg", Hand=_DE_TEX + "glove_dark_eldar_color.jpg")],
	"recolor": _DE_RECOLOR, "rigid": _DE_RIGID,
	"colors": _DE_SKIN,
	"height": 1.05, "pose": "T", "tris": 5000, "atlas": 1024,
}
# Íncubo: a mesma armadura com a pintura do Íncubo, elmo, enfeites e luvas dele.
INFANTRY["dark_eldar_incubus"] = {
	"civ": "dark_eldar", "src": _DE_LIB + "Dark eldar armor.obj",
	"with": [_DE_LIB + "Bonus Incubus/Warrior Incubus Helmet.obj", _DE_LIB + "Bonus Incubus/Warrior Incubus deco.obj",
		_DE_LIB + "Warrior Incubus Glove M3.obj"],
	"tex": [dict(_DE_COMBI, placa=_DE_TEX + "armor DE incibi diff.jpg")],
	"rigid": _DE_RIGID,
	"colors": _DE_SKIN,
	"height": 1.08, "pose": "T", "tris": 5000, "atlas": 1024,
}
# Wych (Lellith): a figura com a roupa, a máscara e a calcinha do pacote.
_WYCH = "79_runtime_wych_sucubus_dark_eldar/runtime/Libraries/Character/40K/Eldar/Dark Eldar/"
INFANTRY["dark_eldar_wych"] = {
	"civ": "dark_eldar", "src": _WYCH + "!Lellith complet.obj",
	"with": [_WYCH + "Cloth dark eldar.obj", _WYCH + "Mask S3 lellith.obj", _WYCH + "S3 Pantie.obj"],
	# O rabo de cavalo da máscara é um cartão plano feito para transparência:
	# sem ela vira uma placa saindo da nuca.
	"drop_materials": ["hair"],
	# A faixa de pano entre as pernas (acima dos joelhos) vai com o quadril.
	"rigid": [((0.45, 0.35, 0.34), (0.55, 0.85, 0.5), "hip")],
	"height": 1.0, "pose": "T", "tris": 5000, "atlas": 1024,
}
# Yvraine: a armadura (com o corpo), o elmo e o cabelo.
_YV = "92_runtime_yvraine_dark_eldar/runtime/"
_YV_LIB = _YV + "Libraries/Character/40K/Eldar/Dark Eldar/Ivraine/"
_YV_TEX = _YV + "textures/!    !!! W40k/!dark eldar warrior/Ivraine/"
INFANTRY["dark_eldar_yvraine"] = {
	"civ": "dark_eldar", "src": _YV_LIB + "Ivrane Armor.obj",
	# O cabelo (hair Ivraine.obj) é todo feito de cartões para transparência
	# (viram placas e hastes soltas): fica de fora; o elmo cobre a cabeça.
	"with": [_YV_LIB + "Helmet Ivraine.obj"],
	# O elmo traz um pedaço solto bem atrás dos pés (y > 0,6, perto do chão).
	"drop_boxes": [((0.0, 0.6, 0.0), (1.0, 1.0, 0.4))],
	"tex": [{"armor": _YV_TEX + "armor Ivraine color.jpg", "plates": _YV_TEX + "armor Ivraine color.jpg",
		"Edge": _YV_TEX + "armor Ivraine color.jpg", "leather": _YV_TEX + "armor Ivraine color.jpg",
		"Cloth": _YV_TEX + "Ivraine catsuit_color.jpg", "combi": _YV_TEX + "Ivraine catsuit_color.jpg",
		"sole": _YV_TEX + "foot_Ivraine_color.jpg", "SkinTorso": _YV_TEX + "Ivraine-Body-1.jpg",
		"SkinNeck": _YV_TEX + "Ivraine-Body-1.jpg", "SkinHead": _YV_TEX + "Ivraine Head-1.jpg",
		"SkinScalp": _YV_TEX + "Ivraine Head-1.jpg"}],
	"colors": _DE_SKIN,
	"height": 1.08, "pose": "T", "tris": 6000, "atlas": 1024,
}

# Caos: demônio (Tripo, curvado, garras compridas) e zumbi (curvado, braços
# caídos à frente). Mãos e cotovelos medidos no modelo.
INFANTRY["chaos_daemon"] = {
	"civ": "chaos", "src": "tripo_convert_71fd91c1_a2e2_49d5_af5c_a4e4359fac2e/tripo_convert_71fd91c1-a2e2-49d5-af5c-a4e4359fac2e.obj",
	"height": 1.4, "anim_scale": 1.4, "center": (0.5, 0.55),
	"pose": {"hand_R": (0.08, 0.15, 0.30), "elbow_R": (0.12, 0.30, 0.60),
		"hand_L": (0.92, 0.15, 0.30), "elbow_L": (0.85, 0.30, 0.60)},
	# As garras (compridas, até perto do chão) vão inteiras com as mãos: sem
	# isso pegam peso das pernas e esticam.
	# A garra de dentro de cada mão se curva na frente da perna: tudo bem à
	# frente (y < 0,2) nessa altura também é garra.
	"rigid": [((0.0, 0.0, 0.12), (0.17, 0.45, 0.5), "hand_R"), ((0.83, 0.0, 0.12), (1.0, 0.45, 0.5), "hand_L"),
		((0.0, 0.0, 0.12), (0.5, 0.2, 0.5), "hand_R"), ((0.5, 0.0, 0.12), (1.0, 0.2, 0.5), "hand_L")],
	"tris": 5000, "atlas": 1024,
}
INFANTRY["chaos_zombie"] = {
	"civ": "chaos", "src": "zombie/source/new_thin_zombie.blend",
	"height": 1.0, "center": (0.45, 0.55),
	"pose": {"hand_R": (0.06, 0.12, 0.43), "elbow_R": (0.06, 0.30, 0.62),
		"hand_L": (0.72, 0.12, 0.32), "elbow_L": (0.78, 0.35, 0.60)},
	"tex": ["zombie/textures/new_thin_zombie.png"],
	"tris": 3500, "atlas": 512,
}
INFANTRY["tau_shasui"] = {
	"civ": "tau", "src": _TAU + "Character/40k/Empire TAU/!Firewarior Tau Officer LOW pol.obj",
	"with": [_TAU_BUILD + "Props/W40K/TAU EMPIRE/Casque officer Tau.obj"],
	"height": 1.08, "pose": "T", "tris": 4000, "atlas": 1024,
}


def log(*a):
	print("@@", *a, flush=True)


def bounds(objs):
	return em.bounds(objs)


def import_reference():
	"""Esqueleto Biped e corpo do jogo; devolve (armature, corpo)."""
	before = set(bpy.context.scene.objects)
	bpy.ops.wm.collada_import(filepath=REFERENCE)
	new = [o for o in bpy.context.scene.objects if o not in before]
	arm = next(o for o in new if o.type == "ARMATURE")
	body = next(o for o in new if o.type == "MESH")
	for o in new:
		if o not in (arm, body):
			bpy.data.objects.remove(o, do_unlink=True)
	return arm, body


def world_bounds(o):
	dg = bpy.context.evaluated_depsgraph_get()
	e = o.evaluated_get(dg)
	m = e.to_mesh()
	lo, hi = Vector((1e18,) * 3), Vector((-1e18,) * 3)
	for v in m.vertices:
		w = o.matrix_world @ v.co
		for i in range(3):
			lo[i] = min(lo[i], w[i])
			hi[i] = max(hi[i], w[i])
	e.to_mesh_clear()
	return lo, hi


def fraction(lo, hi, f):
	return Vector(lo[i] + f[i] * (hi[i] - lo[i]) for i in range(3))


def aim_bone(arm, name, target, stretch=False):
	"""Gira o osso (em pose) para a cabeça dele apontar para target. Com
	stretch, o osso também cresce (escala uniforme) até a ponta chegar lá: a
	junta seguinte (filha) cai em target."""
	pb = arm.pose.bones[name]
	bpy.context.view_layer.update()
	head = pb.head.copy()
	rest = pb.bone.matrix_local
	direction = (target - head).normalized()
	rest_dir = (rest.to_3x3() @ Vector((0, 1, 0))).normalized()
	turn = rest_dir.rotation_difference(direction).to_matrix().to_4x4()
	m = turn @ Matrix(rest.to_3x3()).to_4x4()
	if stretch:
		m = m @ Matrix.Scale((target - head).length / pb.bone.length, 4)
	m.translation = head
	pb.matrix = m
	bpy.context.view_layer.update()


def pose_arms(arm, char, pose, stretch=True):
	"""Leva os braços do esqueleto até a pose do personagem. Com stretch, o
	braço e o antebraço crescem ou encolhem até o cotovelo e o pulso medidos
	(braços compridos: zumbi, garras do demônio); sem isso o osso da mão fica
	no meio do antebraço e a mão de verdade pega peso de outra parte."""
	lo, hi = bounds([char])
	size = hi - lo
	verts = [v.co for v in char.data.vertices]
	for side, sign in (("L", 1.0), ("R", -1.0)):
		if pose == "T":
			# Ponta dos dedos: os vértices mais afastados do centro, nesse lado.
			far = max(sign * v.x for v in verts)
			tips = [v for v in verts if sign * v.x > far - 0.02 * size.x]
			tip = sum(tips, Vector()) / len(tips)
			shoulder = arm.pose.bones["arm_" + side].head
			# Cotovelo e mão em linha reta, na proporção dos ossos do jogo.
			b = arm.data.bones
			upper, fore, hand = b["arm_" + side].length, b["forearm_" + side].length, b["hand_" + side].length
			finger = b["finger_" + side].length + b["fingertip_" + side].length
			total = upper + fore + hand + finger
			elbow = shoulder + (tip - shoulder) * (upper / total)
			wrist = shoulder + (tip - shoulder) * ((upper + fore) / total)
		else:
			def at(key):
				return fraction(lo, hi, pose[key + "_" + side])
			elbow, wrist = at("elbow"), at("hand")
			tip = wrist + (wrist - elbow).normalized() * 0.3
		aim_bone(arm, "arm_" + side, elbow, stretch)
		aim_bone(arm, "forearm_" + side, wrist, stretch)
		aim_bone(arm, "hand_" + side, tip)
		log("   braço %s: cotovelo %s mão %s" % (side, [round(c, 2) for c in elbow], [round(c, 2) for c in wrist]))


def transfer_weights(body, char):
	"""Pesos dos ossos: do corpo do jogo (na pose atual) para o personagem."""
	em.select([char])
	for g in body.vertex_groups:
		char.vertex_groups.new(name=g.name)
	mod = char.modifiers.new("pesos", "DATA_TRANSFER")
	mod.object = body
	mod.use_vert_data = True
	mod.data_types_verts = {"VGROUP_WEIGHTS"}
	mod.vert_mapping = "POLYINTERP_NEAREST"
	mod.layers_vgroup_select_src = "ALL"
	mod.layers_vgroup_select_dst = "NAME"
	bpy.ops.object.modifier_apply(modifier=mod.name)
	# O jogo usa até 4 ossos por vértice.
	bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
	bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
	# Os grupos vazios ficam: o jogo só cria pontos de encaixe (weapon_R,
	# head...) para as juntas da lista da pele, como no corpo do jogo.
	used = {e.group for v in char.data.vertices for e in v.groups if e.weight > 0}
	log("   pesos de %d ossos (%d juntas na pele)" % (len(used), len(char.vertex_groups)))


def hip_blend(arm, char):
	"""Pélvis: perto da linha do meio, entre a virilha e a cintura, o peso
	passa aos poucos para o osso do quadril. Sem isso, a virilha e as placas
	de trás pegam 100% de uma coxa num vértice e 100% da outra no vizinho e
	rasgam quando as pernas se afastam (os pesos vêm da superfície mais perto
	no corpo do jogo, que não tem essas peças)."""
	hip = (arm.matrix_world @ arm.data.bones["hip"].head_local).z
	width = 0.09 * hip
	group = char.vertex_groups.get("hip") or char.vertex_groups.new(name="hip")
	index = group.index
	count = 0
	for v in char.data.vertices:
		x, z = abs(v.co.x), v.co.z
		if x >= width or not 0.5 * hip <= z <= 1.12 * hip:
			continue
		# 1 na linha do meio e no miolo da faixa de altura; cai até 0 nas bordas.
		t = (1 - x / width) * min(1.0, (z - 0.5 * hip) / (0.1 * hip), (1.12 * hip - z) / (0.1 * hip))
		if t <= 0:
			continue
		old = 0.0
		for g in v.groups:
			if g.group == index:
				old = g.weight
			g.weight *= 1 - t
		group.add([v.index], old * (1 - t) + t, "REPLACE")
		count += 1
	em.select([char])
	bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
	bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
	log("   pélvis: %d vértices passam (em parte) para o quadril" % count)


def rigid_parts(char, limit):
	"""Peças soltas pequenas (diagonal da caixa < limit x altura: lâminas,
	espinhos, ombreiras, placas) vão inteiras com o osso que mais pesa nelas,
	como placas de armadura: com peso misturado entre ossos que se afastam
	(braço e tronco, as duas coxas) elas esticam."""
	import bmesh
	bm = bmesh.new()
	bm.from_mesh(char.data)
	bm.verts.ensure_lookup_table()
	height = max(v.co.z for v in bm.verts) - min(v.co.z for v in bm.verts)
	names = {g.index: g.name for g in char.vertex_groups}
	seen = set()
	parts = moved = 0
	for start in bm.verts:
		if start.index in seen:
			continue
		comp, stack = [], [start]
		seen.add(start.index)
		while stack:
			v = stack.pop()
			comp.append(v.index)
			for e in v.link_edges:
				w = e.other_vert(v)
				if w.index not in seen:
					seen.add(w.index)
					stack.append(w)
		co = [bm.verts[i].co for i in comp]
		diag = (Vector([max(c[k] for c in co) for k in range(3)]) - Vector([min(c[k] for c in co) for k in range(3)])).length
		if diag >= limit * height:
			continue
		total = {}
		for i in comp:
			for g in char.data.vertices[i].groups:
				total[g.group] = total.get(g.group, 0.0) + g.weight
		if not total:
			continue
		best = max(total, key=total.get)
		for g in char.vertex_groups:
			g.remove(comp)
		char.vertex_groups[names[best]].add(comp, 1.0, "REPLACE")
		parts += 1
		moved += len(comp)
	bm.free()
	log("   %d peças soltas pequenas (%d vértices) presas a um osso só" % (parts, moved))


LEFT_LEG = {"thigh_L", "leg_L", "foot_L"}
RIGHT_LEG = {"thigh_R", "leg_R", "foot_R"}
ARMS = {"forearm_L", "hand_L", "finger_L", "fingertip_L", "forearm_R", "hand_R", "finger_R", "fingertip_R"}


def split_legs(char, limit):
	"""Apaga os triângulos que ligam a perna esquerda à direita abaixo de
	limit x altura (botas e coxas encostadas, que o arquivo emenda) e os que
	ligam antebraço ou mão a uma perna (mão emendada na coxa): eles sempre
	rasgam quando as pernas ou os braços se mexem."""
	import bmesh
	names = {g.index: g.name for g in char.vertex_groups}
	side = {}
	for v in char.data.vertices:
		if v.groups:
			g = max(v.groups, key=lambda g: g.weight)
			name = names[g.group]
			side[v.index] = "L" if name in LEFT_LEG else "R" if name in RIGHT_LEG else "A" if name in ARMS else None
	bm = bmesh.new()
	bm.from_mesh(char.data)
	top = limit * max(v.co.z for v in bm.verts)
	def bridge(f):
		sides = {side.get(v.index) for v in f.verts}
		return ({"L", "R"} <= sides and f.calc_center_median().z < top) or ("A" in sides and sides & {"L", "R"})
	bad = [f for f in bm.faces if bridge(f)]
	if bad:
		bmesh.ops.delete(bm, geom=bad, context="FACES")
		bm.to_mesh(char.data)
	bm.free()
	log("   %d triângulos emendando as pernas (ou mão e perna) apagados" % len(bad))


def rigid(char, boxes):
	"""Vértices dentro de cada caixa: peso 1 no osso dela, nos outros 0."""
	if not boxes:
		return
	lo, hi = bounds([char])
	for a, b, bone in boxes:
		p0, p1 = fraction(lo, hi, a), fraction(lo, hi, b)
		group = char.vertex_groups.get(bone) or char.vertex_groups.new(name=bone)
		inside = [v.index for v in char.data.vertices if all(p0[i] <= v.co[i] <= p1[i] for i in range(3))]
		for g in char.vertex_groups:
			g.remove(inside)
		group.add(inside, 1.0, "REPLACE")
		log("   %d vértices presos em %s" % (len(inside), bone))


def recolor(cfg):
	"""Copia texturas com cores chapadas trocadas ("recolor": {textura:
	[((r, g, b), tolerância, (r, g, b)), ...]}, cores de 0 a 1) para
	<trabalho>/_recolor/ e aponta o "tex" do personagem para a cópia."""
	import numpy as np
	swap = {}
	for rel, rules in cfg.get("recolor", {}).items():
		img = bpy.data.images.load(os.path.join(WORK, rel))
		w, h = img.size
		px = np.empty(w * h * 4, dtype=np.float32)
		img.pixels.foreach_get(px)
		px = px.reshape(-1, 4)
		total = 0
		for src, tol, dst in rules:
			hit = np.all(np.abs(px[:, :3] - np.array(src, dtype=np.float32)) <= tol, axis=1)
			px[hit, :3] = dst
			total += int(hit.sum())
		out = os.path.join(WORK, "_recolor", os.path.basename(rel).rsplit(".", 1)[0] + ".png")
		os.makedirs(os.path.dirname(out), exist_ok=True)
		img.pixels.foreach_set(px.ravel())
		img.filepath_raw = out
		img.file_format = "PNG"
		img.save()
		bpy.data.images.remove(img)
		swap[rel] = os.path.relpath(out, WORK)
		log("   %s: %d pixels trocados" % (os.path.basename(rel), total))
	if swap:
		cfg = dict(cfg)
		cfg["tex"] = [{k: swap.get(v, v) for k, v in t.items()} if isinstance(t, dict) else swap.get(t, t) for t in cfg.get("tex", [])]
	return cfg


def drop_materials(infos, names):
	"""Apaga as faces dos materiais citados (cartões de cabelo etc.)."""
	import bmesh
	for i in infos:
		o = i["obj"]
		bad = {n for n, m in enumerate(o.data.materials) if m and m.name.rsplit(".", 1)[0] in names}
		if not bad:
			continue
		bm = bmesh.new()
		bm.from_mesh(o.data)
		faces = [f for f in bm.faces if f.material_index in bad]
		bmesh.ops.delete(bm, geom=faces, context="FACES")
		bm.to_mesh(o.data)
		bm.free()
		log("   %s: %d faces de %s fora" % (o.name, len(faces), sorted(names)))


def drop_boxes(infos, boxes):
	"""Apaga as faces com o centro dentro das caixas (frações da caixa do
	modelo inteiro, como em "rigid"): peças soltas fora do lugar."""
	import bmesh
	lo, hi = bounds([i["obj"] for i in infos])
	for a, b in boxes:
		p0, p1 = fraction(lo, hi, a), fraction(lo, hi, b)
		for i in infos:
			o = i["obj"]
			bm = bmesh.new()
			bm.from_mesh(o.data)
			faces = [f for f in bm.faces if all(p0[k] <= f.calc_center_median()[k] <= p1[k] for k in range(3))]
			if faces:
				bmesh.ops.delete(bm, geom=faces, context="FACES")
				bm.to_mesh(o.data)
				log("   %s: %d faces soltas fora" % (o.name, len(faces)))
			bm.free()


def build(name, cfg):
	log("=====", name)
	cfg = recolor(cfg)
	em.CIV = cfg["civ"]
	em.load(os.path.join(WORK, cfg["src"]), cfg)
	for extra in cfg.get("with", []):
		# Peças à parte na mesma cena (capacete do Poser): entram no corpo.
		bpy.ops.wm.obj_import(filepath=os.path.join(WORK, extra))
	infos = em.prepare(cfg)
	if cfg.get("drop_materials"):
		drop_materials(infos, set(cfg["drop_materials"]))
	if cfg.get("drop_boxes"):
		drop_boxes(infos, cfg["drop_boxes"])
	drop = cfg.get("drop")
	for i in [i for i in infos if drop and drop(i)]:
		bpy.data.objects.remove(i["obj"], do_unlink=True)
		infos.remove(i)
	objs = [i["obj"] for i in infos]
	for o in objs:
		# Pesos de um esqueleto próprio do arquivo (.blend com armadura): saem,
		# os do jogo vêm do corpo de referência.
		o.vertex_groups.clear()

	# Altura e lugar: pés em z = 0, centro em x = y = 0 (depois vem o corpo do jogo).
	lo, hi = bounds(objs)
	length = (hi - lo).length
	# Solda os vértices repetidos (o glTF separa cada triângulo).
	for o in objs:
		em.clean(o, 1e-5 * length, 0.004 * length)
	before = em.decimate(objs, cfg["tris"], 40)
	em.select(objs)
	if len(objs) > 1:
		bpy.ops.object.join()
	char = bpy.context.view_layer.objects.active
	char.name = char.data.name = name
	em.only_triangles(char)

	arm, body = import_reference()
	blo, bhi = world_bounds(body)
	lo, hi = bounds([char])
	scale = (bhi.z - blo.z) * cfg.get("height", 1.0) / ((hi.z - lo.z) * cfg.get("top", 1.0))
	cx, cy = cfg.get("center", (0.5, 0.5))
	middle = fraction(lo, hi, (cx, cy, 0.0))
	place = Matrix.Scale(scale, 4) @ Matrix.Translation(-middle)
	char.data.transform(place)
	# O corpo do jogo tem o centro do quadril em y ~ 0: o personagem também.
	lo, hi = bounds([char])
	log("   %d -> %d tris, altura %.2f (corpo do jogo %.2f)" % (before, em.tri_count(char), hi.z - lo.z, bhi.z - blo.z))
	if cfg.get("anim_scale"):
		# Personagem maior que o corpo do jogo: o esqueleto (e o corpo que dá
		# os pesos) cresce junto, a partir do chão, para as juntas caírem no
		# lugar das do personagem. As animações dele são as de
		# tools/animation/scale_anims.py na mesma escala.
		k = cfg["anim_scale"]
		for o in (arm, body):
			world = o.matrix_world.copy()
			o.parent = None
			o.matrix_world = Matrix.Scale(k, 4) @ world
		bpy.context.view_layer.update()
		em.select([arm, body])
		bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
		log("   esqueleto na escala %.2f" % k)

	em.select([arm])
	bpy.ops.object.mode_set(mode="POSE")
	pose_arms(arm, char, cfg["pose"], cfg.get("stretch_arms", True))
	bpy.ops.object.mode_set(mode="OBJECT")
	transfer_weights(body, char)
	if cfg.get("hip_blend", True):
		hip_blend(arm, char)
	if cfg.get("rigid_parts", 0.3):
		rigid_parts(char, cfg.get("rigid_parts", 0.3))
	if cfg.get("split_legs", 0.4):
		split_legs(char, cfg.get("split_legs", 0.4))
	bpy.data.objects.remove(body, do_unlink=True)
	rigid(char, cfg.get("rigid", []))

	# A pose vira o repouso do esqueleto (pose de ligação do .dae).
	em.select([arm])
	bpy.ops.object.mode_set(mode="POSE")
	bpy.ops.pose.select_all(action="SELECT")
	bpy.ops.pose.armature_apply(selected=False)
	bpy.ops.object.mode_set(mode="OBJECT")

	# Atlas de cor (como os veículos), depois o esqueleto.
	texture = os.path.join(MOD, "art", "textures", "skins", "skeletal", cfg["civ"], name + ".png")
	em.unwrap_and_bake([char], cfg, name, texture)
	char.parent = arm
	mod = char.modifiers.new("Armature", "ARMATURE")
	mod.object = arm
	em.select([char])
	bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))

	path = os.path.join(MOD, "art", "meshes", "skeletal", cfg["civ"], name + ".dae")
	os.makedirs(os.path.dirname(path), exist_ok=True)
	em.select([arm, char])
	bpy.ops.wm.collada_export(filepath=path, selected=True, include_children=True, include_armatures=True,
		apply_modifiers=False, triangulate=True, use_texture_copies=False, deform_bones_only=False)
	text = open(path, encoding="utf-8").read()
	if text.count("<triangles") != 1 or "<controller" not in text:
		sys.exit("%s: esperava um <triangles> e um <controller>" % path)
	lo, hi = bounds([char])
	return {"tris_original": before, "tris": em.tri_count(char), "min": [round(c, 3) for c in lo],
		"max": [round(c, 3) for c in hi], "mesh": "skeletal/%s/%s.dae" % (cfg["civ"], name),
		"texture": "skeletal/%s/%s.png" % (cfg["civ"], name)}


def main():
	done = {}
	for name, cfg in INFANTRY.items():
		if ONLY and name not in ONLY:
			continue
		bpy.ops.wm.read_factory_settings(use_empty=True)
		done[name] = build(name, cfg)
		log("  ", name, "->", done[name]["mesh"])
	# Relido agora: outra exportação (export_models.py) pode ter gravado nele.
	report = json.load(open(REPORT_PATH, encoding="utf-8")) if os.path.isfile(REPORT_PATH) else {}
	report.update(done)
	with open(REPORT_PATH, "w", encoding="utf-8") as f:
		json.dump(report, f, indent="\t", sort_keys=True)
		f.write("\n")


main()
