# Necrons (civ necron): tabelas lidas por gen_civs.py (mesmo espaço de nomes:
# ranged, trainer, powers...).
#
# Guerreiros de metal vivo, lentos e duros, que se reparam sozinhos
# (RegenRate: protocolos de reanimação); o Lorde Necron (herói), o Monólito
# e as Aranhas Tumulares (trabalhadores). Poderes: os guerreiros despertam das
# tumbas no ponto escolhido (túnel) e uma salva orbital.

_NC = "necron"
_TOWN_N = '    <VisibleClasses datatype="tokens">Town</VisibleClasses>\n'


def _n(name):
	return "units/necron/" + name


NECRON = {
	"structures": {
		"civil_centre": dict(
			model="necron_civil_centre", parent="structures/rome/civil_centre", cost=(600, 250, 150),
			generic="Pirâmide de Comando", specific="Pirâmide da Dinastia",
			comment="Centro da base Necron: gera Requisição, constrói aranhas tumulares e desperta falanges.",
			tooltip="Núcleo da base. Gera Requisição (4 por segundo). Treina aranhas tumulares e falanges de guerreiros e repõe os guerreiros perdidos por perto.",
			identity='    <Classes datatype="tokens">BattalionResupplyPoint</Classes>\n',
			extra='''  <ResourceTrickle>
    <Rates>
      <requisition>4.0</requisition>
    </Rates>
    <Interval>1000</Interval>
  </ResourceTrickle>
  <ResourceDropsite disable=""/>
''' + CIVIC_TECHS + trainer([_n("support_worker"), _n("battalion_infantry_warrior")]) + population(40)),
		"field": dict(
			model="necron_field", parent="structures/rome/field", cost=(100, 0, 50), hp=900,
			generic="Orbe de Éon", specific="Orbe de Éon",
			comment="Gera Energia. Limite de 4 orbes, mais 2 por Pirâmide (categoria Field).",
			tooltip="Gera Energia: 1 por segundo cada orbe. Limite de 4 orbes, mais 2 por Pirâmide de Comando.",
			identity='    <VisibleClasses datatype="tokens">Village</VisibleClasses>\n',
			extra='''  <BuildRestrictions>
    <Category>Field</Category>
  </BuildRestrictions>
  <ResourceSupply disable=""/>
  <ResourceTrickle>
    <Rates>
      <energy>1.0</energy>
    </Rates>
    <Interval>1000</Interval>
  </ResourceTrickle>
'''),
		"barracks": dict(
			model="necron_barracks", parent="structures/rome/barracks", cost=(300, 0, 120),
			generic="Câmara de Despertar", specific="Câmara de Despertar",
			comment="Quartel: desperta as falanges e faz guerreiros emergirem das tumbas em outro ponto.",
			tooltip="Desperta as falanges de guerreiros e repõe os perdidos por perto. Poder: Despertar das Tumbas (uma falange emerge do chão no ponto escolhido).",
			identity='    <Classes datatype="tokens">BattalionResupplyPoint BattalionBarracks</Classes>\n',
			extra='''  <Researcher>
    <Technologies datatype="tokens" replace="">
      barracks_batch_training
    </Technologies>
  </Researcher>
''' + trainer([_n("battalion_infantry_warrior"), _n("battalion_infantry_immortal")]) + population(20) + powers(
				power("tunnel", 120, "special/necron/tomb_exit", "Despertar das Tumbas",
					"Uma tumba se abre no ponto escolhido (longe de estruturas inimigas) e dela emerge uma falange de guerreiros.",
					battalions=[_n("battalion_infantry_warrior"), _n("battalion_infantry_immortal")],
					extra="      <MinDistanceFromEnemyStructures>50</MinDistanceFromEnemyStructures>\n"))),
		"stable": dict(
			model="necron_stable", parent="structures/rome/stable", cost=(250, 0, 100), phase="phase_town",
			generic="Forja de Monólitos", specific="Forja de Monólitos",
			comment="Estrutura de fase 2: constrói o Monólito.",
			tooltip="Estrutura de fase 2. Constrói o Monólito, fortaleza voadora de metal vivo.",
			extra='''  <Researcher>
    <Technologies datatype="tokens" replace="">
    </Technologies>
  </Researcher>
''' + trainer([_n("vehicle_monolith")]) + population(15)),
		"storehouse": dict(
			model="necron_storehouse", parent="template_structure_economic_market", cost=(150, 0, 60),
			generic="Cripta de Reservas", specific="Cripta de Reservas",
			comment="Mercado: troca Requisição por Energia. +10 de população.",
			tooltip="Troca Requisição por Energia. +10 de população.",
			identity='    <Requirements disable=""/>\n    <VisibleClasses datatype="tokens">-Town Village</VisibleClasses>\n',
			extra=MARKET_TECHS + trainer([]) + population(10)),
		"arsenal": dict(
			model="necron_arsenal", parent="structures/rome/arsenal", cost=(300, 0, 120), phase="phase_town",
			generic="Santuário Celestial", specific="Santuário Celestial",
			comment="Estrutura de fase 2 com a salva orbital.",
			tooltip="Estrutura de fase 2 (conta para a fase 3). Poder (fase 3): Tempestade Celestial, uma salva de raios da órbita sobre uma área ampla.",
			identity=_TOWN_N,
			extra=trainer([]) + powers(power("orbital_saturation", 240, "special/orbital_saturation", "Tempestade Celestial",
				"Naves tumulares em órbita disparam uma salva de raios sobre a área escolhida.", tech="phase_city"))),
		"range": dict(
			model="necron_range", parent="structures/rome/range", cost=(200, 0, 100), phase="phase_town",
			generic="Câmara do Lorde", specific="Câmara do Lorde",
			comment="Estrutura de fase 2: desperta o Lorde Necron.",
			tooltip="Estrutura de fase 2 (conta para a fase 3). Desperta o Lorde Necron (herói, um por vez).",
			identity=_TOWN_N, extra=trainer([_n("hero_necron_lord")]) + population(10)),
		"comms_centre": dict(
			model="necron_comms_centre", parent="structures/rome/outpost", cost=(200, 200, 60), phase="phase_town",
			generic="Pilão de Ressonância", specific="Pilão de Ressonância",
			comment="Pilão sensor: enxerga muito longe.",
			tooltip="Estrutura de fase 2 (conta para a fase 3). Sensor de longo alcance: revela uma área grande em volta.",
			identity=_TOWN_N, extra="  <Vision>\n    <Range>150</Range>\n  </Vision>\n"),
		"forge": dict(
			model="necron_forge", parent="structures/rome/forge", cost=(200, 0, 80),
			generic="Forja Necrontyr", specific="Forja Necrontyr",
			comment="Pesquisa melhorias de armas e blindagem.",
			tooltip="Os crípteks aperfeiçoam armas e metal vivo: melhorias de ataque e resistência.",
			extra=FORGE_TECHS),
		"sentry_tower": dict(
			model="necron_sentry_tower", parent="structures/rome/sentry_tower", cost=(80, 60, 35), hp=550,
			generic="Pilão Gauss", specific="Pilão Gauss",
			comment="Defesa contra infantaria.",
			tooltip="Defesa contra infantaria: raios gauss rápidos. Guerreiros dentro aumentam o fogo.",
			extra=tower_attack("Raio gauss", 10, 0, 55, 1100, "Human", GAUSS, origin=8, arrows=(4, 8))
				+ "  <GarrisonHolder>\n    <Max>3</Max>\n  </GarrisonHolder>\n  <Upgrade disable=\"\"/>\n"),
		"defense_tower": dict(
			model="necron_defense_tower", parent="structures/rome/defense_tower", cost=(200, 0, 90), hp=2500, phase="phase_town",
			generic="Obelisco", specific="Obelisco Necron",
			comment="Torre de defesa reforçada.",
			tooltip="Estrutura de fase 2 (conta para a fase 3). Muito resistente; dispara raios gauss e abriga até 6 guerreiros.",
			identity=_TOWN_N,
			extra=tower_attack("Raios gauss", 14, 2, 65, 1300, "Human Vehicle", GAUSS, origin=20, arrows=(3, 9))
				+ "  <GarrisonHolder>\n    <Max>6</Max>\n  </GarrisonHolder>\n"),
		"at_position": dict(
			model="necron_at_position", parent="structures/rome/tower_artillery", cost=(80, 180, 60), hp=700,
			generic="Pilão Aniquilador", specific="Pilão Aniquilador",
			comment="Defesa contra blindados.",
			tooltip="Defesa contra blindados: o raio aniquilador é lento e muito forte contra veículos.",
			extra=tower_attack("Raio aniquilador", 45, 80, 85, 4500, "Vehicle", GAUSS, origin=8, prepare=1200, minrange=8)
				+ "  <GarrisonHolder>\n    <Max>2</Max>\n  </GarrisonHolder>\n"),
		"outpost": dict(
			model="necron_outpost", parent="structures/rome/outpost", cost=(60, 40, 40), hp=500,
			generic="Obelisco de Vigia", specific="Obelisco de Vigia",
			comment="Enxerga longe. Não ataca.",
			tooltip="Enxerga longe. Não ataca.",
			extra="  <Vision>\n    <Range>120</Range>\n  </Vision>\n"),
	},
	"worker": dict(
		model="tomb_spyder", cost=50, hp=260, actor="vehicle/necron/tomb_spyder.xml", footprint=True,
		generic="Aranha Tumular", specific="Aranha Tumular",
		comment="Trabalhador: a aranha tumular constrói e repara (não coleta). Malha parada, sem esqueleto.",
		tooltip="Constrói e repara estruturas. Não coleta: a Requisição e a Energia vêm das estruturas.",
		classes="-Organic Vehicle",
		builds=["civil_centre", "field", "barracks", "storehouse", "stable", "arsenal", "range", "comms_centre", "forge",
			"sentry_tower", "defense_tower", "at_position", "outpost"],
		extra='''  <Position>
    <Anchor>pitch</Anchor>
  </Position>
  <Selectable>
    <Overlay>
      <Texture>
        <MainTexture>128x256/rounded_rectangle.png</MainTexture>
        <MainTextureMask>128x256/rounded_rectangle_mask.png</MainTextureMask>
      </Texture>
    </Overlay>
  </Selectable>
  <StatusBars>
    <HeightOffset>11.0</HeightOffset>
  </StatusBars>
'''),
	"infantry": {
		"infantry_warrior": dict(
			model="necron_warrior", generic="Guerreiro", specific="Guerreiro Necron",
			comment="Guerreiro Necron: esfolador gauss e lâmina. Lento e resistente; o metal vivo se repara sozinho.",
			melee=("Lâmina do esfolador", 11, 3), ranged=("Esfolador gauss", 13, 2, 55, 1300, GAUSS), cost=(70, 50, 14),
			hp=200, regen=1, armor=(2, 3, 2), speed=0.85),
		"infantry_immortal": dict(
			model="necron_warrior", generic="Imortal", specific="Imortal Necron",
			comment="Imortal Necron: blaster gauss, mais forte e mais duro que o guerreiro.",
			melee=("Lâmina", 14, 4), ranged=("Blaster gauss", 19, 4, 60, 1400, GAUSS), cost=(100, 70, 18),
			hp=260, regen=1.5, armor=(3, 4, 3), speed=0.85),
		"hero_necron_lord": dict(
			model="necron_lord", generic="Lorde Necron", specific="Lorde Necron",
			comment="Lorde Necron: herói (um por vez). Cajado da Luz à distância, lâmina de guerra no corpo a corpo.",
			tooltip="Herói (um por vez, fase 2). Cajado da Luz à distância e lâmina de guerra no corpo a corpo. Muito resistente; o metal vivo se repara rápido.",
			melee=("Lâmina de guerra", 40, 10), ranged=("Cajado da Luz", 28, 8, 60, 1500, GAUSS), cost=(300, 300, 40),
			hp=1600, regen=4, armor=(6, 6, 4), speed=0.9, stance="ready_1",
			identity='    <Requirements>\n      <Techs datatype="tokens" replace="">phase_town</Techs>\n    </Requirements>\n'
				'    <Classes datatype="tokens">Hero</Classes>\n',
			extra="  <TrainingRestrictions>\n    <Category>Hero</Category>\n  </TrainingRestrictions>\n"),
	},
	"battalions": {
		"battalion_infantry_warrior": dict(
			leader="infantry_warrior", profile="defense", cost=(70, 50),
			members=[("battalion_member_infantry_warrior", 6)], member_parents={},
			member_name={"battalion_member_infantry_warrior": "Guerreiro da Falange"},
			generic="Falange de Guerreiros", specific="Falange de Guerreiros Necron",
			comment="Falange de guerreiros Necron: líder + 6 guerreiros, perfil de defesa.",
			tooltip="Esfolador gauss à distância e lâmina no corpo a corpo. Lentos e muito resistentes; o metal vivo se repara sozinho."),
		"battalion_infantry_immortal": dict(
			leader="infantry_immortal", profile="assault", cost=(100, 70), phase="phase_town",
			members=[("battalion_member_infantry_immortal", 6)], member_parents={},
			member_name={"battalion_member_infantry_immortal": "Imortal da Falange"},
			generic="Falange de Imortais", specific="Falange de Imortais",
			comment="Falange de Imortais Necron: blaster gauss, perfil de assalto.",
			tooltip="Infantaria de elite (fase 2): blaster gauss forte contra infantaria e veículos leves; muito resistente."),
	},
	"vehicles": {
		"vehicle_monolith": dict(
			model="monolith", generic="Fortaleza Voadora", specific="Monólito",
			comment="Monólito: fortaleza voadora de metal vivo. Muito lenta e muito resistente; o arco de fluxo gauss atinge uma área. Flutua: sem rastro de lagartas.",
			tooltip="Fortaleza voadora (fase 3): arco de fluxo gauss com dano em área, leva até 10 guerreiros. Muito lenta, muito resistente, se repara sozinha.",
			cost=(300, 800, 6, 70), hp=3200, regen=3, speed=6, armor=(12, 14, 10), garrison=10, phase="phase_city", tracks=False,
			attack=lambda: ranged("Arco de fluxo gauss", 40, 60, 90, 3000, "Vehicle Human Structure", splash=(6, 15, 30), launch=20, **GAUSS)),
	},
	"specials": [
		("tomb_exit", "special/tunnel_exit", "Tumba Desperta", "structures/necron/outpost.xml",
			"Tumba que se abre no ponto escolhido pelo poder tunnel da Câmara de Despertar: dela emerge a falange."),
	],
	"extra_actors": [
		("tomb_spyder", "Aranha Tumular: o trabalhador Necron (malha parada).", None, "", False, False),
	],
	"player": dict(
		name="Necrons",
		history="Há sessenta milhões de anos os Necrontyr trocaram a carne por corpos de metal vivo e adormeceram em tumbas por toda a galáxia. Agora as dinastias despertam: falanges incansáveis de guerreiros que se reerguem depois de abatidos, comandadas por lordes antigos e protegidas por monólitos."),
	"civ": dict(
		bonuses=[
			{"Name": "Protocolos de Reanimação", "History": "O metal vivo dos Necrons se repara sozinho.",
				"Description": "Toda a infantaria Necron, o Lorde e o Monólito recuperam vida com o tempo."},
			{"Name": "O Despertar das Tumbas", "History": "As tumbas Necron estão por toda parte, sob a superfície.",
				"Description": "Poderes especiais: Despertar das Tumbas (uma falange emerge do chão) e Tempestade Celestial (fase 3)."},
		],
		start=[{"Template": "structures/necron/civil_centre"}, {"Template": "units/necron/support_worker", "Count": 4},
			{"Template": "units/necron/battalion_infantry_warrior", "Count": 2}],
		ai_names=["Dinastia Sautekh", "Dinastia Szarekhan", "Dinastia Mephrit", "Dinastia Nihilakh", "Dinastia Novokh", "Dinastia Nephrekh",
			"Dinastia Charnovokh", "Dinastia Ogdobekh"],
		skirmish_infantry="units/necron/battalion_infantry_warrior", skirmish_vehicle="units/necron/battalion_infantry_warrior"),
	"battle": [
		{"Template": "units/necron/battalion_infantry_warrior", "Category": "infantry", "Cost": 110, "Max": 10},
		{"Template": "units/necron/battalion_infantry_immortal", "Category": "infantry", "Cost": 160, "Max": 6},
		{"Template": "units/necron/hero_necron_lord", "Category": "infantry", "Cost": 250, "Max": 1},
		{"Template": "units/necron/vehicle_monolith", "Category": "armor", "Cost": 450, "Max": 2},
	],
	"flag_tint": (0.35, 1.25, 0.45),
	# Base dos prédios: (cor, juntas, veios ou None).
	"plinth": ((42, 44, 42), (22, 24, 22), (40, 170, 70)),
	"minimap_tint": (0.75, 1.3, 0.8),
	"emblem": ("structures/necron/necron_civil_centre.png", (40, 160, 60), (60, 255, 90)),
}
