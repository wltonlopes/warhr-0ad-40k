# Modelos da Guarda Imperial (civ imperial, Astra Militarum).
# Lido por export_models.py (mesmo espaço de nomes: K_*, rot_z, named...).
# Pacotes em refs/ (extract_refs.py, PACKAGES["imperial_guard"]).
#
# Prédios: os kits do Dawn of War (guardia.obj e Imperskaya guardia.obj) trazem
# vários prédios num arquivo só, um por objeto: "drop" deixa só o do papel.
# A escala deles é a maior medida horizontal no jogo ("xy", K = 1).


def _only(name):
	return lambda o: o["name"] != name


def _kit_guardia(name, size, tris=5000, **extra):
	cfg = {
		"civ": "imperial", "src": "guardia/inner/guardia.obj", "drop": _only(name),
		"scale": ("all", size, 1.0, "xy"), "tex": ["guardia/textures/{h}-*"],
		"tris": {}, "atlas": 1024, "kind": "none", "cat": "structural", "gain": 1.6, "concrete": 0.9, "fix_faces": True,
	}
	cfg.update(extra)
	return cfg, tris


def _kit_imperskaya(name, size, tris=5000, **extra):
	cfg = {
		"civ": "imperial", "src": "imperskaya_guardia/inner/Imperskaya guardia.obj", "drop": _only(name),
		"scale": ("all", size, 1.0, "xy"), "tex": ["imperskaya_guardia/textures/{h}-*"],
		"tris": {}, "atlas": 1024, "kind": "none", "cat": "structural", "gain": 1.6, "concrete": 0.9, "fix_faces": True,
	}
	cfg.update(extra)
	return cfg, tris


def _structure(key, made):
	cfg, tris = made
	cfg["tris"] = {key: tris}
	return cfg


MODELS_IMPERIAL = {
	# --------------------------------------------------------------- veículos
	# Leman Russ: carro de combate. A torre (canhão de batalha) gira; os
	# patrocínios laterais (bólteres pesados) e a lâmina ficam no casco.
	"leman_russ": {
		"civ": "imperial", "src": "leman_russ_battle_tank_prototype/source/Vicker 40000 final.fbx",
		"scale": ("all", 7.5, K_GROUND),
		"parts": [("leman_russ_turret", named("MainPart_low.002", "Shield_low.003", "Gun_low.002"))],
		"pivot": {"leman_russ_turret": named("MainPart_low.002")},
		"tris": {"leman_russ": 6000, "leman_russ_turret": 2000},
		"tex": ["leman_russ_battle_tank_prototype/textures/{m}_BaseColor.png"],
		"atlas": 1024, "kind": "ground",
	},
	# Chimera: transporte blindado. No arquivo a frente aponta para +X.
	# A torre leva o multilaser; o bólter pesado do casco fica no casco.
	"chimera": {
		"civ": "imperial", "src": "chimera/inner/model/model.dae",
		"matrix": rot_z(-90),
		"scale": ("all", 6.9, K_GROUND),
		"parts": [("chimera_turret", named("g tower_low", "g bolter_low", "g hatch_low"))],
		"pivot": {"chimera_turret": named("g tower_low")},
		"tris": {"chimera": 5000, "chimera_turret": 1500},
		"tex": ["chimera/textures/lambert3SG_albedo.jpeg"],
		"atlas": 1024, "kind": "ground",
	},
	# Valkyrie: aeronave de assalto. No arquivo o nariz aponta para +X; o
	# interior do compartimento de carga sai.
	"valkyrie": {
		"civ": "imperial", "src": "imperial_guard_valkyrie_vtol_carrier/inner/model/model.dae",
		"matrix": rot_z(-90),
		"drop": named("Interior_Side_Cube.004", "Interior_Side.001_Cube.001", "Dec_interior_Cube", "Ins+eng_Cube.008"),
		"scale": ("all", 16.0, K_AIR),
		"tris": {"valkyrie": 7000},
		"tex": ["imperial_guard_valkyrie_vtol_carrier/textures/{m}_albedo.jpeg"],
		"colors": {"*": (0.18, 0.22, 0.14, 1.0)},
		"atlas": 1024, "kind": "air",
	},
	# ------------------------------------------------------------------ armas
	# Lasgun: arma de mão do guarda (ponto weapon_R). Origem na empunhadura.
	"lasgun": {
		"civ": "imperial", "src": "40k_lasgun/source/zz3.fbx",
		"scale": ("all", 1.0, 3.1),
		"origin_at": (0.5, 0.62, 0.35),
		"tris": {"lasgun": 900},
		"tex": [{"Material.007": "40k_lasgun/textures/zz3_Material.004_BaseColor.png"}],
		"small": 0.004,
		"atlas": 256, "kind": "rifle", "cat": "props",
	},
	# Cápsula de desembarque: o poder "drop_pod" do quartel (cai do céu com um
	# batalhão). O arquivo traz as portas animadas (abertas no repouso).
	"drop_pod": {
		"civ": "imperial", "src": "warhammer_40k_drop_pod/source/Drop pod_animation.fbx",
		"scale": ("all", 9.0, 1.0, "xy"),
		"tex": [{"Базовый градиент": "warhammer_40k_drop_pod/textures/Градиент.jpg"}],
		"tris": {"drop_pod": 3700},
		"atlas": 512, "kind": "none", "cat": "props",
	},
	# ---------------------------------------------------------------- prédios
	# Mesmo objeto do kit em vários papéis, cada um no seu tamanho.
	"imperial_civil_centre": _structure("imperial_civil_centre", _kit_imperskaya("2.014", 40.0, 8000)),
	"imperial_barracks": _structure("imperial_barracks", _kit_imperskaya("2.010", 28.0)),
	"imperial_stable": _structure("imperial_stable", _kit_imperskaya("1.001_1.003", 26.0)),
	"imperial_fortress": _structure("imperial_fortress", _kit_imperskaya("1.001_1.003", 34.0)),
	"imperial_storehouse": _structure("imperial_storehouse", _kit_imperskaya("2.013", 24.0)),
	"imperial_field": _structure("imperial_field", _kit_imperskaya("2.010", 16.0)),
	"imperial_reactor": _structure("imperial_reactor", _kit_imperskaya("1.002", 18.0)),
	"imperial_sentry_tower": _structure("imperial_sentry_tower", _kit_guardia("2.002", 10.0, 3000)),
	"imperial_defense_tower": {
		"civ": "imperial", "src": "bunker/source/Bunker.fbx",
		"scale": ("all", 16.0, 1.0, "xy"),
		"tex": ["bunker/textures/{m}_BaseColor.png"],
		"tris": {"imperial_defense_tower": 4000}, "fix_faces": True,
		"atlas": 1024, "kind": "none", "cat": "structural",
	},
	"imperial_at_position": _structure("imperial_at_position", _kit_guardia("2.006", 10.0, 3000)),
	"imperial_outpost": _structure("imperial_outpost", _kit_guardia("2.015", 9.0, 2500)),
	"imperial_comms_centre": _structure("imperial_comms_centre", _kit_imperskaya("2.003", 18.0)),
	"imperial_arsenal": _structure("imperial_arsenal", _kit_guardia("2.008", 26.0)),
	"imperial_range": _structure("imperial_range", _kit_imperskaya("2.004", 24.0)),
	"imperial_forge": _structure("imperial_forge", _kit_imperskaya("2.010", 22.0)),
	# Prédios do kit no papel que têm no Dawn of War (factions.py, "models"):
	# galpão comprido = Comando de Infantaria; galpão com portão e canhão =
	# Comando Mecanizado; cilindro com cabos = Gerador de Plasma; chaminés e
	# pórtico = Gerador Termoplasma; torre redonda com parapeito = Bastião.
	"imperial_infantry_command": _structure("imperial_infantry_command", _kit_imperskaya("2.012", 28.0)),
	"imperial_mechanized_command": _structure("imperial_mechanized_command", _kit_imperskaya("2.013", 26.0)),
	"imperial_plasma_generator": _structure("imperial_plasma_generator", _kit_imperskaya("1.001_1.003", 12.0, 3000)),
	"imperial_thermo_generator": _structure("imperial_thermo_generator", _kit_guardia("1", 20.0, 5000)),
	"imperial_lascannon_battery": _structure("imperial_lascannon_battery", _kit_guardia("2.005", 10.0, 3000)),
	"imperial_bastion": _structure("imperial_bastion", _kit_imperskaya("2.007", 34.0, 7000)),
	# Comando de Infantaria: o posto octogonal com antena ("101" no teto), a
	# mesma peça do Gerador de Plasma antigo (imperial_field), em tamanho de
	# caserna (escolha do usuário).
	"imperial_command_post": _structure("imperial_command_post", _kit_imperskaya("2.010", 28.0)),
	# Comando Padrão Marte (blindados pesados): o bunker redondo (usuário).
	"imperial_mars_pattern": _structure("imperial_mars_pattern", _kit_imperskaya("2.004", 30.0, 6000)),
}

# ------------------------------------------------- arte extra (ainda sem papel)
_KANTRAEL = "warhammer40k_modular_kantrael_pattern_lasgun/"
MODELS_IMPERIAL.update({
	# Lasgun Kantrael (modular): o arquivo traz todas as peças opcionais,
	# espalhadas (miras de trilho, bipé, empunhadura, adaptador do hellgun, a
	# coronha dobrável); fica o fuzil montado. A boca aponta para +X.
	"kantrael_lasgun": {
		"civ": "imperial", "src": _KANTRAEL + "inner/imperial lasgun.fbx",
		"matrix": rot_z(-90),
		"drop": named("hellgun adapter_low", "lower rail with forward grip_low", "rail optical scope_low", "rail thermal scope_low",
			"forward grip_low", "bipods_low", "foldable stock_low"),
		"scale": ("all", 1.0, 3.1),
		"origin_at": (0.5, 0.68, 0.3),
		"tris": {"kantrael_lasgun": 1200},
		"tex": [{"lasgun base 2": _KANTRAEL + "textures/lasgun base_Base_color_1002.jpeg",
			"lasgun stock 1": _KANTRAEL + "textures/imperial lasgun stock 1_Base_color.jpeg"},
			_KANTRAEL + "textures/{m}_Base_color_1001.jpeg"],
		"small": 0.004,
		"atlas": 256, "kind": "rifle", "cat": "props",
	},
	# Lasgun com baioneta (Alsace). A boca aponta para +Y.
	"lasgun_alsace": {
		"civ": "imperial", "src": "lasgun_alsace/source/Sketchfab_2021_10_12_20_35_13.blend",
		"matrix": rot_z(180),
		"scale": ("all", 1.1, 3.1),
		"origin_at": (0.5, 0.62, 0.35),
		"tris": {"lasgun_alsace": 1200},
		"tex": ["lasgun_alsace/textures/lasgun-alsace_Base_Color.png"],
		"small": 0.004,
		"atlas": 256, "kind": "rifle", "cat": "props",
	},
	# Canhão de campanha sobre rodas (turret.zip). O cano aponta para -X.
	"imperial_field_gun": {
		"civ": "imperial", "src": "turret/inner/turret flatten map on stubstance.dae",
		"matrix": rot_z(90),
		"scale": ("all", 5.0, K_GROUND),
		"tris": {"imperial_field_gun": 3000},
		"tex": ["turret/textures/Material__25_Base_Color.png"],
		"atlas": 512, "kind": "ground", "muzzle": True,
	},
	# Cápsula de fuga Lucisus (pousa como a cápsula de desembarque).
	"escape_pod": {
		"civ": "imperial", "src": "lucisus_escape_pod_green_variant/inner/Lucisus Escape Pod.obj",
		"scale": ("all", 7.0, 1.0, "xy"),
		"tex": ["lucisus_escape_pod_green_variant/textures/Pod_LP_Mat_EscapePod_Map_BaseColor.1001.png"],
		"tris": {"escape_pod": 3000},
		"atlas": 512, "kind": "none", "cat": "props",
	},
	# Prédios grandes: as duas catedrais (maravilhas), o quartel comprido e o
	# capacete gigante (monumento; o arquivo só tem cor por vértice, cinza).
	# As catedrais são dezenas de milhares de peças soltas (caixinhas), que o
	# Decimate não reduz: a casca é refeita por voxels (remesh).
	"imperial_cathedral": {
		"civ": "imperial", "src": "wh40k_athedral_draft/source/Cafedral1.fbx",
		"scale": ("all", 48.0, 1.0, "xy"),
		"tris": {"imperial_cathedral": 9000}, "remesh": 220,
		"atlas": 2048, "kind": "none", "cat": "structural",
	},
	"imperial_cathedral_colossal": {
		"civ": "imperial", "src": "bsp_colossal_gothic_cathedral/source/SM_CatedralCompleta1.fbx",
		"scale": ("all", 44.0, 1.0, "xy"),
		"tex": ["bsp_colossal_gothic_cathedral/textures/T_StoneWall_A.TGA.png"],
		"tris": {"imperial_cathedral_colossal": 9000}, "remesh": 220,
		"atlas": 2048, "kind": "none", "cat": "structural",
	},
	"imperial_barracks_long": {
		"civ": "imperial", "src": "barracks/inner/BARRACKS/BARRACKS.fbx",
		"scale": ("all", 30.0, 1.0, "xy"),
		"tex": ["barracks/inner/BARRACKS/TEX/barracks DIFFUSE.jpg"],
		"tris": {"imperial_barracks_long": 4000},
		"atlas": 1024, "kind": "none", "cat": "structural",
	},
	"imperial_helmet_monument": {
		# Não vem em pacote: o .obj solto em refs/ (caminho absoluto vence WORK).
		"civ": "imperial", "src": os.path.join(MOD, "refs", "Hi3D_GLB0_part01_20260830_223532.obj"),
		"scale": ("all", 16.0, 1.0, "xy"),
		"colors": {"*": (0.42, 0.42, 0.40, 1.0)},
		"tris": {"imperial_helmet_monument": 6000},
		"atlas": 512, "kind": "none", "cat": "structural",
	},
})
