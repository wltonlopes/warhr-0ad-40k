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
# skirt   (padrão sem) meia largura, em fração da altura do quadril, do pano
#         da frente que pende do quadril em vez de esticar entre as pernas
#         (skirt_blend(); hábito dos Dark Angels, tabardos)
# split_legs (padrão 0,4) apaga os triângulos que ligam as duas pernas abaixo
#         dessa fração da altura (split_legs()); 0 desliga
# tear_arms (padrão False) apaga as emendas entre braço/mão/arma e tronco
#         (tear_arms(); modelos de uma peça só numa pose de combate)
# rigid   [((x0, y0, z0), (x1, y1, z1), osso)]: o que estiver na caixa vai
#         inteiro com o osso (arma longa, objeto na mão)
#
# Frações da caixa do modelo já virado: x 0 = -X (lado direito do personagem)
# a 1 = +X (esquerdo); y 0 = frente a 1 = costas; z 0 = pés a 1 = topo.
# with    outros arquivos .obj da mesma cena que entram no corpo (capacete)
# rigid_arms (padrão False) braços de armadura: cada segmento inteiro num osso
#         (rigid_arms(); dobram só no cotovelo e no pulso)
# arm_weights (padrão False) pesos dos braços da pose T refeitos ao longo
#         deles (arm_weights(); braços grossos)
# widen   (padrão False) esqueleto e corpo do jogo alargados até o tronco e as
#         ombreiras do personagem (widen(); Astartes, Ogryn: corpo largo)
# tris    limite de triângulos; atlas: lado da textura
INFANTRY = {}

# Modelos Tripo do usuário (os .zip ficam em refs/fps/ no warhr;
# extraídos na pasta de trabalho dl_ork/ e dl_eldar/).
#
# Chefão Ork em mega-armadura (Evil Sunz, vermelha): canhão no braço direito,
# garra de força no esquerdo, mastro de troféus com chifres nas costas, sobre
# uma peanha de miniatura (sai: drop_boxes). Esqueleto e animações do
# Exterminador (escala 1,4: art/variants/biped/terminator/...).
_ORK = "dl_ork/tripo_convert_49ff9cda-4770-4281-804e-29ab18a295f3.obj"
INFANTRY["ork_warboss"] = {
	"civ": "orks", "src": _ORK,
	"drop_boxes": [((0.0, 0.0, 0.0), (1.0, 1.0, 0.06))],
	"height": 1.5, "anim_scale": 1.4, "top": 0.76, "center": (0.5, 0.55),
	"pose": {"hand_R": (0.10, 0.28, 0.45), "elbow_R": (0.20, 0.50, 0.53),
		"hand_L": (0.88, 0.30, 0.42), "elbow_L": (0.76, 0.50, 0.50)},
	# Canhão e garra vão inteiros com a mão; o mastro de troféus, com o peito.
	"rigid": [((0.0, 0.0, 0.33), (0.22, 0.62, 0.56), "hand_R"), ((0.74, 0.0, 0.28), (1.0, 0.62, 0.55), "hand_L"),
		((0.15, 0.3, 0.80), (0.85, 1.0, 1.0), "chest")],
	"split_legs": 0.25,
	"tris": 9000, "atlas": 1024,
}

# Garoto Ork: o mesmo modelo, menor, no esqueleto do Astartes (escala 1,25:
# art/variants/biped/astartes/...). As cores de clã saem de tools/recolor.py.
INFANTRY["ork_boy"] = dict(INFANTRY["ork_warboss"], height=0.85, anim_scale=0.85, tris=6000)

# Guerreiro Eldar de armadura vermelha (Aspecto), fuzil nas duas mãos, elmo
# com crista alta. Esqueleto e animações de fuzil do jogo (biped/assault_rifle).
_ELDAR = "dl_eldar/tripo_convert_07f98049-8a54-46ee-9a2d-d3987bc5dc83.obj"
INFANTRY["eldar_aspect_warrior"] = {
	"civ": "eldar", "src": _ELDAR,
	"height": 1.1, "top": 0.9, "center": (0.45, 0.62),
	"pose": {"hand_R": (0.25, 0.45, 0.57), "elbow_R": (0.12, 0.56, 0.62),
		"hand_L": (0.55, 0.30, 0.52), "elbow_L": (0.68, 0.52, 0.60)},
	# O fuzil (à frente do peito) vai inteiro com a mão direita.
	"rigid": [((0.28, 0.0, 0.38), (1.0, 0.42, 0.62), "hand_R")],
	# Modelo de uma peça só: o fuzil encosta na cintura e os braços no
	# flanco; sem cortar essas emendas, viram placas esticadas ao mover o
	# braço (tear_arms()).
	"tear_arms": True,
	"tris": 7000, "atlas": 1024,
}


# Lote 2 (dez/2026): quatro modelos Tripo em pose T, sem arma na mão (a arma
# entra como prop em weapon_R). "keep_texture": sem redução de polígonos e sem
# atlas novo; ficam os UVs e a textura originais (1024x1024), na qualidade em
# que vieram. "center": "auto" mede o meio do tronco na altura do quadril
# (o cabelo da Banshee e as cristas dos elmos puxariam o meio da caixa).
# Pastas de trabalho: dl_eldarw/, dl_54f14cfc/, dl_5e8a655c/, dl_00d15242/
# (os .zip de mesmo nome na raiz do mod).
_TPOSE = {"pose": "T", "center": "auto", "keep_texture": True, "tris": None}
# Vingador Implacável (azul, elmo de crista alta): fuzil.
INFANTRY["eldar_dire_avenger"] = dict(_TPOSE, civ="eldar",
	src="dl_eldarw/tripo_convert_c5b334df-3b52-46d3-9fa1-117ebd424785.obj",
	tex_file="dl_eldarw/eldar_warrior_3d_model_basecolor.jpg", height=1.1, top=0.86)
# Banshee Uivante (branca, máscara e cabelo vermelho): espada.
INFANTRY["eldar_banshee"] = dict(_TPOSE, civ="eldar",
	src="dl_54f14cfc/tripo_convert_a740aab6-e467-46f7-b10a-958d59cb23d5.obj",
	tex_file="dl_54f14cfc/54f14cfc-8c66-4a72-a9b0-4f036f44fc18_basecolor.jpg", height=1.05, top=0.94)
# Escorpião Assaltante (verde, elmo com crista curva): espada-serra.
INFANTRY["eldar_scorpion"] = dict(_TPOSE, civ="eldar",
	src="dl_5e8a655c/tripo_convert_445a2fcb-6dc8-4426-8794-20b25c0b8ee2.obj",
	tex_file="dl_5e8a655c/5e8a655c-7bc3-4b49-90e8-1fdcdb7403f6_basecolor.jpg", height=1.1, top=0.9)
# Garoto Ork (couro, pele verde): esqueleto Astartes (1,25), como o ork_boy.
INFANTRY["ork_boy_t"] = dict(_TPOSE, civ="orks",
	src="dl_00d15242/tripo_convert_74d919b0-8ace-4a66-99f5-c428795d4fff.obj",
	tex_file="dl_00d15242/00d15242-8c6d-4aed-837a-dfa8b571c60a_basecolor.jpg", height=0.85, anim_scale=0.85, top=0.99)

# Lote 3: pastas dl_5a5f8862/, dl_orcw/ ("orc warrior 3d model.zip") e
# dl_vespid/ ("insectoid creature 3d model.zip").
# Gretchin (grot): pequeno, orelhas e óculos; esqueleto e animações na escala
# 0,7 (tools/rig/scale_anims.py grot 0.7 ...).
INFANTRY["ork_grot"] = dict(_TPOSE, civ="orks",
	src="dl_5a5f8862/tripo_convert_7750027d-65bd-4a4d-907c-da878683bf64.obj",
	tex_file="dl_5a5f8862/5a5f8862-b664-4a4b-b1c5-bc3e811dfaac_basecolor.jpg", height=0.55, anim_scale=0.55, top=0.97)
# Nob Ork (armadura de sucata, estandarte de caveira, troféus acima da
# cabeça): esqueleto do Exterminador (1,4).
INFANTRY["ork_nob"] = dict(_TPOSE, civ="orks",
	src="dl_orcw/tripo_convert_f5842512-1dd9-4ad0-8ea2-d0329946f315.obj",
	tex_file="dl_orcw/orc_warrior_3d_model_basecolor.jpg", height=1.2, anim_scale=1.2, top=0.86)
# Vespid Stingwing (auxiliar dos T'au): as quatro asas são peças soltas que
# passam das mãos; a pose T é medida só na peça principal ("tips_main") e as
# peças atrás do corpo vão inteiras com o peito ("islands").
INFANTRY["tau_vespid"] = dict(_TPOSE, civ="tau",
	src="dl_vespid/tripo_convert_1edef5e9-13df-484b-9dfc-babf18d355c5.obj",
	tex_file="dl_vespid/tripo_image_1edef5e9-13df-484b-9dfc-babf18d355c5_0_0.jpg", height=1.05, top=0.95,
	tips_main=True, islands=[((0.0, 0.42, 0.45), (1.0, 1.0, 1.0), "chest")])

# Lote 4: pastas dl_krieg/ (death_corp_krig.zip), dl_firew/ (firewarrior.zip)
# e dl_kroot/ (kroot.zip).
# Guarda do Corpo da Morte de Krieg (sobretudo, capacete e máscara de gás):
# substitui o krieg_guardsman antigo no Guarda e no Granadeiro.
INFANTRY["imperial_krieg"] = dict(_TPOSE, civ="imperial",
	src="dl_krieg/tripo_convert_1074c2c4-cba8-440b-bd33-ec28a30bc3df.obj",
	tex_file="dl_krieg/soldier_character_3d_model_basecolor.jpg", height=1.0, top=0.99)
# Guerreiro do Fogo T'au (armadura ocre, elmo com antena).
INFANTRY["tau_fire_warrior_t"] = dict(_TPOSE, civ="tau",
	src="dl_firew/tripo_convert_f393dd68-5760-4eb9-a9cf-545b7df1a3f3.obj",
	tex_file="dl_firew/6d890583-72ba-4b74-96e9-164a7a50e9db_basecolor.jpg", height=0.92, top=0.95)
# Kroot (auxiliar dos T'au): alto, bico e penas-espinho na cabeça.
INFANTRY["tau_kroot"] = dict(_TPOSE, civ="tau",
	src="dl_kroot/tripo_convert_8a0099a1-b890-4892-a436-7b55ef4cc20e.obj",
	tex_file="dl_kroot/avian_humanoid_3d_model_basecolor.jpg", height=1.15, anim_scale=1.15, top=0.9)

# Lote 5: pastas dl_cadm/ (cardia_man_soldier.zip), dl_cadf/
# (cardia_woman_sodier.zip), dl_ogryn/ (ogrin.zip) e dl_sentinel/
# (sentimela.zip; a peanha da miniatura sai antes: sentinel_nobase.obj).
# Guardas de Cádia (homem e mulher): o actor sorteia um dos dois.
INFANTRY["imperial_cadian_m"] = dict(_TPOSE, civ="imperial",
	src="dl_cadm/tripo_convert_2a254876-bf94-441f-92ef-725d7db8f407.obj",
	tex_file="dl_cadm/79e1b11e-b00e-4b4b-a885-779e886400c7_basecolor.jpg", height=1.0, top=1.0)
INFANTRY["imperial_cadian_f"] = dict(_TPOSE, civ="imperial",
	src="dl_cadf/tripo_convert_3b52500c-9c7f-42c3-b94c-db9b0706875a.obj",
	tex_file="dl_cadf/soldier_character_3d_model_basecolor.jpg", height=0.96, top=1.0)
# Ogryn: ab-humano enorme; esqueleto do Exterminador (1,4).
INFANTRY["imperial_ogryn"] = dict(_TPOSE, civ="imperial",
	src="dl_ogryn/tripo_convert_a82cd3ee-ecf9-4ceb-9eef-07f5357eab66.obj",
	tex_file="dl_ogryn/61313d23-d9c3-4ae9-b4ea-3131a3a2b3ce_basecolor.jpg", height=1.65, anim_scale=1.65, top=1.0, widen=True, arm_weights=True)
# Sentinela: andador sem braços, de frente para -X (gira 90 graus). Cabine e
# multilaser vão inteiros com o quadril; as pernas seguem as do esqueleto do
# mech (escala 2,6: art/variants/biped/mech/...). Mãos do esqueleto dentro da
# cabine (não pegam nada).
INFANTRY["imperial_sentinel"] = {
	"civ": "imperial", "src": "dl_sentinel/sentinel_nobase.obj", "matrix": rot_z(90),
	"tex_file": "dl_sentinel/tripo_image_3b94d3f3-b55d-48e6-b127-107b1e9e8a4c_0_0.jpg", "keep_texture": True, "tris": None,
	"height": 2.6, "anim_scale": 2.6, "center": "auto",
	"pose": {"hand_R": (0.35, 0.45, 0.72), "elbow_R": (0.30, 0.55, 0.80),
		"hand_L": (0.65, 0.45, 0.72), "elbow_L": (0.70, 0.55, 0.80)},
	# Cabine no quadril (o peito gira e se inclina nas animações de tiro).
	# As pernas são feitas de muitas peças soltas: cada perna inteira vai com
	# a coxa (balança rígida a partir do quadril, sem se desmontar nas juntas).
	"rigid": [((0.0, 0.0, 0.46), (1.0, 1.0, 1.0), "hip"),
		((0.0, 0.0, 0.0), (0.5, 1.0, 0.46), "thigh_R"), ((0.5, 0.0, 0.0), (1.0, 1.0, 0.46), "thigh_L")],
	# Peças soltas que cruzam essas caixas vão inteiras pelo centro delas.
	"islands": [((0.0, 0.0, 0.46), (1.0, 1.0, 1.0), "hip"),
		((0.0, 0.0, 0.0), (0.5, 1.0, 0.46), "thigh_R"), ((0.5, 0.0, 0.0), (1.0, 1.0, 0.46), "thigh_L")],
	"split_legs": 0,
}

# Lote 6 (dez/2026, os .zip em refs/fps/): pastas dl_comissario/, dl_technoprist/,
# dl_chaos_cultista/, dl_chaos_spacemarine/, dl_necron_warrior/,
# dl_necron_overlord/ ("necron overlord 3d model.zip") e dl_skorpsh_necron/
# ("skorpsh_ necron.zip"). Todos em pose T, sem arma (a arma vai em weapon_R).
# Casacos, mantos e túnicas até o chão: split_legs 0 (não abre o pano entre as pernas).
INFANTRY["imperial_commissar"] = dict(_TPOSE, civ="imperial",
	src="dl_comissario/tripo_convert_ff89d7c2-4f22-41b8-b140-9f2543f9bb77.obj",
	tex_file="dl_comissario/comissario_basecolor.jpg", height=1.02, top=1.0, split_legs=0)
# Inquisitora do Ordo Hereticus (2026-12-30, tools/models/legion_kits.py): o
# chapéu vai inteiro com a cabeça e a capa pende das costas (cape()).
INFANTRY["imperial_inquisitor"] = dict(_TPOSE, civ="imperial", src="dl_legion/inquisitor/inquisitor.obj",
	tex_file="dl_legion/inquisitor/inquisitor_basecolor.jpg", height=1.04, top=0.93, split_legs=0, arm_weights=True, tris=9000,
	skirt=0.15, rigid=[((0.3, 0.0, 0.885), (0.7, 1.0, 1.0), "head")], cape=dict(hem=0.14, back=0.66, side=0.17, top=0.6, shoulder=0.8, follow=0.3))
# Tecnossacerdote (Engenheiro da Guarda): o braço mecânico passa da cabeça.
INFANTRY["imperial_techpriest"] = dict(_TPOSE, civ="imperial",
	src="dl_technoprist/tripo_convert_634d28e2-9d91-4330-bc6c-4bcfc87f91eb.obj",
	tex_file="dl_technoprist/technoprist_basecolor.jpg", height=1.0, top=0.9, split_legs=0)
INFANTRY["chaos_cultist_t"] = dict(_TPOSE, civ="chaos",
	src="dl_chaos_cultista/tripo_convert_f1c97018-553d-4db5-933e-793af64ff2eb.obj",
	tex_file="dl_chaos_cultista/chaos_cultista_basecolor.jpg", height=1.0, top=1.0)
# Lote dos humanos do Caos (2026-12-17, pose T, sem arma: as armas são props).
# Guerreiro do Caos (chaos_human_warrior.zip): o novo Cultista, máscara e ombreira com espinhos.
INFANTRY["chaos_warrior_t"] = dict(_TPOSE, civ="chaos",
	src="dl_chaos_warrior/tripo_convert_45849817-1123-416d-974c-00e7e4ebefd0.obj",
	tex_file="dl_chaos_warrior/chaos_human_warrior_basecolor.jpg", height=1.0, top=1.0)
# Herege trabalhador (heretic_labor.zip): capuz e correntes; o construtor do Caos.
INFANTRY["chaos_heretic_t"] = dict(_TPOSE, civ="chaos",
	src="dl_heretic_labor/tripo_convert_481322e1-742c-44cd-b057-390030477afb.obj",
	tex_file="dl_heretic_labor/heretic_labor_basecolor.jpg", height=1.0, top=1.0)
# Miliciano caótico (rebel_milicia.zip): uniforme vermelho de rebelde, joelheiras.
INFANTRY["chaos_militia_t"] = dict(_TPOSE, civ="chaos",
	src="dl_chaos_militia/tripo_convert_e8627fc7-67f6-4527-90a2-4b04e2aa45c3.obj",
	tex_file="dl_chaos_militia/rebel_milicia_basecolor.jpg", height=1.0, top=1.0)
# Exterminador do Caos da Legião Negra (chaos_terminator(somente BlackLegion).zip).
INFANTRY["chaos_terminator_t"] = dict(_TPOSE, civ="chaos",
	src="dl_chaos_terminator/tripo_convert_39dcfee5-b2be-4298-8c0a-ef4bef784fdb.obj",
	tex_file="dl_chaos_terminator/chaos_terminator_basecolor.jpg", height=1.65, anim_scale=1.65, top=0.95, widen=True, arm_weights=True)
# Fuzileiro do Caos (Legião Negra, chao_spacemarine_blacklegion.zip; o
# anterior era dl_chaos_spacemarine): os chifres passam do elmo.
INFANTRY["chaos_marine_t"] = dict(_TPOSE, civ="chaos",
	src="dl_csm_blacklegion/tripo_convert_d7262c0b-8fcb-4bc5-b1f7-3a5779a82ea2.obj",
	tex_file="dl_csm_blacklegion/chao_spacemarine_blacklegion_basecolor.jpg", height=1.5, anim_scale=1.5, top=0.93, widen=True, arm_weights=True)
# Berserker de Khorne (pose T, crista do elmo acima da cabeça, ombreiras
# vermelhas): corpo a corpo com o machado-serra (tools/models/chaos_chainaxe.py).
INFANTRY["chaos_berzerker_t"] = dict(_TPOSE, civ="chaos",
	src="dl_csm_berzeker/tripo_convert_329434a7-0a7b-440e-8e11-215fb1f57c96.obj",
	tex_file="dl_csm_berzeker/chao_spacemarine_bezerer_basecolor.jpg", height=1.5, anim_scale=1.5, top=0.88, widen=True, arm_weights=True)
# Legiões do Caos (lote 2026-12-22, kits triverse.ai da raiz do mod; peças
# separadas por tools/models/legion_kits.py em dl_legion/<peça>/): pose T,
# armas nos props. Altura relativa ao guarda como as unidades parecidas.
def _legion(piece, height, top=0.92, **kw):
	big = height > 1.2
	return dict(_TPOSE, civ="chaos", tris=5000, src="dl_legion/%s/%s.obj" % (piece, piece),
		tex_file="dl_legion/%s/%s_basecolor.jpg" % (piece, piece), height=height, top=top,
		**dict(dict(anim_scale=height, widen=True, arm_weights=True) if big else {}, **kw))
# Death Guard: Plague Marine (chifres e barriga inchada), Poxwalker (zumbi
# nu de chifres), Blightlord (Exterminador de bronze) e Deathshroud (capuz e manto).
INFANTRY["dg_plague_marine_t"] = _legion("dg_plague_marine", 1.55, 0.92)
INFANTRY["dg_poxwalker_t"] = _legion("dg_poxwalker", 1.0, 0.94)
INFANTRY["dg_blightlord_t"] = _legion("dg_blightlord", 1.7, 0.95)
INFANTRY["dg_deathshroud_t"] = _legion("dg_deathshroud", 1.7, 0.97, split_legs=0)
# World Eaters: Berzerker de Khorne, Eightbound (garras-serra), Jakhal (humano com machado).
INFANTRY["we_berzerker_t"] = _legion("we_berzerker", 1.5, 0.9)
INFANTRY["we_eightbound_t"] = _legion("we_eightbound", 1.7, 0.9)
INFANTRY["we_jakhal_t"] = _legion("we_jakhal", 1.0, 0.95)
# Word Bearers: Apóstolo Negro (túnica), Possuído, Gal Vorbak, Cultista Maldito e Comunhão Negra.
INFANTRY["wb_dark_apostle_t"] = _legion("wb_dark_apostle", 1.55, 0.92, split_legs=0)
INFANTRY["wb_possessed_t"] = _legion("wb_possessed", 1.6, 0.9)
INFANTRY["wb_gal_vorbak_t"] = _legion("wb_gal_vorbak", 1.6, 0.92)
INFANTRY["wb_cultist_t"] = _legion("wb_cultist", 1.0, 0.95)
INFANTRY["wb_dark_commune_t"] = _legion("wb_dark_commune", 1.0, 0.95, split_legs=0)
# Thousand Sons: Rubric Marine, Scarab Occult (Exterminador), Feiticeiro
# Exaltado (túnica), Mestre Infernal (manto e chifres) e o autômato Sekhetar.
INFANTRY["ts_rubric_t"] = _legion("ts_rubric", 1.5, 0.88)
INFANTRY["ts_scarab_occult_t"] = _legion("ts_scarab_occult", 1.7, 0.88)
INFANTRY["ts_exalted_sorcerer_t"] = _legion("ts_exalted_sorcerer", 1.55, 0.85, split_legs=0)
INFANTRY["ts_infernal_master_t"] = _legion("ts_infernal_master", 1.55, 0.9, split_legs=0)
INFANTRY["ts_sekhetar_t"] = _legion("ts_sekhetar", 1.35, 0.95)
# Rubric Marine novo (2026-12-30): armadura que não entorta (armour_joints), a
# mochila de esferas inteira no peito e a crista alta na cabeça; o tabardo
# pende do quadril.
INFANTRY["ts_rubric2_t"] = _legion("ts_rubric2", 1.5, 0.856, split_legs=0, skirt=0.2,
	armour=dict(shoulder=(0.667, 0.655), elbow=(0.775, 0.635), wrist=(0.9, 0.632), pad=(0.605, 0.745), pad_low=0.585),
	rigid=[((0.0, 0.5, 0.74), (1.0, 1.0, 1.0), "chest"), ((0.4, 0.0, 0.87), (0.615, 1.0, 1.0), "head"), ((0.4, 0.0, 0.715), (0.615, 0.62, 0.87), "head")])
INFANTRY["ts_rubric2_t"]["tris"] = 10000
# Tzaangor: o homem-fera de bico e chifres; cabeça e chifres inteiros.
INFANTRY["ts_tzaangor_t"] = _legion("ts_tzaangor", 1.3, 0.92, split_legs=0, skirt=0.15, widen=False,
	rigid=[((0.36, 0.0, 0.83), (0.64, 1.0, 1.0), "head")])
INFANTRY["ts_tzaangor_t"]["tris"] = 9000
# Emperor's Children: Noise Marine (elmo de chifres-alto-falantes), Tormentor,
# Infractor e Flawless Blade (crista e tabardo).
INFANTRY["ec_noise_marine_t"] = _legion("ec_noise_marine", 1.55, 0.92)
INFANTRY["ec_tormentor_t"] = _legion("ec_tormentor", 1.5, 0.93)
INFANTRY["ec_infractor_t"] = _legion("ec_infractor", 1.5, 0.93)
INFANTRY["ec_flawless_blade_t"] = _legion("ec_flawless_blade", 1.55, 0.88, split_legs=0)
# Daemonette de Slaanesh (demonete_female_demon.glb): garras de caranguejo, crista alta (o topo da cabeça fica abaixo dela).
# Armadura que não entorta (armour_joints, armour_weights): frações da caixa
# do lado esquerdo (x, altura) do ombro (centro da ombreira), do cotovelo e do
# pulso; pad = x da ombreira, pad_low = onde ela acaba embaixo.
_EC_ARMOUR = dict(shoulder=(0.657, 0.693), elbow=(0.80, 0.678), wrist=(0.89, 0.678), pad=(0.62, 0.72), pad_low=0.61)
_EC_NOISE_ARMOUR = dict(shoulder=(0.67, 0.67), elbow=(0.826, 0.65), wrist=(0.908, 0.65), pad=(0.62, 0.73), pad_low=0.596)
# Emperor's Children novos (2026-12-25): Legionário (o fuzileiro, no lugar do
# Tormentor) e Noise Marine (os alto-falantes na mochila, inteiros com o peito).
# O pano da frente pende do quadril.
INFANTRY["ec_legionary_t"] = _legion("ec_legionary", 1.5, 0.9, split_legs=0, skirt=0.2, armour=_EC_ARMOUR, rigid=[((0.0, 0.55, 0.72), (1.0, 1.0, 1.0), "chest")])
INFANTRY["ec_noise_marine2_t"] = _legion("ec_noise_marine2", 1.55, 0.9, split_legs=0, skirt=0.2, armour=_EC_NOISE_ARMOUR,
	rigid=[((0.0, 0.5, 0.74), (1.0, 1.0, 1.0), "chest")])
# Manoplas com dedos: 5 mil triângulos deixavam a mão picotada.
for _k in ("ec_legionary_t", "ec_noise_marine2_t"):
	INFANTRY[_k]["tris"] = 8000
INFANTRY["ec_daemonette_t"] = _legion("ec_daemonette", 1.15, 0.88)


# Lote de 2026-12-23 (GLBs triverse.ai da raiz do mod, peças de
# tools/models/legion_kits.py com o AO da malha inteira já na cor por
# tools/models/kit_ao.py): o mesmo formato das Legiões, em outras civs.
def _kit(piece, civ, height, top=0.92, tris=5000, **kw):
	return dict(_legion(piece, height, top, **kw), civ=civ, tris=tris)
# Imortal dos Necrons (immortal.glb, 2026-12-31): armadura rígida, a cabeça inteira;
# mais alto e largo que o Guerreiro.
INFANTRY["nc_immortal_t"] = _kit("nc_immortal", "necron", 1.22, 1.0, tris=9000, split_legs=0,
	armour=dict(shoulder=(0.625, 0.755), elbow=(0.775, 0.752), wrist=(0.905, 0.742), pad=(0.58, 0.677), pad_low=0.79),
	rigid=[((0.44, 0.0, 0.81), (0.56, 0.72, 1.0), "head")])


# Adepta Sororitas. Repentia (cabeça raspada, tanga vermelha), Celestina
# (elmo de crista, tabardo longo), Canonisa (auréola atrás da cabeça, manto),
# Missionária (cajado preso nas costas), monge servidor (garras nas mãos,
# lanterna num poste nas costas: o construtor).
INFANTRY["sor_repentia_t"] = _kit("sor_repentia", "sororitas", 1.0, 0.97)
INFANTRY["sor_celestian_t"] = _kit("sor_celestian", "sororitas", 1.05, 0.93, split_legs=0)
INFANTRY["sor_canoness_t"] = _kit("sor_canoness", "sororitas", 1.1, 0.87, tris=7000, split_legs=0, arm_weights=True)
INFANTRY["sor_missionary_t"] = _kit("sor_missionary", "sororitas", 1.0, 0.9, tris=6000, split_legs=0, arm_weights=True,
	rigid=[((0.5, 0.5, 0.75), (1.0, 1.0, 1.0), "chest")])
INFANTRY["sor_servitor_t"] = _kit("sor_servitor", "sororitas", 1.0, 0.93, split_legs=0, arm_weights=True,
	rigid=[((0.5, 0.4, 0.8), (0.8, 1.0, 1.0), "chest")])
# Serafim (asas de penas e auréola) e a Santa Viva (asas douradas): asas atrás
# dos braços, tão largas quanto eles; mãos e cotovelos medidos na frente
# (profundidade < 0,42) e tudo atrás vai inteiro com o peito.
INFANTRY["sor_seraphim_t"] = _kit("sor_seraphim", "sororitas", 1.05, 0.88, split_legs=0,
	pose={"hand_R": (0.05, 0.2, 0.74), "elbow_R": (0.22, 0.22, 0.745), "hand_L": (0.95, 0.2, 0.74), "elbow_L": (0.78, 0.22, 0.745)},
	rigid=[((0.0, 0.45, 0.45), (1.0, 1.0, 1.0), "chest")])
INFANTRY["sor_living_saint_t"] = _kit("sor_living_saint", "sororitas", 1.25, 0.86, split_legs=0, widen=False,
	pose={"hand_R": (0.01, 0.2, 0.76), "elbow_R": (0.2, 0.22, 0.76), "hand_L": (0.99, 0.2, 0.76), "elbow_L": (0.8, 0.22, 0.76)},
	rigid=[((0.0, 0.5, 0.4), (1.0, 1.0, 1.0), "chest")])
# Penitent Engine: o andador do penitente (pose T, flagelos e lança-chamas
# nos braços), uns 3,6 m: esqueleto e animações na escala 2.
INFANTRY["sor_penitent_t"] = _kit("sor_penitent", "sororitas", 2.0, 0.95, tris=7000)
# Dark Eldar: Bruxa (rabo de cavalo alto) e Mandrake (cabelo longo, saia rasgada).
INFANTRY["de_wych_t"] = _kit("de_wych", "dark_eldar", 1.1, 0.9)
INFANTRY["de_mandrake_t"] = _kit("de_mandrake", "dark_eldar", 1.15, 0.97, split_legs=0.25)
# Ratling (Guarda Imperial): o atirador de elite meio-homem, ~0,65 do guarda
# (o esqueleto encolhe junto, como o do Garoto Ork).
INFANTRY["ig_ratling_t"] = _kit("ig_ratling", "imperial", 0.65, 1.0, anim_scale=0.65)
# Scion do Militarum Tempestus (tempestus_scioun.glb): carapaça e capacete
# fechado, a infantaria de elite que desce de paraquedas da Valkyrie.
INFANTRY["ig_scion_t"] = _kit("ig_scion", "imperial", 1.0, 0.95, tris=6000)
# Tecnomarine (Fuzileiros): servo-braços acima dos ombros (inteiros com o peito).
# Fuzileiro dos Dark Angels (dark_angels.glb): hábito do capítulo na frente
# das pernas (sem abrir o pano), a base dos capítulos com malha própria.
INFANTRY["sm_dark_angel_t"] = _kit("sm_dark_angel", "marines", 1.5, 0.95, tris=7000, split_legs=0, skirt=0.2)
# Armadura que não entorta, como a dos Blood Angels: ombreiras na clavícula,
# braços em peças rígidas e a mochila inteira no peito.
INFANTRY["sm_dark_angel_t"].update(armour=dict(shoulder=(0.66, 0.835), elbow=(0.8, 0.765), wrist=(0.9, 0.765), pad=(0.595, 0.765), pad_low=0.755, torso=False),
	# Peitoral e mochila no peito; abaixo deles os pesos do tronco ficam
	# misturados (peças duras na cintura abriam um vão no tronco inclinado).
	rigid=[((0.36, 0.68, 0.66), (0.64, 1.0, 1.0), "chest"), ((0.38, 0.0, 0.7), (0.62, 1.0, 0.84), "chest")])
# Fuzileiro dos Blood Angels (blood_angels_corr.glb): armadura vermelha, sem pano.
INFANTRY["sm_blood_angel_t"] = _kit("sm_blood_angel", "marines", 1.5, 0.95, tris=7000)
# Armadura que não entorta (os capítulos usam esta malha): ombreiras na
# clavícula, braços em peças rígidas e a mochila com os propulsores inteira
# no peito (dividida entre coluna, quadril e braços, ela se esticava).
INFANTRY["sm_blood_angel_t"].update(armour=dict(shoulder=(0.66, 0.84), elbow=(0.815, 0.805), wrist=(0.9, 0.78), pad=(0.61, 0.77), pad_low=0.70),
	rigid=[((0.36, 0.74, 0.54), (0.64, 1.0, 1.0), "chest")])
# Super unidades de 2026-12-25 (fichas na raiz do mod; GLBs triverse.ai).
# Drazhar, Mestre das Lâminas (Drukhari): elfo alto de armadura negra com
# espinhos nos ombros e nas costas, tabardo na frente das pernas.
INFANTRY["de_drazhar_t"] = _kit("de_drazhar", "dark_eldar", 1.35, 0.86, tris=9000, split_legs=0, skirt=0.2, widen=False, arm_weights=True)
# Princesa Demônio de Slaanesh: esguia, chifres altos, tentáculos das costas
# pendendo dos dois lados até o chão (vão inteiros com o peito) e a tanga na
# frente.
INFANTRY["ec_daemon_princess_t"] = _kit("ec_daemon_princess", "chaos", 2.6, 0.86, tris=9000, split_legs=0, skirt=0.2, widen=False,
	arm_weights=True, rigid=[((0.0, 0.0, 0.0), (0.33, 1.0, 0.66), "chest"), ((0.67, 0.0, 0.0), (1.0, 1.0, 0.66), "chest")])
# Príncipe Demônio de Nurgle: gordo, asas de morcego acima e atrás dos braços
# (vão com o peito); mãos medidas na ponta dos braços, sob as asas.
INFANTRY["dg_daemon_prince_t"] = _kit("dg_daemon_prince", "chaos", 3.0, 0.84, tris=10000, split_legs=0,  skirt=0.3,
	pose={"hand_R": (0.03, 0.5, 0.6), "elbow_R": (0.2, 0.5, 0.62), "hand_L": (0.97, 0.5, 0.6), "elbow_L": (0.8, 0.5, 0.62)},
	rigid=[((0.0, 0.4, 0.68), (0.35, 1.0, 1.0), "chest"), ((0.65, 0.4, 0.68), (1.0, 1.0, 1.0), "chest")], tear_arms=True)
# Lord of Change (Tzeentch): o demônio-pássaro de asas imensas atrás dos
# braços (tudo de 0,35 de profundidade para trás vai com o peito), a faixa do
# manto na frente.
INFANTRY["ec_daemon_princess_t"]["back_tails"] = 0.62
# só as raízes dos tentáculos (abaixo dos braços) inteiras com o peito
INFANTRY["ec_daemon_princess_t"]["rigid"] = [((0.0, 0.0, 0.58), (0.4, 1.0, 0.65), "chest"), ((0.6, 0.0, 0.58), (1.0, 1.0, 0.65), "chest")]
INFANTRY["ts_lord_of_change_t"] = _kit("ts_lord_of_change", "chaos", 3.4, 0.9, tris=10000, split_legs=0, skirt=0.2, widen=False,
	arm_weights=True,
	pose={"hand_R": (0.02, 0.15, 0.7), "elbow_R": (0.22, 0.15, 0.71), "hand_L": (0.98, 0.15, 0.7), "elbow_L": (0.78, 0.15, 0.71)},
	rigid=[((0.0, 0.35, 0.3), (1.0, 1.0, 1.0), "chest")], tear_arms=True)
# T'au (2026-12-27, pranchas em refs/fichas/): malha e textura originais (UV e
# 2048 mantidos). Armaduras que não entortam: peças inteiras num osso.
# XV15 Stealth: traje de infiltração, ombreiras na clavícula e a mochila com
# as antenas inteira no peito.
INFANTRY["tau_stealth_t"] = _kit("tau_stealth", "tau", 1.35, 0.9, tris=25000, split_legs=0)
INFANTRY["tau_stealth_t"].update(armour=dict(shoulder=(0.66, 0.75), elbow=(0.76, 0.72), wrist=(0.87, 0.72), pad=(0.59, 0.73), pad_low=0.69, torso=False),
	rigid=[((0.36, 0.58, 0.6), (0.64, 1.0, 1.0), "chest")])
# Guarda-costas Shas'Ui: a ombreira grande só no ombro esquerdo (inteira na
# clavícula), mochila e antena no peito.
INFANTRY["tau_shasui_t"] = _kit("tau_shasui", "tau", 1.2, 0.9, tris=25000, split_legs=0, arm_weights=True)
INFANTRY["tau_shasui_t"].update(armour=dict(shoulder=(0.63, 0.69), elbow=(0.76, 0.69), wrist=(0.9, 0.69), pad=(0.60, 0.64), pad_low=0.66, torso=False),
	rigid=[((0.58, 0.0, 0.55), (0.76, 1.0, 0.86), "shoulder_L"), ((0.36, 0.6, 0.6), (0.6, 1.0, 1.0), "chest")])
# Auxiliar Gue'vesa: humano, mochila e antena no peito.
INFANTRY["tau_guevesa_t"] = _kit("tau_guevesa", "tau", 1.0, 0.9, tris=25000, split_legs=0, arm_weights=True,
	# as bolsas do cinto inteiras no quadril (puxadas pelos braços, esticavam)
	rigid=[((0.36, 0.64, 0.6), (0.64, 1.0, 1.0), "chest"), ((0.3, 0.0, 0.44), (0.7, 1.0, 0.575), "hip")])
INFANTRY["sm_techmarine_t"] = _kit("sm_techmarine", "marines", 1.5, 0.8, tris=7000, rigid=[((0.0, 0.0, 0.8), (1.0, 1.0, 1.0), "chest")])
# Adeptus Mechanicus (scifi_robed_figure.glb): Skitarii (armadura magra,
# antena acima do capuz), Enginseer (manto, braço servo nas costas: o
# construtor) e o Tecno-Sacerdote Dominus (manto longo, machado preso nas
# costas acima da cabeça). Mantos: pernas sem separar; o que vai nas costas
# segue inteiro com o peito.
INFANTRY["am_skitarii_t"] = _kit("am_skitarii", "mechanicus", 1.0, 0.92)
# A mochila (só o meio: a caixa larga pegava a metade de trás dos braços e o
# manto virava "asas") no peito, e o manto pendendo do quadril (robe()).
INFANTRY["am_enginseer_t"] = _kit("am_enginseer", "mechanicus", 1.05, 0.9, tris=11000, split_legs=0, arm_weights=True,
	rigid=[((0.34, 0.5, 0.62), (0.66, 1.0, 1.0), "chest")], robe=(0.045, 0.56, 0.28))
INFANTRY["am_dominus_t"] = _kit("am_dominus", "mechanicus", 1.15, 0.88, tris=7000, split_legs=0, arm_weights=True,
	rigid=[((0.0, 0.5, 0.5), (1.0, 1.0, 1.0), "chest")])
# Segundo lote: o Kataphron (servidor de batalha pesado, pose T, punhos) e o
# Palatir (o andador-cavaleiro de espada e canhão de plasma nos braços, pose
# T, estandarte na cintura), feitos como o Penitent Engine.
INFANTRY["am_kataphron_t"] = _kit("am_kataphron", "mechanicus", 1.7, 0.97, tris=7000)
# Palatir: o dobro do primeiro tamanho (pedido de 2026-12-23), ~20 m como um Cavaleiro.
INFANTRY["am_palatir_t"] = _kit("am_palatir", "mechanicus", 5.2, 0.95, tris=8000)
# Fuzileiro Espacial (Ultramarine, pose T, tabardo na frente): o novo
# soldado dos Astartes. ~2,7 m: 1,5 vez o guarda.
INFANTRY["marines_marine_t"] = dict(_TPOSE, civ="marines",
	src="dl_marine_t/tripo_convert_8066eb48-f178-4d32-acb1-9ab5f6dd6b00.obj",
	tex_file="dl_marine_t/tripo_image_8066eb48-f178-4d32-acb1-9ab5f6dd6b00_0_0.jpg", height=1.5, anim_scale=1.5, top=1.0, widen=True, arm_weights=True)
INFANTRY["necron_warrior_t"] = dict(_TPOSE, civ="necron",
	src="dl_necron_warrior/tripo_convert_8ec475c9-f800-468c-a740-076ae6278018.obj",
	tex_file="dl_necron_warrior/necron_warrior_basecolor.jpg", height=1.05, top=1.0)
# Senhor Supremo: esqueleto Astartes (1,25); crista alta e manto até o chão.
INFANTRY["necron_overlord_t"] = dict(_TPOSE, civ="necron",
	src="dl_necron_overlord/tripo_convert_9bcd69c5-832c-4446-831f-7d0861f19148.obj",
	tex_file="dl_necron_overlord/necron_overlord_3d_model_basecolor.jpg", height=1.3, anim_scale=1.25, top=0.82, split_legs=0)
# Lote 7 (dez/2026): pasta dl_pathfinder/ (pasta panthfield/ do usuário, com o
# .obj e a textura soltos). Desbravador T'au: elmo com antenas, bolsas no
# cinto; fuzil de trilho como prop em weapon_R.
INFANTRY["tau_pathfinder_t"] = dict(_TPOSE, civ="tau",
	src="dl_pathfinder/tripo_convert_0851455a-b560-49c7-b194-3c386484d8b9.obj",
	tex_file="dl_pathfinder/panthfield_basecolor.jpg", height=0.92, top=0.93)
# Traje Crisis XV8 (xv8-crisis-battlesuits.zip: cena .blend com vários trajes;
# o traje 0, o padrão, sai em dl_xv8/xv8_crisis.obj com as cores da cena).
# De costas para -Y no arquivo (gira -90). Feito de peças rígidas: cada peça
# solta vai inteira com o osso que mais pesa nela (rigid_parts). Armas nos
# antebraços (sem prop). Esqueleto e animações do Exterminador (1,4).
INFANTRY["tau_crisis_t"] = {
	"civ": "tau", "src": "dl_xv8/xv8_crisis.obj", "matrix": rot_z(-90),
	"height": 1.75, "anim_scale": 1.75, "top": 0.86, "center": "auto",
	"pose": {"hand_R": (0.06, 0.10, 0.71), "elbow_R": (0.08, 0.40, 0.64),
		"hand_L": (0.94, 0.10, 0.71), "elbow_L": (0.92, 0.40, 0.64)},
	"rigid_parts": 0, "split_legs": 0,
	# Cada peça do traje vai inteira, pelo centro, com um osso: antebraço com
	# a arma, ombreira e braço, cada perna inteira na coxa (como a
	# Sentinela: o traje anda sem se desmontar nas juntas) e o resto no peito.
	"islands_all": True,
	"islands": [((0.0, 0.0, 0.55), (0.24, 0.32, 0.92), "forearm_R"), ((0.76, 0.0, 0.55), (1.0, 0.32, 0.92), "forearm_L"),
		((0.0, 0.32, 0.55), (0.24, 0.62, 0.95), "arm_R"), ((0.76, 0.32, 0.55), (1.0, 0.62, 0.95), "arm_L"),
		# bocais de baixo da mochila de voo (atrás, na altura do quadril)
		((0.0, 0.72, 0.42), (1.0, 1.0, 0.5), "chest"),
		((0.0, 0.0, 0.0), (0.5, 1.0, 0.47), "thigh_R"), ((0.5, 0.0, 0.0), (1.0, 1.0, 0.47), "thigh_L"),
		((0.0, 0.0, 0.0), (1.0, 1.0, 1.0), "chest")],
	"tris": 9000, "atlas": 1024,
}

# Lote Dark Eldar (dez/2026; zips em refs/fps/, pastas dl_de_<nome>/).
# Arconte (archon.zip): armadura com espinhos e capa longa até os pés.
INFANTRY["dark_eldar_archon_t"] = dict(_TPOSE, civ="dark_eldar",
	src="dl_de_archon/tripo_convert_1b79aa82-3487-43fe-9916-bea8d06399d8.obj",
	tex_file="dl_de_archon/archon_basecolor.jpg", height=1.1, top=0.86, split_legs=0, arm_weights=True)
# Guerreiro Kabalita (drukari_warrior.zip): armadura verde, elmo pontudo alto.
INFANTRY["dark_eldar_warrior_t"] = dict(_TPOSE, civ="dark_eldar",
	src="dl_de_drukari_warrior/tripo_convert_417a5c77-e528-4d1d-ab68-2c6e35e556e7.obj",
	tex_file="dl_de_drukari_warrior/drukari_warrior_basecolor.jpg", height=1.1, top=0.84)
# Hemónculo (haemonculos.zip): manto até o chão e braços mecânicos de aranha
# saindo das costas acima dos ombros (vão inteiros com o peito).
INFANTRY["dark_eldar_haemonculus_t"] = dict(_TPOSE, civ="dark_eldar",
	src="dl_de_haemonculos/tripo_convert_966e6166-228e-4598-bb54-dc1db8f02a90.obj",
	tex_file="dl_de_haemonculos/haemonculos_basecolor.jpg", height=1.1, top=0.8, split_legs=0, arm_weights=True,
	rigid=[((0.0, 0.0, 0.83), (0.42, 1.0, 1.0), "chest"), ((0.58, 0.0, 0.83), (1.0, 1.0, 1.0), "chest")])
# Flagelador (scourge.zip): asas de penas nas costas tão largas quanto os
# braços abertos: mãos e cotovelos medidos (braços na frente, y < 0,3; asas
# de 0,45 para trás, inteiras com o peito), como o Gavião Planador.
INFANTRY["dark_eldar_scourge_t"] = dict(_TPOSE, civ="dark_eldar",
	src="dl_de_scourge/tripo_convert_56eb9ace-1671-456a-a3d1-649cb52e8237.obj",
	tex_file="dl_de_scourge/scourge_basecolor.jpg", height=1.1, top=0.76,
	pose={"hand_R": (0.07, 0.14, 0.565), "elbow_R": (0.2, 0.17, 0.57),
		"hand_L": (0.93, 0.14, 0.565), "elbow_L": (0.8, 0.17, 0.57)},
	rigid=[((0.0, 0.45, 0.5), (1.0, 1.0, 1.0), "chest")])
# Escravo (slave_force_warrior.zip): humano de calça e colete, correntes; o construtor.
INFANTRY["dark_eldar_slave_t"] = dict(_TPOSE, civ="dark_eldar",
	src="dl_de_slave_force_warrior/tripo_convert_50173aa5-5c3d-47da-8bae-e32c13422955.obj",
	tex_file="dl_de_slave_force_warrior/slave_force_warrior_basecolor.jpg", height=1.0, top=1.0)
# Bruxa (wych.zip): gladiadora, cabelo alto.
INFANTRY["dark_eldar_wych_t"] = dict(_TPOSE, civ="dark_eldar",
	src="dl_de_wych/tripo_convert_6b67b1df-c990-4e5a-9c4c-286dc06e8979.obj",
	tex_file="dl_de_wych/wych_basecolor.jpg", height=1.05, top=0.88)

# Destruidor Skorpekh: tronco de guerreiro sobre pernas de aranha; lâminas nos
# braços (o braço do esqueleto não estica até a ponta da lâmina). Esqueleto do
# Exterminador (1,4). As pernas de aranha vão inteiras com o quadril (uma das
# pernas de trás fica no meio e se rasgaria entre as duas coxas): o corpo
# anda sobre o tripé rígido, que acompanha o balanço do quadril.
INFANTRY["necron_skorpekh"] = dict(_TPOSE, civ="necron",
	src="dl_skorpsh_necron/tripo_convert_953279af-f270-4d99-bdbd-d661ae254351.obj",
	tex_file="dl_skorpsh_necron/skorpsh__necron_basecolor.jpg", height=1.35, anim_scale=1.35, top=1.0,
	stretch_arms=False, split_legs=0,
	# Pernas de inseto como peças sólidas: pelve inteira no quadril (sem os
	# vértices que puxavam as coxas e esticavam a perna traseira como pano),
	# cada perna lateral inteira na coxa do lado (dá o passo sem deformar) e a
	# perna traseira, no meio, inteira no quadril.
	rigid=[((0.0, 0.0, 0.0), (1.0, 1.0, 0.6), "hip"),
		((0.0, 0.0, 0.0), (0.47, 1.0, 0.47), "thigh_R"),
		((0.53, 0.0, 0.0), (1.0, 1.0, 0.47), "thigh_L")])


# Lote 8 (dez/2026, os .zip em refs/fps/): pastas dl_sm_dread/ (Dreadnought.zip),
# dl_sm_chaplain/ ("space marine chaplan.zip"), dl_sm_librarian/ ("space marine
# library.zip"), dl_sister/ (battle_sister_reforços1.zip), dl_seraphim/
# (battle_sister_serafins_reforços2.zip) e dl_kasrkin/ (Kasrkin.zip).
# Dreadnought (Ultramarines): braços para baixo, canhão de assalto na direita
# e garra na esquerda. Como o antigo: sarcófago e braços inteiros com o
# quadril (só as pernas andam), na escala 2.
INFANTRY["marines_dreadnought_t"] = {
	"civ": "marines", "src": "dl_sm_dread/tripo_convert_41120b8a-057c-4b92-bbdd-710bfb23919c.obj",
	"tex_file": "dl_sm_dread/Dreadnought_basecolor.jpg", "keep_texture": True, "tris": None,
	"height": 2.0, "anim_scale": 2.0, "top": 1.0, "center": (0.5, 0.5),
	"pose": {"hand_R": (0.06, 0.12, 0.45), "elbow_R": (0.10, 0.50, 0.60),
		"hand_L": (0.92, 0.12, 0.40), "elbow_L": (0.88, 0.50, 0.60)},
	# Pernas em peças rígidas (coxa, canela, pé: dobram no joelho sem os
	# pesos das mãos, que nesta pose ficam na altura da coxa); depois o casco
	# e as pontas do canhão e da garra, que descem abaixo da cintura (as
	# caixas seguintes valem por cima das anteriores).
	"rigid": [((0.0, 0.0, 0.3), (0.5, 1.0, 0.42), "thigh_R"), ((0.5, 0.0, 0.3), (1.0, 1.0, 0.42), "thigh_L"),
		((0.0, 0.0, 0.07), (0.5, 1.0, 0.3), "leg_R"), ((0.5, 0.0, 0.07), (1.0, 1.0, 0.3), "leg_L"),
		((0.0, 0.0, 0.0), (0.5, 1.0, 0.07), "foot_R"), ((0.5, 0.0, 0.0), (1.0, 1.0, 0.07), "foot_L"),
		((0.0, 0.0, 0.42), (1.0, 1.0, 1.0), "hip"),
		((0.0, 0.0, 0.2), (0.18, 0.6, 0.42), "hip"), ((0.82, 0.0, 0.18), (1.0, 0.5, 0.42), "hip")],
	"split_legs": 0,
}
# Capelão (armadura negra, elmo-caveira, auréola de espinhos acima da
# cabeça) e Bibliotecário (azul, capuz psíquico): corpo largo do Astartes.
INFANTRY["marines_chaplain_t"] = dict(_TPOSE, civ="marines",
	src="dl_sm_chaplain/tripo_convert_4ea0f5e3-046f-49cd-8070-90bf8568c666.obj",
	tex_file="dl_sm_chaplain/space_marine_chaplan_basecolor.jpg", height=1.5, anim_scale=1.5, top=0.83, split_legs=0,
	widen=True, arm_weights=True)
INFANTRY["marines_librarian_t"] = dict(_TPOSE, civ="marines",
	src="dl_sm_librarian/tripo_convert_3b1aaa04-7c2a-4c98-ade0-41863ddaa6b4.obj",
	tex_file="dl_sm_librarian/space_marine_library_basecolor.jpg", height=1.5, anim_scale=1.5, top=0.92, split_legs=0,
	widen=True, arm_weights=True)
# Irmã de Batalha e Serafim (Adepta Sororitas, apoio dos Astartes); a
# mochila de salto da Serafim vai inteira com o peito.
INFANTRY["marines_sister_t"] = dict(_TPOSE, civ="marines",
	src="dl_sister/tripo_convert_5fef51e1-436d-4d5a-a1b6-ac30e01aa8ad.obj",
	tex_file="dl_sister/battle_sister_reforços1_basecolor.jpg", height=0.98, top=1.0, split_legs=0)
INFANTRY["marines_seraphim_t"] = dict(_TPOSE, civ="marines",
	src="dl_seraphim/tripo_convert_c7e2c46a-06f4-48bc-ad29-ae68020d273c.obj",
	tex_file="dl_seraphim/battle_sister_serafins_reforços2_basecolor.jpg", height=0.98, top=0.9, split_legs=0,
	islands=[((0.2, 0.5, 0.5), (0.8, 1.0, 1.0), "chest")])
# Kasrkin (tropa de elite de Cádia: carapaça completa, capacete com antena).
INFANTRY["imperial_kasrkin_t"] = dict(_TPOSE, civ="imperial",
	src="dl_kasrkin/tripo_convert_0b10fbdd-be1c-4c15-9c83-cbbe565baf79.obj",
	tex_file="dl_kasrkin/Kasrkin_basecolor.jpg", height=1.0, top=0.98)


# Lote 9 (dez/2026, Orks; os .zip em refs/fps/): pastas dl_mad_doc/, dl_mega_nobz/
# e dl_killa_kan/.
# Doutor Maluco (Painboy): avental de açougueiro, espelho de médico acima da
# cabeça; esqueleto do Nob (1,15).
INFANTRY["ork_mad_doc_t"] = dict(_TPOSE, civ="orks",
	src="dl_mad_doc/tripo_convert_1e5d281a-4233-40b6-a6ee-15630ee20fd9.obj",
	tex_file="dl_mad_doc/mad_doc_basecolor.jpg", height=1.15, anim_scale=1.15, top=0.88, split_legs=0)
# Mega Nob: mega-armadura de sucata; corpo largo, esqueleto do Exterminador.
INFANTRY["ork_meganob_t"] = dict(_TPOSE, civ="orks",
	src="dl_mega_nobz/tripo_convert_ee1e17c5-5419-4b56-b486-99a225fb70b6.obj",
	tex_file="dl_mega_nobz/mega_nobz_basecolor.jpg", height=1.4, anim_scale=1.4, top=0.95, widen=True, arm_weights=True)
# Killa Kan: andador de grot, como o Dreadnought (canhão na direita, garra na
# esquerda, braços para baixo): casco e braços inteiros com o quadril, pernas
# em peças rígidas (coxa, canela, pé).
INFANTRY["ork_killa_kan_t"] = {
	"civ": "orks", "src": "dl_killa_kan/tripo_convert_5d1fcadd-f7c7-4332-87f0-fdbf24b3653c.obj",
	"tex_file": "dl_killa_kan/killa_kan_basecolor.jpg", "keep_texture": True, "tris": None,
	"height": 1.6, "anim_scale": 1.6, "top": 0.86, "center": (0.5, 0.5),
	"pose": {"hand_R": (0.05, 0.05, 0.35), "elbow_R": (0.10, 0.40, 0.55),
		"hand_L": (0.92, 0.08, 0.30), "elbow_L": (0.88, 0.40, 0.55)},
	"rigid": [((0.0, 0.0, 0.28), (0.5, 1.0, 0.4), "thigh_R"), ((0.5, 0.0, 0.28), (1.0, 1.0, 0.4), "thigh_L"),
		((0.0, 0.0, 0.07), (0.5, 1.0, 0.28), "leg_R"), ((0.5, 0.0, 0.07), (1.0, 1.0, 0.28), "leg_L"),
		((0.0, 0.0, 0.0), (0.5, 1.0, 0.07), "foot_R"), ((0.5, 0.0, 0.0), (1.0, 1.0, 0.07), "foot_L"),
		((0.0, 0.0, 0.4), (1.0, 1.0, 1.0), "hip"),
		((0.0, 0.0, 0.15), (0.2, 0.6, 0.4), "hip"), ((0.8, 0.0, 0.08), (1.0, 0.6, 0.4), "hip")],
	"split_legs": 0,
}


# Lote 10 (dez/2026; os .zip em refs/fps/): pastas dl_bonesinger/ (bonesinger.zip),
# dl_wraithlord/ (wrharthlord.zip) e dl_sm_scout/ ("soldier_human _spacemarine.zip").
# Cantor dos Ossos: túnica longa até os pés e cocar alto (as pernas não se
# separam: a túnica acompanha as duas).
INFANTRY["eldar_bonesinger_t"] = dict(_TPOSE, civ="eldar",
	src="dl_bonesinger/tripo_convert_dad8b633-f7c5-40f6-ba59-6ff6921686f4.obj",
	tex_file="dl_bonesinger/bonesinger_basecolor.jpg", height=1.1, top=0.86, split_legs=0,
	# Mangas largas penduradas dos braços: pesos refeitos ao longo do braço
	# (sem isso a ponta das mangas ia com o quadril e esticava no passo).
	arm_weights=True)
# Senhor Espectral: constructo de osso-espectral em pose T, uns 4,5 m.
INFANTRY["eldar_wraithlord_t"] = dict(_TPOSE, civ="eldar",
	src="dl_wraithlord/tripo_convert_b1f74935-3c05-4276-aa7a-d2ac6859d9df.obj",
	tex_file="dl_wraithlord/wrharthlord_basecolor.jpg", height=2.4, anim_scale=2.4, top=0.95, split_legs=0)
# Escoteiro dos Astartes (neófito sem a armadura energizada): humano, altura da Guarda.
INFANTRY["marines_scout_t"] = dict(_TPOSE, civ="marines",
	src="dl_sm_scout/tripo_convert_cb59a437-4e1b-4db9-b34e-e23b5ca1eae9.obj",
	tex_file="dl_sm_scout/soldier_human__spacemarine_basecolor.jpg", height=1.05, top=1.0)

# Lote 11 (dez/2026; os .zip em refs/fps/): pastas dl_fire_dragon/ (fire_dragon.zip),
# dl_harlequin/ (harlequin.zip) e dl_warp_spider/ (warp_spider.zip).
# Dragão de Fogo: armadura vermelha e crista alta no elmo.
INFANTRY["eldar_fire_dragon_t"] = dict(_TPOSE, civ="eldar",
	src="dl_fire_dragon/tripo_convert_ec690657-2e11-4af6-837a-c8804513eee2.obj",
	tex_file="dl_fire_dragon/fire_dragon_basecolor.jpg", height=1.1, top=0.86)
# Arlequim: roupa de losangos, faixas soltas na cintura e crista curva; ágil
# (pistola numa mão, tools/animation/gen_biped_anims.py).
INFANTRY["eldar_harlequin_t"] = dict(_TPOSE, civ="eldar",
	src="dl_harlequin/tripo_convert_8ea7fa99-ad31-4d3f-b724-349c3fd47f57.obj",
	tex_file="dl_harlequin/harlequin_basecolor.jpg", height=1.1, top=0.88, arm_weights=True)
# Aranha da Disformidade: gerador de salto nas costas (placas acima dos ombros).
INFANTRY["eldar_warp_spider_t"] = dict(_TPOSE, civ="eldar",
	src="dl_warp_spider/tripo_convert_e5d9f6f4-df03-480d-be72-3d9dfe6fe8c2.obj",
	tex_file="dl_warp_spider/warp_spider_basecolor.jpg", height=1.1, top=0.86)
# Gavião Planador (hawk_warrior_eldar.zip, pasta dl_swooping_hawk/): asas de
# penas nas costas, presas ao corpo e tão largas quanto os braços abertos (a
# pose T medida pelas pontas pegaria as asas): mãos e cotovelos medidos no
# modelo (braços na frente, profundidade 0,1 a 0,4; asas atrás, de 0,5 em
# diante), e tudo atrás dos ombros vai inteiro com o peito.
INFANTRY["eldar_swooping_hawk_t"] = dict(_TPOSE, civ="eldar",
	src="dl_swooping_hawk/tripo_convert_1af257c9-27b7-4089-9453-47e7aea9546d.obj",
	tex_file="dl_swooping_hawk/hawk_warrior_eldar_basecolor.jpg", height=1.1, top=0.8,
	pose={"hand_R": (0.11, 0.27, 0.595), "elbow_R": (0.23, 0.27, 0.6),
		"hand_L": (0.89, 0.27, 0.595), "elbow_L": (0.77, 0.27, 0.6)},
	rigid=[((0.0, 0.47, 0.42), (1.0, 1.0, 1.0), "chest")])

# Lote 12: pastas dl_avatar_kane/ (avatar_kane.zip) e dl_farseer/ (farseer.zip).
# Avatar de Khaine: o deus da guerra encarnado, uns 4,7 m (2,6 da Guarda);
# armadura de ferro em brasa, elmo de chifres. A espada é um prop
# (tripo_props.py eldar_avatar_sword).
INFANTRY["eldar_avatar_t"] = dict(_TPOSE, civ="eldar",
	src="dl_avatar_kane/tripo_convert_56160277-1ce3-4325-b915-b145bd5e838c.obj",
	tex_file="dl_avatar_kane/avatar_kane_basecolor.jpg", height=2.6, anim_scale=2.6, top=0.88, widen=True)
# Vidente: manto longo até o chão, mangas largas e elmo cônico alto.
INFANTRY["eldar_farseer_t"] = dict(_TPOSE, civ="eldar",
	src="dl_farseer/tripo_convert_095193f1-9527-4692-83c1-9091fa04746c.obj",
	tex_file="dl_farseer/farseer_basecolor.jpg", height=1.1, top=0.82, split_legs=0, arm_weights=True)

# Lote Caos (dez/2026): zips na pasta principal, guardados em refs/fps/;
# pastas de trabalho dl_chaos_*/, dl_daemon_prince/, dl_bloodthirster/.
# Senhor do Caos (chao_lord.zip): armadura negra e dourada, capa vermelha
# até os pés (pernas juntas), troféus e chifres acima da cabeça.
INFANTRY["chaos_lord_t"] = dict(_TPOSE, civ="chaos",
	src="dl_chaos_lord/tripo_convert_d278f76d-48cf-4ec1-b2c3-6ebbf04df218.obj",
	tex_file="dl_chaos_lord/chao_lord_basecolor.jpg", height=1.6, anim_scale=1.6, top=0.8, widen=True, arm_weights=True, split_legs=0)
# Possuído (chaos space marine_possessed.zip): braço esquerdo mutado em garras,
# auréola e esferas acima das costas.
INFANTRY["chaos_possessed_t"] = dict(_TPOSE, civ="chaos",
	src="dl_chaos_possessed/tripo_convert_765d9a2b-6e6a-4293-84ab-94e868ab8749.obj",
	tex_file="dl_chaos_possessed/chaos_space_marine_possessed_basecolor.jpg", height=1.6, anim_scale=1.6, top=0.88, widen=True, arm_weights=True,
	# A mochila, a auréola e as esferas com as hastes vão inteiras com o peito
	# (seguiam os braços e se esticavam).
	rigid=[((0.0, 0.68, 0.55), (1.0, 1.0, 1.0), "chest")])
# Feiticeiro do Caos (dark priest sorceres.zip): manto roxo até o chão, chamas
# psíquicas nos ombros e auréola acima do elmo.
INFANTRY["chaos_sorcerer_t"] = dict(_TPOSE, civ="chaos",
	src="dl_chaos_sorcerer/tripo_convert_d26b52d7-615b-496f-bed9-c066d145fdc1.obj",
	tex_file="dl_chaos_sorcerer/dark_priest_sorceres_basecolor.jpg", height=1.5, anim_scale=1.5, top=0.8, widen=True, arm_weights=True, split_legs=0)
# Horror Rosa de Tzeentch (horror_squad.zip): demônio magro de braços longos,
# chifres altos.
INFANTRY["chaos_horror_t"] = dict(_TPOSE, civ="chaos",
	src="dl_chaos_horror/tripo_convert_8933a89a-deda-4cb9-9990-e4e7c031e782.obj",
	tex_file="dl_chaos_horror/horror_squad_basecolor.jpg", height=1.1, top=0.86)
# Obliterador (chaos_obliterators.zip; OBLITERATER.zip é o mesmo modelo): massa
# de carne e metal, canhão fundido no braço direito, garras no esquerdo, os dois
# braços abertos para a frente. Canhão e garras inteiros com as mãos.
INFANTRY["chaos_obliterator_t"] = {
	"civ": "chaos", "src": "dl_chaos_obliterator/tripo_convert_5b8bfdec-5eb5-49da-8124-2d834c2b8a82.obj",
	"tex_file": "dl_chaos_obliterator/chaos_obliterators_basecolor.jpg", "keep_texture": True, "tris": None,
	"height": 1.8, "anim_scale": 1.8, "top": 0.88, "center": (0.5, 0.78), "widen": True,
	"pose": {"hand_R": (0.12, 0.35, 0.59), "elbow_R": (0.22, 0.6, 0.6),
		"hand_L": (0.88, 0.45, 0.6), "elbow_L": (0.78, 0.7, 0.6)},
	"rigid": [((0.0, 0.0, 0.42), (0.2, 0.6, 0.78), "hand_R"), ((0.8, 0.0, 0.42), (1.0, 0.65, 0.78), "hand_L")],
}
# Príncipe-Demônio (demon_prince.zip): asas de morcego abertas atrás dos braços
# (a pose T medida pelas pontas pegaria as asas): mãos e cotovelos medidos na
# frente (profundidade 0 a 0,3) e tudo atrás de 0,6 vai inteiro com o peito.
INFANTRY["chaos_daemon_prince_t"] = dict(_TPOSE, civ="chaos",
	src="dl_daemon_prince/tripo_convert_87748e69-b331-4ef6-bd10-1e1f804471dc.obj",
	tex_file="dl_daemon_prince/demon_prince_basecolor.jpg", height=2.8, anim_scale=2.8, top=0.84, widen=True,
	pose={"hand_R": (0.17, 0.15, 0.6), "elbow_R": (0.31, 0.15, 0.62),
		"hand_L": (0.83, 0.15, 0.6), "elbow_L": (0.69, 0.15, 0.62)},
	rigid=[((0.0, 0.6, 0.3), (1.0, 1.0, 1.0), "chest")])
# Devorador de Sangue (bloodthrister_daemon.zip): demônio maior de Khorne, asas
# de morcego (meio da profundidade, de 0,38 para trás, e as pontas de cima).
INFANTRY["chaos_bloodthirster_t"] = dict(_TPOSE, civ="chaos",
	src="dl_bloodthirster/tripo_convert_7cba7274-6cda-4ea9-b252-28487007cffa.obj",
	tex_file="dl_bloodthirster/bloodthrister_daemon_basecolor.jpg", height=3.6, anim_scale=3.6, top=0.82, widen=True,
	pose={"hand_R": (0.11, 0.17, 0.56), "elbow_R": (0.25, 0.17, 0.57),
		"hand_L": (0.89, 0.17, 0.56), "elbow_L": (0.75, 0.17, 0.57)},
	rigid=[((0.0, 0.38, 0.38), (0.36, 1.0, 1.0), "chest"), ((0.64, 0.38, 0.38), (1.0, 1.0, 1.0), "chest"),
		((0.0, 0.0, 0.7), (0.38, 1.0, 1.0), "chest"), ((0.62, 0.0, 0.7), (1.0, 1.0, 1.0), "chest")])


# Chefão de Guerra Ork (war_boss.zip, 2026-12-17): substitui o warboss antigo
# (ork_mega); maior que o Meganob, troféus nas costas (top abaixo deles).
INFANTRY["ork_warboss_t"] = dict(_TPOSE, civ="orks",
	src="dl_war_boss/tripo_convert_56a5c668-fae3-4e29-849a-01def531d2db.obj",
	tex_file="dl_war_boss/war_boss_basecolor.jpg", height=1.6, anim_scale=1.6, top=0.86, widen=True, arm_weights=True)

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


def islands_of(char):
	"""Peças soltas da malha (listas de índices de vértices), maior primeiro."""
	import bmesh
	bm = bmesh.new()
	bm.from_mesh(char.data)
	bm.verts.ensure_lookup_table()
	seen, comps = set(), []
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
		comps.append(comp)
	bm.free()
	return sorted(comps, key=len, reverse=True)


def rigid_islands(char, boxes, every=False):
	"""Peças soltas (menos a principal; com every, todas) com o centro dentro
	de uma caixa (frações da caixa do modelo): inteiras com o osso da
	primeira caixa que o contém (asas nas costas, peças de um traje)."""
	lo, hi = bounds([char])
	comps = islands_of(char)
	for comp in (comps if every else comps[1:]):
		co = [char.data.vertices[i].co for i in comp]
		mid = sum(co, Vector()) / len(co)
		for a, b, bone in boxes:
			p0, p1 = fraction(lo, hi, a), fraction(lo, hi, b)
			if all(p0[k] <= mid[k] <= p1[k] for k in range(3)):
				for g in char.vertex_groups:
					g.remove(comp)
				(char.vertex_groups.get(bone) or char.vertex_groups.new(name=bone)).add(comp, 1.0, "REPLACE")
				if not every:
					log("   peça solta de %d vértices presa em %s" % (len(comp), bone))
				break
	if every:
		log("   %d peças presas pelo centro a um osso cada" % len(comps))


def pose_arms(arm, char, pose, stretch=True, only=None):
	"""Leva os braços do esqueleto até a pose do personagem. Com stretch, o
	braço e o antebraço crescem ou encolhem até o cotovelo e o pulso medidos
	(braços compridos: zumbi, garras do demônio); sem isso o osso da mão fica
	no meio do antebraço e a mão de verdade pega peso de outra parte."""
	lo, hi = bounds([char])
	size = hi - lo
	verts = [v.co for v in char.data.vertices] if only is None else [char.data.vertices[i].co for i in only]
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


def shoulder_width(verts, height):
	"""Largura no alto dos ombros (80-86% da altura do corpo): ombreiras e
	deltoides; acima dos braços da pose T e abaixo da cabeça larga."""
	xs = sorted(v.x for v in verts if 0.80 * height <= v.z <= 0.86 * height)
	cut = len(xs) // 50
	return xs[-cut - 1] - xs[cut]


def torso_size(verts, height):
	"""Largura (x) e profundidade (y) do tronco na faixa da barriga (55-65% da
	altura do corpo; na pose T os braços passam mais acima), sem as pontas
	soltas (2% de cada lado)."""
	band = [v for v in verts if 0.55 * height <= v.z <= 0.65 * height]
	xs, ys = sorted(v.x for v in band), sorted(v.y for v in band)
	cut = len(band) // 50
	return xs[-cut - 1] - xs[cut], ys[-cut - 1] - ys[cut]


def widen(arm, body, char):
	"""Corpo largo (Astartes, Ogryn): a altura só não basta. O esqueleto e o
	corpo do jogo (que dá os pesos) se alargam até a largura e a
	profundidade do tronco do personagem: os ombros e os quadris caem dentro
	dos dele e cada placa da armadura pega o peso do osso certo, em vez de o
	tronco seguir o braço e se espremer quando ele se move."""
	dg = bpy.context.evaluated_depsgraph_get()
	e = body.evaluated_get(dg)
	m = e.to_mesh()
	all_verts = [body.matrix_world @ v.co for v in m.vertices]
	height = max(v.z for v in all_verts) - min(v.z for v in all_verts)
	# Só o tronco do corpo do jogo (os braços dele pendem na mesma faixa).
	trunk = {body.vertex_groups[n].index for n in ("hip", "spine", "spine1", "chest") if n in body.vertex_groups}
	body_verts = [all_verts[v.index] for v in m.vertices
		if v.groups and max(v.groups, key=lambda g: g.weight).group in trunk]
	e.to_mesh_clear()
	bw, bd = torso_size(body_verts, height)
	char_verts = [char.matrix_world @ v.co for v in char.data.vertices]
	cw, cd = torso_size(char_verts, height)
	bs, cs = shoulder_width(all_verts, height), shoulder_width(char_verts, height)
	log("   ombros %.2f (corpo do jogo %.2f)" % (cs, bs))
	# Cintura fina e ombreiras enormes (Astartes): vale a maior das duas.
	kx = min(1.6, max(1.0, cw / bw, cs / bs))
	ky = min(1.5, max(1.0, cd / bd))
	for o in (arm, body):
		world = o.matrix_world.copy()
		o.parent = None
		o.matrix_world = Matrix.Diagonal((kx, ky, 1.0, 1.0)) @ world
	bpy.context.view_layer.update()
	em.select([arm, body])
	bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
	log("   tronco %.2f x %.2f (corpo do jogo %.2f x %.2f): esqueleto alargado %.2f x %.2f" % (cw, cd, bw, bd, kx, ky))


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


SKIRT_MAX = 0.8   # peso do quadril no meio do pano (o resto fica com as pernas)


def skirt_blend(arm, char, half):
	"""Pano pendurado na frente das pernas (hábito, tabardo): com split_legs 0
	ele fica preso às duas coxas e vira um lençol esticado entre elas quando
	as pernas se afastam. Na frente do corpo, perto da linha do meio (até
	half x a altura do quadril para cada lado) e abaixo da cintura, o peso
	passa aos poucos para o osso do quadril: o pano pende do cinto e só
	acompanha um pouco as pernas. Transição suave para as bordas, sem emenda."""
	hip = (arm.matrix_world @ arm.data.bones["hip"].head_local).z
	width = half * hip
	ys = sorted(v.co.y for v in char.data.vertices if v.co.z < hip)
	mid = ys[len(ys) // 2]
	group = char.vertex_groups.get("hip") or char.vertex_groups.new(name="hip")
	index = group.index
	count = 0
	for v in char.data.vertices:
		x, y, z = abs(v.co.x), v.co.y, v.co.z
		# frente em -Y; só abaixo da cintura
		if x >= width or y > mid or z > 1.05 * hip:
			continue
		u = 1 - x / width
		t = SKIRT_MAX * u * u * (3 - 2 * u) * min(1.0, (1.05 * hip - z) / (0.15 * hip))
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
	log("   pano da frente: %d vértices pendem do quadril" % count)


ARM_TRUNK = 0.3   # fração do ombro ao cotovelo em que o peso do tronco some


def arm_weights(arm, char):
	"""Braços em pose T: os pesos de cada braço refeitos pela posição ao longo
	dele. Os do corpo do jogo vêm pela superfície mais perto e, num braço bem
	mais grosso (Ogryn, Astartes), o antebraço pega peso dos dedos e do peito:
	quando a mão fecha ou gira ele vira um triângulo achatado. Do cotovelo para
	fora, só ossos do braço (braço, antebraço, mão; os dedos vão com a mão), em
	faixas com transição suave no cotovelo e no pulso; do ombro ao cotovelo, os
	pesos do tronco ficam (a emenda com o peito) e o do braço junta os demais
	ossos dele."""
	groups = {g.name: g for g in char.vertex_groups}
	for side, sign in (("L", 1.0), ("R", -1.0)):
		def x_of(name):
			return sign * (arm.matrix_world @ arm.pose.bones[name].head).x
		chain = ["arm_" + side, "forearm_" + side, "hand_" + side, "finger_" + side, "fingertip_" + side]
		chain_idx = {groups[n].index for n in chain if n in groups}
		shoulder, elbow, wrist = x_of("arm_" + side), x_of("forearm_" + side), x_of("hand_" + side)
		d_elbow, d_wrist = 0.12 * (elbow - shoulder), 0.1 * (wrist - elbow)
		for g in chain[:3]:
			if g not in groups:
				groups[g] = char.vertex_groups.new(name=g)
		# Só na altura dos braços (as pernas abertas e os espinhos dos joelhos
		# passam do ombro em x).
		low = 0.6 * (arm.matrix_world @ arm.pose.bones["arm_" + side].head).z
		changed = 0
		for v in char.data.vertices:
			co = char.matrix_world @ v.co
			x = sign * co.x
			if x <= shoulder or co.z < low:
				continue
			weights = {e.group: e.weight for e in v.groups if e.weight > 0}
			in_chain = sum(w for g, w in weights.items() if g in chain_idx)
			if x < elbow - d_elbow:
				# o peso do tronco só fica junto ao ombro (a emenda com o
				# peito) e some até ARM_TRUNK do braço: num braço grosso a
				# face de dentro pegava peso do peito pela superfície mais
				# perto e, com o braço cruzado à frente (arma de duas mãos),
				# esses vértices ficavam com o peito e esticavam em lascas
				f = min(1.0, max(0.0, (x - shoulder) / (ARM_TRUNK * (elbow - shoulder))))
				f = f * f * (3 - 2 * f)
				other = {g: w for g, w in weights.items() if g not in chain_idx}
				keep = {g: w * (1 - f) for g, w in other.items()}
				total = in_chain + f * sum(other.values())
				if total <= 1e-6:
					continue
			else:
				keep, total = {}, 1.0
			# Parte do braço, antebraço e mão em x (rampas no cotovelo e no pulso).
			t_e = min(1.0, max(0.0, (x - (elbow - d_elbow)) / (2 * d_elbow)))
			t_w = min(1.0, max(0.0, (x - (wrist - d_wrist)) / (2 * d_wrist)))
			share = {"arm_" + side: 1 - t_e, "forearm_" + side: t_e * (1 - t_w), "hand_" + side: t_w}
			for g in list(weights):
				if g not in keep:
					char.vertex_groups[g].remove([v.index])
				elif keep[g] > 1e-4:
					char.vertex_groups[g].add([v.index], keep[g], "REPLACE")
				else:
					char.vertex_groups[g].remove([v.index])
			for name, w in share.items():
				if w * total > 1e-4:
					groups[name].add([v.index], w * total, "REPLACE")
			changed += 1
		log("   braço %s: pesos refeitos em %d vértices (ombro %.2f cotovelo %.2f pulso %.2f)" % (side, changed, shoulder, elbow, wrist))


def armour_point(lo, hi, side, fx, fz, depth):
	"""Ponto do lado (fx do lado esquerdo, espelhado no direito) na altura fz
	e na profundidade (y do mundo) depth."""
	x = fx if side == "L" else 1.0 - fx
	p = fraction(lo, hi, (x, 0.5, fz))
	p.y = depth
	return p


def armour_joints(arm, char, a):
	"""Armadura (Astartes): as juntas do braço no eixo do braço do modelo. O
	ombro vai para o centro da ombreira (o braço gira lá, não dentro do
	peitoral), o cotovelo e o pulso nas folgas entre as placas."""
	lo, hi = bounds([char])
	for side in ("L", "R"):
		depth = arm.pose.bones["forearm_" + side].head.y
		sh, el, wr = (armour_point(lo, hi, side, a[k][0], a[k][1], depth) for k in ("shoulder", "elbow", "wrist"))
		aim_bone(arm, "shoulder_" + side, sh, True)
		aim_bone(arm, "arm_" + side, el, True)
		aim_bone(arm, "forearm_" + side, wr, True)
		aim_bone(arm, "hand_" + side, wr + (wr - el).normalized() * arm.data.bones["hand_" + side].length)
		log("   armadura %s: ombro %s cotovelo %s pulso %s" % (side, [round(c, 2) for c in sh], [round(c, 2) for c in el], [round(c, 2) for c in wr]))


def armour_weights(arm, char, a):
	"""Armadura que não entorta: cada peça inteira num osso só. A ombreira
	(x entre pad[0] e pad[1] do lado, acima de pad_low) com a clavícula
	(shoulder_*): o braço gira por baixo dela; braço até o cotovelo,
	antebraço até o pulso e a mão; o tronco, cada vértice com o osso que mais
	pesa nele (peito, coluna, quadril), sem mistura."""
	lo, hi = bounds([char])
	groups = {g.name: g for g in char.vertex_groups}
	names = {g.index: g.name for g in char.vertex_groups}
	def gx(fx):
		return fraction(lo, hi, (fx, 0.5, 0.5)).x
	low = fraction(lo, hi, (0.5, 0.5, a["pad_low"])).z
	arm_low = fraction(lo, hi, (0.5, 0.5, a.get("arm_low", a["pad_low"] - 0.06))).z
	torso = {"hip", "spine", "spine1", "chest", "neck"}
	seg = {}
	for side, sign in (("L", 1.0), ("R", -1.0)):
		mid = gx(0.5)
		x0, x1 = sign * (gx(a["pad"][0] if side == "L" else 1 - a["pad"][0]) - mid), sign * (gx(a["pad"][1] if side == "L" else 1 - a["pad"][1]) - mid)
		xe = sign * (gx(a["elbow"][0] if side == "L" else 1 - a["elbow"][0]) - mid)
		xw = sign * (gx(a["wrist"][0] if side == "L" else 1 - a["wrist"][0]) - mid)
		for v in char.data.vertices:
			co = char.matrix_world @ v.co
			x = sign * (co.x - mid)
			if x < x0:
				continue
			if x < x1:
				if co.z >= low:
					seg[v.index] = "shoulder_" + side
			elif co.z >= arm_low:
				seg[v.index] = "arm_" + side if x < xe else "forearm_" + side if x < xw else "hand_" + side
	for v in char.data.vertices:
		if v.index in seg or not v.groups:
			continue
		best = names[max(v.groups, key=lambda g: g.weight).group]
		if best in torso and a.get("torso", True):
			seg[v.index] = best
	by = {}
	for i, n in seg.items():
		by.setdefault(n, []).append(i)
	for n, idx in by.items():
		for g in char.vertex_groups:
			g.remove(idx)
		(groups.get(n) or char.vertex_groups.new(name=n)).add(idx, 1.0, "REPLACE")
	log("   armadura rígida: " + ", ".join("%s %d" % (n, len(i)) for n, i in sorted(by.items())))


def back_tails(char, top):
	"""Tentáculos que saem das costas (Princesa-Demônio): abaixo da fração top
	da altura eles não se ligam às pernas pela malha. O que, cortado ali, não
	chega aos pés nem é a tanga do meio vai inteiro com o peito; antes, pelos
	pesos da superfície mais perto, esticava entre pernas, braços e costas."""
	lo, hi = bounds([char])
	cut = lo.z + top * (hi.z - lo.z)
	foot = lo.z + 0.04 * (hi.z - lo.z)
	verts = char.data.vertices
	key, parent = {}, {}
	def find(a):
		while parent[a] != a:
			parent[a] = parent[parent[a]]
			a = parent[a]
		return a
	low = {}
	for v in verts:
		if v.co.z < cut:
			# vértices repetidos nas costuras do UV contam como um só
			k = key.setdefault(tuple(round(c, 4) for c in v.co), v.index)
			low[v.index] = k
			parent.setdefault(k, k)
	for e in char.data.edges:
		a, b = e.vertices
		if a in low and b in low:
			ra, rb = find(low[a]), find(low[b])
			if ra != rb:
				parent[ra] = rb
	comps = {}
	for i, k in low.items():
		comps.setdefault(find(k), []).append(i)
	moved = []
	for idx in comps.values():
		zs = [verts[i].co.z for i in idx]
		x = sum(verts[i].co.x for i in idx) / len(idx)
		leg = min(zs) < foot and len(idx) > 0.03 * len(low)
		if not leg and abs(x - (lo.x + hi.x) / 2) > 0.05 * (hi.x - lo.x):
			moved += idx
		log("   parte baixa: %d vértices, x %.2f, z %.2f..%.2f %s" % (len(idx), x, min(zs), max(zs), "-> peito" if idx[0] in moved else "fica"))
	# O tentáculo que encosta numa perna fica ligado a ela: o modelo é
	# simétrico, então o espelho do par já achado completa o que falta.
	near = 0.035 * (hi.z - lo.z)
	found = [verts[i].co.copy() for i in moved]
	have = set(moved)
	mirror = [i for i in low if i not in have and any((Vector((-verts[i].co.x, verts[i].co.y, verts[i].co.z)) - q).length < near for q in found)]
	log("   tentáculos: %d vértices pelo espelho" % len(mirror))
	moved += mirror
	group = char.vertex_groups.get("chest") or char.vertex_groups.new(name="chest")
	for g in char.vertex_groups:
		g.remove(moved)
	group.add(moved, 1.0, "REPLACE")
	log("   tentáculos: %d vértices presos no peito" % len(moved))
	# emendas do tentáculo com as pernas e os braços: viravam lâminas
	import bmesh
	tail = set(moved)
	names = {g.index: g.name for g in char.vertex_groups}
	limb = set()
	for v in char.data.vertices:
		if v.index not in tail and v.groups:
			if names[max(v.groups, key=lambda g: g.weight).group].split("_")[0] in ("thigh", "leg", "foot", "toe"):
				limb.add(v.index)
	bm = bmesh.new()
	bm.from_mesh(char.data)
	bm.verts.ensure_lookup_table()
	bad = [f for f in bm.faces if any(v.index in tail for v in f.verts) and any(v.index in limb for v in f.verts)]
	if bad:
		bmesh.ops.delete(bm, geom=bad, context="FACES")
		bm.to_mesh(char.data)
	bm.free()
	log("   %d triângulos entre tentáculo e membros apagados" % len(bad))


def rigid_arms(arm, char):
	"""Armadura nos braços (pose T): cada vértice do braço vai inteiro para um
	só osso, pela posição ao longo dele: ombreira e braço com o braço, depois
	do cotovelo com o antebraço, depois do pulso com a mão. As placas não
	entortam nem se espremem contra o peito: o braço só dobra nas juntas."""
	groups = {g.name: g for g in char.vertex_groups}
	for side, sign in (("L", 1.0), ("R", -1.0)):
		def x_of(name):
			return sign * (arm.matrix_world @ arm.pose.bones[name].head).x
		shoulder, elbow, wrist = x_of("arm_" + side), x_of("forearm_" + side), x_of("hand_" + side)
		for g in ("arm_" + side, "forearm_" + side, "hand_" + side):
			if g not in groups:
				groups[g] = char.vertex_groups.new(name=g)
		low = 0.6 * (arm.matrix_world @ arm.pose.bones["arm_" + side].head).z
		start = shoulder + RIGID_ARM_START * (elbow - shoulder)
		seg = {"arm_" + side: [], "forearm_" + side: [], "hand_" + side: []}
		for v in char.data.vertices:
			co = char.matrix_world @ v.co
			x = sign * co.x
			if x <= start or co.z < low:
				continue
			seg["arm_" + side if x < elbow else "forearm_" + side if x < wrist else "hand_" + side].append(v.index)
		for name, idx in seg.items():
			for g in char.vertex_groups:
				g.remove(idx)
			groups[name].add(idx, 1.0, "REPLACE")
		log("   braço %s rígido: %s" % (side, ", ".join("%s %d" % (n, len(i)) for n, i in seg.items())))


# Onde começa a parte rígida do braço (fração do ombro ao cotovelo): antes
# disso a emenda com o peito continua misturada.
RIGID_ARM_START = 0.15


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


def tear_arms(char):
	"""Apaga os triângulos que emendam braço, mão ou arma presa na mão ao
	tronco, e uma mão à outra (modelos numa pose de combate, de uma peça só:
	o fuzil encostado na cintura e na mão esquerda, o braço colado no
	flanco). Sem o corte, a emenda vira uma
	placa esticada quando o braço se mexe. O ombro (braço com peito) fica."""
	import bmesh
	names = {g.index: g.name for g in char.vertex_groups}
	upper = {"arm_L", "arm_R"}
	trunk = {"spine", "spine1", "hip"}
	kind = {}
	for v in char.data.vertices:
		if v.groups:
			name = names[max(v.groups, key=lambda g: g.weight).group]
			kind[v.index] = ("a" + name[-1]) if name in ARMS else "u" if name in upper else "t" if name in trunk else "c" if name == "chest" else "l" if name in LEFT_LEG | RIGHT_LEG else None
	bm = bmesh.new()
	bm.from_mesh(char.data)
	def bridge(f):
		k = {kind.get(v.index) for v in f.verts}
		arm = k & {"aL", "aR"}
		# antebraço/mão com tronco ou perna, braço com cintura, uma mão com a outra
		return (arm and k & {"t", "c", "l"}) or ("u" in k and "t" in k) or len(arm) == 2
	bad = [f for f in bm.faces if bridge(f)]
	if bad:
		bmesh.ops.delete(bm, geom=bad, context="FACES")
		bm.to_mesh(char.data)
	bm.free()
	log("   %d triângulos emendando braço (ou arma) e tronco apagados" % len(bad))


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


def robe(char, hem, waist, follow):
	"""Manto longo (da barra hem à cintura waist, frações da altura): pende do
	quadril e, quanto mais perto da barra, mais acompanha a coxa do lado (até
	follow), misturando os dois lados no meio. Sem pesos de braço nem de
	canela: o manto não estica com as mãos nem rasga no passo."""
	lo, hi = bounds([char])
	groups = {n: char.vertex_groups.get(n) or char.vertex_groups.new(name=n) for n in ("hip", "thigh_L", "thigh_R")}
	count = 0
	for v in char.data.vertices:
		fz = (v.co.z - lo.z) / (hi.z - lo.z)
		fx = (v.co.x - lo.x) / (hi.x - lo.x)
		if not hem <= fz < waist or abs(fx - 0.5) > 0.24:
			continue
		leg = follow * (waist - fz) / (waist - hem)
		left = min(1.0, max(0.0, (fx - 0.44) / 0.12))
		for g in char.vertex_groups:
			g.remove([v.index])
		for name, w in (("hip", 1.0 - leg), ("thigh_L", leg * left), ("thigh_R", leg * (1.0 - left))):
			if w > 0.0:
				groups[name].add([v.index], w, "REPLACE")
		count += 1
	log("   manto: %d vértices pendem do quadril" % count)


def cape(char, hem, back, side, top, shoulder, follow):
	"""Capa aberta, fundida ao corpo. Da barra (fração hem da altura) até top, o que
	fica atrás das pernas (fração da profundidade, da frente para as costas,
	acima de back) ou mais longe do meio que side (fração da envergadura) pende do
	quadril e, perto da barra, acompanha a coxa do lado (até follow). Entre top
	e shoulder a parte de trás passa do quadril para o peito, sem peso de braço
	(os braços se mexem sem puxar o pano). Transição suave na borda de back."""
	lo, hi = bounds([char])
	size = hi - lo
	names = ("hip", "chest", "thigh_L", "thigh_R")
	groups = {n: char.vertex_groups.get(n) or char.vertex_groups.new(name=n) for n in names}
	count = 0
	for v in char.data.vertices:
		fx, fy, fz = ((v.co[i] - lo[i]) / size[i] for i in range(3))
		if not hem <= fz < shoulder or abs(fx - 0.5) > 0.36:
			continue
		t = min(1.0, max(0.0, (fy - back + 0.03) / 0.06))
		if fz < top and abs(fx - 0.5) > side:
			t = 1.0
		if t <= 0.0:
			continue
		if fz < top:
			leg = follow * (top - fz) / top
			left = min(1.0, max(0.0, (fx - 0.4) / 0.2))
			want = {"hip": 1.0 - leg, "thigh_L": leg * left, "thigh_R": leg * (1.0 - left)}
		else:
			up = (fz - top) / (shoulder - top)
			want = {"hip": 1.0 - up, "chest": up}
		have = {char.vertex_groups[g.group].name: g.weight for g in v.groups}
		total = sum(have.values()) or 1.0
		for g in char.vertex_groups:
			w = have.get(g.name, 0.0) / total * (1.0 - t) + want.get(g.name, 0.0) * t
			if w > 0.001:
				g.add([v.index], w, "REPLACE")
			elif g.name in have:
				g.remove([v.index])
		count += 1
	em.select([char])
	bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
	bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
	log("   capa: %d vértices" % count)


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


def keep_texture(char, cfg, name, path):
	"""Sem atlas novo: os UVs do arquivo ficam e a textura original é gravada
	como PNG, no mesmo tamanho (nada de perda de qualidade)."""
	img = bpy.data.images.load(os.path.join(WORK, cfg["tex_file"]))
	img.pixels[0]  # lê os pixels agora (antes de trocar o caminho)
	os.makedirs(os.path.dirname(path), exist_ok=True)
	img.filepath_raw = path
	img.file_format = "PNG"
	img.save()
	layers = char.data.uv_layers
	for l in [l for l in layers if l.name != "src"]:
		layers.remove(l)
	layers[0].name = "UVMap"
	final = bpy.data.materials.new(em.CIV + "_" + name)
	final.use_nodes = True
	tex = final.node_tree.nodes.new("ShaderNodeTexImage")
	tex.image = img
	shader = next(n for n in final.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
	final.node_tree.links.new(tex.outputs[0], shader.inputs["Base Color"])
	char.data.materials.clear()
	char.data.materials.append(final)
	log("   textura original %dx%d mantida -> %s" % (img.size[0], img.size[1], os.path.relpath(path, MOD)))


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
	if cfg.get("tris"):
		before = em.decimate(objs, cfg["tris"], 40)
	else:
		before = sum(em.tri_count(o) for o in objs)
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
	if cfg.get("center") == "auto":
		# Meio do tronco: caixa dos vértices perto do eixo, na faixa do quadril
		# (45-60% da altura; os braços em T ficam mais acima).
		h = hi.z - lo.z
		mid_x = (lo.x + hi.x) / 2
		band = [v.co for v in char.data.vertices if lo.z + 0.45 * h <= v.co.z <= lo.z + 0.6 * h and abs(v.co.x - mid_x) < 0.25 * h]
		ys = sorted(c.y for c in band)
		middle = Vector((mid_x, (ys[len(ys) // 20] + ys[-len(ys) // 20 - 1]) / 2, lo.z))
	else:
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
	if cfg.get("widen"):
		widen(arm, body, char)

	em.select([arm])
	bpy.ops.object.mode_set(mode="POSE")
	pose_arms(arm, char, cfg["pose"], cfg.get("stretch_arms", True), islands_of(char)[0] if cfg.get("tips_main") else None)
	if cfg.get("armour"):
		armour_joints(arm, char, cfg["armour"])
	bpy.ops.object.mode_set(mode="OBJECT")
	transfer_weights(body, char)
	if cfg.get("hip_blend", True):
		hip_blend(arm, char)
	if cfg.get("skirt"):
		skirt_blend(arm, char, cfg["skirt"])
	if cfg.get("arm_weights") and cfg["pose"] == "T":
		arm_weights(arm, char)
	if cfg.get("rigid_arms") and cfg["pose"] == "T":
		rigid_arms(arm, char)
	if cfg.get("armour"):
		armour_weights(arm, char, cfg["armour"])
	if cfg.get("rigid_parts", 0.3):
		rigid_parts(char, cfg.get("rigid_parts", 0.3))
	if cfg.get("split_legs", 0.4):
		split_legs(char, cfg.get("split_legs", 0.4))
	bpy.data.objects.remove(body, do_unlink=True)
	rigid(char, cfg.get("rigid", []))
	if cfg.get("robe"):
		robe(char, *cfg["robe"])
	if cfg.get("cape"):
		cape(char, **cfg["cape"])
	if cfg.get("islands"):
		rigid_islands(char, cfg["islands"], cfg.get("islands_all", False))
	if cfg.get("tear_arms"):
		tear_arms(char)
	if cfg.get("back_tails"):
		back_tails(char, cfg["back_tails"])

	# A pose vira o repouso do esqueleto (pose de ligação do .dae).
	em.select([arm])
	bpy.ops.object.mode_set(mode="POSE")
	bpy.ops.pose.select_all(action="SELECT")
	bpy.ops.pose.armature_apply(selected=False)
	bpy.ops.object.mode_set(mode="OBJECT")

	# Atlas de cor (como os veículos), depois o esqueleto.
	texture = os.path.join(MOD, "art", "textures", "skins", "skeletal", cfg["civ"], name + ".png")
	if cfg.get("keep_texture"):
		keep_texture(char, cfg, name, texture)
	else:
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
