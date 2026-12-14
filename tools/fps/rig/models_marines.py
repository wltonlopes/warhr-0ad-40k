# Modelos dos Space Marines (civ marines; por enquanto só arte, sem civ).
# Lido por export_models.py (mesmo espaço de nomes: K_*, rot_z, named...).
# Pacotes em refs/ (extract_refs.py, PACKAGES["space_marines"] e
# ["space_marines_more"]). A infantaria com esqueleto (Salamander, MK7,
# Exterminador, Dreadnought) está em rig_infantry.py.
#
# Armas de mão do Astartes: escala do lasgun (3,1 por metro) vezes 1,25, o
# tamanho do Astartes (as animações dele são as de scale_anims.py x 1,25).

_MARINE_POSER = "yye9q4mtg8w0_runtime/runtime/Libraries/Props/W40K/!Freack MK7 Armor/"

MODELS_MARINES = {
	# ------------------------------------------------------------------ armas
	# Bolter: arma padrão do Astartes (ponto weapon_R). No arquivo a boca
	# aponta para +Y: gira 180°. Fica de fora o segundo objeto (um pente solto
	# bem abaixo da arma). Origem na empunhadura, atrás do pente.
	"bolter": {
		"civ": "marines", "src": "bolt_gun_bolter_v2/source/Bolt-gun.fbx",
		"matrix": rot_z(180),
		"drop": named("BG-Geometry.002"),
		"scale": ("all", 0.85, 3.1 * 1.25),
		"origin_at": (0.5, 0.78, 0.35),
		"tris": {"bolter": 1500},
		"tex": ["bolt_gun_bolter_v2/textures/{m}_BaseColor.png"],
		"small": 0.004,
		"atlas": 512, "kind": "rifle", "cat": "props",
	},
	# Lança-chamas pesado. No arquivo o bico aponta para +Y e o tanque fica
	# atrás (-Y): gira 180°. Origem na alça de cima, um pouco atrás do meio.
	"heavy_flamer": {
		"civ": "marines", "src": "novos_heavy_flammer_warhammer_40k/source/fl2.fbx",
		"matrix": rot_z(180),
		"scale": ("all", 1.0, 3.1 * 1.25),
		"origin_at": (0.5, 0.55, 0.45),
		"tris": {"heavy_flamer": 1500},
		"tex": ["novos_heavy_flammer_warhammer_40k/textures/fl2_{m}_BaseColor.png"],
		"small": 0.004,
		"atlas": 512, "kind": "rifle", "cat": "props",
	},
	# Pistola bolter e espada-serra (props do Poser, na mão da figura MK7):
	# "align" deita o eixo comprido em Y.
	"bolt_pistol": {
		"civ": "marines", "src": _MARINE_POSER + "pistobolt R hand.obj",
		# Vem deitada (plano XY): eixos principais medidos no arquivo. Cano
		# (-0,826; -0,556; 0,09) -> -Y, empunhadura (-0,558; 0,83; 0) -> -Z.
		"matrix": Matrix(((-0.0758, -0.0486, -0.9958, 0), (0.826, 0.556, -0.09, 0), (0.558, -0.83, -0.002, 0), (0, 0, 0, 1))),
		"scale": ("all", 0.45, 3.1 * 1.25),
		"origin_at": (0.5, 0.75, 0.35),
		"tris": {"bolt_pistol": 800},
		"small": 0.004,
		"atlas": 256, "kind": "rifle", "cat": "props",
	},
	"chainsword": {
		"civ": "marines", "src": _MARINE_POSER + "chainsword freack heros.obj",
		"matrix": rot_z(90), "melee": True,
		"scale": ("all", 0.8, 3.1 * 1.25, 2),
		"origin_at": (0.5, 0.5, 0.12),
		"tris": {"chainsword": 1000},
		"small": 0.004,
		"atlas": 256, "kind": "none", "cat": "props",
	},
}
