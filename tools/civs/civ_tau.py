# Império Tau (civ tau): tabelas lidas por gen_civs.py (mesmo espaço de nomes:
# ranged, trainer, powers...).
#
# Armas de pulso de longo alcance: equipes de Guerreiros do Fogo, Desbravadores
# com carabina de trilho, o comandante Shas'el (herói) e as armaduras XV8
# Crisis. Poder: bombardeio da frota da Casta do Ar.

_TAU_TOWN = '    <VisibleClasses datatype="tokens">Town</VisibleClasses>\n'
PULSE = dict(projectile="props/units/weapons/ammo/pulse_bolt.xml", impact="props/units/weapons/ammo/bullet_impact.xml", speed=240, spread=1.2)
PULSE_HEAVY = dict(projectile="props/units/weapons/ammo/pulse_bolt.xml", impact="props/units/weapons/ammo/heavy_impact.xml", speed=260, spread=1.0)


def _t(name):
	return "units/tau/" + name


TAU = {
	"structures": {
		"civil_centre": dict(
			model="tau_civil_centre", parent="structures/rome/civil_centre", cost=(600, 250, 150),
			generic="Base de Fogo", specific="Base de Fogo da Casta do Fogo",
			comment="Centro da base Tau: gera Requisição, treina técnicos e equipes de Guerreiros do Fogo.",
			tooltip="Núcleo da base. Gera Requisição (4 por segundo). Treina técnicos e equipes de Guerreiros do Fogo e repõe os guerreiros perdidos por perto.",
			identity='    <Classes datatype="tokens">BattalionResupplyPoint</Classes>\n',
			extra='''  <ResourceTrickle>
    <Rates>
      <requisition>4.0</requisition>
    </Rates>
    <Interval>1000</Interval>
  </ResourceTrickle>
  <ResourceDropsite disable=""/>
''' + CIVIC_TECHS + trainer([_t("support_worker"), _t("battalion_infantry_fire_warrior")]) + population(40)),
		"field": dict(
			model="tau_field", parent="structures/rome/field", cost=(100, 0, 50), hp=900,
			generic="Gerador de Plasma", specific="Gerador de Plasma Tau",
			comment="Gera Energia. Limite de 4 geradores, mais 2 por Base de Fogo (categoria Field).",
			tooltip="Gera Energia: 1 por segundo cada gerador. Limite de 4 geradores, mais 2 por Base de Fogo.",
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
			model="tau_barracks", parent="structures/rome/barracks", cost=(300, 0, 120),
			generic="Quartel da Casta do Fogo", specific="Quartel da Casta do Fogo",
			comment="Quartel: treina as equipes de Guerreiros do Fogo e de Desbravadores.",
			tooltip="Treina as equipes de Guerreiros do Fogo e de Desbravadores e repõe os guerreiros perdidos por perto.",
			identity='    <Classes datatype="tokens">BattalionResupplyPoint BattalionBarracks</Classes>\n',
			extra='''  <Researcher>
    <Technologies datatype="tokens" replace="">
      barracks_batch_training
    </Technologies>
  </Researcher>
''' + trainer([_t("battalion_infantry_fire_warrior"), _t("battalion_infantry_pathfinder")]) + population(20)),
		"stable": dict(
			model="tau_stable", parent="structures/rome/stable", cost=(250, 0, 100), phase="phase_town",
			generic="Baliza de Veículos", specific="Baliza de Pouso de Veículos",
			comment="Estrutura de fase 2: plataforma onde pousam as armaduras XV8 Crisis.",
			tooltip="Estrutura de fase 2. Plataforma de pouso: recebe as armaduras de batalha XV8 Crisis.",
			extra='''  <Researcher>
    <Technologies datatype="tokens" replace="">
    </Technologies>
  </Researcher>
''' + trainer([_t("vehicle_xv8_crisis")]) + population(15)),
		"storehouse": dict(
			model="tau_storehouse", parent="template_structure_economic_market", cost=(150, 0, 60),
			generic="Via da Iluminação", specific="Santuário da Via da Iluminação",
			comment="Mercado: troca Requisição por Energia. +10 de população.",
			tooltip="Troca Requisição por Energia. +10 de população.",
			identity='    <Requirements disable=""/>\n    <VisibleClasses datatype="tokens">-Town Village</VisibleClasses>\n',
			extra=MARKET_TECHS + trainer([]) + population(10)),
		"arsenal": dict(
			model="tau_arsenal", parent="structures/rome/arsenal", cost=(300, 0, 120), phase="phase_town",
			generic="Posto de Comando Mont'ka", specific="Posto de Comando Mont'ka",
			comment="Estrutura de fase 2 com o bombardeio da frota.",
			tooltip="Estrutura de fase 2 (conta para a fase 3). Poder (fase 3): Golpe Mont'ka, o bombardeio de uma nave da Casta do Ar no ponto escolhido.",
			identity=_TAU_TOWN,
			extra=trainer([]) + powers(power("orbital_laser", 240, "special/orbital_laser", "Golpe Mont'ka",
				"Uma nave da Casta do Ar em órbita dispara contra o ponto escolhido: o feixe queima tudo por alguns segundos.",
				tech="phase_city"))),
		"range": dict(
			model="tau_range", parent="structures/rome/range", cost=(200, 0, 100), phase="phase_town",
			generic="Posto de Comando Kauyon", specific="Posto de Comando Kauyon",
			comment="Estrutura de fase 2: chama o comandante Shas'el.",
			tooltip="Estrutura de fase 2 (conta para a fase 3). Chama o comandante Shas'el (herói, um por vez).",
			identity=_TAU_TOWN, extra=trainer([_t("hero_shasel")]) + population(10)),
		"comms_centre": dict(
			model="tau_comms_centre", parent="structures/rome/outpost", cost=(200, 200, 60), phase="phase_town",
			generic="Centro de Coalizão", specific="Centro de Coalizão",
			comment="Torre de sensores: enxerga muito longe.",
			tooltip="Estrutura de fase 2 (conta para a fase 3). Sensores de longo alcance: revela uma área grande em volta.",
			identity=_TAU_TOWN, extra="  <Vision>\n    <Range>160</Range>\n  </Vision>\n"),
		"forge": dict(
			model="tau_forge", parent="structures/rome/forge", cost=(200, 0, 80),
			generic="Laboratório da Casta da Terra", specific="Laboratório da Casta da Terra",
			comment="Pesquisa melhorias de armas e blindagem.",
			tooltip="Os engenheiros da Casta da Terra aperfeiçoam armas de pulso e armaduras: melhorias de ataque e resistência.",
			extra=FORGE_TECHS),
		"sentry_tower": dict(
			model="tau_sentry_tower", parent="structures/rome/sentry_tower", cost=(80, 60, 35), hp=500,
			generic="Torre Sentinela", specific="Torre Sentinela",
			comment="Defesa contra infantaria.",
			tooltip="Defesa contra infantaria: rajadas de pulso de longo alcance. Guerreiros dentro aumentam o fogo.",
			extra=tower_attack("Canhão de pulso", 9, 0, 65, 1000, "Human", PULSE, origin=5, arrows=(4, 8))
				+ "  <GarrisonHolder>\n    <Max>3</Max>\n  </GarrisonHolder>\n  <Upgrade disable=\"\"/>\n"),
		"defense_tower": dict(
			model="tau_defense_tower", parent="structures/rome/defense_tower", cost=(200, 0, 90), hp=2200, phase="phase_town",
			generic="Torre de Defesa", specific="Torre de Defesa Tau",
			comment="Torre de defesa reforçada.",
			tooltip="Estrutura de fase 2 (conta para a fase 3). Resistente; dispara rajadas de pulso e abriga até 8 guerreiros.",
			identity=_TAU_TOWN,
			extra=tower_attack("Canhões de pulso", 13, 2, 75, 1200, "Human Vehicle", PULSE, origin=9, arrows=(3, 11))
				+ "  <GarrisonHolder>\n    <Max>8</Max>\n  </GarrisonHolder>\n"),
		"at_position": dict(
			model="tau_at_position", parent="structures/rome/tower_artillery", cost=(80, 180, 60), hp=650,
			generic="Canhão de Íons", specific="Bateria de Canhão de Íons",
			comment="Defesa contra blindados.",
			tooltip="Defesa contra blindados: o canhão de íons é lento e muito forte contra veículos.",
			extra=tower_attack("Canhão de íons", 45, 80, 90, 4500, "Vehicle", PULSE_HEAVY, origin=6, prepare=1200, minrange=8)
				+ "  <GarrisonHolder>\n    <Max>2</Max>\n  </GarrisonHolder>\n"),
		"outpost": dict(
			model="tau_outpost", parent="structures/rome/outpost", cost=(60, 40, 40), hp=500,
			generic="Antena de Vigia", specific="Antena de Vigia",
			comment="Enxerga longe. Não ataca.",
			tooltip="Enxerga longe. Não ataca.",
			extra="  <Vision>\n    <Range>130</Range>\n  </Vision>\n"),
	},
	"worker": dict(
		model="tau_fire_warrior", cost=50, hp=140, actor="units/tau/support_worker.xml",
		generic="Técnico", specific="Técnico da Casta da Terra",
		comment="Trabalhador: o técnico da Casta da Terra constrói e repara (não coleta).",
		tooltip="Constrói e repara estruturas. Não coleta: a Requisição e a Energia vêm das estruturas.",
		builds=["civil_centre", "field", "barracks", "storehouse", "stable", "arsenal", "range", "comms_centre", "forge",
			"sentry_tower", "defense_tower", "at_position", "outpost"],
		infantry_actor=("tau_fire_warrior", "Técnico da Casta da Terra: o corpo do Guerreiro do Fogo com a carabina de pulso.", "relax_1",
			"props/units/weapons/tau_pulse_rifle.xml")),
	"infantry": {
		"infantry_fire_warrior": dict(
			model="tau_fire_warrior", generic="Guerreiro do Fogo", specific="Shas'la da Casta do Fogo",
			comment="Guerreiro do Fogo com carabina de pulso. Sozinho não é treinado: entra nas equipes.",
			melee=("Coronha", 6, 1), ranged=("Carabina de pulso", 15, 0, 70, 1200, PULSE), cost=(70, 45, 12),
			weapon="props/units/weapons/tau_pulse_rifle.xml"),
		"infantry_pathfinder": dict(
			model="tau_fire_warrior", generic="Desbravador", specific="Desbravador Tau",
			comment="Desbravador: carabina de trilho de precisão, alcance muito longo.",
			melee=("Coronha", 5, 1), ranged=("Carabina de trilho", 32, 4, 95, 3500, PULSE_HEAVY), cost=(90, 70, 16),
			weapon="props/units/weapons/tau_rail_rifle.xml"),
		"hero_shasel": dict(
			model="tau_shasui", generic="Comandante Shas'el", specific="Comandante Shas'el",
			comment="Comandante Shas'el: herói (um por vez). Carabina de pulso de alta potência.",
			tooltip="Herói (um por vez, fase 2). Carabina de pulso de alta potência e alcance longo. Resistente.",
			melee=("Lâmina de honra", 20, 5), ranged=("Carabina de pulso de comando", 30, 6, 80, 1100, PULSE_HEAVY), cost=(300, 300, 40),
			hp=1300, armor=(5, 6, 4), stance="ready_1", weapon="props/units/weapons/tau_pulse_rifle.xml",
			identity='    <Requirements>\n      <Techs datatype="tokens" replace="">phase_town</Techs>\n    </Requirements>\n'
				'    <Classes datatype="tokens">Hero</Classes>\n',
			extra="  <TrainingRestrictions>\n    <Category>Hero</Category>\n  </TrainingRestrictions>\n"),
	},
	"battalions": {
		"battalion_infantry_fire_warrior": dict(
			leader="infantry_fire_warrior", profile="skirmisher", cost=(70, 45),
			members=[("battalion_member_infantry_fire_warrior", 6)], member_parents={},
			member_name={"battalion_member_infantry_fire_warrior": "Guerreiro da Equipe"},
			generic="Equipe de Guerreiros do Fogo", specific="Equipe de Guerreiros do Fogo",
			comment="Equipe de Guerreiros do Fogo: líder + 6 guerreiros, perfil de escaramuça.",
			tooltip="Carabinas de pulso de longo alcance; fracos no corpo a corpo."),
		"battalion_infantry_pathfinder": dict(
			leader="infantry_pathfinder", profile="skirmisher", cost=(90, 70), phase="phase_town",
			members=[("battalion_member_infantry_pathfinder", 4)], member_parents={},
			member_name={"battalion_member_infantry_pathfinder": "Desbravador da Equipe"},
			generic="Equipe de Desbravadores", specific="Equipe de Desbravadores",
			comment="Equipe de Desbravadores: carabinas de trilho, perfil de escaramuça.",
			tooltip="Atiradores de elite (fase 2): carabinas de trilho de alcance muito longo, fortes contra infantaria e veículos leves."),
	},
	"vehicles": {
		"vehicle_xv8_crisis": dict(
			model="xv8_crisis", generic="Armadura de Batalha", specific="XV8 Crisis",
			comment="XV8 Crisis: armadura de batalha com propulsores. Rápida para o tamanho; canhão de rajada e lança-mísseis. Sem rastro de lagartas.",
			tooltip="Armadura de batalha (fase 2): canhão de rajada e mísseis, forte contra infantaria e veículos. Rápida e resistente.",
			cost=(170, 380, 3, 40), hp=1000, speed=15, armor=(5, 7, 5), phase="phase_town", tracks=False,
			attack=lambda: ranged("Canhão de rajada e mísseis", 18, 25, 80, 1200, "Human Vehicle", splash=(4, 6, 12), launch=10, **PULSE_HEAVY)),
	},
	"player": dict(
		name="Império Tau",
		history="O jovem Império Tau avança pela galáxia em nome do Bem Maior. Seus exércitos evitam o corpo a corpo e vencem pelo alcance e pela tecnologia: Guerreiros do Fogo com armas de pulso, armaduras de batalha XV8 e o apoio da frota da Casta do Ar."),
	"civ": dict(
		bonuses=[
			{"Name": "O Bem Maior", "History": "As castas Tau trabalham juntas por um propósito comum.",
				"Description": "Armas de pulso de longo alcance: a infantaria Tau atira de mais longe que a das outras civs."},
			{"Name": "Mont'ka", "History": "O golpe certeiro, no momento exato.",
				"Description": "Poder especial: Golpe Mont'ka, o bombardeio da frota (fase 3)."},
		],
		start=[{"Template": "structures/tau/civil_centre"}, {"Template": "units/tau/support_worker", "Count": 4},
			{"Template": "units/tau/battalion_infantry_fire_warrior", "Count": 2}],
		ai_names=["Sept T'au", "Sept Vior'la", "Sept Sa'cea", "Sept Dal'yth", "Sept Bork'an", "Sept Fal'shia", "Sept Ke'lshan", "Sept Elsy'eir"],
		skirmish_infantry="units/tau/battalion_infantry_fire_warrior", skirmish_vehicle="units/tau/vehicle_xv8_crisis"),
	"battle": [
		{"Template": "units/tau/battalion_infantry_fire_warrior", "Category": "infantry", "Cost": 110, "Max": 10},
		{"Template": "units/tau/battalion_infantry_pathfinder", "Category": "infantry", "Cost": 150, "Max": 5},
		{"Template": "units/tau/hero_shasel", "Category": "infantry", "Cost": 220, "Max": 1},
		{"Template": "units/tau/vehicle_xv8_crisis", "Category": "armor", "Cost": 240, "Max": 5},
	],
	"flag_tint": (1.25, 0.9, 0.5),
	# Base dos prédios: (cor, juntas, veios ou None).
	"plinth": ((150, 112, 62), (95, 68, 36), (70, 140, 200)),
	"minimap_tint": (1.3, 1.05, 0.7),
	"emblem": ("units/tau/tau_fire_warrior.png", (190, 140, 60), (90, 170, 255)),
}
