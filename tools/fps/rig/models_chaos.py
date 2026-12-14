# Modelos do Caos (civ chaos; por enquanto só arte, sem civ).
# Lido por export_models.py (mesmo espaço de nomes: K_*, rot_z, named...).
# Pacotes em refs/ (extract_refs.py, PACKAGES["chaos"]). A infantaria com
# esqueleto (zumbi, demônio) está em rig_infantry.py.
#
# Prédios: kit do Dawn of War "Buld chaos.blend", um prédio por objeto
# ("buld.NNN"); "drop" deixa só o do papel. Texturas pelo hash ({h}).


def _chaos_kit(key, number, size, tris=4000):
	name = "buld.%03d" % number
	return {
		"civ": "chaos", "src": "buld_chaos/source/Buld chaos.blend", "drop": lambda o: o["name"] != name,
		"scale": ("all", size, 1.0, "xy"), "tex": ["buld_chaos/textures/{h}-*"],
		"tris": {key: tris}, "atlas": 1024, "kind": "none", "cat": "structural", "gain": 1.3, "fix_faces": True,
	}


_CHAOS = {
	# papel: (objeto do kit, tamanho, triângulos)
	"civil_centre": (1, 40.0, 4000),      # torre central com os obeliscos
	"barracks": (4, 28.0, 2500),          # salão com as colunas
	"field": (8, 14.0, 1600),             # pirâmide com a engrenagem
	"reactor": (9, 18.0, 1700),           # pirâmide com o canhão
	"storehouse": (10, 24.0, 3500),       # casco comprido
	"stable": (5, 26.0, 2700),            # pátio com o hangar
	"range": (6, 24.0, 2800),             # arena circular
	"arsenal": (2, 24.0, 2900),           # pátio octogonal com a agulha
	"comms_centre": (12, 14.0, 1600),     # santuário em arco
	"forge": (7, 22.0, 4000),             # pátio com o arco
	"fortress": (3, 30.0, 2600),          # arena com as correntes
	"monument": (13, 16.0, 3800),         # estátua do demônio alado
	"warp_gate": (11, 22.0, 3500),        # portal partido
	"sentry_tower": (17, 8.0, 2400),      # torre com o estandarte
	"defense_tower": (16, 10.0, 3100),
	"at_position": (15, 10.0, 3400),
}

MODELS_CHAOS = {"chaos_" + role: _chaos_kit("chaos_" + role, n, size, tris) for role, (n, size, tris) in _CHAOS.items()}

# Carruagem assombrada (modelo Tripo): veículo do Caos. No arquivo os cavalos
# ficam em -X: gira para a frente ficar em -Y. Desliza, como os outros
# veículos sem esqueleto.
MODELS_CHAOS["chaos_carriage"] = {
	"civ": "chaos", "src": "tripo_convert_5aadccb2_1eed_41d4_8a05_18c5c6553196/tripo_convert_5aadccb2-1eed-41d4-8a05-18c5c6553196.obj",
	"matrix": rot_z(90),
	"scale": ("all", 6.0, K_GROUND),
	"tris": {"chaos_carriage": 5000},
	"atlas": 1024, "kind": "ground",
}
