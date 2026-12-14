# Modelos dos Necrons (civ necron).
# Lido por export_models.py (mesmo espaço de nomes: K_*, rot_z, named...).
# Pacotes em refs/ (extract_refs.py, PACKAGES["necrons"]).
#
# Prédios: o kit "necron .blend" traz um prédio por objeto ("necron buld.NNN");
# "drop" deixa só o do papel. Texturas embutidas no .blend.


def _necron_kit(key, number, size, tris=4000):
	name = "necron buld.%03d" % number
	return {
		"civ": "necron", "src": "necron_build/source/necron .blend",
		"drop": lambda o: o["name"] != name,
		"scale": ("all", size, 1.0, "xy"),
		"tris": {key: tris},
		"atlas": 1024, "kind": "none", "cat": "structural", "gain": 1.3,
	}


MODELS_NECRON = {
	# --------------------------------------------------------------- veículos
	# Monólito: fortaleza voadora. A arma (o cristal do topo) atira do teto.
	"monolith": {
		"civ": "necron", "src": "monolit/source/MONOLIT.blend",
		"scale": ("all", 9.0, K_GROUND, "xy"),
		"tris": {"monolith": 4500},
		"atlas": 1024, "kind": "ground", "gun_on_roof": True,
	},
	# Aranha Tumular: o trabalhador da civ (constrói e repara).
	"tomb_spyder": {
		"civ": "necron", "src": "tomb_spyder/source/Tomb spyder.blend",
		"scale": ("all", 5.0, K_GROUND),
		"tris": {"tomb_spyder": 3000},
		"atlas": 512, "kind": "ground",
	},
	# ---------------------------------------------------------------- prédios
	"necron_civil_centre": _necron_kit("necron_civil_centre", 1, 40.0, 3000),
	"necron_barracks": _necron_kit("necron_barracks", 8, 22.0),
	"necron_stable": _necron_kit("necron_stable", 15, 26.0),
	"necron_storehouse": _necron_kit("necron_storehouse", 3, 13.0),
	# Gerador de Energia: o orbe de Éon.
	"necron_field": {
		"civ": "necron", "src": "onic_orb/source/untitled.blend",
		"drop": named("Cube"),
		"scale": ("all", 16.0, 1.0, "xy"),
		"tris": {"necron_field": 4000},
		"atlas": 1024, "kind": "none", "cat": "structural",
	},
	"necron_sentry_tower": _necron_kit("necron_sentry_tower", 21, 8.0, 2000),
	"necron_defense_tower": _necron_kit("necron_defense_tower", 14, 10.0, 2500),
	"necron_at_position": _necron_kit("necron_at_position", 22, 9.0, 2000),
	"necron_outpost": _necron_kit("necron_outpost", 13, 4.5, 1000),
	"necron_comms_centre": _necron_kit("necron_comms_centre", 11, 14.0, 3000),
	"necron_arsenal": _necron_kit("necron_arsenal", 10, 26.0),
	"necron_range": _necron_kit("necron_range", 9, 24.0),
	"necron_forge": _necron_kit("necron_forge", 6, 16.0),
}
