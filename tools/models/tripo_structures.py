"""Estruturas do usuário feitas no Tripo3D (um OBJ + basecolor por prédio).

Para cada prédio em STRUCTURES:
  - importa o OBJ (frente em -Y, Z para cima, como os outros prédios do mod);
  - põe na escala do jogo: o maior lado da planta (X ou Y) vira `size`;
  - centra a planta na origem e encosta o chão em z = 0 (afunda `sink` para
    a base não flutuar no terreno irregular);
  - grava art/meshes/structural/<civ>/<nome>.dae e
    art/textures/skins/structural/<civ>/<nome>.png;
  - registra o modelo "<civ>_<nome>" em tools/models/export_report.json
    (min/max/malha/textura), que tools/dow/gen_dow.py usa para a planta,
    a obstrução e o actor (factions.py: structures=...).

Os zips originais ficam em refs/structures/<civ>/.

Uso (na pasta do mod):
  blender -b --python tools/models/tripo_structures.py -- <pasta com uma subpasta por prédio> [nome ...]
  (cada subpasta <nome>/ com o tripo_convert_*.obj e o *_basecolor.jpg do zip)
"""
import glob
import json
import math
import os
import struct
import sys
import zlib

import bpy
import numpy as np
from mathutils import Vector

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
REPORT = os.path.join(MOD, "tools", "models", "export_report.json")

# nome (subpasta): (civ, maior lado da planta no jogo, afundamento[, categoria[, nome no jogo]])
# Afundamento negativo levanta a malha (veículos antigravitacionais Eldar flutuam).
# Categoria "structural" (padrão: chave "<civ>_<nome>" no relatório); "vehicle" e
# "props" (veículos de malha fixa, peças do mapa) gravam art/meshes/<categoria>/<civ>/
# e entram no relatório com o nome no jogo (o gen_civs.py procura o veículo por ele).
STRUCTURES = {
	"settlement": ("orks", 34.0, 0.4),       # Forte da Turba (QG)
	"da_boys_hut": ("orks", 27.0, 0.4),      # Kabana dos Garotos (caserna)
	"power_reator": ("orks", 17.0, 0.3),     # Gerador Ork
	"pile_a_gunz": ("orks", 22.0, 0.3),      # Pilha di Armas (armaria / pesquisa)
	"da_mek_shop": ("orks", 27.0, 0.4),      # Oficina do Mek (veículos)
	"listem_post": ("orks", 11.0, 0.2),      # Posto de Vigia (ponto estratégico)
	"wagaag_banner": ("orks", 12.0, 0.2),    # Estandarte da WAAAGH!
	# Astartes (Ultramarines).
	"stronghold": ("marines", 36.0, 0.4),           # Fortaleza (QG)
	"chapel_barracks": ("marines", 28.0, 0.4),      # Capela-Quartel
	"reator_level1": ("marines", 16.0, 0.3),        # Reator de Plasma (gerador)
	"reator_level2": ("marines", 18.0, 0.3),        # Reator Avançado (termogerador)
	"armoury": ("marines", 27.5, 0.3),              # Armaria (+25%)
	"machine_cult": ("marines", 32.5, 0.4),         # Culto da Máquina (veículos, +25%)
	"orbtal_relay": ("marines", 22.0, 0.3),         # Relé Orbital (estrutura de nível)
	"sacret_arctefact": ("marines", 20.0, 0.3),     # Artefato Sagrado (Irmãs de Batalha)
	"listerning_post": ("marines", 13.0, 0.2),      # Posto de Escuta
	"heavy_bolter_turret": ("marines", 9.0, 0.2),   # Torre de Bólter Pesado
	# Orks, lote 2: veículos e o ponto de controle (todas as facções).
	"dl_wartrack": ("orks", 9.5, 0.1, "vehicle", "wartrak"),             # Wartrak (lagartas, lança-rokkits)
	"dl_fighta_bomb": ("orks", 15.0, 0.0, "vehicle", "fighta_bommer"),   # Fighta-Bommer (aeronave e o bombardeiro do poder)
	"dl_point_control": ("dow", 9.0, 0.4, "props", "point_control"),    # ponto estratégico antigo (hoje só cenário)
	"control_point2": ("dow", 13.0, 0.15, "props", "strategic_ring"),   # ponto estratégico: anel e pedestal do estandarte
	"dl_looted_tank": ("orks", 11.0, 0.0, "vehicle", "looted_tank"),     # Tanque Saqueado
	# Guarda Imperial (Astra Militarum).
	"field_command": ("imperial", 36.0, 0.4),          # Comando de Campo (QG)
	"military_barracks": ("imperial", 28.0, 0.4),      # Comando de Infantaria (caserna)
	"reator_level_01": ("imperial", 16.0, 0.3),        # Gerador de Plasma
	"tatical_control": ("imperial", 26.0, 0.3),        # Controle Tático (armaria / pesquisa)
	"mechanical_control": ("imperial", 30.0, 0.4),     # Comando Mecanizado (veículos leves)
	"mars_partner_command": ("imperial", 32.0, 0.4),   # Comando Padrão Marte (blindados; estrutura de nível)
	"listerning_outpost": ("imperial", 13.0, 0.2),     # Posto de Escuta
	"heavy_botter_tower": ("imperial", 9.0, 0.2),      # Torre de Bólter Pesado
	# Eldar (osso-espectral; os zips em refs/structures/eldar/; os dois
	# reatores renomeados reator_eldar_0N para não colidir com os da Guarda).
	"webway_assembly": ("eldar", 36.0, 0.4),           # Assembleia da Teia (QG)
	"aspect_portal": ("eldar", 28.0, 0.4),             # Portal de Aspecto (caserna)
	"reator_eldar_01": ("eldar", 16.0, 0.3),           # Gerador de Plasma
	"reator_eldar_02": ("eldar", 18.0, 0.3),           # Gerador Termoplasma
	"soul_shrine": ("eldar", 16.0, 0.3),               # Santuário das Almas (armaria / pesquisa)
	"support_portal": ("eldar", 30.0, 0.4),            # Portal de Apoio (veículos)
	"webway_gate": ("eldar", 22.0, 0.3),               # Portal da Teia (estrutura de nível)
	"support_plataform": ("eldar", 10.0, -3.0),        # Plataforma de Apoio (torre; paira 3 m acima do chão)
	"listening_shirine": ("eldar", 13.0, 0.2),         # Santuário de Escuta
	# Caos (Legião Negra; os zips em refs/structures/chaos/).
	"stronghould": ("chaos", 36.0, 0.4),               # Templo do Caos (QG)
	"temple_barracks": ("chaos", 28.0, 0.4),           # Templo Profano (caserna)
	"reator_lvel_01": ("chaos", 16.0, 0.3),            # Gerador Profano
	"reator_level_02": ("chaos", 18.0, 0.3),           # Gerador Disforme (termogerador)
	"armory": ("chaos", 26.0, 0.3),                    # Armaria do Caos
	"mechanical_pit": ("chaos", 30.0, 0.4),            # Forja de Máquinas (veículos)
	"sacrificial_cicle": ("chaos", 24.0, 0.2),         # Altar da Disformidade (estrutura de nível)
	"daemon_pit_portal": ("chaos", 24.0, 0.3),         # Fosso Demoníaco (fortaleza: Devorador de Sangue)
	"listerning_tower": ("chaos", 10.0, 0.2),          # Posto Profano
	"chaos_bolter_tower": ("chaos", 9.0, 0.2),         # Torre de Bólter Profano
	# Veículos de malha fixa (os zips em refs/fps/).
	"dl_falcon_grav": ("eldar", 14.0, -1.2, "vehicle", "falcon"),                  # Falcon (tanque antigravitacional)
	"dl_brightlance_grav": ("eldar", 9.0, -1.2, "vehicle", "brightlance_grav"),    # Plataforma grav de lança brilhante
	"dl_nightwing": ("eldar", 16.0, 0.0, "vehicle", "nightwing"),                 # Nightwing (caça)
	"dl_land_raider": ("marines", 16.0, 0.0, "vehicle", "land_raider"),           # Land Raider
	"dl_land_speeder": ("marines", 8.0, 0.0, "vehicle", "land_speeder"),          # Land Speeder
	"dl_predator_chaos": ("chaos", 13.0, 0.0, "vehicle", "chaos_predator"),       # Predator do Caos
	"dl_rhino_chaos": ("chaos", 11.5, 0.0, "vehicle", "chaos_rhino"),             # Rhino do Caos
	"dl_hell_talon": ("chaos", 16.0, 0.0, "vehicle", "hell_talon"),               # Hell Talon (caça)
	# T'au: os quatro vinham juntos num GLB (refs/vehicles/tau/tau_veicle.glb,
	# separados por altura em refs/vehicles/tau/<nome>/, textura compartilhada).
	# Antigravitacionais: levantados como o Falcon.
	"dl_devilfish": ("tau", 13.0, -1.0, "vehicle", "devilfish"),                  # Devilfish (transporte de tropas)
	"dl_skyray": ("tau", 13.0, -1.0, "vehicle", "skyray"),                        # Skyray (mísseis buscadores)
	"dl_tau_drone": ("tau", 2.4, -1.6, "vehicle", "attack_drone"),                # Drone do Esquadrão de Drones
	"dl_harbinger": ("tau", 15.0, -1.0, "vehicle", "harbinger"),                  # Drone Harbinger (plataforma pesada)
	# T'au, lote 2 (refs/vehicles/tau/TAU_UNITS_VEIC_02.glb, separado por tools/models/glb_split.py).
	"dl_hammerhead": ("tau", 15.0, -1.0, "vehicle", "hammerhead"),                # Hammerhead (canhão de trilho na torre)
	"dl_barracuda": ("tau", 15.0, 0.0, "vehicle", "barracuda"),                   # Barracuda (caça)
	# Guarda Imperial (refs/vehicles/imperial/GUARDA_VEICULOS.glb, idem); o Leman
	# Russ substitui o modelo antigo (mesmos nomes de arquivo).
	"dl_leman_russ": ("imperial", 15.0, 0.0, "vehicle", "leman_russ"),            # Leman Russ (carro de combate)
	"dl_basilisk": ("imperial", 15.5, 0.0, "vehicle", "basilisk"),                # Basilisk (artilharia Earthshaker)
	"dl_thunderbolt": ("imperial", 16.0, 0.0, "vehicle", "thunderbolt"),          # Thunderbolt (caça)
	# Tirânidas: dois GLBs com cinco prédios cada (refs/structures/tyranids/
	# TYRANID_01.glb e TYRANID_02.glb, separados por tools/models/glb_split.py).
	# Necrons (becron_structures.glb e necron_strutures01.glb, 2026-12-22;
	# peças separadas por tools/models/legion_kits.py em <trabalho>/dl_legion/).
	"dormant_monolith": ("necron", 36.0, 0.4),          # Monólito Adormecido (QG)
	"summoning_core": ("necron", 28.0, 0.4),            # Núcleo de Invocação (caserna)
	"greater_summoning_core": ("necron", 30.0, 0.4),    # Núcleo de Invocação Maior (tropas fortes e veículos)
	"plasma_generator": ("necron", 16.0, 0.3),          # Gerador de Plasma
	"thermo_plasma": ("necron", 18.0, 0.3),             # Gerador Termoplasma
	"forbidden_archive": ("necron", 26.0, 0.3),         # Arquivo Proibido (armaria / pesquisa)
	"energy_core": ("necron", 22.0, 0.3),               # Núcleo de Energia (estrutura de nível)
	"gauss_turret": ("necron", 9.0, 0.2),               # Torre Gauss (o canhão gira: GUNS)
	"obelisk": ("necron", 9.0, 0.2),                    # Obelisco (posto de escuta)
	"gauss_pylon": ("necron", 11.0, 0.2),               # Pilone de Lança Gauss (a Torre Gauss inteira; pasta ligada a gauss_turret/)
	"hive_spire": ("tyranids", 36.0, 0.5),          # Agulha da Colmeia (QG)
	"gaunt_hive": ("tyranids", 30.0, 0.4),          # Colmeia de Ninhada Gaunt (caserna)
	"reclamation_pool": ("tyranids", 17.0, 0.3),    # Poço de Reclamação (gerador)
	"magma_vent": ("tyranids", 18.0, 0.3),          # Fenda de Magma (termogerador)
	"brood_womb": ("tyranids", 26.0, 0.4),          # Útero de Xenótipos (armaria / pesquisa)
	"carnifex_chamber": ("tyranids", 30.0, 0.4),    # Câmara dos Carnifex (monstros)
	"brood_spire": ("tyranids", 20.0, 0.3),         # Agulha Tyranicus (estrutura de nível)
	"capillary_tower": ("tyranids", 10.0, 0.3),     # Torre Capilar (defesa)
	"spore_chimney": ("tyranids", 12.0, 0.3),       # Chaminé de Esporos (posto de escuta)
	"trygon_warren": ("tyranids", 26.0, 0.4),       # Toca do Trygon (fortaleza)
	# Adepta Sororitas (church.glb, gothic_cathedral.glb e
	# sci_fi_religious_buildings.glb, 2026-12-22; tools/models/legion_kits.py).
	# Saem de tools/models/lowpoly_bake.py (malha baixa com cor, relevo e AO
	# assados da original), que lê tamanho e afundamento daqui.
	"ecclesiarchal_chapel": ("sororitas", 34.0, 0.4),      # Capela Eclesiárquica (QG)
	"sororitas_convent": ("sororitas", 32.0, 0.4),         # Convento da Adepta Sororitas (caserna)
	"manufactorum": ("sororitas", 28.0, 0.4),              # Manufactorum (veículos)
	"sacred_plasma_generator": ("sororitas", 16.0, 0.3),   # Gerador de Plasma
	"thermo_plasma_shrine": ("sororitas", 19.0, 0.3),      # Gerador Termoplasma
	"holy_reliquary": ("sororitas", 22.0, 0.3),            # Relicário Sagrado (armaria / pesquisa)
	"pristine_sanctuary": ("sororitas", 26.0, 0.4),        # Santuário Imaculado (estrutura de nível)
	"living_saint_shrine": ("sororitas", 26.0, 0.4),       # Santuário da Santa Viva (fortaleza)
	"sororitas_listening_post": ("sororitas", 10.0, 0.2),  # Posto de Escuta
	"sororitas_turret": ("sororitas", 9.0, 0.2),           # Torre de Bólter Pesado (o canhão gira: GUNS)
	# Adeptus Mechanicus (pranchas mechanico_01..04.png; mechanic_01..04.glb,
	# peças de tools/models/legion_kits.py, malha baixa de lowpoly_bake.py).
	"dominus_forge_temple": ("mechanicus", 34.0, 0.4),     # Templo-Forja do Dominus (QG)
	"skitarii_war_foundry": ("mechanicus", 32.0, 0.4),     # Fundição de Guerra Skitarii (caserna)
	"forge_manufactorum": ("mechanicus", 30.0, 0.4),       # Manufactorum (veículos)
	"cybernetica_control_nexus": ("mechanicus", 28.0, 0.4),  # Nexo de Controle Cybernetica (nível 2)
	"mechanicus_armoury": ("mechanicus", 24.0, 0.3),       # Arsenal do Mechanicus (pesquisa)
	"mars_plasma_generator": ("mechanicus", 16.0, 0.3),    # Gerador de Plasma
	"thermic_plasma_reactor": ("mechanicus", 19.0, 0.3),   # Reator Termoplasma
	"noosphere_relay": ("mechanicus", 11.0, 0.2),          # Retransmissor da Noosfera (posto de escuta)
	"cognis_defence_platform": ("mechanicus", 10.0, 0.2),  # Plataforma de Defesa Cognis (o canhão gira: GUNS)
	"void_shield_generator": ("mechanicus", 24.0, 0.3),    # Gerador de Escudo de Vácuo (fortaleza)
	"cult_mechanicus_sanctum": ("mechanicus", 26.0, 0.3),  # Santuário do Culto Mechanicus (segundo quartel)
	"archaeotech_archive": ("mechanicus", 24.0, 0.3),      # Arquivo Archaeotech (pesquisa, nível 2)
	# Hive City, moradias (refs/props/hive/hive_housing/PREDIOS DA HIVECITY.glb,
	# separado por tools/models/glb_split.py; no GLB, de baixo para cima, a
	# ordem inversa da prancha). Peças do mapa: art/meshes/props/hive/.
	"hive_stepped_complex": ("hive", 42.0, 0.3, "props"),   # Complexo Escalonado
	"hive_hab_tower": ("hive", 26.0, 0.3, "props"),         # Torre Residencial
	"hive_dormitory": ("hive", 44.0, 0.3, "props"),         # Dormitório Operário
	"hive_tenement": ("hive", 34.0, 0.3, "props"),          # Cortiço
	"hive_hab_block": ("hive", 38.0, 0.3, "props"),         # Bloco Popular
	"hive_worker_house": ("hive", 13.0, 0.2, "props"),      # Casa Operária
}

# Textura do Tripo inútil (quase toda preta, faixas borradas): UV novo
# (projeção inteligente) e textura procedural pintada pela posição e pela
# normal (tools/models/hive_retexture.py). Valor: altura do andar em metros
# (a grade de janelas segue os andares da prancha do usuário).
# Prédios do mesmo kit triverse.ai (UVs entrelaçados no atlas do kit, uma
# textura só): os Necrons e as Sororitas agora saem de lowpoly_bake.py, com
# malha baixa e textura própria por prédio. Fica vazio para kits futuros.
SHARED_TEX = {}

# Teto de triângulos por facção (decimação): os prédios triverse.ai vêm com até
# 17 mil, e o AO por raios do 2.80 (mesh_ao) cresce com o quadrado disso.
TRIS_CAP = {"dow": 9000, "necron": 12000, "sororitas": 12000}
# Especular por facção: a pedra clara e pouco saturada das Sororitas passava
# por metal (brilho de bronze ao sol).
SPEC_GAIN = {"sororitas": 0.25}

RETEXTURE = {
	"hive_stepped_complex": 3.3,
	"hive_hab_tower": 4.6,
	"hive_dormitory": 4.4,
	"hive_tenement": 5.6,
	"hive_hab_block": 4.2,
	"hive_worker_house": 5.6,
}


# ------------------------------------------------- mapas do material completo
# Prédios, o ponto de controle e os veículos saem com o material
# player_trans_ao_parallax_spec.xml: além da basecolor, um mapa de oclusão
# (AO, assado no Cycles num segundo UV, que o jogo lê em a_uv1), um normal
# map (relevo tirado da luminância da basecolor em duas escalas, fina e
# média, com uma máscara que tira o relevo das áreas de pintura lisa; verde
# no padrão do jogo, altura do parallax no alfa) e um mapa especular (metal
# claro e pouco saturado brilha, pedra e tinta não). Especular em MAPS_SIZE,
# normal em NORM_SIZE, o AO em AO_SIZE, ao lado da textura: <nome>_norm.png,
# <nome>_spec.png e ao/<nome>.png.
MAPS_SIZE = 2048
NORM_SIZE = 512  # o normal map é calculado em MAPS_SIZE e reduzido (média 4x4) para caber no repositório
AO_SIZE = 2048
AO_SAMPLES = 160
AO_MARGIN = 12

# Limpeza da malha do Tripo antes do sombreamento: junta vértices repetidos
# (distância em metros, já na escala do jogo), apaga faces degeneradas e
# peças soltas e vira para fora as normais invertidas.
MERGE_DIST = 0.002

# Sombreamento suave por ângulo (o "Shade Auto Smooth" do Blender) em todos
# os modelos: o OBJ do Tripo traz normais suaves em tudo (as quinas
# ficam arredondadas, borradas); sem elas, faces que se encontram em menos de
# SMOOTH_ANGLE graus são suavizadas e as quinas mais vivas que isso ficam
# marcadas (o usuário testou 30 e 50 graus: ambos ficam melhores).
SMOOTH_ANGLE = 50

# Depois do smooth, normais ponderadas pela área das faces (modificador
# Weighted Normal, na exportação): as faces grandes mandam, então
# paredes e placas ficam planas de fato, sem os degradês de sombra da malha
# irregular, e as quinas marcadas pelo ângulo continuam marcadas.
WEIGHTED_NORMAL_WEIGHT = 100


# Aeronaves: AO sem o chão.
AIRCRAFT = {"dl_fighta_bomb", "dl_nightwing", "dl_hell_talon", "dl_tau_drone", "dl_barracuda", "dl_thunderbolt"}

# Blender 2.80 (o do snap) também serve: sem o importador OBJ novo, sem o
# "smooth por ângulo" do 4.1 e com o smart_project em graus.
OLD_BLENDER = bpy.app.version < (3, 2, 0)


def write_png(path, arr):
	"""Grava um array (altura, largura, canais) 0..1 com a linha 0 embaixo (como o Blender)."""
	a = (np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8)[::-1]
	h, w, c = a.shape
	raw = b"".join(b"\0" + a[y].tobytes() for y in range(h))
	chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
	color = {1: 0, 3: 2, 4: 6}[c]
	os.makedirs(os.path.dirname(path), exist_ok=True)
	with open(path, "wb") as f:
		f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, color, 0, 0, 0))
			+ chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def pixels(img):
	if img.colorspace_settings.name != "Non-Color":  # trocar de novo apaga uma imagem gerada (o AO assado)
		img.colorspace_settings.name = "Non-Color"
	w, h = img.size
	if OLD_BLENDER:
		a = np.array(img.pixels[:], dtype=np.float32)  # 2.80: sem foreach_get nos pixels
	else:
		a = np.empty(w * h * 4, dtype=np.float32)
		img.pixels.foreach_get(a)
	return a.reshape(h, w, 4)


def blur(a, r):
	"""Borrão de caixa separável (com borda repetida), raio r em pixels."""
	for axis in (0, 1):
		pad = [(0, 0)] * a.ndim
		pad[axis] = (r + 1, r)
		c = np.cumsum(np.pad(a, pad, mode="edge"), axis=axis)
		a = (np.take(c, range(2 * r + 1, c.shape[axis]), axis=axis) - np.take(c, range(0, c.shape[axis] - 2 * r - 1), axis=axis)) / (2 * r + 1)
	return a


def shrink_normal(a, size):
	"""Reduz um normal map (RGB = normal, A = altura) pela média de blocos e renormaliza."""
	f = a.shape[0] // size
	if f <= 1:
		return a
	a = a.reshape(size, f, size, f, a.shape[2]).mean(axis=(1, 3))
	n = a[..., :3] * 2 - 1
	n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
	return np.dstack((n * 0.5 + 0.5, a[..., 3:]))


def surface_maps(base_png, norm_png, spec_png, spec_gain=1.0):
	img = bpy.data.images.load(base_png, check_existing=False)
	img.colorspace_settings.name = "Non-Color"  # antes de ampliar: trocar depois recarrega do disco (volta a 1024)
	if tuple(img.size) != (MAPS_SIZE, MAPS_SIZE):
		img.scale(MAPS_SIZE, MAPS_SIZE)
	rgb = pixels(img)[..., :3]
	bpy.data.images.remove(img)
	lum = rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
	# Fundo do atlas (preto entre as ilhas de UV): preenchido com a cor das
	# bordas, para o relevo não ver um degrau na beira de cada ilha.
	mask = (blur((rgb.max(axis=2) > 0.02).astype(np.float32), 1) > 0.99).astype(np.float32)
	fill = lum * mask
	for r in (2, 4, 8, 16, 32, 64):
		w = blur(mask, r)
		est = blur(fill * mask, r) / np.maximum(w, 1e-4)
		fill = np.where(mask > 0, fill, np.where(w > 1e-3, est, fill))
		mask = np.maximum(mask, (w > 1e-3).astype(np.float32))
	lum_f = fill
	# Raios proporcionais ao tamanho (valores pensados para 1024).
	sc = MAPS_SIZE / 1024.0
	R = lambda r: max(1, int(round(r * sc)))
	# Máscara de pintura lisa: onde a cor quase não varia em volta (desvio
	# local pequeno em relação ao brilho), não há relevo a mostrar.
	mean = blur(lum_f, R(3))
	dev = np.sqrt(np.maximum(blur(lum_f * lum_f, R(3)) - mean * mean, 0)) / np.maximum(mean, 0.05)
	detail = np.clip((dev - 0.02) / 0.06, 0, 1)
	detail = blur(detail, R(2))
	# Relevo em duas escalas: fino (riscos, rebites, bordas de placa) e
	# médio (painéis, volumes), sem o tom geral.
	fine = blur(lum_f, R(0.75)) - blur(lum_f, R(3))
	medium = blur(lum_f, R(3)) - blur(lum_f, R(16))
	relief = (fine * 0.55 + medium * 0.45) * (0.15 + 0.85 * detail)
	height = relief + 0.5 * (blur(lum_f, R(16)) - blur(lum_f, R(40)))
	lo, hi = np.percentile(height, (2, 98))
	height = np.clip((height - lo) / max(hi - lo, 1e-4), 0, 1)
	dy, dx = np.gradient(relief)
	k = 9.0 * sc / max(np.percentile(lum_f, 95), 0.1)  # texturas escuras do Tripo: relevo pela variação relativa
	n = np.dstack((-dx * k, dy * k, np.ones_like(dx)))  # verde invertido: o shader do jogo desfaz (y = -y)
	n /= np.linalg.norm(n, axis=2, keepdims=True)
	write_png(norm_png, shrink_normal(np.dstack((n * 0.5 + 0.5, height)), NORM_SIZE))
	# Especular: claro e pouco saturado (metal, vidro) brilha; cores fortes e
	# escuros, não. Brilho relativo ao da própria textura.
	rel = lum / max(np.percentile(lum, 97), 0.1)
	sat = (rgb.max(axis=2) - rgb.min(axis=2)) / np.maximum(rgb.max(axis=2), 0.05)
	spec = np.clip((rel - 0.25) / 0.75, 0, 1) ** 1.4 * np.clip(1.15 - sat * 1.6, 0, 1) * 0.7 * spec_gain + 0.04
	write_png(spec_png, np.repeat(blur(spec, R(0.75))[..., None], 3, axis=2))


def bake_ao(o, size, ao_png, ground=True):
	"""Segundo UV (projeção inteligente) e oclusão ambiente assada nele, com o chão."""
	mesh = o.data
	base_uv = mesh.uv_layers[0]
	ao_uv = mesh.uv_layers.new(name="ao")
	mesh.uv_layers.active = ao_uv
	bpy.ops.object.mode_set(mode="EDIT")
	bpy.ops.mesh.select_all(action="SELECT")
	if OLD_BLENDER:
		bpy.ops.uv.smart_project(angle_limit=60, island_margin=0.004, user_area_weight=0.0, stretch_to_bounds=True)
	else:
		bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004, area_weight=0.0, scale_to_bounds=True)
	bpy.ops.object.mode_set(mode="OBJECT")
	base_uv.active_render = True
	# Chão em z = 0 (o terreno): escurece o pé das paredes. As aeronaves
	# passam o jogo no ar: sem chão, a barriga não fica preta.
	plane = None
	if ground:
		bpy.ops.mesh.primitive_plane_add(size=size * 3, location=(0, 0, 0))
		plane = bpy.context.active_object
		plane.select_set(False)
	scene = bpy.context.scene
	scene.render.engine = "CYCLES"
	scene.cycles.device = "CPU"
	# 2.80: o bake sai quase uniforme e é refeito pelo mesh_ao (abaixo, em build): poucas amostras
	scene.cycles.samples = 2 if OLD_BLENDER else AO_SAMPLES
	if scene.world is None:
		scene.world = bpy.data.worlds.new("w")
	scene.world.light_settings.distance = max(2.5, size * 0.12)
	img = bpy.data.images.new("ao", AO_SIZE, AO_SIZE, alpha=False, float_buffer=True)
	img.colorspace_settings.name = "Non-Color"
	mat = o.active_material or bpy.data.materials.new("m")
	if not o.data.materials:
		o.data.materials.append(mat)
	mat.use_nodes = True
	for m in o.data.materials:
		node = m.node_tree.nodes.new("ShaderNodeTexImage")
		node.image = img
		m.node_tree.nodes.active = node
	bpy.ops.object.select_all(action="DESELECT")
	o.select_set(True)
	bpy.context.view_layer.objects.active = o
	bpy.ops.object.bake(type="AO", uv_layer="ao", margin=AO_MARGIN, use_clear=True)
	ao = pixels(img)[..., 0]
	# Clareia um pouco (o AO só escurece a luz ambiente) e suaviza o ruído.
	ao = np.clip(0.18 + 0.82 * blur(ao, max(1, AO_SIZE // 1024)), 0, 1)
	write_png(ao_png, np.repeat(ao[..., None], 3, axis=2))
	for m in o.data.materials:
		m.node_tree.nodes.remove(m.node_tree.nodes.active)
	if plane:
		bpy.data.objects.remove(plane)
	mesh.uv_layers.active = base_uv
	o.select_set(True)


def clean_mesh(o):
	"""Junta vértices repetidos, apaga faces degeneradas e peças soltas, normais para fora."""
	# bmesh, não os operadores do modo de edição: depois deles o Cycles cai
	# ao assar o AO.
	import bmesh
	before = (len(o.data.vertices), len(o.data.polygons))
	bm = bmesh.new()
	bm.from_mesh(o.data)
	bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=MERGE_DIST)
	bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=MERGE_DIST * 0.5)
	bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
	bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context="EDGES")
	bm.faces.ensure_lookup_table()
	old = [f.normal.copy() for f in bm.faces]
	bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
	flipped = sum(1 for f, n in zip(bm.faces, old) if f.normal.dot(n) < 0)
	bm.to_mesh(o.data)
	bm.free()
	o.data.update()
	print("  limpeza: %d -> %d vértices, %d -> %d faces, %d viradas para fora" % (before[0], len(o.data.vertices), before[1], len(o.data.polygons), flipped), flush=True)


def shade_hard_surface(o):
	"""Normais do Tripo fora, limpeza e smooth por ângulo."""
	if o.data.has_custom_normals:
		bpy.ops.mesh.customdata_custom_splitnormals_clear()
	clean_mesh(o)
	if OLD_BLENDER:
		bpy.ops.object.shade_smooth()
		o.data.use_auto_smooth = True
		o.data.auto_smooth_angle = math.radians(SMOOTH_ANGLE)
	else:
		bpy.ops.object.shade_smooth_by_angle(angle=math.radians(SMOOTH_ANGLE), keep_sharp_edges=True)


def weighted_normals(o):
	"""Modificador Weighted Normal, aplicado na exportação. Vai depois do AO:
	o Cycles cai ao assar malhas com normais próprias (custom normals)."""
	mod = o.modifiers.new("weighted", "WEIGHTED_NORMAL")
	mod.mode = "FACE_AREA"
	mod.weight = WEIGHTED_NORMAL_WEIGHT
	mod.keep_sharp = True


# Torres com a arma separada da base: a parte acima de GUNS[nome] (fração
# da altura) vira a arma, uma malha própria com o pivô no anel da torre
# (centro da planta da arma logo acima do corte), que o jogo gira na
# direção do alvo (entidade de torreta do TurretHolder; gen_dow.py). A base
# fica com o modelo "<civ>_<nome>"; a arma, "<civ>_<nome>_gun", com
# "mount" = pivô na base (x, y, z). Os cortes ficam tampados. Uma parte por
# processo do Blender: "<nome>" faz a base, "<nome>:gun" a arma.
GUNS = {
	"chaos_bolter_tower": 0.53,
	"heavy_bolter_turret": 0.516,
	"heavy_botter_tower": 0.45,
	"gauss_turret": 0.46,
	"sororitas_turret": 0.5,
	"cognis_defence_platform": 0.78,
	# Veículos: torre no topo, só dentro da caixa da planta (x0, x1, y0, y1 em
	# frações; y 0 = frente), para não levar junto o motor ou as aletas mais
	# altas que o anel da torre. A malha sai como "<nome>_turret" (gen_civs.py).
	"dl_leman_russ": (0.70, (0.27, 0.75, 0.0, 0.62)),
	"dl_basilisk": (0.50, (0.25, 0.75, 0.0, 0.74)),
	"dl_hammerhead": (0.52, (0.2, 0.8, 0.0, 0.95)),
	"dl_falcon_grav": (0.66, (0.36, 0.64, 0.3, 0.78)),
	"dl_predator_chaos": (0.57, (0.2, 0.8, 0.0, 0.72)),
	"dl_looted_tank": (0.56, (0.15, 0.85, 0.0, 0.7)),
}


def size_of(bm):
	return max(v.co.z for v in bm.verts) - min(v.co.z for v in bm.verts)


def split_gun(o, frac, part):
	"""Corta a malha num plano horizontal e fica com a base ou com a arma
	(frac: altura do corte, ou (altura, caixa da planta) nos veículos)."""
	import bmesh
	bm = bmesh.new()
	bm.from_mesh(o.data)
	box = None
	if isinstance(frac, tuple):
		frac, box = frac
		xs = [v.co.x for v in bm.verts]
		ys = [v.co.y for v in bm.verts]
		bx = (min(xs) + box[0] * (max(xs) - min(xs)), min(xs) + box[1] * (max(xs) - min(xs)),
			min(ys) + box[2] * (max(ys) - min(ys)), min(ys) + box[3] * (max(ys) - min(ys)))
	zs = [v.co.z for v in bm.verts]
	# Veículos: fração da altura da própria malha (os antigravitacionais
	# começam acima do chão).
	cut = (min(zs) + frac * (max(zs) - min(zs))) if box else frac * max(zs)
	bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=(0, 0, cut), plane_no=(0, 0, 1))
	bm.faces.ensure_lookup_table()
	def inside(c):
		return box is None or (bx[0] <= c.x <= bx[1] and bx[2] <= c.y <= bx[3])
	upper = [f for f in bm.faces if f.calc_center_median().z > cut and inside(f.calc_center_median())]
	# Peças acima do corte que não são da arma (pontas de espigões, antenas
	# da base): ilhas pequenas, longe do centro e encostadas no corte, ficam
	# na base (a boca do cano, solta no ar, continua na arma).
	span = max(max(v.co.x for v in bm.verts) - min(v.co.x for v in bm.verts), max(v.co.y for v in bm.verts) - min(v.co.y for v in bm.verts))
	todo, islands = set(upper), []
	while todo:
		stack, isl = [todo.pop()], []
		while stack:
			f = stack.pop()
			isl.append(f)
			for e in f.edges:
				for g in e.link_faces:
					if g in todo:
						todo.remove(g)
						stack.append(g)
		islands.append(isl)
	def far_small(isl):
		c = sum((f.calc_center_median() for f in isl), Vector()) / len(isl)
		touches = min(v.co.z for f in isl for v in f.verts) < cut + 1e-3
		return touches and len(isl) < 0.03 * len(upper) and Vector((c.x, c.y)).length > 0.28 * span
	upper = [f for isl in islands if not far_small(isl) for f in isl]
	band = 0.06 * size_of(bm)
	ring = [v.co for f in upper for v in f.verts if v.co.z < cut + band]
	pivot = Vector(((min(c.x for c in ring) + max(c.x for c in ring)) / 2, (min(c.y for c in ring) + max(c.y for c in ring)) / 2, cut))
	keep = set(upper) if part == "gun" else set(bm.faces) - set(upper)
	bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in keep], context="FACES")
	bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
	# Tampa: as bordas abertas no plano do corte.
	# Nos veículos o recorte da caixa sobe pela lateral da torre: a borda
	# do buraco não fica só no plano, então vale toda borda aberta do corte
	# para cima.
	if box:
		edges = [e for e in bm.edges if e.is_boundary and all(v.co.z > cut - 1e-4 for v in e.verts)]
	else:
		edges = [e for e in bm.edges if e.is_boundary and all(abs(v.co.z - cut) < 1e-4 for v in e.verts)]
	uv = bm.loops.layers.uv.active
	uvs = [l[uv].uv.copy() for e in edges for v in e.verts for l in v.link_loops]
	new = bmesh.ops.holes_fill(bm, edges=edges, sides=0)["faces"]
	if uvs:
		mid = sum(uvs, Vector((0, 0))) / len(uvs)
		for f in new:
			for l in f.loops:
				l[uv].uv = mid
	if part == "gun":
		for v in bm.verts:
			v.co -= pivot
	bm.to_mesh(o.data)
	bm.free()
	o.data.update()
	print("  %s: corte em z %.2f, pivô %s, %d tampas" % (part, cut, tuple(round(c, 2) for c in pivot), len(new)), flush=True)
	return [round(c, 3) for c in pivot]


def new_uv(o):
	"""Troca o UV do Tripo por uma projeção inteligente (para a textura nova)."""
	mesh = o.data
	while len(mesh.uv_layers) > 1:
		mesh.uv_layers.remove(mesh.uv_layers[-1])
	mesh.uv_layers.active = mesh.uv_layers[0]
	bpy.ops.object.mode_set(mode="EDIT")
	bpy.ops.mesh.select_all(action="SELECT")
	if OLD_BLENDER:
		bpy.ops.uv.smart_project(angle_limit=55, island_margin=0.004, user_area_weight=0.0, stretch_to_bounds=True)
	else:
		bpy.ops.uv.smart_project(angle_limit=math.radians(55), island_margin=0.004, area_weight=0.0, scale_to_bounds=True)
	bpy.ops.object.mode_set(mode="OBJECT")


def fix_inside_out(o):
	"""Malha do avesso (a maior parte da área virada para o centro, como a
	Colmeia de Ninhada depois do recalc_face_normals): inverte todas as faces. O jogo desenha
	só a frente, então do avesso o prédio aparece oco/transparente."""
	cen = Vector([sum(v.co[k] for v in o.data.vertices) / len(o.data.vertices) for k in range(3)])
	out = total = 0.0
	for p in o.data.polygons:
		total += p.area
		if p.normal.dot(p.center - cen) > 0:
			out += p.area
	if total and out / total < 0.4:
		for p in o.data.polygons:
			p.flip()
		o.data.update()
		print("  malha do avesso (%.0f%% da área para fora): faces invertidas" % (100 * out / total), flush=True)


def build(name, folder, part=None):
	entry = STRUCTURES[name]
	civ, size, sink = entry[:3]
	cat = entry[3] if len(entry) > 3 else "structural"
	out = entry[4] if len(entry) > 4 else name
	obj_path = glob.glob(os.path.join(folder, "*.obj"))[0]
	tex_path = glob.glob(os.path.join(folder, "*basecolor*"))[0]
	bpy.ops.wm.read_factory_settings(use_empty=True)
	if OLD_BLENDER:
		bpy.ops.import_scene.obj(filepath=obj_path, split_mode="OFF")
	else:
		bpy.ops.wm.obj_import(filepath=obj_path)
	objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
	if len(objs) != 1:
		sys.exit("%s: esperava uma malha, achei %d" % (name, len(objs)))
	o = objs[0]
	bpy.context.view_layer.objects.active = o
	o.select_set(True)
	bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
	tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
	if tris > TRIS_CAP.get(civ, tris):
		dec = o.modifiers.new("decimate", "DECIMATE")
		dec.ratio = TRIS_CAP[civ] / tris
		bpy.ops.object.modifier_apply(modifier=dec.name)
	pts = [v.co for v in o.data.vertices]
	lo = Vector([min(p[k] for p in pts) for k in range(3)])
	hi = Vector([max(p[k] for p in pts) for k in range(3)])
	k = size / max(hi.x - lo.x, hi.y - lo.y)
	shift = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
	for v in o.data.vertices:
		v.co = (v.co - shift) * k - Vector((0, 0, sink))
	o.data.update()
	mount = None
	if name in GUNS:
		part = part or "base"
		mount = split_gun(o, GUNS[name], part)
	tex_name = SHARED_TEX.get(name, out)
	suffix = "_turret" if cat == "vehicle" else "_gun"
	if part == "gun":
		out += suffix
	o.name = out
	shade_hard_surface(o)
	fix_inside_out(o)  # o recalc_face_normals erra em malhas abertas (Colmeia de Ninhada)
	if name in RETEXTURE:
		new_uv(o)
	# Textura: PNG ao lado das outras do mod; o material aponta para ela.
	tex_rel = "%s/%s/%s.png" % (cat, civ, tex_name)
	tex_abs = os.path.join(MOD, "art/textures/skins", tex_rel)
	os.makedirs(os.path.dirname(tex_abs), exist_ok=True)
	img = bpy.data.images.load(tex_path, check_existing=True)
	scene = bpy.context.scene
	scene.render.image_settings.file_format = "PNG"
	scene.render.image_settings.color_mode = "RGB"
	scene.view_settings.view_transform = "Standard"
	# SHARED_TEX_KEEP=1: a textura do kit já gravada por outra peça fica como
	# está (várias peças do mesmo kit em paralelo não regravam o mesmo arquivo).
	keep = name in SHARED_TEX and os.environ.get("SHARED_TEX_KEEP") and os.path.isfile(tex_abs)
	if not keep:
		img.save_render(tex_abs, scene=scene)
	img.filepath = tex_abs  # o .dae aponta para a cópia do mod, não para a pasta de trabalho
	stem = tex_rel[:-4]
	maps = {"norm": stem + "_norm.png", "spec": stem + "_spec.png", "ao": "%s/%s/ao/%s.png" % (cat, civ, out)}
	skins = os.path.join(MOD, "art/textures/skins")
	if name not in RETEXTURE and not keep:
		surface_maps(tex_abs, os.path.join(skins, maps["norm"]), os.path.join(skins, maps["spec"]), SPEC_GAIN.get(civ, 1.0))
	bake_ao(o, size, os.path.join(skins, maps["ao"]), ground=name not in AIRCRAFT and part != "gun")
	weighted_normals(o)
	mesh_rel = "%s/%s/%s.dae" % (cat, civ, out)
	mesh_abs = os.path.join(MOD, "art/meshes", mesh_rel)
	os.makedirs(os.path.dirname(mesh_abs), exist_ok=True)
	bpy.ops.wm.collada_export(filepath=mesh_abs, selected=True, apply_modifiers=True, triangulate=True,
		use_texture_copies=False)
	text = open(mesh_abs, encoding="utf-8").read().replace(tex_abs, os.path.relpath(tex_abs, os.path.dirname(mesh_abs)))
	open(mesh_abs, "w", encoding="utf-8").write(text)
	if text.count("<triangles") != 1:
		sys.exit("%s: o jogo só aceita um bloco <triangles>" % mesh_abs)
	if maps and 'set="1"' not in text:
		sys.exit("%s: o segundo UV (AO) não foi exportado" % mesh_abs)
	sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
	import mesh_ao
	ao = None
	if OLD_BLENDER or name in RETEXTURE:
		# O bake de AO do Cycles 2.80 sai quase uniforme: refaz pelo .dae
		# (raios contra a malha, tools/models/mesh_ao.py) no mesmo UV.
		ground = name not in AIRCRAFT and part != "gun"
		ao = mesh_ao.bake(mesh_abs, AO_SIZE, max(2.5, size * 0.12), ground)
		write_png(os.path.join(skins, maps["ao"]), np.repeat(ao[..., None], 3, axis=2))
	if name in RETEXTURE:
		import hive_retexture
		write_png(tex_abs, hive_retexture.paint(mesh_abs, MAPS_SIZE, RETEXTURE[name], ao))
		surface_maps(tex_abs, os.path.join(skins, maps["norm"]), os.path.join(skins, maps["spec"]))
	pts = [v.co for v in o.data.vertices]
	lo = [round(min(p[i] for p in pts), 3) for i in range(3)]
	hi = [round(max(p[i] for p in pts), 3) for i in range(3)]
	tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
	print("  %s: %s x %s x %s, %d tris" % (out, *(round(b - a, 1) for a, b in zip(lo, hi)), tris))
	extra = {"mount": mount} if part == "gun" else {}
	if cat == "vehicle":
		extra["props"] = {}
	if civ == "hive":
		extra["kit"] = "hive_housing"
	key = "%s_%s" % (civ, name) + ("_gun" if part == "gun" else "") if cat == "structural" else out
	return key, {**extra, "mesh": mesh_rel, "texture": tex_rel, "min": lo, "max": hi, "tris": tris, "tris_original": tris, **maps}


def main():
	args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
	if not args:
		sys.exit(__doc__)
	work, only = os.path.abspath(args[0]), args[1:] or list(STRUCTURES)
	for arg in only:
		name, _, part = arg.partition(":")
		key, entry = build(name, os.path.join(work, name), part or None)
		# relê na hora de gravar: vários Blenders em paralelo somam no relatório
		report = json.load(open(REPORT, encoding="utf-8"))
		report[key] = entry
		with open(REPORT, "w", encoding="utf-8") as f:
			json.dump(report, f, indent="\t", sort_keys=True)
	print("relatório:", REPORT)


if __name__ == "__main__":
	main()
