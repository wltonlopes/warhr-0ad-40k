# Guarda Imperial (civ imperial, Astra Militarum): tabelas lidas por
# gen_civs.py (mesmo espaço de nomes: ranged, trainer, powers...).
#
# Infantaria em massa (soldados da Death Korps of Krieg com lasgun, em
# pelotões), blindados Chimera e Leman Russ, a aeronave Valkyrie, cápsulas de
# desembarque e o bombardeio orbital da frota.

_IG = "imperial"
_TOWN = '    <VisibleClasses datatype="tokens">Town</VisibleClasses>\n'


def _u(name):
	return "units/imperial/" + name


IMPERIAL = {
	"structures": {
		"civil_centre": dict(
			model="imperial_civil_centre", parent="structures/rome/civil_centre", cost=(600, 250, 150),
			generic="Posto de Comando", specific="Posto de Comando Imperial",
			comment="Centro da base da Guarda Imperial: gera Requisição, treina sapadores e pelotões.",
			tooltip="Núcleo da base. Gera Requisição (4 por segundo). Treina sapadores e pelotões de infantaria e repõe os soldados dos pelotões por perto.",
			identity='    <Classes datatype="tokens">BattalionResupplyPoint</Classes>\n',
			extra='''  <ResourceTrickle>
    <Rates>
      <requisition>4.0</requisition>
    </Rates>
    <Interval>1000</Interval>
  </ResourceTrickle>
  <ResourceDropsite disable=""/>
''' + CIVIC_TECHS + trainer([_u("support_worker"), _u("battalion_infantry_guardsman")]) + population(40)),
		"field": dict(
			model="imperial_field", parent="structures/rome/field", cost=(100, 0, 50), hp=900,
			generic="Gerador de Plasma", specific="Gerador de Plasma",
			comment="Gera Energia. Limite de 4 geradores, mais 2 por Posto de Comando (categoria Field).",
			tooltip="Gera Energia: 1 por segundo cada gerador. Limite de 4 geradores, mais 2 por Posto de Comando.",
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
		"reactor": dict(
			model="imperial_reactor", parent="structures/rome/field", cost=(250, 100, 80), hp=1500, phase="phase_town",
			generic="Reator Avançado", specific="Reator de Plasma Avançado",
			comment="Gerador de Energia de fase 2: 3 por segundo, fora do limite dos Geradores de Plasma.",
			tooltip="Estrutura de fase 2 (conta para a fase 3). Gera Energia: 3 por segundo. Não conta no limite dos Geradores de Plasma.",
			identity=_TOWN,
			extra='''  <BuildRestrictions>
    <Category>Reactor</Category>
  </BuildRestrictions>
  <ResourceSupply disable=""/>
  <ResourceTrickle>
    <Rates>
      <energy>3.0</energy>
    </Rates>
    <Interval>1000</Interval>
  </ResourceTrickle>
'''),
		"fortress": dict(
			model="imperial_fortress", parent="structures/rome/fortress", cost=(600, 400, 200), hp=5000, phase="phase_city",
			generic="Fortaleza", specific="Bastião Imperial",
			comment="Fortaleza de fase 3: atira, abriga até 20 soldados e treina granadeiros e Leman Russ.",
			tooltip="Estrutura de fase 3. Muito resistente; canhões laser e bólteres atiram em tudo por perto, e soldados dentro aumentam o fogo. Treina granadeiros e o Leman Russ e repõe os soldados dos pelotões por perto.",
			identity='    <Classes datatype="tokens">BattalionResupplyPoint</Classes>\n',
			extra=tower_attack("Canhões laser e bólteres", 16, 6, 75, 1500, "Human Vehicle", LAS_HEAVY, origin=20, arrows=(4, 20))
				+ "  <GarrisonHolder>\n    <Max>20</Max>\n  </GarrisonHolder>\n"
				+ trainer([_u("battalion_infantry_grenadier"), _u("vehicle_leman_russ")]) + population(20)),
		"barracks": dict(
			model="imperial_barracks", parent="structures/rome/barracks", cost=(300, 0, 120),
			generic="Comando de Infantaria", specific="Comando de Infantaria",
			comment="Quartel: treina os pelotões, repõe os soldados perdidos e chama cápsulas de desembarque.",
			tooltip="Treina os pelotões de infantaria e repõe os soldados perdidos por perto. Poder: Cápsula de Desembarque (um pelotão cai do céu no ponto escolhido).",
			identity='    <Classes datatype="tokens">BattalionResupplyPoint BattalionBarracks</Classes>\n',
			extra='''  <Researcher>
    <Technologies datatype="tokens" replace="">
      barracks_batch_training
    </Technologies>
  </Researcher>
''' + trainer([_u("battalion_infantry_guardsman"), _u("battalion_infantry_grenadier")]) + population(20) + powers(
				power("drop_pod", 150, "special/imperial/drop_pod", "Cápsula de Desembarque",
					"Uma cápsula de desembarque cai no ponto escolhido, esmaga quem estiver embaixo e libera um pelotão.",
					battalions=[_u("battalion_infantry_guardsman"), _u("battalion_infantry_grenadier")]))),
		"stable": dict(
			model="imperial_stable", parent="structures/rome/stable", cost=(250, 0, 100),
			generic="Comando Mecanizado", specific="Comando Mecanizado",
			comment="Garagem: treina os blindados Chimera e Leman Russ.",
			tooltip="Treina os blindados: transporte Chimera e carro de combate Leman Russ.",
			extra='''  <Researcher>
    <Technologies datatype="tokens" replace="">
    </Technologies>
  </Researcher>
''' + trainer([_u("vehicle_chimera"), _u("vehicle_leman_russ")]) + population(15)),
		"storehouse": dict(
			model="imperial_storehouse", parent="template_structure_economic_market", cost=(150, 0, 60),
			generic="Depósito do Munitorum", specific="Depósito do Munitorum",
			comment="Mercado: troca Requisição por Energia. +10 de população.",
			tooltip="Troca Requisição por Energia. +10 de população.",
			identity='    <Requirements disable=""/>\n    <VisibleClasses datatype="tokens">-Town Village</VisibleClasses>\n',
			extra=MARKET_TECHS + trainer([]) + population(10)),
		"arsenal": dict(
			model="imperial_arsenal", parent="structures/rome/arsenal", cost=(300, 0, 120), phase="phase_town",
			generic="Comando Tático", specific="Comando Tático",
			comment="Estrutura de fase 2 com o bombardeio orbital da frota.",
			tooltip="Estrutura de fase 2 (conta para a fase 3). Poder (fase 3): Bombardeio Orbital, o tiro de lança de uma nave da frota no ponto escolhido.",
			identity=_TOWN,
			extra=trainer([]) + powers(power("orbital_laser", 240, "special/orbital_laser", "Bombardeio Orbital",
				"Uma nave da frota imperial dispara sua lança contra o ponto escolhido: o feixe queima tudo por alguns segundos.",
				tech="phase_city"))),
		"range": dict(
			model="imperial_range", parent="structures/rome/range", cost=(200, 0, 100), phase="phase_town",
			generic="Plataforma de Pouso", specific="Plataforma de Pouso",
			comment="Estrutura de fase 2: treina a aeronave Valkyrie.",
			tooltip="Estrutura de fase 2 (conta para a fase 3). Treina a aeronave de assalto Valkyrie.",
			identity=_TOWN, extra=trainer([_u("aircraft_valkyrie")]) + population(10)),
		"comms_centre": dict(
			model="imperial_comms_centre", parent="structures/rome/outpost", cost=(200, 200, 60), phase="phase_town",
			generic="Posto de Escuta", specific="Posto de Escuta",
			comment="Antena de comunicações: enxerga muito longe.",
			tooltip="Estrutura de fase 2 (conta para a fase 3). Antena de longo alcance: revela uma área grande em volta.",
			identity=_TOWN, extra="  <Vision>\n    <Range>150</Range>\n  </Vision>\n"),
		"forge": dict(
			model="imperial_forge", parent="structures/rome/forge", cost=(200, 0, 80),
			generic="Templo do Mechanicus", specific="Templo do Adeptus Mechanicus",
			comment="Pesquisa melhorias de armas e blindagem.",
			tooltip="Os tecnossacerdotes do Mechanicus abençoam armas e blindagens: melhorias de ataque e resistência.",
			extra=FORGE_TECHS),
		"sentry_tower": dict(
			model="imperial_sentry_tower", parent="structures/rome/sentry_tower", cost=(80, 60, 35), hp=500,
			generic="Ninho de Bólter Pesado", specific="Ninho de Bólter Pesado",
			comment="Defesa contra infantaria.",
			tooltip="Defesa contra infantaria: rajadas de bólter pesado, fracas contra blindados. Soldados dentro aumentam o fogo.",
			extra=tower_attack("Bólter pesado", 9, 0, 55, 1000, "Human", BOLTER, origin=2, arrows=(4, 8), sound="attack/weapon/machine_gun.xml")
				+ "  <GarrisonHolder>\n    <Max>3</Max>\n  </GarrisonHolder>\n  <Upgrade disable=\"\"/>\n"),
		"defense_tower": dict(
			model="imperial_defense_tower", parent="structures/rome/defense_tower", cost=(200, 0, 90), hp=2500, phase="phase_town",
			generic="Casamata", specific="Casamata de Ferrocreto",
			comment="Posição defensiva reforçada: abriga até 10 soldados, que atiram pelas seteiras.",
			tooltip="Estrutura de fase 2 (conta para a fase 3). Muito resistente, abriga até 10 soldados, que atiram pelas seteiras.",
			identity=_TOWN,
			extra=tower_attack("Lasguns pelas seteiras", 12, 0, 60, 1200, "Human", LAS, origin=3, arrows=(2, 12))
				+ "  <GarrisonHolder>\n    <Max>10</Max>\n  </GarrisonHolder>\n"),
		"at_position": dict(
			model="imperial_at_position", parent="structures/rome/tower_artillery", cost=(80, 180, 60), hp=700,
			generic="Bateria de Canhão Laser", specific="Bateria de Canhão Laser",
			comment="Defesa contra blindados.",
			tooltip="Defesa contra blindados: o canhão laser é lento e muito forte contra veículos.",
			extra=tower_attack("Canhão laser", 45, 80, 85, 4500, "Vehicle", LAS_HEAVY, origin=2, prepare=1200, minrange=8)
				+ "  <GarrisonHolder>\n    <Max>2</Max>\n  </GarrisonHolder>\n"),
		"outpost": dict(
			model="imperial_outpost", parent="structures/rome/outpost", cost=(60, 40, 40), hp=500,
			generic="Torre de Vigia", specific="Torre de Vigia",
			comment="Enxerga longe. Não ataca.",
			tooltip="Enxerga longe. Não ataca.",
			extra="  <Vision>\n    <Range>120</Range>\n  </Vision>\n"),
	},
	"worker": dict(
		model="krieg_guardsman", cost=50, hp=150, actor="units/imperial/support_worker.xml",
		generic="Sapador", specific="Sapador de Krieg",
		comment="Trabalhador: o sapador de Krieg constrói e repara (não coleta).",
		tooltip="Constrói e repara estruturas. Não coleta: a Requisição e a Energia vêm das estruturas.",
		builds=["civil_centre", "field", "reactor", "barracks", "storehouse", "stable", "arsenal", "range", "comms_centre", "forge",
			"fortress", "sentry_tower", "defense_tower", "at_position", "outpost"],
		infantry_actor=("krieg_guardsman", "Sapador de Krieg: o soldado de Krieg com o lasgun às costas.", "relax_1", "props/units/weapons/imperial_lasgun.xml")),
	"infantry": {
		"infantry_guardsman": dict(
			model="krieg_guardsman", generic="Guarda", specific="Guarda da Death Korps de Krieg",
			comment="Guarda de Krieg com lasgun. Sozinho não é treinado: entra nos pelotões.",
			melee=("Baioneta", 10, 3), ranged=("Lasgun", 12, 0, 60, 1100, LAS), cost=(60, 40, 12),
			weapon="props/units/weapons/imperial_lasgun.xml"),
		"infantry_grenadier": dict(
			model="krieg_guardsman", generic="Granadeiro", specific="Granadeiro de Krieg",
			comment="Granadeiro de Krieg: hellgun (lasgun de alta potência) e armadura de carapaça.",
			melee=("Baioneta", 12, 3), ranged=("Hellgun", 17, 0, 55, 1200, LAS), cost=(90, 60, 16), hp=220,
			armor=(2, 3, 0), weapon="props/units/weapons/imperial_lasgun.xml"),
	},
	"battalions": {
		"battalion_infantry_guardsman": dict(
			leader="infantry_guardsman", profile="assault", cost=(60, 40),
			members=[("battalion_member_infantry_guardsman", 4), ("battalion_member_infantry_guardsman_grenade", 2)],
			member_parents={"battalion_member_infantry_guardsman_grenade": "hand_grenade|"},
			member_name={"battalion_member_infantry_guardsman": "Guarda do Pelotão", "battalion_member_infantry_guardsman_grenade": "Guarda com Granada"},
			generic="Pelotão de Infantaria", specific="Pelotão da Death Korps",
			comment="Pelotão de guardas de Krieg: líder + 6 soldados (2 com granada de mão), perfil de assalto.",
			tooltip="Lasgun à distância, baioneta no corpo a corpo. Dois guardas levam uma granada de mão cada, arremessada a até 28 m; ela volta em 2 minutos, ou em segundos perto do Posto de Comando ou do Comando de Infantaria."),
		"battalion_infantry_grenadier": dict(
			leader="infantry_grenadier", profile="defense", cost=(90, 60), phase="phase_town",
			members=[("battalion_member_infantry_grenadier", 6)], member_parents={"battalion_member_infantry_grenadier": "hand_grenade|"},
			member_name={"battalion_member_infantry_grenadier": "Granadeiro do Esquadrão"},
			generic="Esquadrão de Granadeiros", specific="Granadeiros de Krieg",
			comment="Esquadrão de granadeiros de Krieg: hellguns, carapaça e granadas, perfil de defesa.",
			tooltip="Infantaria de elite (fase 2): hellgun mais forte que o lasgun, armadura de carapaça e uma granada de mão por soldado."),
	},
	"vehicles": {
		"vehicle_chimera": dict(
			model="chimera", turret=True, generic="Transporte Blindado", specific="Chimera",
			comment="Chimera: transporte blindado sobre lagartas. Leva um pelotão; a torre de multilaser atira.",
			tooltip="Transporte blindado: leva até 8 soldados. Torre de multilaser contra infantaria e veículos leves.",
			cost=(140, 300, 3, 40), hp=800, speed=13, garrison=8,
			turret_attack=lambda: ranged("Multilaser", 18, 4, 70, 800, "Human Vehicle", **LAS_HEAVY)),
		"vehicle_leman_russ": dict(
			model="leman_russ", turret=True, generic="Carro de Combate", specific="Leman Russ",
			comment="Leman Russ: carro de combate principal. Lento, muito resistente; a torre (canhão de batalha) atira.",
			tooltip="Carro de combate (fase 2): canhão de batalha com explosão em área, forte contra veículos e estruturas. Lento e muito resistente.",
			cost=(180, 520, 4, 50), hp=1400, speed=9, armor=(8, 11, 8), phase="phase_town",
			turret_sound="attack/weapon/cannon_heavy.xml",
			turret_attack=lambda: ranged("Canhão de batalha", 55, 140, 100, 5000, "Vehicle Structure", splash=(6, 12, 40), **CANNON)),
		# Modelo Tripo do usuário (refs/vehicles/imperial/GUARDA_VEICULOS.glb): o
		# Earthshaker é a torre (gira e mira sozinho); o casco só anda.
		"vehicle_basilisk": dict(
			model="basilisk", turret=True, generic="Artilharia Autopropulsada", specific="Basilisk",
			comment="Basilisk: artilharia sobre o chassi do Chimera. O canhão Earthshaker gira e bombardeia de muito longe.",
			tooltip="Artilharia (fase 2): o Earthshaker acerta de muito longe, com explosão grande, forte contra infantaria em massa e estruturas. Não atira de perto; blindagem leve.",
			cost=(160, 480, 4, 50), hp=850, speed=9, armor=(2, 3, 2), phase="phase_town",
			turret_sound="attack/weapon/cannon_heavy.xml",
			turret_attack=lambda: ranged("Canhão Earthshaker", 30, 150, 160, 7000, "Structure Infantry", minrange=30, prepare=900,
				splash=(10, 20, 55), **dict(CANNON, speed=120, spread=5.0))),
	},
	"aircraft": {
		"aircraft_valkyrie": dict(
			model="valkyrie", generic="Aeronave de Assalto", specific="Valkyrie",
			comment="Valkyrie: aeronave de assalto de decolagem vertical. Leva um pelotão; multilaser e foguetes.",
			tooltip="Aeronave de assalto (fase 2): leva até 8 soldados, ataca com multilaser e foguetes.",
			cost=(200, 450, 4, 45), hp=650, garrison=8, phase="phase_town",
			attack=lambda: ranged("Multilaser e foguetes", 20, 30, 80, 1200, "Human Vehicle", splash=(4, 6, 15), **LAS_HEAVY)),
		"aircraft_thunderbolt": dict(
			model="thunderbolt", generic="Caça", specific="Thunderbolt",
			comment="Thunderbolt: caça pesado da Marinha Imperial (modelo Tripo do usuário). Autocanhões e mísseis.",
			tooltip="Caça da Marinha Imperial (fase 3): autocanhões contra infantaria e mísseis contra blindados e aeronaves. Rápido, sem transporte.",
			cost=(220, 360, 5, 45), hp=700, phase="phase_city",
			attack=lambda: ranged("Autocanhões e mísseis", 26, 34, 80, 1000, "Vehicle Human", splash=(3, 8, 14), **ROCKET)),
	},
	"specials": [
		("drop_pod", "special/drop_pod", "Cápsula de Desembarque", "props/special/imperial_drop_pod.xml",
			"Cápsula de desembarque do Comando de Infantaria (poder drop_pod): cai do céu, causa dano em volta e libera o pelotão."),
	],
	"player": dict(
		name="Guarda Imperial",
		history="O Astra Militarum, a Guarda Imperial, é o martelo do Imperador: bilhões de soldados comuns, regimentos de mundos inteiros, blindados aos milhares. A Death Korps de Krieg, nascida de um mundo envenenado pela guerra, luta com máscaras de gás e pás, sem medo da morte."),
	"civ": dict(
		bonuses=[
			{"Name": "Só na Morte Termina o Dever", "History": "Os regimentos de Krieg lutam até o último homem.",
				"Description": "Pelotões de infantaria baratos e numerosos, repostos sem custo de população perto do Comando de Infantaria."},
			{"Name": "A Frota Imperial", "History": "Naves da Marinha Imperial dão apoio da órbita.",
				"Description": "Poderes especiais: Cápsula de Desembarque (um pelotão cai do céu) e Bombardeio Orbital (fase 3)."},
		],
		start=[{"Template": "structures/imperial/civil_centre"}, {"Template": "units/imperial/support_worker", "Count": 4},
			{"Template": "units/imperial/battalion_infantry_guardsman", "Count": 2}, {"Template": "units/imperial/vehicle_chimera"}],
		ai_names=["Regimento de Cadia", "Death Korps de Krieg", "Catachan", "Valhalla", "Mordian", "Tallarn", "Vostroya", "Armageddon"],
		skirmish_infantry="units/imperial/battalion_infantry_guardsman", skirmish_vehicle="units/imperial/vehicle_chimera"),
	"battle": [
		{"Template": "units/imperial/battalion_infantry_guardsman", "Category": "infantry", "Cost": 100, "Max": 10},
		{"Template": "units/imperial/battalion_infantry_grenadier", "Category": "infantry", "Cost": 150, "Max": 6},
		{"Template": "units/imperial/vehicle_chimera", "Category": "armor", "Cost": 180, "Max": 6},
		{"Template": "units/imperial/vehicle_leman_russ", "Category": "armor", "Cost": 300, "Max": 4},
		{"Template": "units/imperial/aircraft_valkyrie", "Category": "air", "Cost": 260, "Max": 3},
		{"Template": "units/imperial/vehicle_basilisk", "Category": "armor", "Cost": 280, "Max": 3},
		{"Template": "units/imperial/aircraft_thunderbolt", "Category": "air", "Cost": 280, "Max": 3},
	],
	# Base dos prédios: (cor, juntas, veios ou None).
	"plinth": ((150, 147, 140), (105, 102, 96), None),
	"minimap_tint": (1.25, 0.95, 0.75),
	"emblem": ("units/imperial/krieg_guardsman.png", (150, 120, 40), (190, 40, 30)),
}
