# Prédios dos Eldar (civ eldar) e dos Eldar Sombrios (civ dark_eldar).
# Por enquanto só arte, sem civ: os nomes seguem os papéis das outras civs.
# Lido por export_models.py (mesmo espaço de nomes: K_*, rot_z, named...).
# Pacotes em refs/ (extract_refs.py, PACKAGES["eldar"]).
#
# Os dois são kits do Dawn of War como os da Guarda: um prédio por objeto
# ("drop" deixa só o do papel), texturas pelo hash do material ({h}).
# A escala é a maior medida horizontal no jogo ("xy", K = 1).


def _kit_dark_eldar(key, name, size, tris=4000):
	return {
		"civ": "dark_eldar", "src": "dark_eldars/inner/untitled.obj", "drop": lambda o: o["name"] != name,
		"scale": ("all", size, 1.0, "xy"), "tex": ["dark_eldars/textures/{h}*"],
		"tris": {key: tris}, "atlas": 1024, "kind": "none", "cat": "structural", "gain": 1.5, "fix_faces": True,
	}


def _kit_eldar(key, name, size, tris=4000):
	return {
		"civ": "eldar", "src": "novos_eldars_bulding/inner/Eldars.obj", "drop": lambda o: o["name"] != name,
		"scale": ("all", size, 1.0, "xy"), "tex": ["novos_eldars_bulding/textures/{h}-*"],
		"tris": {key: tris}, "atlas": 1024, "kind": "none", "cat": "structural", "gain": 1.5, "fix_faces": True,
	}


_DARK = {
	# papel: (objeto do kit, tamanho, triângulos)
	"civil_centre": ("3.004", 40.0, 6000),   # cidadela com a torre central e as torres menores
	"fortress": ("1.025", 20.0, 4000),       # torre alta de lâminas (é alta: tamanho menor)
	"barracks": ("3.006", 28.0, 3000),       # cúpula roxa sob espinhos
	"field": ("3.003_3.018", 14.0, 4000),    # feixe de chifres (energia)
	"reactor": ("3.016", 18.0, 3000),        # santuário roxo com garras
	"storehouse": ("3.005", 22.0, 4000),     # círculo de chifres
	"stable": ("3.008", 26.0, 2000),         # cúpula-gaiola com a torre
	"range": ("3.009", 24.0, 3000),          # plataforma comprida
	"arsenal": ("3.012", 24.0, 1500),        # garras em volta da cúpula
	"comms_centre": ("3.013", 18.0, 1500),   # cunha com o leque
	"forge": ("3.014", 22.0, 2500),          # chapa com a agulha
	"sentry_tower": ("1.028", 8.0, 2500),    # agulha sobre patas de aranha
	"defense_tower": ("3.007_3.017", 12.0, 1000),  # cabeça no pedestal
	"at_position": ("1.027", 10.0, 2700),    # braço curvo (lança)
	"outpost": ("1.021", 9.0, 400),          # laje com luzes
}

_ELDAR = {
	"civil_centre": ("1", 22.0, 3000),       # portal da teia (anel com o cristal)
	"field": ("1.001", 9.0, 2200),          # cristal entre os pilares
	"barracks": ("2.007", 28.0, 3200),       # três braços com placas
	"storehouse": ("2.010", 22.0, 1200),     # plataforma com braços
	"stable": ("2.004", 26.0, 3600),         # cunha comprida
	"forge": ("2.011", 26.0, 4000),          # plataforma grande com braços
	"range": ("2.005", 20.0, 2500),          # hangar com o grav-tanque
	"comms_centre": ("2.003", 16.0, 2700),   # arco com placas
	"sentry_tower": ("2.002", 6.0, 2700),    # torre alta
	"defense_tower": ("2.006", 10.0, 1700),  # braço fino
	"at_position": ("2.001", 12.0, 2100),    # braço curvo sobre a rocha
	"outpost": ("2.009", 4.5, 800),          # "G" sobre a base
}

MODELS_ELDAR = {}
for _role, (_obj, _size, _tris) in _DARK.items():
	MODELS_ELDAR["dark_eldar_" + _role] = _kit_dark_eldar("dark_eldar_" + _role, _obj, _size, _tris)
for _role, (_obj, _size, _tris) in _ELDAR.items():
	MODELS_ELDAR["eldar_" + _role] = _kit_eldar("eldar_" + _role, _obj, _size, _tris)
# Torre fina: o tronco é estreito demais para solid_ground (enterraria metade
# da torre); o chão fica no ponto mais baixo.
MODELS_ELDAR["dark_eldar_fortress"]["lowest_ground"] = True

# Armas dos Eldar Sombrios (props do Poser, já na mão da figura):
# rifle estilhaçador (com baioneta) e klaive (espada do Íncubo).
_DE_POSER = "58_runtime_warrior_de/runtime/Libraries/Character/40K/Eldar/Dark Eldar/"
MODELS_ELDAR.update({
	"splinter_rifle": {
		"civ": "dark_eldar", "src": _DE_POSER + "Splinter01.obj",
		"align": -1,
		"scale": ("all", 1.15, 3.1),
		"origin_at": (0.5, 0.62, 0.4),
		"tris": {"splinter_rifle": 1000},
		"small": 0.004,
		"atlas": 256, "kind": "rifle", "cat": "props",
	},
	"klaive": {
		"civ": "dark_eldar", "src": _DE_POSER + "Bonus Incubus/Warrior Incubus Sword.obj",
		# Lâmina para cima (como as espadas do jogo), do tamanho da espada
		# longa de duas mãos do jogo (2,4 de comprimento); origem no cabo.
		"align": 1, "melee": True,
		"scale": ("all", 0.85, 3.1, 2),
		"origin_at": (0.5, 0.5, 0.12),
		"tris": {"klaive": 600},
		"small": 0.004,
		"atlas": 256, "kind": "none", "cat": "props",
	},
})
