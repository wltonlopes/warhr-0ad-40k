"""Armas do usuário (Tripo3D, refs/fps/armas.zip) separadas em props (weapon_R).

A folha traz todas as armas lado a lado num só OBJ com uma textura. Cada arma
é um grupo de peças soltas (tools/fps/rig/armas_clusters.json, feito pela
separação por proximidade); aqui cada grupo vira um .dae no padrão dos props
do mod:
  armas de tiro e cajados: cano/ponta para -Y, origem na empunhadura, Z para
  cima, pontos prop_projectile e prop_shoot na boca;
  lâminas: lâmina para +Z, origem no punho.
Todas usam a mesma textura (art/textures/skins/props/tripo/armas.png).

Grava art/meshes/props/tripo/<nome>.dae e art/actors/props/units/weapons/tripo_<nome>.xml.

Segunda folha (refs/fps/eldar_chaos_weapons.zip): armas Eldar e do Caos,
grupos em tools/fps/rig/eldar_chaos_clusters.json e textura própria
(props/tripo/eldar_chaos.png); escolhida com --sheet=eldar_chaos.

Uso (na pasta do mod):
  blender -b --python tools/fps/rig/tripo_weapons.py -- <pasta com o OBJ e a basecolor> [--sheet=eldar_chaos] [arma ...]
  (com nomes de armas, refaz só elas)
"""
import glob
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
CLUSTERS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "armas_clusters.json")

# nome: (grupos da folha, tipo, comprimento no jogo, empunhadura (fração do
# comprimento a partir da traseira/punho), rótulo)
# tipos: gun (tiro), staff (cajado, como gun mas sem boca de tiro útil), blade
WEAPONS = {
	# Eldar
	"eldar_shuriken_catapult": ([0], "gun", 3.0, 0.33, "Catapulta shuriken (Eldar)"),
	"eldar_witchblade": ([1, 2], "blade", 3.0, 0.07, "Espada de energia Eldar"),
	"eldar_scorpion_chainsword": ([3], "blade", 3.0, 0.08, "Espada-serra do Escorpião (Eldar)"),
	# Fuzileiros Espaciais
	"marines_bolter": ([4], "gun", 3.3, 0.27, "Bolter (Fuzileiros)"),
	"marines_chainsword": ([5], "blade", 3.0, 0.08, "Espada-serra (Fuzileiros)"),
	"marines_bolt_pistol": ([6], "gun", 1.75, 0.3, "Pistola bolter (Fuzileiros)"),
	"marines_storm_bolter": ([7, 15, "8low"], "gun", 3.3, 0.25, "Bolter de assalto (Exterminador)"),
	# Orks
	"orks_slugga": ([9, 10], "gun", 1.9, 0.25, "Slugga (Orks)"),
	"orks_choppa": ([11], "blade", 2.4, 0.1, "Choppa (Orks)"),
	"orks_big_choppa": ([13], "blade", 3.4, 0.1, "Big choppa (Orks)"),
	"orks_shoota": ([18, 12], "gun", 3.2, 0.3, "Shoota (Orks)"),
	# Tau e Kroot
	"kroot_rifle": ([16], "gun", 3.6, 0.25, "Fuzil Kroot"),
	# Tau: soldados menores que os Fuzileiros (Guerreiro do Fogo ~3,7 m); o
	# perfil alto das armas Tau pede comprimento menor que o do bolter.
	"tau_neutron_blaster": ([17], "gun", 1.9, 0.3, "Blaster de nêutrons (Vespid)"),
	"tau_rail_rifle": ([19], "gun", 2.7, 0.22, "Fuzil de trilho (Tau)"),
	"tau_pulse_carbine": ([20], "gun", 1.9, 0.35, "Carabina de pulso (Tau)"),
	"tau_burst_rifle": ([21], "gun", 2.2, 0.2, "Fuzil de rajada (Tau)"),
	"tau_pulse_rifle": ([23], "gun", 2.3, 0.3, "Fuzil de pulso (Tau)"),
	# Guarda Imperial
	"imperial_lasgun": ([24, 25], "gun", 3.1, 0.45, "Fuzil laser (Guarda)"),
	"imperial_lasgun_cadian": ([26], "gun", 3.1, 0.45, "Fuzil laser de Cádia (Guarda)"),
	"imperial_laspistol": ([27], "gun", 1.6, 0.3, "Pistola (Guarda)"),
	"imperial_power_sword": ([28], "blade", 2.8, 0.1, "Espada de energia (Comissário)"),
	"imperial_ripper_gun": ([29, 36, 37], "gun", 3.8, 0.2, "Arma Ripper (Ogryn)"),
	"imperial_longlas": ([30], "gun", 3.8, 0.25, "Fuzil longo laser (Guarda)"),
	# Necrons
	"necron_gauss_flayer": ([33], "gun", 3.3, 0.25, "Esfolador gauss (Necrons)"),
	"necron_gauss_flayer_b": ([31], "gun", 3.3, 0.3, "Esfolador gauss (variante)"),
	"necron_gauss_flayer_c": ([32], "gun", 3.3, 0.3, "Esfolador gauss (variante)"),
	"necron_gauss_blaster": ([35], "gun", 3.4, 0.22, "Desintegrador gauss (Necrons)"),
	"necron_warscythe": ([38], "staff", 4.6, 0.35, "Gadanha de guerra (Necrons)"),
	"necron_hyperphase_blade": ([39], "blade", 3.0, 0.12, "Lâmina hiperfásica (Necrons)"),
	"necron_staff_of_light": ([40], "staff", 5.0, 0.32, "Cajado de luz (Necrons)"),
	# Caos
	"chaos_staff": ([41], "staff", 4.4, 0.3, "Cajado do Caos"),
	"chaos_autogun": ([42, 44], "gun", 3.1, 0.3, "Autofuzil (Cultista)"),
	"chaos_chainsword": ([43], "blade", 3.0, 0.08, "Espada-serra do Caos"),
	"chaos_bolter": ([45], "gun", 3.3, 0.25, "Bolter do Caos"),
}
# Folha Eldar e Caos (ELDAR_E _CHAOS_WEAPONS.zip). Machados e o cajado têm a
# cabeça à esquerda na folha (o contrário das outras): "flip" gira 180 graus
# antes de pôr no padrão, e a empunhadura conta a partir do cabo. O prop não
# acompanha a escala do esqueleto: as armas dos demônios grandes já saem no
# tamanho deles.
WEAPONS_EC = {
	"eldar_power_sword": ([0], "blade", 2.8, 0.1, "Espada de energia curva (Banshee)"),
	"eldar_singing_spear": ([1], "staff", 4.6, 0.4, "Lança cantante (Eldar)"),
	"chaos_missile_launcher": ([2], "gun", 3.3, 0.3, "Lança-mísseis do Caos (Havoc)"),
	"eldar_lasblaster": ([3], "gun", 2.8, 0.3, "Lasblaster (Gavião Planador)"),
	"eldar_fusion_gun": ([4], "gun", 2.6, 0.35, "Arma de fusão (Dragão de Fogo)"),
	"eldar_long_rifle": ([5, 6], "gun", 3.8, 0.28, "Fuzil longo Eldar"),
	"eldar_dagger": ([7], "blade", 2.0, 0.14, "Adaga curva Eldar"),
	"eldar_lance": ([8], "staff", 4.4, 0.4, "Lança de gemas (Eldar)", "flip"),
	"chaos_daemon_sword": ([9], "blade", 9.0, 0.09, "Espada demoníaca flamejante (Príncipe-Demônio, ~5 m)"),
	"eldar_death_spinner": ([10], "gun", 2.6, 0.35, "Fiandeira mortal (Aranha da Disformidade)"),
	"eldar_shuriken_pistol": ([11], "gun", 1.7, 0.4, "Pistola shuriken (Eldar)"),
	"chaos_wheel_axe": ([12, 13, 14], "blade", 4.2, 0.12, "Machado da Estrela do Caos (Senhor do Caos)", "flip"),
	"chaos_sorcerer_staff": ([15, 16], "blade", 4.6, 0.3, "Cajado do Feiticeiro (Caos), em pé como a espada", "flip"),
	"chaos_blood_axe": ([17], "blade", 9.0, 0.1, "Machado de sangue (Devorador de Sangue, ~6,5 m)", "flip"),
	"chaos_whip": ([18], "blade", 3.0, 0.1, "Chicote de espinhos (Caos)", "flip"),
}
# Folhas do lote de 2026-12-23 (GLBs triverse.ai da raiz do mod, separados por
# tools/models/legion_kits.py em dl_legion/sheet_<nome>/; grupos de
# tools/fps/rig/sheet_clusters.py). Armas das Irmãs de Batalha (bolter,
# lança-chamas, fuzil de fusão), escudo e maça das Celestinas e o fuzil de
# precisão steampunk dos Ratlings (menor: o prop não cresce com o esqueleto).
WEAPONS_SOR = {
	"sororitas_bolter": ([0], "gun", 2.8, 0.3, "Bolter das Irmãs de Batalha"),
	"sororitas_flamer": ([1], "gun", 2.8, 0.3, "Lança-chamas das Irmãs de Batalha"),
	"sororitas_melta": ([2], "gun", 2.8, 0.3, "Fuzil de fusão das Irmãs de Batalha"),
}
WEAPONS_CEL = {
	"celestian_shield": ([0], "shield", 1.7, 0.5, "Escudo da Celestina (frente para -Y)"),
	"celestian_mace": ([2], "blade", 2.4, 0.1, "Maça da Celestina e da Missionária"),
}
WEAPONS_STEAM = {
	"ratling_sniper_rifle": ([5], "gun", 2.6, 0.3, "Fuzil de precisão do Ratling (steampunk)"),
	# Adeptus Mechanicus: o mesmo fuzil longo vira o galvânico dos Skitarii
	# (maior), o fuzil de plasma azul o calibre de plasma, a lâmina curva a
	# transônica dos Sicarianos e as três pistolas as de arco, rádio e volkite.
	"mechanicus_galvanic_rifle": ([5], "gun", 2.9, 0.3, "Fuzil galvânico dos Skitarii"),
	"mechanicus_plasma_caliver": ([3], "gun", 2.9, 0.3, "Calibre de plasma dos Skitarii"),
	"mechanicus_transonic_blade": ([1], "blade", 2.6, 0.12, "Lâmina transônica (Sicarianos e o Dominus)"),
	"mechanicus_arc_pistol": ([0], "gun", 1.7, 0.3, "Pistola de arco (Mechanicus)"),
	"mechanicus_radium_pistol": ([2], "gun", 1.7, 0.3, "Pistola de rádio (Mechanicus)"),
	"mechanicus_volkite_pistol": ([4], "gun", 1.8, 0.3, "Pistola volkite (Dominus)"),
}
# Armas das super unidades de 2026-12-25 (fantasy_weapons.glb e
# weapon_collection.glb, grupos de sheet_clusters.py no eixo z): o cutelo da
# peste do Príncipe de Nurgle, a lâmina e o chicote da Princesa de Slaanesh, o
# cajado da mutação do Lord of Change e as duas lâminas de Drazhar.
WEAPONS_FANTASY = {
	"daemon_plague_cleaver": ([5], "blade", 7.5, 0.1, "Espada da Peste (Príncipe Demônio de Nurgle)"),
	"daemon_ecstasy_blade": ([3], "blade", 5.5, 0.12, "Lâmina do Êxtase (Princesa Demônio de Slaanesh)"),
	"daemon_whip": ([2], "blade", 6.0, 0.08, "Chicote da Submissão (Princesa Demônio de Slaanesh)"),
	"daemon_tzeentch_staff": ([1], "blade", 10.0, 0.35, "Cajado da Mutação (Lord of Change), em pé como a espada"),
}
WEAPONS_SUPER = {
	"drazhar_blade_r": ([3], "blade", 3.4, 0.12, "Lâmina de Drazhar (direita)"),
	"drazhar_blade_l": ([2], "blade", 3.4, 0.12, "Lâmina de Drazhar (esquerda)"),
}
# Folha da Inquisitora (sci_fi_weapons_set.glb, 2026-12-30; grupos de
# sheet_clusters.py nos eixos xz, folga 0). As armas vêm viradas uns 20 graus
# em torno de Z ("straight": cada uma é endireitada pelo eixo mais longo). A
# besta, a pistola de plasma e o cajado (grupos 1, 2 e 4) ficam fora de uso.
WEAPONS_INQ = {
	"inquisitor_power_sword": ([0], "blade", 2.9, 0.1, "Espada energizada da Inquisitora"),
	"inquisitor_bolt_pistol": ([3], "gun", 1.75, 0.2, "Pistola bolter da Inquisitora"),
}
# Blaster gauss do Imortal ("Blasters Gauss.glb", 2026-12-31): o arquivo é a arma
# inteira (sem grupos), na espessura do modelo (wide: DEPTH a deixaria chata).
WEAPONS_IMMORTAL = {"necron_immortal_blaster": (None, "gun", 3.9, 0.24, "Blaster gauss do Imortal (Necrons)")}
SHEETS = {
	"immortal": dict(weapons=WEAPONS_IMMORTAL, clusters=None, texture="necron_immortal_blaster", zip="Blasters Gauss.glb", wide=2.2, tris=3200,
		muzzle=(0.0, -2.75, 0.23)),  # entre os dois canos (a ponta do arquivo é a lâmina)
	"inquisitor": dict(weapons=WEAPONS_INQ, clusters=os.path.join(os.path.dirname(CLUSTERS), "inquisitor_clusters.json"),
		texture="inquisitor_weapons", zip="sci_fi_weapons_set.glb", straight=True),
	"fantasy": dict(weapons=WEAPONS_FANTASY, clusters=os.path.join(os.path.dirname(CLUSTERS), "fantasy_clusters.json"),
		texture="fantasy_weapons", zip="fantasy_weapons.glb"),
	"super": dict(weapons=WEAPONS_SUPER, clusters=os.path.join(os.path.dirname(CLUSTERS), "super_clusters.json"),
		texture="super_weapons", zip="weapon_collection.glb"),
	"armas": dict(weapons=WEAPONS, clusters=CLUSTERS, texture="armas", zip="armas.zip"),
	"sororitas": dict(weapons=WEAPONS_SOR, clusters=os.path.join(os.path.dirname(CLUSTERS), "sororitas_clusters.json"),
		texture="sororitas_weapons", zip="sororita_weapons.glb"),
	"celestian": dict(weapons=WEAPONS_CEL, clusters=os.path.join(os.path.dirname(CLUSTERS), "celestian_clusters.json"),
		texture="celestian_weapons", zip="sororitas_lanca.glb"),
	"steampunk": dict(weapons=WEAPONS_STEAM, clusters=os.path.join(os.path.dirname(CLUSTERS), "steampunk_clusters.json"),
		texture="steampunk_weapons", zip="steampunk_weapons.glb"),
	"eldar_chaos": dict(weapons=WEAPONS_EC, clusters=os.path.join(os.path.dirname(CLUSTERS), "eldar_chaos_clusters.json"),
		texture="eldar_chaos", zip="eldar_chaos_weapons.zip"),
}

# altura da empunhadura (fração da altura da arma, de baixo; padrão 0,35).
# As armas Tau têm cabo fundo e corpo alto: com 0,35 o cano fica meio metro
# acima da mão e a arma cobre a cabeça ao mirar; mais alto, o cano fica na
# linha do olho.
ZGRIP = {"tau_pulse_rifle": 0.62, "tau_rail_rifle": 0.6, "tau_pulse_carbine": 0.6,
	"tau_burst_rifle": 0.6, "tau_neutron_blaster": 0.55, "necron_immortal_blaster": 0.46}
# Teto de triângulos de um prop (as folhas triverse.ai têm até 15 mil numa arma
# só; o prop se repete em cada soldado do esquadrão): acima disso, decimado.
MAX_TRIS = 2500
# espessura (fração do comprimento) de cada tipo
DEPTH = {"gun": 0.075, "staff": 0.06, "blade": 0.035, "shield": 1.0}
# Armas da Guarda Imperial e das Irmãs de Batalha (pedido de 2026-12-23):
# 15% mais curtas e com o corte (altura e espessura) 30% maior em relação ao
# comprimento novo, isto é, uns 10% mais grossas que antes. As compartilhadas
# com os Fuzileiros (espada de energia, fuzil longo) ficam como estão.
GUARD_SIZE = (0.85, 1.3)
SIZE = {n: GUARD_SIZE for n in ("imperial_lasgun", "imperial_lasgun_cadian", "imperial_laspistol", "imperial_ripper_gun",
	"ratling_sniper_rifle", "celestian_mace")}
# As armas das Irmãs têm o perfil alto (cabo e carregador): no tamanho da
# Guarda ficavam do tamanho do tronco. Bem mais curtas, sem engrossar.
SIZE.update({n: (0.62, 1.0) for n in ("sororitas_bolter", "sororitas_flamer", "sororitas_melta")})
# Armas de fogo humanas (Guarda, Fuzileiros, Irmãs, Mechanicus, Caos): no
# jogo pareciam tábuas. Pedidos de 2026-12-24: largura 3x, depois a arma 30%
# menor e a largura pela metade (1,5x no fim, em proporção à arma). As malhas
# gravadas foram corrigidas por tools/models/thicken_props.py.
HUMAN_GUN_SCALE = 0.7
THICKEN = {n: 1.5 for n in ("imperial_lasgun", "imperial_lasgun_cadian", "imperial_laspistol", "imperial_longlas",
	"imperial_ripper_gun", "inquisitor_bolt_pistol", "marines_bolter", "marines_bolt_pistol", "marines_storm_bolter", "mechanicus_arc_pistol",
	"mechanicus_galvanic_rifle", "mechanicus_plasma_caliver", "mechanicus_radium_pistol", "mechanicus_volkite_pistol",
	"ratling_sniper_rifle", "sororitas_bolter", "sororitas_flamer", "sororitas_melta", "chaos_autogun", "chaos_bolter",
	"chaos_missile_launcher")}
# o grupo 8 tem a garra verde (Eldar, no alto, fora de uso) e restos do bolter
# de assalto (embaixo): "8low" são só os vértices de baixo
SPLIT8_Z = 0.64

ACTOR = '''<?xml version="1.0" encoding="utf-8"?>
<!-- %s: arma do usuário (Tripo3D, refs/fps/%s), tools/fps/rig/tripo_weapons.py.
     %s -->
<actor version="1">
	<castshadow/>
	<group>
		<variant frequency="1" name="Base">
			<mesh>props/tripo/%s.dae</mesh>
			<textures>
				<texture file="props/tripo/%s.png" name="baseTex"/>
			</textures>
		</variant>
	</group>
	<material>basic_trans.xml</material>
</actor>
'''


def log(*a):
	print("@@", *a, flush=True)


def load(src):
	bpy.ops.wm.read_factory_settings(use_empty=True)
	bpy.ops.wm.obj_import(filepath=glob.glob(os.path.join(src, "*.obj"))[0])
	o = [x for x in bpy.context.scene.objects if x.type == "MESH"][0]
	# coordenadas do mundo (o importador guarda a rotação no objeto)
	o.data.transform(o.matrix_world)
	o.matrix_world = Matrix()
	return o


def piece(sheet, verts, name):
	me = sheet.data.copy()
	bm = bmesh.new()
	bm.from_mesh(me)
	bm.verts.ensure_lookup_table()
	bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in verts], context="VERTS")
	bm.to_mesh(me)
	bm.free()
	me.name = name
	o = bpy.data.objects.new(name, me)
	bpy.context.scene.collection.objects.link(o)
	return o


def straighten(o):
	"""Gira a arma em torno de Z até o comprimento dela ficar no eixo X."""
	co = [v.co for v in o.data.vertices]
	mx, my = sum(c.x for c in co) / len(co), sum(c.y for c in co) / len(co)
	sxx, syy = sum((c.x - mx) ** 2 for c in co), sum((c.y - my) ** 2 for c in co)
	angle = 0.5 * math.atan2(2 * sum((c.x - mx) * (c.y - my) for c in co), sxx - syy)
	o.data.transform(Matrix.Rotation(-angle, 4, "Z"))
	log("   endireitada: %.1f graus" % math.degrees(angle))


def place(o, kind, length, grip, zgrip=0.35, flip=False, thick=1.0, wide=1.0):
	"""Folha: boca/ponta para +X, cima +Z. Leva ao padrão do prop. thick:
	fator do corte (altura e espessura) em relação ao comprimento."""
	if flip:
		o.data.transform(Matrix.Rotation(math.pi, 4, "Z"))
	co = [v.co for v in o.data.vertices]
	x0, x1 = min(c.x for c in co), max(c.x for c in co)
	z0, z1 = min(c.z for c in co), max(c.z for c in co)
	y0, y1 = min(c.y for c in co), max(c.y for c in co)
	s = length / (x1 - x0)
	# a folha tem a mesma espessura para todas as armas: ampliada junto com o
	# comprimento, a arma pequena vira uma tábua; a espessura vai à parte
	sd = min(s, DEPTH[kind] * length / max(y1 - y0, 1e-6)) * wide
	if kind == "shield":
		# Escudo: a face da folha (plano XZ, frente para -Y) fica como está, no
		# tamanho "length" de altura; origem no meio (a mão segura no centro).
		s = length / (z1 - z0)
		m = Matrix.Scale(s, 4) @ Matrix.Translation(-Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)))
		o.data.transform(m)
		return Vector((0, 0, 0))
	if kind == "blade":
		# empunhadura: altura do meio dos vértices perto do punho
		gx = x0 + grip * (x1 - x0)
		near = [c.z for c in co if abs(c.x - gx) < 0.03 * (x1 - x0)] or [(z0 + z1) / 2]
		origin = Vector((gx, (y0 + y1) / 2, (min(near) + max(near)) / 2))
		# +X -> +Z (lâmina para cima); cima da folha -> +Y (largura no eixo Y,
		# como a espada-serra antiga; espessura em X)
		rot = Matrix.Rotation(math.radians(-90), 4, "Z") @ Matrix.Rotation(math.radians(-90), 4, "Y")
	else:
		origin = Vector((x0 + grip * (x1 - x0), (y0 + y1) / 2, z0 + zgrip * (z1 - z0)))
		rot = Matrix.Rotation(math.radians(-90), 4, "Z")  # +X -> -Y
	m = rot @ Matrix.Diagonal((s, sd * thick, s * thick, 1.0)) @ Matrix.Translation(-origin)
	front = [c for c in co if c.x > x1 - 0.03 * (x1 - x0)]
	muzzle = m @ Vector((x1, (y0 + y1) / 2, sum(c.z for c in front) / len(front)))
	o.data.transform(m)
	return muzzle


def export(o, name, kind, muzzle, mat="armas"):
	for v in bpy.context.scene.objects:
		v.select_set(False)
	sel = [o]
	if kind not in ("blade", "shield"):
		for point in ("prop_projectile", "prop_shoot"):
			e = bpy.data.objects.new(point, None)
			bpy.context.scene.collection.objects.link(e)
			e.location = muzzle
			e.parent = o
			sel.append(e)
	o.data.materials.clear()
	o.data.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
	for v in sel:
		v.select_set(True)
	bpy.context.view_layer.objects.active = o
	path = os.path.join(MOD, "art/meshes/props/tripo", name + ".dae")
	os.makedirs(os.path.dirname(path), exist_ok=True)
	bpy.ops.wm.collada_export(filepath=path, selected=True, apply_modifiers=True, triangulate=True)
	for v in sel[1:]:
		bpy.data.objects.remove(v)
	return path


def texture(src, name="armas"):
	"""JPG da folha -> PNG (o motor lê PNG/DDS)."""
	try:
		from PIL import Image
	except ImportError:
		log("sem PIL no Python do Blender: converta a basecolor para art/textures/skins/props/tripo/%s.png" % name)
		return
	path = os.path.join(MOD, "art/textures/skins/props/tripo/%s.png" % name)
	os.makedirs(os.path.dirname(path), exist_ok=True)
	img = Image.open(glob.glob(os.path.join(src, "*basecolor*"))[0]).convert("RGB")
	img.save(path)
	log("textura ->", path, img.size)


def main():
	args = sys.argv[sys.argv.index("--") + 1:]
	sheet_name = next((a.split("=", 1)[1] for a in args[1:] if a.startswith("--sheet=")), "armas")
	cfg = SHEETS[sheet_name]
	src, only = args[0], {a for a in args[1:] if not a.startswith("--")}
	clusters = {c["id"]: c for c in json.load(open(cfg["clusters"]))} if cfg["clusters"] else {}
	max_tris = cfg.get("tris", MAX_TRIS)
	sheet = load(src)
	z = [v.co.z for v in sheet.data.vertices]
	texture(src, cfg["texture"])
	for name, (groups, kind, length, grip, label, *opts) in cfg["weapons"].items():
		if only and name not in only:
			continue
		verts = set() if groups else set(range(len(sheet.data.vertices)))
		for g in groups or ():
			if g == "8low":
				verts |= {i for i in clusters[8]["verts"] if z[i] < SPLIT8_Z}
			else:
				verts |= set(clusters[g]["verts"])
		o = piece(sheet, verts, name)
		if cfg.get("straight"):
			straighten(o)
		k_len, k_thick = SIZE.get(name, (1.0, 1.0))
		if name in THICKEN:
			k_len *= HUMAN_GUN_SCALE
		muzzle = place(o, kind, length * k_len, grip, ZGRIP.get(name, 0.35), "flip" in opts, k_thick, THICKEN.get(name, cfg.get("wide", 1.0)))
		muzzle = Vector(cfg["muzzle"]) if "muzzle" in cfg else muzzle
		tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
		if tris > max_tris:
			dec = o.modifiers.new("decimate", "DECIMATE")
			dec.ratio = max_tris / tris
			dec.use_collapse_triangulate = True
			bpy.context.view_layer.objects.active = o
			bpy.ops.object.modifier_apply(modifier=dec.name)
			log(name, "%d triângulos -> ~%d" % (tris, max_tris))
		# Arestas e vértices soltos (sem face) viram <lines> no .dae, que o
		# conversor do jogo recusa ("mesh is made of triangles").
		bm = bmesh.new()
		bm.from_mesh(o.data)
		loose = [e for e in bm.edges if not e.link_faces]
		bmesh.ops.delete(bm, geom=loose, context="EDGES")
		bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_edges], context="VERTS")
		bm.to_mesh(o.data)
		bm.free()
		path = export(o, name, kind, muzzle, cfg["texture"])
		bb = [tuple(round(f(v.co[k] for v in o.data.vertices), 2) for f in (min, max)) for k in range(3)]
		bpy.data.objects.remove(o)
		kinddesc = "Escudo de frente para -Y, origem no meio." if kind == "shield" else "Lâmina para +Z, origem no punho." if kind == "blade" else "Cano para -Y, origem na empunhadura; prop_shoot e prop_projectile na ponta."
		actor = os.path.join(MOD, "art/actors/props/units/weapons/tripo_%s.xml" % name)
		open(actor, "w", encoding="utf-8").write(ACTOR % (label, cfg["zip"], kinddesc, name, cfg["texture"]))
		log(name, len(verts), "vértices", bb, "boca", tuple(round(c, 2) for c in muzzle), "->", os.path.relpath(path, MOD))


main()
