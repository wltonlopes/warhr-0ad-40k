# Modelos do Império Tau (civ tau).
# Lido por export_models.py (mesmo espaço de nomes: K_*, rot_z, named...).
# Pacotes em refs/ (extract_refs.py, PACKAGES["tau"]). Os prédios e as armas
# vêm do Poser (.pp2/.cr2): extract_refs.py os converte em .obj + .mtl.

_TAU_B = "achv2c0eegao_projet_building_tau/RE-upload BUILding tau/Runtime/Libraries/"
_TAU_PROPS = _TAU_B + "Props/W40K/TAU EMPIRE/"
_TAU_CHAR = _TAU_B + "Character/40k/Empire TAU/"


def _tau(key, obj, size, tris=4000, **extra):
	cfg = {
		"civ": "tau", "src": obj, "scale": ("all", size, 1.0, "xy"),
		"tris": {key: tris}, "atlas": 1024, "kind": "none", "cat": "structural",
	}
	cfg.update(extra)
	return cfg


MODELS_TAU = {
	# --------------------------------------------------------------- veículos
	# Armadura XV8 Crisis: o arquivo traz cinco enfileiradas; fica a primeira
	# (y entre -32 e -21 no arquivo). Voa com os propulsores (sem lagartas).
	"xv8_crisis": {
		"civ": "tau", "src": "xv8_crisis_battlesuits/source/Sketchfab_2021_01_22_00_49_28.blend",
		# No arquivo a frente (o visor) aponta para +X.
		"matrix": rot_z(-90),
		"drop": lambda o: not -32 < (o["lo"].x + o["hi"].x) / 2 < -21,
		"scale": ("all", 4.6, K_GROUND, 2),
		"tris": {"xv8_crisis": 6000}, "floor": 20,
		"atlas": 1024, "kind": "ground", "gun_on_roof": True,
	},
	# ------------------------------------------------------------------ armas
	# Carabina de pulso e carabina de precisão (props do Poser): arma de mão.
	"pulse_rifle": {
		"civ": "tau", "src": _TAU_PROPS + "Carabine Tau.obj",
		"align": 1,
		"scale": ("all", 1.0, 3.1),
		"origin_at": (0.5, 0.6, 0.4),
		"tris": {"pulse_rifle": 900},
		"small": 0.004,
		"atlas": 256, "kind": "rifle", "cat": "props",
	},
	"rail_rifle": {
		"civ": "tau", "src": _TAU_PROPS + "Sniper Carabine Tau.obj",
		"align": 1,
		"scale": ("all", 1.25, 3.1),
		"origin_at": (0.5, 0.6, 0.4),
		"tris": {"rail_rifle": 900},
		"small": 0.004,
		"atlas": 256, "kind": "rifle", "cat": "props",
	},
	# ---------------------------------------------------------------- prédios
	"tau_civil_centre": _tau("tau_civil_centre", _TAU_PROPS + "Firebase tau.obj", 40.0, 5000),
	"tau_barracks": _tau("tau_barracks", _TAU_PROPS + "Barack.obj", 28.0),
	"tau_field": _tau("tau_field", _TAU_PROPS + "Plasma generator.obj", 14.0),
	"tau_stable": _tau("tau_stable", _TAU_PROPS + "Balise vehicules.obj", 26.0),
	"tau_storehouse": _tau("tau_storehouse", _TAU_PROPS + "Voie de illumination.obj", 24.0),
	"tau_arsenal": _tau("tau_arsenal", _TAU_PROPS + "PC Monka.obj", 16.0),
	"tau_range": _tau("tau_range", _TAU_PROPS + "PC KAUYON.obj", 16.0),
	"tau_comms_centre": _tau("tau_comms_centre", _TAU_PROPS + "Centre de coalition.obj", 12.0),
	"tau_forge": _tau("tau_forge", _TAU_PROPS + "Kroot Evolution.obj", 14.0),
	"tau_sentry_tower": _tau("tau_sentry_tower", _TAU_CHAR + "turet centry.obj", 9.0, 2000),
	"tau_defense_tower": _tau("tau_defense_tower", _TAU_CHAR + "Canon defense tau.obj", 13.0, 2500),
	"tau_at_position": _tau("tau_at_position", _TAU_CHAR + "Canon defense tau.obj", 9.0, 2500),
	"tau_outpost": _tau("tau_outpost", _TAU_PROPS + "Centre de coalition.obj", 6.0, 1500),
}
