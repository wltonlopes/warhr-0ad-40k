"""Mundos do 40k: grava os mapas aleatórios (maps/random/w40k_<id>.json e
maps/random/w40k/<id>.js, que usam o gerador comum maps/random/w40k/world.js),
os biomas (maps/random/rmbiome/warhr/), as ruínas e destroços de gaia
(simulation/templates/gaia/w40k/), as peças do cenário (gen_scenery.py) e as imagens: a prévia do jogo
(art/textures/ui/session/icons/mappreview/w40k/<id>.png) e o cartão do
seletor de mapas (art/textures/ui/dow/maps/<id>.png), uma "varredura auspex"
desenhada a partir do tema.

Só os mapas com a palavra-chave "w40k" aparecem na escolha da partida
(gui/maps/ZZ_W40kMapFilters.js).

Uso (na pasta do mod):  python3 tools/dow/gen_maps.py
"""
import json
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import gen_ascension
import gen_hive
import gen_manufactorum
import gen_scenery

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MARK = "Gerado por tools/dow/gen_maps.py"
REPORT = json.load(open(os.path.join(MOD, "tools", "models", "export_report.json"), encoding="utf-8"))
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def write(rel, text):
	path = os.path.join(MOD, rel)
	os.makedirs(os.path.dirname(path), exist_ok=True)
	with open(path, "w", encoding="utf-8") as f:
		f.write(text)


def dump(rel, data):
	write(rel, json.dumps(data, ensure_ascii=False, indent="\t") + "\n")


# ----------------------------------------------------------------- ruínas
# nome: (actor, modelo do export_report para a planta, nome, cor no minimapa)
DECOR = {
	"wreck_tank": ("vehicle/imperial/leman_russ.xml", "leman_russ", "Carcaça de Leman Russ", (90, 85, 75)),
	"wreck_chimera": ("vehicle/imperial/chimera.xml", "chimera", "Carcaça de Chimera", (90, 85, 75)),
	"wreck_valkyrie": ("vehicle/imperial/valkyrie.xml", "valkyrie", "Valkyrie abatida", (90, 85, 75)),
	"cathedral": ("structures/imperial/cathedral.xml", "imperial_cathedral", "Catedral em ruínas", (120, 110, 95)),
	"cathedral_colossal": ("structures/imperial/cathedral_colossal.xml", "imperial_cathedral_colossal", "Basílica colossal", (120, 110, 95)),
	# Ruínas das facções: os prédios próprios de cada uma (factions.py
	# structures=; actor de tools/dow/gen_dow.py), no lugar dos kits antigos.
	"imperial_reactor": ("structures/dow/marines/thermo.xml", "marines_reator_level2", "Reator abandonado", (100, 100, 90)),
	"imperial_generator": ("structures/dow/imperial/generator.xml", "imperial_reator_level_01", "Gerador abandonado", (100, 100, 90)),
	"chaos_monument": ("structures/dow/chaos/arsenal.xml", "chaos_sacrificial_cicle", "Altar profano", (130, 40, 40)),
	"chaos_warp_gate": ("structures/dow/chaos/fortress.xml", "chaos_daemon_pit_portal", "Fenda disforme", (130, 40, 40)),
	"necron_obelisk": ("structures/dow/necron/listening_post.xml", "necron_obelisk", "Obelisco necron", (60, 130, 80)),
	"necron_pylon": ("structures/dow/necron/arsenal.xml", "necron_energy_core", "Núcleo de energia adormecido", (60, 130, 80)),
	"necron_tomb": ("structures/dow/necron/barracks.xml", "necron_summoning_core", "Entrada de tumba", (60, 130, 80)),
	"monolith_dormant": ("structures/dow/necron/hq.xml", "necron_dormant_monolith", "Monólito adormecido", (60, 130, 80)),
	"eldar_spire": ("structures/dow/eldar/listening_post.xml", "eldar_listening_shirine", "Agulha de osso-espectral", (90, 120, 160)),
	"eldar_ruin": ("structures/dow/eldar/armory.xml", "eldar_soul_shrine", "Santuário eldar em ruínas", (90, 120, 160)),
}


def decor_templates():
	for name, (actor, model, title, color) in DECOR.items():
		lo, hi = REPORT[model]["min"], REPORT[model]["max"]
		w, d, h = (hi[i] - lo[i] for i in range(3))
		write("simulation/templates/gaia/w40k/%s.xml" % name, """<?xml version="1.0" encoding="utf-8"?>
<!-- %s -->
<Entity parent="template_gaia">
  <Footprint>
    <Square width="%.1f" depth="%.1f"/>
    <Height>%.1f</Height>
  </Footprint>
  <Identity>
    <GenericName>%s</GenericName>
    <Icon>gaia/geology_stone.png</Icon>
  </Identity>
  <Minimap>
    <Color r="%d" g="%d" b="%d"/>
  </Minimap>
  <Obstruction>
    <Static width="%.1f" depth="%.1f"/>
  </Obstruction>
  <VisualActor>
    <Actor>%s</Actor>
  </VisualActor>
</Entity>
""" % (MARK, w, d, h, title, *color, max(1, w - 1), max(1, d - 1), actor))


# ----------------------------------------------------------------- biomas
def env(sky, sun, ambient, fog, water=((0.2, 0.18, 0.15), (0.3, 0.25, 0.2), 0.95), saturation=0.8, contrast=1.1, bloom=0.18,
		elevation=0.45, rotation=-0.6):
	rgb = lambda c: {"r": c[0], "g": c[1], "b": c[2]}
	return {
		"SkySet": sky,
		"SunColor": rgb(sun), "SunElevation": elevation, "SunRotation": rotation,
		"AmbientColor": rgb(ambient),
		"Water": {"WaterBody": {"Color": rgb(water[0]), "Tint": rgb(water[1]), "Murkiness": water[2], "Waviness": 2}},
		"Fog": {"FogThickness": fog[0], "FogFactor": fog[1], "FogColor": rgb(fog[2])},
		"Postproc": {"PostprocEffect": "hdr", "Saturation": saturation, "Contrast": contrast, "Bloom": bloom},
	}


BIOMES = {
	"ash": dict(title="Planícies de Cinza", environment=env("stormy", (1.0, 0.72, 0.5), (0.32, 0.26, 0.24), (0.25, 0.0045, (0.45, 0.33, 0.26)), saturation=0.7, contrast=1.12),
		terrains=dict(mainTerrain=["desert_dirt_cracks", "nubia_dirt_cracks_01", "desert_dirt_badlands"], tier1Terrain="desert_dirt_rocks_2",
			tier2Terrain="steppe_rocks_dirt_01", tier3Terrain="dirt_burned", cliff=["desert_cliff_badlands", "desert_cliff_badlands_2"],
			road="medit_road_broken", roadWild="desert_dirt_persia_rocky", crater="india_mud_01", pavement="medit_city_pavement",
			forestFloor1="dirt_burned"),
		gaia=dict(tree1="gaia/tree/baobab_4_dead", tree2="gaia/tree/bush_badlands")),
	"ruins": dict(title="Colmeia em Ruínas", environment=env("overcast", (0.95, 0.85, 0.72), (0.34, 0.33, 0.33), (0.3, 0.004, (0.42, 0.40, 0.38)), saturation=0.6, contrast=1.15),
		terrains=dict(mainTerrain=["medit_road_broken", "desert_dirt_cracks", "medit_city_pavement"], tier1Terrain="medit_city_tile",
			tier2Terrain="steppe_rocks_dirt_01", tier3Terrain="dirt_burned", cliff=["desert_cliff_badlands", "desert_cliff_badlands_2"],
			road="medit_road_broken", roadWild="desert_dirt_persia_rocky", crater="india_mud_01", pavement="medit_city_pavement"),
		gaia=dict(tree1="gaia/tree/oak_dead", tree2="gaia/tree/poplar_dead")),
	# Cidade Colmeia (mapa hive_city): terrenos do usuário (tools/dow/gen_hive.py).
	"hive": dict(title="Cidade Colmeia", environment=env("overcast", (1.0, 0.82, 0.62), (0.3, 0.29, 0.3), (0.32, 0.0045, (0.36, 0.33, 0.3)),
			saturation=0.62, contrast=1.18, bloom=0.22),
		terrains=dict(mainTerrain="warhr_hive_soot", tier1Terrain="warhr_hive_basalt", tier2Terrain="warhr_hive_metal",
			tier3Terrain="warhr_hive_soot", cliff="warhr_hive_soot", road="warhr_hive_concrete", roadWild="warhr_hive_basalt",
			crater="warhr_hive_soot", pavement="warhr_hive_gothic"),
		gaia=dict(tree1="gaia/tree/oak_dead", tree2="gaia/tree/poplar_dead")),
	"forge": dict(title="Mundo-Forja", environment=env("fog", (1.0, 0.6, 0.35), (0.3, 0.24, 0.22), (0.35, 0.005, (0.38, 0.28, 0.22)),
			water=((0.05, 0.04, 0.03), (0.1, 0.08, 0.05), 0.99), saturation=0.65, contrast=1.2, bloom=0.25),
		terrains=dict(mainTerrain=["india_mud_01", "desert_dirt_persia_rocky", "medit_road_broken"], tier1Terrain="medit_city_pavement",
			tier2Terrain="desert_dirt_rocks_3", tier3Terrain="dirt_burned", cliff=["cliff volcanic coarse", "cliff_darkgray"],
			road="medit_road_broken", roadWild="desert_dirt_persia_rocky", crater="dirt_burned", pavement="medit_city_pavement",
			water="dirt_burned"),
		gaia=dict(tree1="gaia/tree/pine_black_dead", tree2="gaia/tree/bush_badlands")),
	"ice": dict(title="Mundo Gelado", environment=env("stormy", (0.92, 0.97, 1.05), (0.32, 0.4, 0.5), (0.2, 0.005, (0.78, 0.86, 0.95)),
			water=((0.08, 0.25, 0.4), (0.47, 1, 0.5), 0.88), saturation=0.85, contrast=1.08),
		terrains=dict(mainTerrain=["alpine_snow_01", "alpine_snow_02", "polar_snow_b"], tier1Terrain="polar_snow_rocks", tier2Terrain="alpine_snow_rocky",
			tier3Terrain="polar_tundra_snow", cliff=["polar_cliff_a", "polar_cliff_snow"], road="alpine_paving_stones_01", roadWild="alpine_dirt_snow",
			crater="alpine_dirt", pavement="new_alpine_citytile", water="polar_ice_cracked", forestFloor1="alpine_forrestfloor_snow"),
		gaia=dict(tree1="gaia/tree/fir_winter", tree2="gaia/tree/pine_w")),
	"jungle": dict(title="Mundo Mortal", environment=env("cumulus", (1.0, 0.95, 0.82), (0.3, 0.36, 0.3), (0.35, 0.004, (0.55, 0.62, 0.5)),
			water=((0.12, 0.2, 0.1), (0.3, 0.45, 0.2), 0.95), saturation=1.05, contrast=1.05),
		terrains=dict(mainTerrain=["tropic_grass_c", "tropic_grass_plants", "tropic_plants_b"], tier1Terrain="tropic_dirt_b_plants",
			tier2Terrain="tropic_mud_a", tier3Terrain="tropic_swamp_a", cliff=["tropic_cliff_a", "tropic_cliff_b"], road="road_tropic_c",
			roadWild="tropic_dirt_a_plants", crater="tropic_mud_a", pavement="tropic_citytile_plants", water="tropic_swamp_a",
			forestFloor1="tropic_forestfloor_a"),
		gaia=dict(tree1="gaia/tree/tropic_rainforest", tree2="gaia/tree/strangler")),
	"tomb": dict(title="Mundo-Tumba", environment=env("sunny", (1.05, 0.95, 0.78), (0.36, 0.33, 0.3), (0.15, 0.003, (0.8, 0.7, 0.55)), saturation=0.85, contrast=1.1,
			elevation=0.6),
		terrains=dict(mainTerrain=["desert_sand_smooth", "desert_sand_dunes_50", "desert_sand_smooth_b"], tier1Terrain="desert_sand_stones",
			tier2Terrain="desert_dirt_rough", tier3Terrain="desert_sand_dunes_rocks", cliff=["desert_cliff_egypt_1", "desert_cliff_egypt_2"],
			road="sahara_paving_stones_02", roadWild="desert_sand_stones", crater="desert_dirt_cracks", pavement="sahara_paving_stones_01"),
		gaia=dict(tree1="gaia/tree/date_palm_dead", tree2="gaia/tree/bush_badlands")),
	"warp": dict(title="Fenda Disforme", environment=env("stormy", (1.1, 0.45, 0.4), (0.38, 0.2, 0.28), (0.4, 0.006, (0.45, 0.15, 0.2)),
			water=((0.3, 0.05, 0.08), (0.6, 0.1, 0.2), 0.9), saturation=1.15, contrast=1.2, bloom=0.3),
		terrains=dict(mainTerrain=["savanna_dirt_a_red", "savanna_dirt_b_red", "savanna_dirt_rocks_a_red"], tier1Terrain="savanna_dirt_rocks_c_red",
			tier2Terrain="cliff volcanic ground", tier3Terrain="dirt_burned", cliff=["tropic_cliff_volcanic", "cliff volcanic coarse"],
			road="savanna_tile_a_red", roadWild="savanna_tile_a_dirt_red", crater="dirt_burned", pavement="savanna_tile_a_red", water="dirt_burned",
			forestFloor1="dirt_burned"),
		gaia=dict(tree1="gaia/tree/cedar_atlas_4_dead", tree2="gaia/tree/elm_dead")),
}


def biomes():
	for name, b in BIOMES.items():
		dump("maps/random/rmbiome/warhr/%s.json" % name, {
			"Description": {"Title": b["title"], "Description": MARK},
			"Environment": b["environment"],
			"Terrains": b["terrains"],
			"Gaia": b["gaia"],
		})


# ----------------------------------------------------------------- mapas
W = "gaia/w40k/"
SMOKE = "actor|particle/smoke_med.xml"
MAPS = [
	dict(id="ash_plains", name="Planícies de Cinza", world="Armageddon", biome="ash",
		desc="Ermos queimados por séculos de guerra de atrito: crateras de artilharia, trincheiras abandonadas e carcaças de blindados até o horizonte.",
		palette=((70, 56, 46), (122, 98, 76), (164, 132, 98)), accent=(255, 150, 60),
		theme=dict(relief=[10, 5], craters=[120, 300], trenches=True, roads=True,
			forests=dict(trees=["gaia/tree/baobab_4_dead", "gaia/tree/bush_badlands"], count=[2, 8], size=10, gap=16),
			decor=[dict(t=W + "wreck_tank", count=[4, 14]), dict(t=W + "wreck_chimera", count=[4, 12]), dict(t=W + "wreck_valkyrie", count=[1, 3]),
				dict(t="rubble/rubble_stone_4x4", count=[10, 40]),
				dict(t="actor|geology/stone_desert_badlands_furrowed.xml", count=[30, 100], group=[1, 3]),
				dict(t=SMOKE, count=[6, 18], where="crater"), dict(t="actor|props/flora/bush_dry_a.xml", count=[30, 120], group=[2, 4]),
				dict(t=W + "hive/hive_bastion_deck", count=[1, 3], avoidPlayer=26, gap=16), dict(t=W + "hive/hive_obelisk", count=[1, 4], avoidPlayer=16)])),
	dict(id="hive_ruins", name="Colmeia em Ruínas", world="Necromunda", biome="ruins",
		desc="Os níveis inferiores de uma cidade-colmeia que desabou. Quarteirões de escombros, catedrais partidas e avenidas que viram corredores de morte.",
		palette=((62, 60, 58), (104, 100, 94), (150, 144, 134)), accent=(255, 200, 90),
		theme=dict(relief=[6, 3], craters=[50, 140], roads=True, hive=14,
			decor=[dict(t=W + "cathedral", count=[1, 3], avoidPlayer=30, gap=20), dict(t=W + "cathedral_colossal", count=[0, 1], avoidPlayer=40, gap=30),
				dict(t="rubble/rubble_stone_6x6", count=[40, 140], where="hive", gap=1), dict(t="rubble/rubble_stone_wall_long", count=[40, 120], where="hive", gap=1),
				dict(t="rubble/rubble_stone_5x5", count=[40, 120], where="hive", gap=1), dict(t="rubble/rubble_stone_wall_medium", count=[30, 100], where="hive", gap=1),
				dict(t="actor|geology/stone_granite_small.xml", count=[60, 200], group=[2, 5], where="hive"), dict(t=W + "wreck_tank", count=[2, 6]), dict(t="gaia/ruins/stone_structure_tower", count=[4, 14], where="hive"),
				dict(t="gaia/ruins/stone_structure_house", count=[6, 20], where="hive"), dict(t=W + "wreck_chimera", count=[3, 9]),
				dict(t=SMOKE, count=[4, 14], where="hive"),
				# Peças Tripo da Cidade Colmeia (tools/dow/gen_hive.py).
				dict(t=W + "hive/hive_cathedral", count=[1, 2], avoidPlayer=30, gap=20), dict(t=W + "hive/hive_hab_bastion", count=[2, 5], where="hive", avoidPlayer=24, gap=10),
				dict(t=W + "hive/hive_tower_block", count=[2, 6], where="hive", avoidPlayer=24, gap=8), dict(t=W + "hive/hive_bastion_deck", count=[1, 4], where="hive", avoidPlayer=24, gap=8),
				dict(t=W + "hive/hive_marine_statue", count=[1, 4], avoidPlayer=20), dict(t=W + "hive/hive_obelisk", count=[2, 6], avoidPlayer=16),
				dict(t=W + "hive/hive_lamppost", count=[6, 18], where="hive"), dict(t=W + "hive/hive_planter", count=[3, 10], where="hive"),
				dict(t=W + "hive/hive_shrine", count=[1, 4], avoidPlayer=16), dict(t=W + "hive/hive_gatepost", count=[2, 6], where="hive")])),
	dict(id="forge_world", name="Mundo-Forja", world="Lucius", biome="forge",
		desc="Fábricas sem fim sob um céu de fuligem. Reatores abandonados, lagos de óleo e serras de escória dividem o campo.",
		palette=((48, 40, 36), (92, 74, 60), (130, 100, 80)), accent=(255, 110, 40),
		theme=dict(relief=[8, 4], mountains=[2, 16, 26], craters=[30, 90], roads=True, lakes=[2, 2.6, "dirt_burned"],
			decor=[dict(t=W + "imperial_reactor", count=[3, 10], avoidPlayer=24), dict(t=W + "imperial_generator", count=[3, 10], avoidPlayer=24),
				dict(t=W + "wreck_tank", count=[2, 8]), dict(t="rubble/rubble_stone_4x6", count=[10, 30]),
				dict(t="actor|particle/smoke_volcano.xml", count=[3, 8], avoidPlayer=30), dict(t=SMOKE, count=[6, 16]),
				dict(t="actor|geology/stone_desert_med.xml", count=[60, 200], group=[1, 3]), dict(t="rubble/rubble_stone_6x4", count=[20, 60]),
				dict(t=W + "wreck_chimera", count=[2, 8]), dict(t="actor|props/flora/bush_dry_a.xml", count=[30, 100], group=[2, 4]),
				dict(t="gaia/tree/pine_black_dead", count=[20, 60], group=[1, 3], avoidPlayer=10),
				dict(t=W + "hive/hive_manufactorum", count=[2, 5], avoidPlayer=26, gap=12), dict(t=W + "hive/hive_warehouse", count=[2, 5], avoidPlayer=26, gap=12),
				dict(t=W + "hive/hive_tower_block", count=[1, 4], avoidPlayer=24, gap=10), dict(t=W + "hive/hive_lamppost", count=[4, 12])])),
	dict(id="ice_world", name="Mundo Gelado", world="Valhalla", biome="ice",
		desc="Tundra congelada varrida por nevascas. Lagos de gelo, florestas de pinheiros e destroços de uma guerra esquecida sob a neve.",
		palette=((150, 160, 172), (196, 206, 216), (236, 242, 248)), accent=(140, 200, 255),
		theme=dict(relief=[10, 6], mountains=[2, 14, 24], craters=[30, 80], lakes=[3, 3.8, "polar_ice"],
			forests=dict(trees=["gaia/tree/fir_winter", "gaia/tree/pine_w"], count=[6, 22], size=14, floor="alpine_forrestfloor_snow"),
			decor=[dict(t=W + "wreck_tank", count=[2, 8]), dict(t=W + "wreck_valkyrie", count=[1, 3]),
				dict(t="actor|particle/blowing_snow.xml", count=[6, 20]), dict(t="actor|geology/stone_granite_med.xml", count=[20, 80], group=[1, 3]),
				dict(t=W + "hive/hive_hab_bastion", count=[0, 2], avoidPlayer=30, gap=20), dict(t=W + "hive/hive_marine_statue", count=[1, 2], avoidPlayer=20)])),
	dict(id="death_world", name="Mundo Mortal", world="Catachan", biome="jungle",
		desc="Selva onde tudo quer matar. Pântanos, morros cobertos de mata e clareiras estreitas para as bases.",
		palette=((34, 58, 30), (60, 96, 44), (96, 128, 60)), accent=(160, 255, 90),
		theme=dict(relief=[10, 6], mountains=[2, 14, 22], lakes=[3, -2.5, "tropic_mud_a"], craters=[10, 40],
			forests=dict(trees=["gaia/tree/tropic_rainforest", "gaia/tree/strangler", "gaia/tree/palm_tropical", "gaia/tree/banyan"], count=[14, 44], size=16, gap=8),
			decor=[dict(t=W + "wreck_chimera", count=[1, 5]), dict(t=W + "eldar_spire", count=[1, 4], avoidPlayer=30),
				dict(t="actor|props/flora/ferns.xml", count=[60, 200], group=[2, 5]), dict(t="actor|props/flora/plant_tropic_large.xml", count=[30, 120], group=[1, 3])])),
	dict(id="tomb_world", name="Mundo-Tumba", world="Solemnace", biome="tomb",
		desc="Dunas sobre necrópoles que despertam. Obeliscos verdes, pilares de gauss e um Monólito adormecido guardam o centro.",
		palette=((150, 120, 80), (196, 166, 116), (228, 204, 156)), accent=(90, 255, 140),
		theme=dict(relief=[14, 6], craters=[10, 40], roads=True,
			decor=[dict(t=W + "necron_obelisk", count=[4, 12], avoidPlayer=24), dict(t=W + "necron_pylon", count=[3, 9], avoidPlayer=24),
				dict(t=W + "necron_tomb", count=[1, 3], avoidPlayer=34, gap=24), dict(t=W + "monolith_dormant", count=[1, 1], avoidPlayer=40, gap=30),
				dict(t="gaia/ruins/pyramid_minor", count=[1, 3], avoidPlayer=34, gap=24),
				dict(t="actor|geology/stone_desert_med.xml", count=[60, 200], group=[1, 3]), dict(t="actor|geology/stone_desert_boulder.xml", count=[20, 70]),
				dict(t="gaia/ruins/stone_statues_egyptian", count=[3, 10], avoidPlayer=20), dict(t="gaia/tree/date_palm_dead", count=[20, 60], group=[1, 3], avoidPlayer=10),
				dict(t="actor|props/flora/bush_desert_dry_a.xml", count=[30, 100], group=[2, 4]), dict(t=W + "wreck_tank", count=[1, 4])])),
	dict(id="warp_rift", name="Fenda Disforme", world="Olho do Terror", biome="warp",
		desc="Onde o Imaterium sangra na realidade: chão rubro, altares profanos e portais da disformidade. Nada aqui é estável.",
		palette=((70, 24, 30), (130, 44, 50), (176, 70, 70)), accent=(255, 60, 90),
		theme=dict(relief=[10, 6], mountains=[1, 14, 24], craters=[60, 160], lakes=[2, 3.0, "dirt_burned"],
			forests=dict(trees=["gaia/tree/cedar_atlas_4_dead", "gaia/tree/elm_dead"], count=[2, 8], size=10, gap=16),
			decor=[dict(t=W + "chaos_monument", count=[3, 9], avoidPlayer=26), dict(t=W + "chaos_warp_gate", count=[1, 3], avoidPlayer=34, gap=24),
				dict(t=W + "wreck_tank", count=[4, 10]),
				dict(t="actor|particle/flame_firepit_1.xml", count=[8, 24], where="crater"), dict(t=SMOKE, count=[6, 18], where="crater"),
				dict(t="actor|geology/stone_desert_badlands_furrowed.xml", count=[20, 80], group=[1, 3])])),
	# Planta fixa (tools/dow/gen_hive.py, maps/random/w40k/hive_city.js), não usa world.js.
	dict(id="hive_city", name="Cidade Colmeia", world="Necromunda", biome="hive", custom=True,
		desc="Uma cidade-colmeia inteira em guerra: pátio ferroviário ao norte, a praça do Santo no centro e o distrito industrial ao sul. Cinco pontos ao longo da grande avenida; portais e becos entre os quarteirões.",
		palette=((40, 38, 36), (92, 88, 82), (140, 132, 120)), accent=(255, 190, 90), theme={}),
	# Planta fixa de 2 contra 2 (tools/dow/gen_ascension.py, maps/random/w40k/ascension.js).
	dict(id="ascension", name="Praça da Ascensão", world="Distrito Imperial", biome="ascension", custom=True, players="2 – 4", relief="Três níveis",
		desc="Combate de rua no coração de uma metrópole imperial, feito para 2 contra 2. A praça central no nível da rua, dois terraços e duas acrópoles ligados por escadarias monumentais; becos, pátios e mirantes para flanquear. As escadas dos mirantes só servem à infantaria. Tamanho recomendado: Pequeno ou Normal.",
		palette=((36, 36, 40), (90, 88, 88), (150, 142, 128)), accent=(255, 196, 96), theme={}),
	# Setor industrial de planta fixa (tools/dow/gen_manufactorum.py).
	dict(id="manufactorum", name="Manufatora Kheled-IX", world="Mundo-Forja", biome="manufactorum", custom=True, players="2 – 4", relief="Quatro níveis",
		desc="Complexo manufatureiro fechado: corredores industriais, dois pátios de produção, poços de refinaria com tanques de promethium e passarelas elevadas em volta de um pátio central. Quatro níveis, de -6 a +12 metros: quem domina os deques atira de cima, quem desce às galerias chega pelo flanco. Tamanho recomendado: Pequeno ou Normal.",
		palette=((30, 24, 22), (84, 82, 84), (150, 110, 50)), accent=(255, 150, 60), theme={}),
]


# Feras de cada mundo (gaia/w40k/fauna, tools/dow/kit_units.py FAUNA): o Grox e
# o sapo-latidor em bandos; o Enslaver e o Psychneuein (psíquicos, atacam
# quem chegar perto) longe das bases.
FA = "gaia/w40k/fauna/"
GROX = lambda lo, hi: dict(t=FA + "grox", count=[lo, hi], group=[2, 4], spread=6, avoidPlayer=30, gap=6, where="open")
TOAD = lambda lo, hi: dict(t=FA + "barking_toad", count=[lo, hi], group=[1, 3], spread=4, avoidPlayer=24, gap=4)
ENSLAVER = lambda lo, hi: dict(t=FA + "enslaver", count=[lo, hi], avoidPlayer=55, gap=20)
PSYCH = lambda lo, hi: dict(t=FA + "psychneuein", count=[lo, hi], group=[1, 2], spread=5, avoidPlayer=45, gap=14)
FAUNA = {
	"ash_plains": [GROX(2, 6), ENSLAVER(0, 1)],
	"hive_ruins": [TOAD(2, 6), PSYCH(0, 2)],
	"forge_world": [GROX(1, 4)],
	"ice_world": [GROX(2, 6)],
	"death_world": [TOAD(4, 10), GROX(2, 5), PSYCH(1, 3), ENSLAVER(1, 1)],
	"tomb_world": [PSYCH(1, 2)],
	"warp_rift": [ENSLAVER(1, 3), PSYCH(2, 4)],
}


def maps():
	for m in MAPS:
		if m.get("custom"):
			dump("maps/random/w40k_%s.json" % m["id"], {"settings": {
				"Name": m["name"],
				"Script": "w40k/%s.js" % m["id"],
				"Description": "%s — %s" % (m["world"], m["desc"]),
				"Preview": "w40k/%s.png" % m["id"],
				"Keywords": ["w40k"],
				"CircularMap": False,
			}})
			continue
		theme = dict(m["theme"], biome="warhr/" + m["biome"])
		# peças do cenário (modelos de refs/cenario/): ruínas e pontos capturáveis
		theme["decor"] = gen_scenery.map_decor(m["id"]) + theme["decor"] + FAUNA.get(m["id"], [])
		write("maps/random/w40k/%s.js" % m["id"], """/* %s: tema do mapa "%s" (o gerador é world.js). */
Engine.LoadLibrary("rmgen");
Engine.LoadLibrary("rmgen-common");
Engine.LoadLibrary("rmbiome");

import { generateWorld } from "maps/random/w40k/world.js";

export function* generateMap(mapSettings)
{
	return yield* generateWorld(mapSettings, %s);
}
""" % (MARK, m["name"], json.dumps(theme, ensure_ascii=False)))
		dump("maps/random/w40k_%s.json" % m["id"], {"settings": {
			"Name": m["name"],
			"Script": "w40k/%s.js" % m["id"],
			"Description": "%s — %s" % (m["world"], m["desc"]),
			"Preview": "w40k/%s.png" % m["id"],
			"Keywords": ["w40k"],
			"CircularMap": True,
			"PlayerPlacements": ["circle", "river", "groupedLines", "randomGroup", "stronghold"],
		}})


# ----------------------------------------------------------------- imagens
def fbm(n, seed, octaves=6):
	rng = np.random.default_rng(seed)
	out = np.zeros((n, n))
	amp, total = 1.0, 0.0
	for o in range(octaves):
		size = 2 ** (o + 2)
		grid = rng.random((size + 1, size + 1))
		img = Image.fromarray((grid * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC)
		out += amp * np.asarray(img, dtype=float) / 255
		total += amp
		amp *= 0.5
	return out / total


def auspex(m, w, h, seed):
	if m.get("custom"):
		return {"hive_city": gen_hive, "ascension": gen_ascension, "manufactorum": gen_manufactorum}[m["id"]].plan_image(w, h, tuple(m["accent"]))
	"""Vista orbital estilizada do mundo: relevo sombreado nas cores do tema,
	crateras, estradas, colmeia, lagos e as posições de partida."""
	n = max(w, h)
	rnd = random.Random(seed)
	height = fbm(n, seed)
	th = m["theme"]
	feat = Image.new("L", (n, n), 0)
	fd = ImageDraw.Draw(feat)
	# morros e serras
	for _ in range((th.get("relief") or [8])[0] + 4):
		x, y, r = rnd.uniform(0, n), rnd.uniform(0, n), rnd.uniform(n * 0.04, n * 0.1)
		fd.ellipse((x - r, y - r, x + r, y + r), fill=150)
	for _ in range((th.get("mountains") or [0])[0] * 2):
		x, y, r = rnd.uniform(0, n), rnd.uniform(0, n), rnd.uniform(n * 0.03, n * 0.06)
		fd.ellipse((x - r, y - r, x + r, y + r), fill=255)
	feat = feat.filter(ImageFilter.GaussianBlur(n * 0.03))
	height = height * 0.6 + np.asarray(feat, dtype=float) / 255 * 0.6
	craters = np.zeros((n, n))
	if th.get("craters"):
		ci = Image.new("L", (n, n), 0)
		cd = ImageDraw.Draw(ci)
		for _ in range(th["craters"][0] // 2):
			x, y, r = rnd.uniform(0, n), rnd.uniform(0, n), rnd.uniform(2, n * 0.025)
			cd.ellipse((x - r, y - r, x + r, y + r), fill=255)
		craters = np.asarray(ci.filter(ImageFilter.GaussianBlur(1.5)), dtype=float) / 255
		height -= craters * 0.25
	# sombreamento
	gy, gx = np.gradient(height * 60)
	shade = np.clip(0.75 + (-gx * 0.7 - gy * 0.7), 0.25, 1.4)
	lo, mid, hi = (np.array(c, dtype=float) for c in m["palette"])
	t = np.clip((height - height.min()) / (np.ptp(height) + 1e-6), 0, 1)[..., None]
	color = np.where(t < 0.5, lo + (mid - lo) * (t / 0.5), mid + (hi - mid) * ((t - 0.5) / 0.5))
	color = color * shade[..., None]
	color = color * (1 - craters[..., None] * 0.35)
	img = Image.fromarray(np.clip(color, 0, 255).astype(np.uint8)).convert("RGBA")
	d = ImageDraw.Draw(img, "RGBA")
	c = n / 2
	players = 4
	start = rnd.uniform(0, math.tau)
	bases = [(c + math.cos(start + i * math.tau / players) * n * 0.33, c + math.sin(start + i * math.tau / players) * n * 0.33) for i in range(players)]
	if th.get("lakes"):
		for _ in range(th["lakes"][0] + 1):
			x, y, r = rnd.uniform(n * 0.2, n * 0.8), rnd.uniform(n * 0.2, n * 0.8), rnd.uniform(n * 0.04, n * 0.08)
			water = (200, 220, 235, 200) if m["biome"] == "ice" else (25, 30, 25, 210) if m["biome"] != "warp" else (90, 10, 20, 210)
			d.ellipse((x - r, y - r * 0.7, x + r, y + r * 0.7), fill=water)
	if th.get("hive"):
		step = n / 14
		for i in range(1, 14):
			for j in range(1, 14):
				if rnd.random() < 0.7:
					x, y = i * step, j * step
					d.rectangle((x - step * 0.38, y - step * 0.38, x + step * 0.38, y + step * 0.38), fill=(0, 0, 0, 45), outline=(220, 210, 190, 90))
	if th.get("roads"):
		for bx, by in bases:
			d.line((bx, by, c, c), fill=(30, 26, 22, 150), width=max(2, n // 90))
	if th.get("forests"):
		for _ in range(th["forests"]["count"][0] * 3):
			x, y, r = rnd.uniform(0, n), rnd.uniform(0, n), rnd.uniform(n * 0.02, n * 0.05)
			if min(math.hypot(x - bx, y - by) for bx, by in bases) > n * 0.12:
				d.ellipse((x - r, y - r, x + r, y + r), fill=(18, 40, 16, 150) if m["biome"] != "ice" else (40, 70, 60, 150))
	ax = tuple(m["accent"])
	for bx, by in bases:
		r = n * 0.035
		d.ellipse((bx - r, by - r, bx + r, by + r), outline=ax + (255,), width=max(2, n // 160))
		d.ellipse((bx - r * 0.35, by - r * 0.35, bx + r * 0.35, by + r * 0.35), fill=ax + (255,))
	# pontos estratégicos
	for i in range(players * 2 + 1):
		a = start + (i + 0.5) * math.tau / (players * 2)
		px, py = (c, c) if i == players * 2 else (c + math.cos(a) * n * 0.2, c + math.sin(a) * n * 0.2)
		s = n * 0.012
		d.polygon([(px, py - s), (px + s, py), (px, py + s), (px - s, py)], fill=(255, 230, 140, 230))
	# varredura: grade, círculo e vinheta
	for k in range(1, 8):
		d.line((k * n / 8, 0, k * n / 8, n), fill=ax + (22,), width=1)
		d.line((0, k * n / 8, n, k * n / 8), fill=ax + (22,), width=1)
	for y in range(0, n, 3):
		d.line((0, y, n, y), fill=(0, 0, 0, 28))
	yy, xx = np.mgrid[0:n, 0:n]
	vign = np.clip(1.15 - np.hypot(xx - c, yy - c) / (n * 0.62), 0.25, 1)
	arr = np.asarray(img, dtype=float)
	arr[..., :3] *= vign[..., None]
	img = Image.fromarray(arr.astype(np.uint8))
	return img.crop(((n - w) // 2, (n - h) // 2, (n - w) // 2 + w, (n - h) // 2 + h))


def images():
	for k, m in enumerate(MAPS):
		seed = 1000 + k * 37
		# Prévia do jogo: 400 x 300 dentro de uma textura 512 x 512.
		preview = Image.new("RGBA", (512, 512), (0, 0, 0, 255))
		preview.paste(auspex(m, 400, 300, seed), (0, 0))
		path = os.path.join(MOD, "art/textures/ui/session/icons/mappreview/w40k/%s.png" % m["id"])
		os.makedirs(os.path.dirname(path), exist_ok=True)
		preview.save(path)
		# Cartão do seletor: 512 x 512, desenho completo (o GUI recorta).
		card = auspex(m, 512, 512, seed)
		path = os.path.join(MOD, "art/textures/ui/dow/maps/%s.png" % m["id"])
		os.makedirs(os.path.dirname(path), exist_ok=True)
		card.save(path)
		auspex(m, 512, 256, seed).save(os.path.join(MOD, "art/textures/ui/dow/maps/card_%s.png" % m["id"]))
	# Cartão "aleatório": faixas de todos os mundos, escurecidas, com o medalhão "?".
	dow = os.path.join(MOD, "art/textures/ui/dow/")
	for size, name in (((512, 256), "maps/card_random.png"), ((512, 512), "maps/random.png")):
		img = Image.new("RGBA", size, (0, 0, 0, 255))
		w = size[0] // len(MAPS) + 1
		for i, m in enumerate(MAPS):
			t = Image.open(dow + "maps/%s.png" % m["id"]).convert("RGBA").resize(size)
			img.paste(t.crop((i * w, 0, i * w + w, size[1])), (i * w, 0))
		img = Image.blend(img, Image.new("RGBA", size, (0, 0, 0, 255)), 0.45)
		e = Image.open(dow + "emblems/random.png").convert("RGBA")
		k = int(size[1] * 0.7)
		img.alpha_composite(e.resize((k, k)), ((size[0] - k) // 2, (size[1] - k) // 2))
		img.save(dow + name)
	# Dados para o seletor de mapas (gui/dow_maps).
	# Ficha do mundo (seletor, como no atlas de interface): tipo, jogadores,
	# tamanho e relevo. Os mapas de escaramuça (feitos à mão) o seletor acha
	# sozinho em maps/skirmishes/ (palavra-chave "w40k").
	dump("gui/dow_maps/maps.json", [{"id": m["id"], "file": "maps/random/w40k_%s" % m["id"], "name": m["name"], "world": m["world"],
		"desc": m["desc"], "accent": "%d %d %d" % m["accent"], "biome": BIOMES[m["biome"]]["title"] if m["biome"] in BIOMES else {"ascension": gen_ascension, "manufactorum": gen_manufactorum}[m["biome"]].BIOME["Description"]["Title"],
		"type": "random", "players": m.get("players", "2 – 8"), "size": "À escolha", "relief": relief_of(m)} for m in MAPS])


def relief_of(m):
	t = m.get("theme", {})
	if m.get("custom"):
		return m.get("relief", "Urbano")
	if t.get("mountains"):
		return "Montanhoso"
	r = t.get("relief", [0])[0]
	return "Irregular" if r >= 8 else "Ondulado" if r >= 5 else "Plano"


def main():
	gen_hive.main()
	gen_ascension.main()
	gen_manufactorum.main()
	decor_templates()
	gen_scenery.main()
	biomes()
	maps()
	images()
	print("mapas:", ", ".join(m["id"] for m in MAPS))


main()

# Texturas idênticas de peças do mesmo kit viram um arquivo só (tools/dedup_textures.py).
import subprocess, sys  # noqa: E401,E402
subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dedup_textures.py"), "--apply"], check=True)
