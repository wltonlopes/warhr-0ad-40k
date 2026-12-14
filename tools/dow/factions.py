"""Tabelas das oito facções do warhr no estilo de RTS de esquadrões
(lidas por tools/dow/gen_dow.py e tools/dow/sync_art.py).

Regras gerais (as mesmas para todas as facções):
  - Economia: Requisição (Quartel-General e pontos estratégicos capturados;
    o posto de escuta erguido sobre o ponto rende mais) e Energia
    (geradores; o gerador avançado rende mais). Nada é coletado no mapa.
  - Um construtor por facção (começa com um só; dá para treinar até 4).
  - Estruturas: "build" (a planta se constrói sozinha, devagar; o construtor
    acelera) ou "summon" (a estrutura é invocada: chega quase pronta, com o
    efeito de teletransporte, e o construtor não precisa ficar junto).
  - Esquadrões: nascem com parte dos soldados (start) e crescem até o
    máximo comprando reforços com o esquadrão selecionado, em qualquer lugar.
    Armas especiais (soldados com arma pesada) são vagas extras do esquadrão.
  - Níveis: Nível 2 (exige o Arsenal) e Nível 3 (exige a estrutura de nível),
    pesquisados no Quartel-General.

MODELOS: o mapa MODELS diz qual actor cada unidade usa. Os modelos Tripo do
usuário (rigados no 30000k_fps) já estão no lugar; para trocar uma unidade por
um modelo novo, rigue-o com tools/fps/rig/rig_infantry.py, ponha o actor
em MODELS e rode tools/dow/sync_art.py e tools/dow/gen_dow.py.
"""

# ------------------------------------------------------------------ armas
AMMO = "props/units/weapons/ammo/"
PROJ = {
	"las": (AMMO + "las_bolt.xml", AMMO + "bullet_impact.xml", 260, 1.8),
	"las_heavy": (AMMO + "las_bolt.xml", AMMO + "heavy_impact.xml", 300, 1.2),
	"pulse": (AMMO + "pulse_bolt.xml", AMMO + "bullet_impact.xml", 320, 1.4),
	"pulse_heavy": (AMMO + "pulse_bolt.xml", AMMO + "heavy_impact.xml", 360, 1.0),
	"gauss": (AMMO + "gauss_bolt.xml", AMMO + "heavy_impact.xml", 280, 1.4),
	"bolt": (AMMO + "tracer_heavy.xml", AMMO + "bullet_impact.xml", 260, 1.6),
	"rifle": (AMMO + "tracer_rifle.xml", AMMO + "bullet_impact.xml", 260, 2.4),
	"heavy": (AMMO + "tracer_heavy.xml", AMMO + "heavy_impact.xml", 280, 2.2),
	"cannon": (AMMO + "tracer_cannon.xml", AMMO + "cannon_impact.xml", 220, 1.2),
	"flame": (AMMO + "tracer_cannon.xml", AMMO + "bullet_impact.xml", 60, 3.0),
	"rocket": (AMMO + "sam_interceptor.xml", AMMO + "cannon_impact.xml", 120, 1.0),
}
SND = {
	"lasgun": "attack/weapon/w40k/lasgun.xml",
	"pulse": "attack/weapon/w40k/pulse.xml",
	"rail": "attack/weapon/w40k/railgun.xml",
	"gauss": "attack/weapon/w40k/gauss.xml",
	"splinter": "attack/weapon/w40k/splinter.xml",
	"multilaser": "attack/weapon/w40k/multilaser.xml",
	"bolt": "attack/weapon/machine_gun.xml",
	"rifle": "attack/weapon/rifle_real.xml",
	"cannon": "attack/weapon/cannon_heavy.xml",
	"flame": "attack/weapon/flamethrower.xml",
}


def R(name, rng, rep, ammo="las", snd="lasgun", splash=None, vs=None, pref="Human", minr=0, prep=300, **dmg):
	"""Arma de tiro. dmg: Pierce, Crush, Hack, Fire... vs: (classes, multiplicador)
	contra veículos ou estruturas. splash: (raio, {dano})."""
	return dict(name=name, dmg=dmg, range=rng, repeat=rep, ammo=ammo, snd=snd, splash=splash, vs=vs, pref=pref, minr=minr, prep=prep)


def M(name, rep, rng=4.5, splash=None, vs=None, **dmg):
	return dict(name=name, dmg=dmg, repeat=rep, range=rng, splash=splash, vs=vs)


AT = ("Vehicle Structure", 3.0)      # armas antitanque
DEMO = ("Structure", 2.5)            # armas de demolição


def U(name, model, portrait, hp, armor, speed, rng=None, mel=None, kind="infantry", desc="", classes="", regen=0, vision=80, scale=None):
	"""Unidade (soldado de esquadrão, veículo, herói ou construtor).
	kind: infantry, cavalry (montado), walker (andador), vehicle (tanque) ou hover (aeronave baixa)."""
	return dict(name=name, model=model, portrait=portrait, hp=hp, armor=armor, speed=speed, ranged=rng, melee=mel, kind=kind,
		desc=desc, classes=classes, regen=regen, vision=vision)


def S(name, desc, members, start, cost, reinforce, at="barracks", tier=1, time=25, profile="assault", leader=None):
	"""Esquadrão: members = [(unidade, máximo)]; o líder é o primeiro soldado
	(ou leader). start = soldados ao nascer (contando o líder).
	cost = (requisição, energia) do esquadrão inicial; reinforce = custo de
	cada reforço (as vagas de arma especial custam o dobro)."""
	return dict(name=name, desc=desc, members=members, start=start, cost=cost, reinforce=reinforce, at=at, tier=tier,
		time=time, profile=profile, leader=leader or members[0][0])


def V(unit, cost, at="stable", tier=2, pop=4, time=40, garrison=0):
	return dict(unit=unit, cost=cost, at=at, tier=tier, pop=pop, time=time, garrison=garrison)


# ----------------------------------------------------------- modelos 3D
# Unidade -> actor. "w40k/..." são os actors do 30000k_fps (com textura e
# arma de cada unidade); os outros são do próprio warhr.
# TRIPO: modelos do usuário feitos no Tripo3D (rigados com o esqueleto do jogo).
TRIPO = {
	"units/w40k/imperial/guardsman.xml", "units/w40k/imperial/grenadier.xml", "units/w40k/imperial/cadian.xml",
	"units/w40k/imperial/ogryn.xml", "units/w40k/imperial/sentinel.xml", "units/w40k/imperial/knight.xml",
	"units/w40k/imperial/heavy_knight.xml",
	"units/w40k/tau/fire_warrior.xml", "units/w40k/tau/kroot.xml", "units/w40k/tau/vespid.xml", "units/w40k/tau/breacher.xml",
	"units/w40k/tau/drone.xml", "units/w40k/tau/battlesuit.xml", "units/w40k/tau/shaso.xml",
	"units/w40k/orks/boy.xml", "units/w40k/orks/shoota.xml", "units/w40k/orks/burna.xml", "units/w40k/orks/grot.xml",
	"units/w40k/orks/ork_nob.xml", "units/w40k/orks/nob.xml", "units/w40k/orks/warboss.xml", "units/w40k/orks/deff_dread.xml",
	"units/w40k/eldar/guardian.xml", "units/w40k/eldar/dire_avenger.xml", "units/w40k/eldar/banshee.xml", "units/w40k/eldar/scorpion.xml",
	"units/w40k/eldar/fire_dragon.xml", "units/w40k/eldar/reaper.xml", "units/w40k/eldar/autarch.xml", "units/w40k/eldar/wraithlord.xml",
	"units/w40k/chaos/daemon.xml", "units/w40k/chaos/daemon_prince.xml", "units/w40k/chaos/defiler.xml",
	"units/w40k/dark_eldar/chaos_carriage.xml",
	# Lote 6: comissário, tecnossacerdote, cultista, fuzileiro do Caos, guerreiro,
	# senhor e senhor supremo Necron, destruidor Skorpekh.
	"units/w40k/imperial/commissar.xml", "units/w40k/imperial/techpriest.xml",
	"units/w40k/chaos/cultist.xml", "units/w40k/chaos/chaos_marine.xml",
	"units/w40k/necron/warrior.xml", "units/w40k/necron/lord.xml", "units/w40k/necron/overlord.xml", "units/w40k/necron/skorpekh.xml",
}

A_GUARD, A_LIGHT, A_MED = (2, 3, 1), (3, 4, 2), (6, 8, 4)
A_MARINE, A_TERM, A_NECRON = (12, 14, 8), (20, 22, 14), (8, 10, 6)
A_WALKER, A_HEAVY, A_TANK = (18, 20, 8), (24, 26, 12), (30, 30, 14)

P40 = "w40k/"   # retratos pintados (40k_wars) em session/portraits/w40k/

FACTIONS = {}

# ======================================================================= #
FACTIONS["imperial"] = dict(
	name="Guarda Imperial", group="Imperium", emblem="imperial.png", kit="imperial", mode="build",
	history="O Astra Militarum: bilhões de soldados, regimentos de mundos inteiros e blindados aos milhares. Cádia e Krieg mandam os seus melhores para a linha.",
	bonuses=[("Pelotões Numerosos", "Esquadrões baratos que crescem até dez guardas."),
		("A Frota Imperial", "Cápsulas de desembarque e o Bombardeio Orbital.")],
	ai=["Regimento de Cádia", "Death Korps de Krieg", "Catachan", "Valhalla", "Mordian", "Tallarn"],
	units=dict(
		engineer=U("Tecnossacerdote", "units/w40k/imperial/techpriest.xml", "astra_inf/enginseer.png", 240, A_MED, 9.0,
			R("Pistola", 40, 1000, Pierce=6), desc="Sacerdote do Deus-Máquina: ergue e repara as obras da Guarda."),
		cadian=U("Guarda de Cádia", "units/w40k/imperial/cadian.xml", "astra_inf/r0c0.png", 120, A_GUARD, 9.5,
			R("Fuzil laser", 65, 1300, Pierce=9), M("Baioneta", 1000, Hack=8)),
		cadian_gl=U("Guarda com Lança-granadas", "units/w40k/imperial/cadian.xml", "astra_inf/r0c2.png", 120, A_GUARD, 9.5,
			R("Lança-granadas", 55, 3200, ammo="cannon", snd="cannon", splash=(5, {"Crush": 14}), vs=DEMO, Crush=20)),
		krieg=U("Granadeiro de Krieg", "units/w40k/imperial/guardsman.xml", "astra_inf/r1c3.png", 170, A_LIGHT, 9.0,
			R("Fuzil infernal", 70, 1200, ammo="las", Pierce=13), M("Baioneta", 1000, Hack=10)),
		krieg_flamer=U("Krieg com Lança-chamas", "units/w40k/imperial/grenadier.xml", "astra_inf/r0c3.png", 170, A_LIGHT, 9.0,
			R("Lança-chamas", 26, 700, ammo="flame", snd="flame", splash=(5, {"Fire": 8}), Fire=12)),
		krieg_rider=U("Cavaleiro da Morte de Krieg", "units/imperial/krieg_cavalry.xml", "krieg/r1c3.png", 280, A_LIGHT, 17.0,
			mel=M("Lança de caça e sabre", 1400, rng=5, Hack=24, Crush=20), kind="cavalry",
			desc="Cavalaria de choque de Krieg: carga rápida com a lança de caça explosiva, boa contra blindados leves."),
		ogryn=U("Ogryn", "units/w40k/imperial/ogryn.xml", "astra_inf/r3c0.png", 650, A_MED, 10.0,
			R("Arma ripper", 45, 800, ammo="heavy", snd="bolt", Pierce=12, Crush=4), M("Coronhada", 1200, Crush=40, Hack=10)),
		commissar=U("Comissário", "units/w40k/imperial/commissar.xml", "astra_inf/r2c0.png", 900, A_MED, 10.0,
			R("Pistola bolter", 45, 900, ammo="bolt", snd="bolt", Pierce=18), M("Espada-serra", 900, Hack=40, Pierce=8),
			desc="Herói: mantém a disciplina dos pelotões à sua volta."),
		sentinel=U("Sentinela", "units/w40k/imperial/sentinel.xml", "astra_veh/r0c2.png", 1100, A_WALKER, 10.0,
			R("Multilaser", 75, 350, ammo="las_heavy", snd="multilaser", Pierce=12, Crush=2), kind="walker"),
		knight=U("Cavaleiro Imperial", "units/w40k/imperial/knight.xml", "astra_veh/r3c2.png", 7000, A_HEAVY, 7.0,
			R("Canhão rotativo", 85, 380, ammo="heavy", snd="bolt", splash=(3, {"Crush": 10}), vs=AT, Pierce=22, Crush=10),
			M("Pisotear", 1800, rng=7, splash=(5, {"Crush": 40}), Crush=70), kind="walker",
			desc="Máquina de guerra de uma casa nobre: a unidade suprema da Guarda."),
		heavy_knight=U("Armadura Pesada", "units/w40k/imperial/heavy_knight.xml", "astra_veh/r2c2.png", 2400, A_HEAVY, 7.0,
			R("Canhão pesado", 100, 4500, ammo="cannon", snd="cannon", splash=(6, {"Crush": 35}), vs=AT, minr=10, Pierce=40, Crush=80),
			kind="walker"),
	),
	turret_vehicles=["vehicle_chimera", "vehicle_leman_russ"], aircraft=["aircraft_valkyrie"],
	squads=dict(
		squad_guardsmen=S("Pelotão de Guardas de Cádia", "Guardas de Cádia com fuzil laser. Cresce até dez; o lança-granadas é a arma especial.",
			[("cadian", 8), ("cadian_gl", 2)], 5, (180, 0), (20, 0), profile="assault"),
		squad_krieg=S("Granadeiros de Krieg", "Fuzis infernais, carapaça e lança-chamas: a tropa de choque da Guarda.",
			[("krieg", 6), ("krieg_flamer", 2)], 4, (260, 40), (35, 5), tier=1),
		squad_krieg_riders=S("Cavaleiros da Morte de Krieg", "Esquadrão de cavalaria de Krieg: rápido, carrega com lanças de caça e sabres. Cresce até seis.",
			[("krieg_rider", 6)], 3, (280, 60), (70, 15), at="stable", tier=1, profile="assault"),
		squad_ogryn=S("Ogryns", "Ab-humanos enormes e leais: armas ripper e coronhadas que derrubam.",
			[("ogryn", 4)], 2, (300, 80), (110, 25), tier=2, profile="defense"),
	),
	vehicles=dict(sentinel=V("sentinel", (160, 60), at="stable", tier=1, pop=3),
		heavy_knight=V("heavy_knight", (420, 220), at="arsenal", tier=3, pop=6)),
	# Como no Dawn of War: o Comando Mecanizado faz os leves (Sentinela,
	# Chimera, Valkyrie) e o Depósito de Tanques os blindados pesados.
	vehicle_at=dict(vehicle_leman_russ="arsenal"),
	heroes=dict(commissar=dict(cost=(250, 50), at="barracks", tier=1)),
	relic=dict(knight=V("knight", (900, 600), at="fortress", tier=3, pop=12, time=90)),
	builder="engineer",
	powers=dict(barracks=[("drop_pod", 150, "special/imperial/drop_pod", "Cápsula de Desembarque",
		"Uma cápsula cai no ponto escolhido, esmaga quem estiver embaixo e libera um pelotão.", ["squad_guardsmen", "squad_krieg"])],
		arsenal=[("orbital_laser", 240, "special/orbital_laser", "Bombardeio Orbital",
		"Uma nave da frota imperial dispara sua lança contra o ponto escolhido.", None)]),
	names=dict(hq="Quartel-General", barracks="Comando de Infantaria", generator="Gerador de Plasma", thermo="Gerador Termoplasma",
		armory="Controle Tático", stable="Comando Mecanizado", arsenal="Depósito de Tanques", turret="Torre de Bólter Pesado",
		at_turret="Bateria de Canhão Laser", fortress="Bastião Imperial", aerodrome="Plataforma de Pouso", listening_post="Posto de Escuta",
		mine="Campo Minado"),
	# Prédios do kit da Guarda no papel que têm no Dawn of War (models_imperial.py).
	models=dict(barracks="infantry_command", generator="plasma_generator", thermo="thermo_generator", armory="comms_centre",
		stable="mechanized_command", arsenal="arsenal", turret="sentry_tower", at_turret="lascannon_battery", fortress="bastion",
		listening_post="outpost"),
	tooltips=dict(
		hq="Quartel-General: treina o Tecnossacerdote e pesquisa os Níveis 2 e 3. Gera 2 de Requisição por segundo.",
		barracks="Treina os pelotões de infantaria (Guardas de Cádia, Granadeiros de Krieg, Ogryns) e o Comissário. Chama a Cápsula de Desembarque.",
		armory="Controle Tático: pesquisa melhorias de armas e armaduras. Exigido pelo Nível 2.",
		stable="Treina os Cavaleiros da Morte de Krieg e os veículos leves: Sentinela, Chimera e Valkyrie.",
		arsenal="Depósito de Tanques (Nível 2): treina o Leman Russ e a Armadura Pesada (Nível 3). Exigido pelo Nível 3; libera o Bombardeio Orbital.",
		fortress="Bastião Imperial (Nível 3): treina o Cavaleiro Imperial."),
	tint=None,
)

# ======================================================================= #
FACTIONS["marines"] = dict(
	name="Space Marines", group="Imperium", emblem="ultramarines.png", kit="imperial", mode="build",
	history="Os Anjos da Morte do Imperador: super-soldados em armadura energizada, poucos e devastadores. Chegam do céu em cápsulas e não conhecem o medo.",
	bonuses=[("E Eles Não Conhecerão o Medo", "Esquadrões pequenos e muito resistentes; a moral quase não quebra."),
		("Assalto Orbital", "Cápsulas de desembarque com esquadras táticas e o Bombardeio Orbital.")],
	ai=["Ultramarines", "Blood Angels", "Salamanders", "Dark Angels", "Space Wolves", "Imperial Fists"],
	units=dict(
		techmarine=U("Tecnomarine", "units/w40k/marines/tactical.xml", "imperium/intercessor.png", 520, A_MARINE, 10.0,
			R("Pistola bolter", 45, 900, ammo="bolt", snd="bolt", Pierce=18), desc="Ergue e repara as estruturas do Capítulo."),
		tactical=U("Fuzileiro Tático", "units/w40k/marines/tactical.xml", "ultramarines/r0c0.png", 420, A_MARINE, 10.5,
			R("Bolter", 70, 800, ammo="bolt", snd="bolt", Pierce=20, Crush=5), M("Coronhada", 1000, Hack=18, Crush=8)),
		tactical_flamer=U("Fuzileiro com Lança-chamas", "units/w40k/marines/flamer.xml", "ultramarines/r1c0.png", 440, A_MARINE, 10.0,
			R("Lança-chamas pesado", 26, 600, ammo="flame", snd="flame", splash=(6, {"Fire": 12}), Fire=18)),
		tactical_missile=U("Fuzileiro com Lança-mísseis", "units/w40k/marines/tactical.xml", "ultramarines/r1c1.png", 420, A_MARINE, 9.5,
			R("Lança-mísseis", 95, 3200, ammo="rocket", snd="cannon", splash=(4, {"Crush": 15}), vs=AT, minr=6, Pierce=45, Crush=30)),
		assault=U("Fuzileiro de Assalto", "units/w40k/marines/assault.xml", "ultramarines/r0c1.png", 460, A_MARINE, 13.5,
			None, M("Espada-serra", 900, Hack=46, Pierce=8)),
		terminator=U("Exterminador", "units/w40k/marines/terminator.xml", "imperium/terminator.png", 950, A_TERM, 8.5,
			R("Bolter de assalto", 75, 500, ammo="bolt", snd="bolt", Pierce=30, Crush=10), M("Punho de combate", 1400, Crush=60)),
		captain=U("Capitão", "units/w40k/marines/captain.xml", "ultramarines/r2c3.png", 2200, A_TERM, 9.5,
			R("Bolter de assalto", 75, 450, ammo="bolt", snd="bolt", Pierce=30, Crush=10), M("Punho de combate", 1300, Crush=90),
			desc="Herói: mestre de companhia; inspira os esquadrões por perto."),
		dreadnought=U("Dreadnought", "units/w40k/marines/dreadnought.xml", "imperium/dreadnought.png", 2200, A_WALKER, 8.0,
			R("Canhão de assalto", 75, 250, ammo="heavy", snd="bolt", Pierce=14, Crush=4), M("Punho do Dreadnought", 1800, rng=6,
			splash=(4, {"Crush": 30}), vs=AT, Crush=70), kind="walker"),
		predator=U("Predator", "units/w40k/marines/predator.xml", "ultramarines/r3c3.png", 2600, A_TANK, 9.0,
			R("Autocanhão e canhões laser", 90, 2500, ammo="cannon", snd="cannon", splash=(4, {"Crush": 20}), vs=AT, Pierce=40, Crush=50),
			kind="vehicle"),
	),
	squads=dict(
		squad_tactical=S("Esquadra Tática", "Fuzileiros com bolter. Cresce até oito; lança-chamas e lança-mísseis são as armas especiais.",
			[("tactical", 6), ("tactical_flamer", 1), ("tactical_missile", 1)], 4, (300, 0), (60, 0), at="hq"),
		squad_assault=S("Esquadra de Assalto", "Retrorreatores e espadas-serra: chega rápido ao corpo a corpo.",
			[("assault", 6)], 4, (380, 60), (75, 10), tier=1, profile="assault"),
		squad_terminator=S("Exterminadores", "A Primeira Companhia em armadura tática dreadnought: quase indestrutíveis.",
			[("terminator", 5)], 3, (600, 300), (180, 80), tier=3, profile="defense", time=40),
	),
	vehicles=dict(dreadnought=V("dreadnought", (320, 220), tier=2, pop=5), predator=V("predator", (380, 300), tier=2, pop=6)),
	heroes=dict(captain=dict(cost=(300, 60), at="hq", tier=1)),
	relic=dict(),
	builder="techmarine",
	powers=dict(barracks=[("drop_pod", 150, "special/imperial/drop_pod", "Cápsula de Desembarque",
		"Uma cápsula cai no ponto escolhido e libera uma esquadra tática.", ["squad_tactical", "squad_assault"])],
		arsenal=[("orbital_laser", 240, "special/orbital_laser", "Bombardeio Orbital",
		"A barca de batalha do Capítulo dispara contra o ponto escolhido.", None)]),
	names=dict(hq="Mosteiro-Fortaleza", barracks="Capela-Quartel", generator="Gerador de Plasma", thermo="Gerador Termoplasma",
		armory="Armaria", stable="Forja de Veículos", arsenal="Torre de Comando Orbital", turret="Torre de Bólter Pesado",
		at_turret="Torre de Mísseis", fortress="Relicário do Capítulo", aerodrome="Plataforma de Pouso", listening_post="Posto de Escuta",
		mine="Campo Minado"),
	tint=(0.55, 0.7, 1.35),
)

# ======================================================================= #
FACTIONS["orks"] = dict(
	name="Orks", group="Xenos", emblem="orks.png", kit="imperial", mode="build",
	history="WAAAGH! Hordas verdes, armas barulhentas e sucata com rodas. Os prédios são saque imperial remendado com chapa e tinta vermelha.",
	bonuses=[("Turbas Enormes", "Esquadrões de garotos baratos que crescem até doze."),
		("Mais Dakka", "Bombardeiros e reforços que caem do céu (do jeito Ork).")],
	ai=["Goffs", "Evil Sunz", "Bad Moons", "Blood Axes", "Deathskulls", "Snakebites"],
	units=dict(
		grot=U("Gretchin Construtor", "units/w40k/orks/grot.xml", "orks_inf/r0c2.png", 120, A_LIGHT, 11.0,
			R("Blasta de grot", 45, 1000, ammo="rifle", snd="rifle", Pierce=5), desc="Pequeno, covarde e esperto com uma chave inglesa."),
		boy=U("Garoto Ork", "units/w40k/orks/boy.xml", "orks_inf/r0c0.png", 170, A_MED, 11.5, None, M("Choppa", 900, Hack=16)),
		shoota=U("Garoto com Shoota", "units/w40k/orks/shoota.xml", "orks_inf/r0c1.png", 160, A_MED, 10.5,
			R("Shoota", 55, 650, ammo="rifle", snd="rifle", Pierce=7), M("Choppa", 900, Hack=12)),
		burna=U("Garoto Burna", "units/w40k/orks/burna.xml", "orks_inf/r2c0.png", 170, A_MED, 10.0,
			R("Burna", 24, 650, ammo="flame", snd="flame", splash=(5, {"Fire": 10}), Fire=14), M("Choppa", 900, Hack=12)),
		tankbusta=U("Caça-Tanques", "units/w40k/orks/shoota.xml", "orks_inf/r2c2.png", 170, A_MED, 10.0,
			R("Rokkit", 85, 3500, ammo="rocket", snd="cannon", splash=(3, {"Crush": 15}), vs=AT, minr=6, Pierce=40, Crush=30)),
		nob=U("Nob Ork", "units/w40k/orks/ork_nob.xml", "orks_inf/r1c0.png", 600, (10, 12, 6), 11.0, None,
			M("Big choppa", 1000, Hack=40, Crush=10)),
		meganob=U("Meganob", "units/w40k/orks/nob.xml", "orks_inf/r1c1.png", 1100, A_TERM, 9.0,
			R("Kombi-shoota", 55, 600, ammo="rifle", snd="rifle", Pierce=12), M("Garra de força", 1400, rng=5.5, vs=AT, Hack=60, Crush=50)),
		warboss=U("Chefão de Guerra", "units/w40k/orks/warboss.xml", "orks_inf/r1c1.png", 3200, A_TERM, 10.0,
			R("Kustom shoota", 60, 500, ammo="heavy", snd="bolt", Pierce=16), M("Garra de força", 1200, rng=5.5, splash=(3, {"Crush": 20}),
			vs=AT, Hack=80, Crush=60), desc="Herói: o maior e mais forte da WAAAGH!"),
		deff_dread=U("Deff Dread", "units/w40k/orks/deff_dread.xml", "orks_veh/r3c1.png", 1600, A_WALKER, 8.5,
			R("Big shootas", 65, 300, ammo="heavy", snd="bolt", Pierce=10), M("Garras", 1500, rng=6, vs=AT, Hack=50, Crush=40), kind="walker"),
		looted_wagon=U("Vagão Saqueado", "units/w40k/orks/looted_wagon.xml", "orks_veh/r1c2.png", 2400, A_TANK, 9.0,
			R("Kannon", 90, 4200, ammo="cannon", snd="cannon", splash=(6, {"Crush": 35}), vs=AT, minr=8, Pierce=25, Crush=50),
			kind="vehicle"),
	),
	squads=dict(
		squad_boyz=S("Turba de Garotos", "Choppas e entusiasmo. Cresce até doze; shootas e burnas são as armas especiais.",
			[("boy", 8), ("shoota", 2), ("burna", 2)], 6, (160, 0), (14, 0), at="hq"),
		squad_shoota=S("Garotos Shoota", "Mais barulho que pontaria; os caça-tanques levam rokkits.",
			[("shoota", 8), ("tankbusta", 2)], 5, (200, 20), (18, 2), tier=1, profile="skirmisher"),
		squad_nobz=S("Nobz", "Os maiores da turba: big choppas e armadura de sucata.",
			[("nob", 5)], 3, (360, 120), (90, 30), tier=2, profile="assault"),
		squad_meganobz=S("Meganobz", "Mega-armadura e garras de força.", [("meganob", 4)], 2, (520, 260), (200, 90), tier=3, profile="defense"),
	),
	vehicles=dict(deff_dread=V("deff_dread", (280, 160), tier=2, pop=5), looted_wagon=V("looted_wagon", (360, 260), tier=2, pop=6)),
	heroes=dict(warboss=dict(cost=(320, 40), at="hq", tier=1)),
	relic=dict(),
	builder="grot",
	powers=dict(arsenal=[("strategic_bomber", 200, "special/strategic_bomber", "Ataque de Bombardeiros",
		"Uma esquadrilha de bombardeiros Ork despeja um tapete de bombas sobre o alvo.", None)],
		barracks=[("drop_pod", 160, "special/imperial/drop_pod", "Teleporta dos Mekboyz",
		"Os mekboyz teleportam uma turba de garotos para o ponto escolhido.", ["squad_boyz"])]),
	names=dict(hq="Forte da Turba", barracks="Kabana dos Garotos", generator="Gerador Ork", thermo="Gerador Grandão",
		armory="Oficina do Mek", stable="Garagem do Mek", arsenal="Torre da WAAAGH!", turret="Torre de Big Shoota",
		at_turret="Torre de Rokkit", fortress="Pilha de Sucata do Chefão", aerodrome="Pista de Pouso", listening_post="Posto de Vigia Ork",
		mine="Bombas-Esquilo"),
	tint=(0.95, 0.75, 0.45),
)

# ======================================================================= #
FACTIONS["eldar"] = dict(
	name="Eldar", group="Xenos", emblem="eldar.png", kit="eldar", mode="summon",
	history="Os Aeldari dos mundos-nave: uma raça antiga e moribunda que luta com graça e precisão. As estruturas chegam pela Teia, invocadas pelos Cantores dos Ossos.",
	bonuses=[("Portais da Teia", "As estruturas são invocadas: chegam quase prontas, sem precisar do construtor."),
		("Templos de Aspecto", "Esquadrões pequenos e especializados.")],
	ai=["Ulthwé", "Biel-Tan", "Saim-Hann", "Iyanden", "Alaitoc"],
	units=dict(
		bonesinger=U("Cantor dos Ossos", "units/w40k/eldar/guardian.xml", "eldar/r0c2.png", 260, A_LIGHT, 12.0,
			R("Pistola shuriken", 40, 900, ammo="rifle", snd="splinter", Pierce=8), desc="Canta as estruturas de osso-espectral através da Teia."),
		guardian=U("Guardião", "units/w40k/eldar/guardian.xml", "eldar/r0c0.png", 130, A_LIGHT, 12.5,
			R("Catapulta shuriken", 65, 800, ammo="rifle", snd="splinter", Pierce=11, Hack=2), M("Lâmina", 900, Hack=8)),
		guardian_heavy=U("Guardião com Plataforma", "units/w40k/eldar/guardian.xml", "eldar/r0c0.png", 160, A_LIGHT, 11.0,
			R("Canhão de luz", 85, 2600, ammo="pulse_heavy", snd="pulse", vs=AT, Pierce=50, Fire=10)),
		avenger=U("Vingador Implacável", "units/w40k/eldar/dire_avenger.xml", "eldar/r0c3.png", 200, A_MED, 12.5,
			R("Catapulta vingadora", 70, 750, ammo="rifle", snd="splinter", Pierce=13, Hack=3), M("Lâmina", 900, Hack=10)),
		banshee=U("Banshee Uivante", "units/w40k/eldar/banshee.xml", "eldar/r1c0.png", 190, A_MED, 14.5, None,
			M("Espada de energia", 650, Hack=34, Pierce=10)),
		scorpion=U("Escorpião Assaltante", "units/w40k/eldar/scorpion.xml", "eldar/r1c1.png", 250, A_MED, 12.0, None,
			M("Espada-serra escorpião", 800, Hack=40, Pierce=6)),
		fire_dragon=U("Dragão de Fogo", "units/w40k/eldar/fire_dragon.xml", "eldar/r1c2.png", 210, A_MED, 11.5,
			R("Arma de fusão", 35, 2500, ammo="pulse_heavy", snd="rail", vs=AT, Pierce=90, Fire=30)),
		reaper=U("Ceifador Sombrio", "units/w40k/eldar/reaper.xml", "eldar/r1c3.png", 210, A_MED, 10.5,
			R("Lançador ceifador", 110, 2200, ammo="cannon", snd="cannon", splash=(3, {"Crush": 15}), Pierce=30, Crush=20)),
		autarch=U("Autarca", "units/w40k/eldar/autarch.xml", "eldar/r2c0.png", 1800, A_MED, 13.0,
			R("Pistola de fusão", 40, 1500, ammo="pulse_heavy", snd="rail", vs=AT, Pierce=60), M("Espada de energia", 650, Hack=60, Pierce=15),
			desc="Herói: mestre de todos os Aspectos."),
		wraithlord=U("Senhor Espectral", "units/w40k/eldar/wraithlord.xml", "eldar/r3c1.png", 2600, A_WALKER, 8.0,
			R("Lança brilhante", 110, 3000, ammo="pulse_heavy", snd="pulse", vs=AT, Pierce=110, Fire=20),
			M("Punhos espectrais", 1600, rng=6, splash=(4, {"Crush": 30}), Crush=80), kind="walker"),
	),
	squads=dict(
		squad_guardians=S("Hoste de Guardiões", "Cidadãos-soldados com catapultas shuriken; a plataforma de arma pesada é a arma especial.",
			[("guardian", 7), ("guardian_heavy", 1)], 4, (200, 0), (30, 0), at="hq", profile="skirmisher"),
		squad_avengers=S("Vingadores Implacáveis", "Aspecto de Khaine guerreiro: tiro shuriken disciplinado.",
			[("avenger", 6)], 3, (260, 40), (55, 10), tier=1, profile="skirmisher"),
		squad_banshees=S("Banshees Uivantes", "Espadas de energia e o grito que paralisa.", [("banshee", 6)], 3, (280, 40), (55, 10), tier=1),
		squad_scorpions=S("Escorpiões Assaltantes", "Caçadores silenciosos de espada-serra.", [("scorpion", 6)], 3, (320, 60), (65, 15), tier=2),
		squad_dragons=S("Dragões de Fogo", "Armas de fusão: derretem blindados de perto.", [("fire_dragon", 5)], 3, (320, 120), (70, 30), tier=2),
		squad_reapers=S("Ceifadores Sombrios", "Lançadores de mísseis de longo alcance.", [("reaper", 5)], 3, (340, 140), (75, 35), tier=3,
			profile="defense"),
	),
	vehicles=dict(wraithlord=V("wraithlord", (420, 280), tier=3, pop=7)),
	heroes=dict(autarch=dict(cost=(320, 80), at="hq", tier=1)),
	relic=dict(),
	builder="bonesinger",
	powers=dict(barracks=[("tunnel", 150, "special/dow/webway_exit", "Portal da Teia",
		"Um portal da Teia se abre no ponto escolhido e dele sai uma hoste.", ["squad_guardians", "squad_avengers", "squad_banshees"])],
		arsenal=[("orbital_saturation", 240, "special/orbital_saturation", "Tempestade Eldritch",
		"Os videntes conjuram uma tempestade de raios sobre a área escolhida.", None)]),
	names=dict(hq="Portal da Teia", barracks="Santuário de Aspecto", generator="Cristal de Energia", thermo="Pedra-Espírito Ancestral",
		armory="Templo do Vidente", stable="Portal de Apoio", arsenal="Templo de Khaine", turret="Torre de Catapulta Shuriken",
		at_turret="Torre de Lança Brilhante", fortress="Coração do Mundo-Nave", aerodrome="Portal Aéreo", listening_post="Posto de Vigília Eldar",
		mine="Minas Ilusórias"),
	models=dict(arsenal="range", fortress="storehouse", thermo="field", aerodrome="outpost"),
	tint=None,
	# Prédios claros: os painéis pretos do kit viram osso-espectral (wraithbone,
	# marfim acinzentado); os detalhes azuis ficam e ganham brilho (gen_dow.py,
	# lighten_image).
	lighten=dict(base=(236, 236, 230), lift=0.74, gain=0.7),
)

# ======================================================================= #
FACTIONS["dark_eldar"] = dict(
	name="Eldar Sombrios", group="Xenos", emblem="drukhari.png", kit="dark_eldar", mode="summon",
	history="Os Drukhari de Commorragh: piratas rápidos e cruéis, armas de estilhaços envenenados. Os seus portais trazem as estruturas da Cidade Sombria.",
	bonuses=[("Ataque Relâmpago", "Os esquadrões mais rápidos da galáxia."),
		("Portais da Cidade Sombria", "Estruturas invocadas: chegam quase prontas.")],
	ai=["Cabala do Coração Negro", "Culto da Lâmina Maldita", "Cabala da Última Lâmina", "Coven do Prazer Profano"],
	units=dict(
		slave=U("Escravo Construtor", "units/w40k/dark_eldar/kabalite.xml", "drukhari/r2c3.png", 200, A_LIGHT, 12.0,
			R("Pistola de estilhaços", 40, 1000, ammo="rifle", snd="splinter", Pierce=8), desc="Abre os portais por onde chegam as estruturas."),
		kabalite=U("Guerreiro Kabalita", "units/w40k/dark_eldar/kabalite.xml", "drukhari/r0c0.png", 120, A_LIGHT, 12.0,
			R("Fuzil de estilhaços", 65, 900, ammo="rifle", snd="splinter", Pierce=9, Poison=3), M("Lâmina", 900, Hack=8)),
		trueborn=U("Nato Verdadeiro", "units/w40k/dark_eldar/kabalite.xml", "drukhari/r0c1.png", 150, A_LIGHT, 12.0,
			R("Lança escura", 90, 2800, ammo="pulse_heavy", snd="rail", vs=AT, Pierce=70, Fire=10)),
		wych=U("Bruxa", "units/w40k/dark_eldar/wych.xml", "drukhari/r0c2.png", 140, A_LIGHT, 14.0, None, M("Lâmina hekatarii", 600, Hack=20, Pierce=4)),
		incubus=U("Íncubo", "units/w40k/dark_eldar/incubus.xml", "drukhari/r1c0.png", 340, A_MED, 11.5, None, M("Klaive", 1000, Hack=60, Pierce=10)),
		archon=U("Arconte", "units/w40k/dark_eldar/archon.xml", "drukhari/r0c3.png", 1600, A_MED, 12.5,
			R("Pistola de explosão", 40, 1600, ammo="pulse_heavy", snd="rail", vs=AT, Pierce=60), M("Klaive", 700, Hack=80, Pierce=15),
			desc="Herói: senhor de uma Cabala."),
		raider=U("Barca de Ataque", "units/w40k/dark_eldar/chaos_carriage.xml", "drukhari/r3c2.png", 1700, A_WALKER, 13.0,
			R("Lança escura", 90, 2500, ammo="pulse_heavy", snd="rail", vs=AT, Pierce=60, Fire=10), kind="vehicle"),
	),
	squads=dict(
		squad_kabalites=S("Guerreiros da Cabala", "Fuzis de estilhaços envenenados; a lança escura é a arma especial.",
			[("kabalite", 7), ("trueborn", 1)], 4, (180, 0), (25, 0), at="hq", profile="skirmisher"),
		squad_wyches=S("Culto das Bruxas", "Gladiadoras das arenas: as mais rápidas no corpo a corpo.", [("wych", 8)], 4, (240, 30), (35, 5), tier=1),
		squad_incubi=S("Templo dos Íncubos", "Mercenários de klaive: partem armaduras.", [("incubus", 5)], 3, (380, 140), (95, 35), tier=2),
	),
	vehicles=dict(raider=V("raider", (300, 200), tier=2, pop=5)),
	heroes=dict(archon=dict(cost=(320, 80), at="hq", tier=1)),
	relic=dict(),
	builder="slave",
	powers=dict(arsenal=[("orbital_saturation", 220, "special/orbital_saturation", "Chuva de Estilhaços",
		"Caças de Commorragh despejam estilhaços envenenados sobre a área escolhida.", None)],
		barracks=[("tunnel", 150, "special/dow/webway_exit", "Portal da Cidade Sombria",
		"Um portal se abre no ponto escolhido e dele salta um esquadrão.", ["squad_kabalites", "squad_wyches"])]),
	names=dict(hq="Fortaleza da Cabala", barracks="Salão dos Guerreiros", generator="Gerador de Almas", thermo="Prisma de Almas",
		armory="Laboratório do Hemónculo", stable="Doca de Barcas", arsenal="Torre do Arconte", turret="Torre de Estilhaços",
		at_turret="Torre de Lança Escura", fortress="Fortaleza de Commorragh", aerodrome="Doca Aérea", listening_post="Posto de Vigília",
		mine="Minas de Espinhos"),
	tint=None,
)

# ======================================================================= #
FACTIONS["chaos"] = dict(
	name="Caos", group="Caos", emblem="chaos.png", kit="chaos", mode="summon",
	history="Traidores do Imperador e servos dos Deuses Sombrios: fuzileiros corrompidos, cultistas e demônios. Os templos do Caos se erguem da Disformidade.",
	bonuses=[("Pactos Sombrios", "Estruturas invocadas da Disformidade."),
		("Hordas e Traidores", "Cultistas baratos ao lado de fuzileiros do Caos e demônios.")],
	ai=["Legião Negra", "World Eaters", "Death Guard", "Thousand Sons", "Emperor's Children", "Night Lords"],
	units=dict(
		heretic=U("Herege", "units/w40k/chaos/cultist.xml", "chaos/r0c0.png", 160, A_GUARD, 9.5,
			R("Pistola laser", 40, 1000, Pierce=6), desc="Escravo que abre as fendas por onde as estruturas chegam."),
		cultist=U("Cultista", "units/w40k/chaos/cultist.xml", "chaos/r0c0.png", 100, A_GUARD, 10.0,
			R("Fuzil laser", 60, 1300, Pierce=8), M("Faca", 900, Hack=8)),
		chaos_marine=U("Fuzileiro do Caos", "units/w40k/chaos/chaos_marine.xml", "chaos/r0c1.png", 420, A_MARINE, 10.5,
			R("Bolter", 70, 800, ammo="bolt", snd="bolt", Pierce=20, Crush=5), M("Coronhada", 1000, Hack=18, Crush=8)),
		havoc=U("Havoc", "units/w40k/chaos/chaos_marine.xml", "chaos/r0c2.png", 430, A_MARINE, 9.5,
			R("Lança-mísseis", 95, 3200, ammo="rocket", snd="cannon", splash=(4, {"Crush": 15}), vs=AT, minr=6, Pierce=45, Crush=30)),
		berserker=U("Berserker de Khorne", "units/w40k/chaos/berserker.xml", "khorne/r0c1.png", 480, A_MARINE, 13.5, None,
			M("Machado-serra", 900, Hack=55, Pierce=8)),
		chaos_terminator=U("Exterminador do Caos", "units/w40k/chaos/chaos_terminator.xml", "chaos/r1c2.png", 980, A_TERM, 8.5,
			R("Bolter combinado", 75, 500, ammo="bolt", snd="bolt", Pierce=30, Crush=10), M("Garra relâmpago", 1300, Hack=60, Crush=20)),
		lord=U("Senhor do Caos", "units/w40k/chaos/chaos_terminator.xml", "chaos/r1c1.png", 2000, A_TERM, 9.5,
			R("Bolter combinado", 75, 450, ammo="bolt", snd="bolt", Pierce=30, Crush=10), M("Espada demoníaca", 1100, Hack=90, Crush=20),
			desc="Herói: campeão dos Deuses Sombrios."),
		helbrute=U("Brutamontes Infernal", "units/w40k/chaos/helbrute.xml", "chaos/r3c0.png", 2100, A_WALKER, 8.0,
			R("Multimelta", 45, 2200, ammo="pulse_heavy", snd="rail", vs=AT, Pierce=80), M("Punho", 1700, rng=6, splash=(4, {"Crush": 30}), Crush=70),
			kind="walker"),
		defiler=U("Profanador", "units/w40k/chaos/defiler.xml", "chaos/r3c3.png", 2600, A_HEAVY, 7.5,
			R("Canhão de batalha", 100, 4200, ammo="cannon", snd="cannon", splash=(6, {"Crush": 35}), vs=AT, minr=10, Pierce=40, Crush=80),
			M("Garras", 1600, rng=7, Hack=60, Crush=40), kind="walker"),
		daemon_prince=U("Príncipe-Demônio", "units/w40k/chaos/daemon_prince.xml", "chaos/r1c3.png", 6000, (22, 24, 10), 9.5, None,
			M("Garras demoníacas", 1500, rng=6, splash=(4, {"Crush": 30}), vs=AT, Hack=90, Crush=60), kind="walker",
			desc="O campeão ascendido: a unidade suprema do Caos."),
	),
	squads=dict(
		squad_cultists=S("Bando de Cultistas", "Fanáticos baratos com fuzis laser roubados. Cresce até dez.",
			[("cultist", 9)], 5, (150, 0), (16, 0), at="hq", profile="skirmisher"),
		squad_marines=S("Fuzileiros do Caos", "Traidores de dez mil anos; o Havoc leva o lança-mísseis.",
			[("chaos_marine", 6), ("havoc", 2)], 4, (320, 0), (65, 0), tier=1),
		squad_berserkers=S("Berserkers de Khorne", "Sangue para o Deus do Sangue!", [("berserker", 6)], 3, (380, 100), (90, 20), tier=2),
		squad_terminators=S("Exterminadores do Caos", "Veteranos da Longa Guerra.", [("chaos_terminator", 5)], 3, (620, 300), (190, 80), tier=3,
			profile="defense", time=40),
	),
	vehicles=dict(helbrute=V("helbrute", (320, 220), tier=2, pop=5), defiler=V("defiler", (440, 340), tier=3, pop=7)),
	heroes=dict(lord=dict(cost=(300, 60), at="hq", tier=1)),
	relic=dict(daemon_prince=V("daemon_prince", (900, 650), at="fortress", tier=3, pop=12, time=90)),
	builder="heretic",
	powers=dict(arsenal=[("orbital_saturation", 240, "special/orbital_saturation", "Tempestade Disforme",
		"A Disformidade transborda e raios profanos caem sobre a área escolhida.", None)],
		barracks=[("tunnel", 160, "special/dow/warp_rift", "Fenda Disforme",
		"Uma fenda se abre no ponto escolhido e dela sai um bando.", ["squad_cultists", "squad_marines"])]),
	names=dict(hq="Templo do Caos", barracks="Templo Profano", generator="Gerador Profano", thermo="Gerador Disforme",
		armory="Armaria do Caos", stable="Forja de Máquinas", arsenal="Altar da Disformidade", turret="Torre de Bólter Profano",
		at_turret="Torre de Mísseis Profanos", fortress="Monumento da Ruína", aerodrome="Portal da Disformidade", listening_post="Posto Profano",
		mine="Minas Profanas"),
	models=dict(fortress="monument", aerodrome="warp_gate", turret="sentry_tower"),
	tint=None,
)

# ======================================================================= #
FACTIONS["necron"] = dict(
	name="Necrons", group="Xenos", emblem="necrons.png", kit="necron", mode="build",
	history="Legiões de metal vivo que despertam dos túmulos para reclamar a galáxia. As suas estruturas crescem sozinhas da rocha, sem pressa; o construtor só as apressa.",
	bonuses=[("Metal Vivo", "As unidades se reparam sozinhas."),
		("Túmulos que Despertam", "As estruturas se erguem sozinhas (devagar, mas sem construtor).")],
	ai=["Dinastia Sautekh", "Dinastia Szarekhan", "Dinastia Mephrit", "Dinastia Nihilakh", "Dinastia Novokh"],
	units=dict(
		scarab=U("Construtor Canóptico", "units/w40k/necron/warrior.xml", "necrons/r2c0.png", 300, A_NECRON, 9.0,
			R("Esfolador gauss", 50, 1300, ammo="gauss", snd="gauss", Pierce=8), regen=1.0, desc="Desperta as estruturas da rocha."),
		warrior=U("Guerreiro Necron", "units/w40k/necron/warrior.xml", "necrons/r0c0.png", 260, A_NECRON, 8.5,
			R("Esfolador gauss", 70, 1200, ammo="gauss", snd="gauss", Pierce=14, Hack=4), M("Coronhada", 1000, Hack=14), regen=0.8),
		immortal=U("Imortal", "units/w40k/necron/immortal.xml", "necrons/r0c1.png", 380, (8, 14, 6), 8.5,
			R("Desintegrador gauss", 80, 1300, ammo="gauss", snd="gauss", vs=("Vehicle", 1.6), Pierce=24, Hack=8), M("Coronhada", 1000, Hack=16), regen=1.0),
		flayed=U("Esfolado", "units/w40k/necron/flayed.xml", "necrons/r0c3.png", 230, A_NECRON, 12.0, None,
			M("Garras esfoladoras", 700, Hack=22, Pierce=4), regen=0.8),
		lord=U("Senhor Necron", "units/w40k/necron/lord.xml", "necrons/r1c3.png", 1900, (10, 16, 8), 8.5,
			R("Cajado de luz", 80, 900, ammo="gauss", snd="gauss", splash=(3, {"Fire": 8}), Pierce=26, Fire=8),
			M("Gadanha de guerra", 1300, rng=5.5, splash=(3, {"Hack": 30}), Hack=80, Pierce=20), regen=3.0, desc="Herói: nobre de uma dinastia."),
		skorpekh=U("Destruidor Skorpekh", "units/w40k/necron/skorpekh.xml", "necrons/r2c3.png", 650, (10, 12, 8), 11.0, None,
			M("Lâminas hiperfásicas", 1100, rng=5.0, splash=(2.5, {"Hack": 20}), Hack=55, Pierce=12), regen=1.0,
			desc="Destruidor sobre pernas de aranha: lâminas hiperfásicas no lugar das mãos."),
		tomb_spyder=U("Aranha Canóptica", "units/w40k/necron/tomb_spyder.xml", "necrons/r2c2.png", 1700, A_WALKER, 9.0,
			R("Projetor de partículas", 70, 900, ammo="gauss", snd="gauss", splash=(3, {"Fire": 8}), Pierce=20, Fire=12),
			M("Pisotear", 1800, rng=6, Crush=70), kind="vehicle", regen=2.0),
		monolith=U("Monólito", "units/w40k/necron/monolith.xml", "necrons/r3c3.png", 4500, A_TANK, 5.0,
			R("Raio mortal", 100, 3000, ammo="gauss", snd="gauss", splash=(6, {"Fire": 35}), vs=AT, Pierce=40, Fire=40), kind="vehicle", regen=4.0,
			desc="Fortaleza voadora com o raio mortal."),
	),
	squads=dict(
		squad_warriors=S("Falange de Guerreiros", "Esfoladores gauss e corpos que se reconstroem. Cresce até dez.",
			[("warrior", 10)], 5, (240, 0), (35, 0), at="hq", profile="defense"),
		squad_flayed=S("Esfolados", "Necrons enlouquecidos pela maldição da carne.", [("flayed", 6)], 3, (260, 60), (55, 10), tier=1),
		squad_skorpekh=S("Destruidores Skorpekh", "Destruidores que vivem para matar: corpo a corpo rápido e devastador.",
			[("skorpekh", 3)], 2, (320, 120), (120, 45), tier=2, profile="assault"),
		squad_immortals=S("Imortais", "Guarda de elite com desintegradores gauss.", [("immortal", 6)], 3, (360, 160), (85, 35), tier=2, profile="defense"),
	),
	vehicles=dict(tomb_spyder=V("tomb_spyder", (300, 200), tier=2, pop=5)),
	heroes=dict(lord=dict(cost=(320, 80), at="hq", tier=1)),
	relic=dict(monolith=V("monolith", (900, 700), at="fortress", tier=3, pop=12, time=90)),
	builder="scarab",
	autobuild=0.45,
	powers=dict(barracks=[("tunnel", 120, "special/necron/tomb_exit", "Despertar das Tumbas",
		"Uma tumba se abre no ponto escolhido e dela emerge uma falange.", ["squad_warriors", "squad_immortals"])],
		arsenal=[("orbital_saturation", 240, "special/orbital_saturation", "Tempestade Celestial",
		"Naves tumulares em órbita disparam uma salva de raios sobre a área escolhida.", None)]),
	names=dict(hq="Núcleo Necron", barracks="Câmara de Despertar", generator="Gerador Plasmático", thermo="Reator de Singularidade",
		armory="Forja do Criptek", stable="Câmara Canóptica", arsenal="Obelisco da Dinastia", turret="Pilone Gauss",
		at_turret="Pilone de Lança", fortress="Monólito Sepulcral", aerodrome="Portal Celestial", listening_post="Obelisco Vigia",
		mine="Escaravelhos Ocultos"),
	models=dict(fortress="arsenal", thermo="field"),
	tint=None,
)

# ======================================================================= #
FACTIONS["tau"] = dict(
	name="Império Tau", group="Xenos", emblem="tau.png", kit="tau", mode="build",
	history="Pelo Bem Maior: armas de pulso de longo alcance, drones e trajes de batalha. Auxiliares Kroot e Vespid lutam ao lado da Casta do Fogo.",
	bonuses=[("Pelo Bem Maior", "O melhor alcance da galáxia."),
		("Auxiliares", "Kroot e Vespid completam o exército.")],
	ai=["Seita de Vior'la", "Seita de T'au", "Seita de Sa'cea", "Enclave de Farsight", "Seita de Dal'yth"],
	units=dict(
		drone=U("Drone Construtor", "units/w40k/tau/drone.xml", "tau/r1c3.png", 200, A_LIGHT, 13.0,
			R("Carabina de pulso", 50, 900, ammo="pulse", snd="pulse", Pierce=8), desc="Ergue e repara as estruturas da Casta da Terra."),
		fire_warrior=U("Guerreiro do Fogo", "units/w40k/tau/fire_warrior.xml", "tau/r0c0.png", 140, A_LIGHT, 10.0,
			R("Fuzil de pulso", 85, 1100, ammo="pulse", snd="pulse", Pierce=16), M("Coronhada", 1000, Hack=6)),
		pathfinder=U("Desbravador", "units/w40k/tau/pathfinder.xml", "tau/r0c2.png", 130, A_LIGHT, 10.5,
			R("Fuzil de trilho", 120, 3500, ammo="pulse_heavy", snd="rail", vs=("Vehicle", 2.0), prep=600, Pierce=70)),
		kroot=U("Caçador Kroot", "units/w40k/tau/kroot.xml", "tau/r0c3.png", 180, A_LIGHT, 12.5,
			R("Fuzil kroot", 60, 1200, ammo="rifle", snd="rifle", Pierce=12), M("Lâminas do fuzil", 850, Hack=18)),
		vespid=U("Vespid Stingwing", "units/w40k/tau/vespid.xml", "tau/r1c0.png", 160, A_LIGHT, 13.5,
			R("Blaster de nêutrons", 55, 1000, ammo="pulse", snd="pulse", Pierce=18, Crush=4), M("Garras", 800, Hack=9)),
		breacher=U("Rompedor Blindado", "units/w40k/tau/breacher.xml", "tau/r0c1.png", 320, A_MED, 9.0,
			R("Rifle de pulso pesado", 60, 900, ammo="pulse", snd="pulse", Pierce=22), M("Coronhada", 1000, Hack=12)),
		commander=U("Shas'el", "units/w40k/tau/commander.xml", "tau/r2c1.png", 1500, A_MED, 10.5,
			R("Fuzil de pulso", 85, 600, ammo="pulse", snd="pulse", Pierce=24), M("Coronhada", 1000, Hack=14), desc="Herói: oficial veterano da Casta do Fogo."),
		crisis=U("Traje Crisis XV8", "units/w40k/tau/crisis.xml", "tau/r2c1.png", 1300, A_WALKER, 10.0,
			R("Canhão de rajada", 75, 250, ammo="pulse", snd="pulse", Pierce=12), kind="walker"),
		battlesuit=U("Traje Broadside", "units/w40k/tau/battlesuit.xml", "tau/r2c2.png", 2400, A_HEAVY, 8.0,
			R("Canhão de trilho pesado", 120, 4500, ammo="pulse_heavy", snd="rail", vs=AT, minr=8, Pierce=120, Crush=60), kind="walker"),
		shaso=U("Shas'O", "units/w40k/tau/shaso.xml", "tau/r2c3.png", 6500, (24, 32, 12), 8.5,
			R("Canhões de rajada", 80, 180, ammo="pulse", snd="pulse", vs=("Vehicle", 1.5), Pierce=16, Fire=4), kind="walker",
			desc="O comandante supremo em traje pesado: a unidade suprema dos Tau."),
	),
	squads=dict(
		squad_fire=S("Equipe de Fogo", "Guerreiros do Fogo com fuzis de pulso. Cresce até oito; o desbravador leva o fuzil de trilho.",
			[("fire_warrior", 7), ("pathfinder", 1)], 4, (220, 0), (35, 0), at="hq", profile="skirmisher"),
		squad_kroot=S("Bando Kroot", "Mercenários rápidos: fuzis kroot e lâminas para o corpo a corpo.", [("kroot", 10)], 5, (200, 0), (22, 0), tier=1),
		squad_vespid=S("Vespid Stingwing", "Auxiliares alados com blasters de nêutrons.", [("vespid", 6)], 3, (260, 60), (55, 12), tier=2),
		squad_breachers=S("Rompedores Blindados", "Infantaria pesada de abordagem.", [("breacher", 6)], 3, (320, 120), (70, 25), tier=2,
			profile="defense"),
	),
	vehicles=dict(crisis=V("crisis", (300, 180), tier=2, pop=5), battlesuit=V("battlesuit", (440, 320), tier=3, pop=7)),
	heroes=dict(commander=dict(cost=(300, 60), at="hq", tier=1)),
	relic=dict(shaso=V("shaso", (900, 650), at="fortress", tier=3, pop=12, time=90)),
	builder="drone",
	powers=dict(arsenal=[("orbital_laser", 240, "special/orbital_laser", "Golpe Mont'ka",
		"Uma nave da Casta do Ar dispara contra o ponto escolhido.", None)],
		barracks=[("drop_pod", 150, "special/imperial/drop_pod", "Desembarque da Manta",
		"Uma cápsula da Manta pousa no ponto escolhido com uma equipe.", ["squad_fire", "squad_kroot"])]),
	names=dict(hq="Centro de Comando Tau", barracks="Quartel da Casta do Fogo", generator="Gerador de Plasma", thermo="Gerador de Fusão",
		armory="Laboratório da Casta da Terra", stable="Fábrica de Trajes", arsenal="Centro de Comunicações", turret="Torre de Pulso",
		at_turret="Torre de Trilho", fortress="Torre do Bem Maior", aerodrome="Plataforma Aérea", listening_post="Relé de Vigia",
		mine="Minas de Fótons"),
	models=dict(thermo="field", fortress="arsenal"),
	tint=None,
)

ORDER = ["imperial", "marines", "orks", "eldar", "dark_eldar", "chaos", "necron", "tau"]

# Funções das estruturas (papel -> modelo padrão do kit e regras).
ROLES = ["hq", "barracks", "generator", "thermo", "armory", "stable", "arsenal", "turret", "at_turret", "fortress"]
ROLE_MODEL = dict(hq="civil_centre", barracks="barracks", generator="field", thermo="reactor", armory="forge", stable="stable",
	arsenal="arsenal", turret="sentry_tower", at_turret="at_position", fortress="fortress", aerodrome="range",
	listening_post="comms_centre", outpost="outpost")

EXTRA_FILES = [
	"audio/attack/weapon/w40k/",
	"audio/music/w40k/",
	"art/actors/particle/air_burst_fire.xml", "art/actors/particle/air_burst_smoke.xml", "art/actors/particle/air_burst_debris.xml",
	"art/actors/particle/exp_big.xml", "art/actors/particle/explosion_fire_core.xml", "art/actors/particle/explosion_dustA.xml",
	"art/actors/particle/explosion_dustB.xml", "art/actors/particle/muzzleflash_1.xml", "art/actors/particle/pulse_bolt_glow.xml",
	"art/actors/props/units/weapons/ammo/pulse_bolt.xml", "art/actors/props/units/weapons/frag_grenade.xml",
	"art/actors/units/w40k/fx/drop_pod.xml", "art/actors/units/w40k/fx/grenade_blast.xml",
]


def unit_actors():
	for f in FACTIONS.values():
		for u in f["units"].values():
			yield u["model"]


def art_dependencies():
	for model in unit_actors():
		yield "art/actors/" + model, "actor"
	for snd in SND.values():
		yield "audio/" + snd, "sound"
	for proj, impact, _, _ in PROJ.values():
		yield "art/actors/" + proj, "actor"
		yield "art/actors/" + impact, "actor"


def portrait_files():
	return []
