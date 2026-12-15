"""Tabelas do cenário (modelos de impressão 3D de refs/cenario/).

SCENERY: um item por modelo do jogo.
  name    nome do modelo (art/meshes/props/scenery/<name>.dae)
  src     pasta em refs/cenario_cache/ (scenery_import.py)
  pieces  peças usadas (padrão: todas, na posição do arquivo)
  at      {peça: (x, y, z, giro Z, inclinação X)} em mm, para montar peças que
          vêm espalhadas na mesa de impressão
  k       unidades do jogo por mm (0,15 ~ miniatura 28 mm ao lado dos tanques)
  rot     giro final em Z (frente em -Y)
  tris    triângulos do modelo do jogo
  theme   cores do bake (THEMES)
  role    papel no jogo (tools/dow/gen_scenery.py):
          decor   destroço/ruína: só bloqueia e dá cobertura visual
          bunker  capturável, guarnece infantaria e atira em quem chega perto
          relay   capturável, revela uma área grande e rende Energia
          depot   capturável, rende Requisição
          shrine  capturável, aura de moral para as tropas do dono
          salvage capturável, rende Energia e Requisição (sucata de titã)
  title   nome no jogo
"""


def srgb(*c):
	"""Cor sRGB para o valor linear que o bake grava."""
	return tuple(round(x ** 2.2, 4) for x in c)


def theme(base, alt, stain, edge, dust=(0.47, 0.42, 0.35), **kw):
	return dict(base=srgb(*base), alt=srgb(*alt), stain=srgb(*stain), edge=srgb(*edge), dust_color=srgb(*dust), **kw)


THEMES = {
	"stone": theme((0.56, 0.53, 0.48), (0.46, 0.44, 0.41), (0.30, 0.27, 0.22), (0.76, 0.73, 0.67)),
	"ceramite": theme((0.43, 0.46, 0.48), (0.36, 0.38, 0.37), (0.42, 0.26, 0.15), (0.72, 0.70, 0.64)),
	"hive": theme((0.50, 0.50, 0.47), (0.38, 0.40, 0.42), (0.30, 0.25, 0.20), (0.70, 0.70, 0.66)),
	"rust": theme((0.47, 0.31, 0.18), (0.36, 0.34, 0.31), (0.26, 0.15, 0.08), (0.66, 0.60, 0.52), wear=0.5),
	"titan": theme((0.30, 0.29, 0.28), (0.42, 0.35, 0.23), (0.40, 0.21, 0.10), (0.64, 0.62, 0.56), dust=(0.38, 0.33, 0.28)),
	"ship": theme((0.26, 0.25, 0.27), (0.34, 0.31, 0.26), (0.47, 0.36, 0.18), (0.78, 0.66, 0.40)),
	"shrine": theme((0.74, 0.70, 0.60), (0.62, 0.57, 0.47), (0.36, 0.31, 0.25), (0.88, 0.72, 0.36), wear=0.9),
}

K = 0.15

SCENERY = [
	# ------------------------------------------------ pontos interativos
	dict(name="relay", src="centre_de_communication", k=0.13, tris=6000, theme="ceramite", role="relay", title="Relé de comunicação",
		at={"01": (0, 0, 0), "00": (30, 70, 0, 0), "02": (-62, 40, 0, 0), "03": (-62, -10, 0, 0)}),
	dict(name="chapel_tower", src="imperial_tower_1", pieces=["05", "03"], k=0.13, tris=9000, tex=2048, theme="stone", role="bunker",
		title="Capela fortificada", at={"05": (0, 0, 0), "03": (0, 0, 25.5)}),
	dict(name="reliquary", src="artefact_sacr", pieces=["00"], k=0.1, tris=5000, theme="shrine", role="shrine", title="Relicário sagrado"),
	dict(name="supply_stack", src="grimdark_block_structures", pieces=["block_stack_a"], k=0.11, tris=4000, theme="ceramite", role="depot",
		title="Depósito de suprimentos"),
	dict(name="supply_stack_pipes", src="grimdark_block_structures", pieces=["block_stack_a_pipes"], k=0.11, tris=4500, theme="hive", role="depot",
		title="Depósito de suprimentos"),
	dict(name="ork_fort", src="batiment_ork_1", k=0.12, tris=9000, tex=2048, theme="rust", role="bunker", title="Fortim de sucata"),
	dict(name="gun_platform", src="reduced_color_260626163735_coqf", k=0.13, tris=7000, theme="rust", role="bunker", title="Plataforma de canhões"),
	dict(name="titan_wreck_a", src="titan_graveyard_part_2", pieces=["00"], k=0.22, tris=10000, tex=2048, theme="titan", role="salvage",
		title="Carcaça de Titã"),
	dict(name="titan_wreck_b", src="titan_graveyard_part_2", pieces=["01"], k=0.22, tris=10000, tex=2048, theme="titan", role="decor",
		title="Destroços de Titã"),
	dict(name="titan_wreck_c", src="titan_graveyard_part_2", pieces=["02"], k=0.22, tris=9000, tex=2048, theme="titan", role="decor",
		title="Destroços de Titã"),
	# ------------------------------------------------ ruínas da cidade
	dict(name="gothic_ruin_corner", src="v2", pieces=["02"], k=K, tris=9000, tex=2048, theme="stone", role="bunker", title="Ruína fortificável"),
	dict(name="ruined_block_a", src="small_terrain", pieces=["00"], k=K, tris=8000, tex=2048, theme="stone", role="decor", title="Quarteirão em ruínas"),
	dict(name="ruined_block_b", src="small_terrain", pieces=["01"], k=K, tris=6000, theme="stone", role="decor", title="Quarteirão em ruínas"),
	dict(name="palace_ruin", src="palace_base_floor", k=0.12, tris=10000, tex=2048, theme="stone", role="decor", title="Palácio em ruínas"),
	dict(name="medieval_ruin", src="medieval_ruin_3d_model_2", k=K, tris=5000, theme="stone", role="decor", title="Posto em ruínas"),
	dict(name="barricade", src="armoured_container_1", pieces=["04"], k=K, tris=3000, theme="ceramite", role="decor", title="Barricada"),
] + [
	dict(name="gothic_wall_%s" % p, src="modular_gothic_terrain_c11", pieces=[p], k=0.22, tris=2500, theme="stone", role="decor", title=t)
	for p, t in (("01", "Muro gótico em ruínas"), ("02", "Esquina gótica"), ("03", "Muro gótico em ruínas"), ("04", "Escombros góticos"),
		("06", "Fachada gótica"), ("09", "Fachada gótica"), ("13", "Arco partido"), ("16", "Muro gótico em ruínas"), ("17", "Pilar gótico"))
] + [
	dict(name="ship_" + p, src="gothic_spaceship_wreck_a", pieces=[p], k=K, tris=5000, theme="ship", role="decor", title="Destroço de nave gótica")
	for p in ("wreck_wall_a", "wreck_wall_b", "wreck_gunport_a", "wreck_gunport_b")
] + [
	dict(name="scatter_%s" % p, src="imperial_city_scatter_terrain", pieces=[p], k=K, tris=3000, theme="hive", role="decor", title="Escombros da colmeia")
	for p in ("00", "01", "02", "03", "04", "05", "06", "07")
] + [
	dict(name="hive_block_%s" % p, src="revised_sizing", pieces=[p], k=K, tris=3500, theme="hive", role="decor", title="Módulo da colmeia")
	for p in ("00", "01", "02", "03", "04")
] + [
	dict(name="sump_%s" % p, src="sump77terrain_02", pieces=[p], k=K, tris=3000, theme="hive", role="decor", title=t)
	for p, t in (("01", "Muralha do subnível"), ("02", "Muralha desabada"), ("03", "Ruína do subnível"), ("08", "Comporta do subnível"),
		("11", "Torre do subnível"), ("12", "Exaustor"))
]
