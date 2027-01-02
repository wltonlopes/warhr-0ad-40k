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
	# Feixes de laser (tools/dow/laser_fx.py): vermelho, azul (pulso Tau) e verde (gauss).
	"las": (AMMO + "las_bolt.xml", AMMO + "las_impact.xml", 300, 1.6),
	"las_heavy": (AMMO + "las_bolt_heavy.xml", AMMO + "las_impact.xml", 340, 1.0),
	"pulse": (AMMO + "pulse_bolt.xml", AMMO + "pulse_impact.xml", 320, 1.4),
	"pulse_heavy": (AMMO + "pulse_bolt_heavy.xml", AMMO + "pulse_impact.xml", 360, 1.0),
	"gauss": (AMMO + "gauss_bolt.xml", AMMO + "gauss_impact.xml", 300, 1.4),
	"gauss_heavy": (AMMO + "gauss_bolt_heavy.xml", AMMO + "gauss_impact.xml", 320, 1.0),
	"bolt": (AMMO + "tracer_heavy.xml", AMMO + "bullet_impact.xml", 260, 1.6),
	"rifle": (AMMO + "tracer_rifle.xml", AMMO + "bullet_impact.xml", 260, 2.4),
	"heavy": (AMMO + "tracer_heavy.xml", AMMO + "heavy_impact.xml", 280, 2.2),
	"cannon": (AMMO + "tracer_cannon.xml", AMMO + "cannon_impact.xml", 220, 1.2),
	"flame": (AMMO + "tracer_cannon.xml", AMMO + "bullet_impact.xml", 60, 3.0),
	"rocket": (AMMO + "sam_interceptor.xml", AMMO + "cannon_impact.xml", 120, 1.0),
	# Bola de fogo roxa e dourada da Warp Beast (do Bio-Dragão do mars_wars).
	"dragon": (AMMO + "dragon_fireball.xml", "props/units/explosions/dragon_fire_impact.xml", 30, 1.0),
}
SND = {
	"lasgun": "attack/weapon/w40k/lasgun.xml",
	"pulse": "attack/weapon/w40k/pulse.xml",
	"rail": "attack/weapon/w40k/railgun.xml",
	"gauss": "attack/weapon/w40k/gauss.xml",
	"heat_ray": "attack/weapon/w40k/heat_ray.xml",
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
# Crânio servidor e drone de combate: máquinas voadoras que andam com a infantaria
# (gen_dow: sem captura; reforço de preço normal, não é arma especial).
DRONE = "-Human -Organic Mechanical Drone"
DEMO = ("Structure", 2.5)            # armas de demolição


def U(name, model, portrait, hp, armor, speed, rng=None, mel=None, kind="infantry", desc="", classes="", regen=0, vision=80, scale=None,
		charge=None, heal=None, jet=None):
	"""Unidade (soldado de esquadrão, veículo, herói ou construtor).
	kind: infantry, cavalry (montado), walker (andador), vehicle (tanque) ou hover (aeronave baixa).
	charge: (intervalo em ms, distância mínima): atira correndo até o corpo a
	corpo, sem parar (simulation/components/ChargeFire.js; rng é essa arma).
	heal: (alcance, vida, intervalo em ms): cura os aliados orgânicos em volta.
	jet: voo curto (JetPack.js), J(...)."""
	return dict(name=name, model=model, portrait=portrait, hp=hp, armor=armor, speed=speed, ranged=rng, melee=mel, kind=kind,
		desc=desc, classes=classes, regen=regen, vision=vision, charge=charge, heal=heal, jet=jet)


def J(preset, style, nozzle, glide=None):
	"""Voo curto (simulation/components/JetPack.js; tools/dow/flight_fx.py).
	preset: pack (mochila de salto: desce para o corpo a corpo), pistols
	(mochila de salto, atira voando), wings (asas), warp (saltos curtos do
	gerador da Disformidade), suit (propulsores do Traje Crisis).
	style: animações no ar (gen_biped_anims.py: biped/jet/<style>.xml).
	nozzle: (altura, distância atrás do centro, meia largura) dos bocais ou
	das asas, em metros, na malha parada.
	glide: (Walk, Run), só criatura com esqueleto próprio: voa com o walk.dae
	dela nessas velocidades. O motor multiplica a velocidade da animação pela da
	unidade: 100 / (m/s em voo) toca no ritmo em que foi feita. Só inteiros: com decimal o
	jogo recusa o actor ("string pointer is null" ao criar a unidade)."""
	return dict(preset=preset, style=style, nozzle=nozzle, glide=glide)


def S(name, desc, members, start, cost, reinforce, at="barracks", tier=1, time=25, profile="assault", leader=None, hq_only=False, spacing=None):
	"""Esquadrão: members = [(unidade, máximo)]; o líder é o primeiro soldado
	(ou leader). start = soldados ao nascer (contando o líder).
	cost = (requisição, energia) do esquadrão inicial; reinforce = custo de
	cada reforço (as vagas de arma especial custam o dobro).
	at="hq" também põe o esquadrão na caserna, salvo hq_only=True."""
	return dict(name=name, desc=desc, members=members, start=start, cost=cost, reinforce=reinforce, at=at, tier=tier,
		time=time, profile=profile, leader=leader or members[0][0], hq_only=hq_only, spacing=spacing)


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
	"units/w40k/tau/pathfinder.xml", "units/w40k/tau/crisis.xml",
	"units/w40k/orks/boy.xml", "units/w40k/orks/shoota.xml", "units/w40k/orks/burna.xml", "units/w40k/orks/grot.xml",
	"units/w40k/orks/ork_nob.xml", "units/w40k/orks/nob.xml", "units/w40k/orks/warboss.xml",
	"units/w40k/orks/mad_doc.xml", "units/w40k/orks/killa_kan.xml",
	"units/w40k/eldar/guardian.xml", "units/w40k/eldar/dire_avenger.xml", "units/w40k/eldar/banshee.xml", "units/w40k/eldar/scorpion.xml",
	"units/w40k/eldar/fire_dragon.xml", "units/w40k/eldar/reaper.xml", "units/w40k/eldar/autarch.xml", "units/w40k/eldar/wraithlord.xml",
	"units/w40k/chaos/daemon.xml", "units/w40k/chaos/daemon_prince.xml", "units/w40k/chaos/defiler.xml",
	"units/w40k/chaos/havoc.xml", "units/w40k/chaos/possessed.xml", "units/w40k/chaos/horror.xml", "units/w40k/chaos/obliterator.xml",
	"units/w40k/chaos/lord.xml", "units/w40k/chaos/sorcerer.xml", "units/w40k/eldar/swooping_hawk.xml", "units/w40k/eldar/warp_spider.xml",
	"units/w40k/dark_eldar/slave.xml", "units/w40k/dark_eldar/kabalite.xml", "units/w40k/dark_eldar/wych.xml",
	"units/w40k/dark_eldar/archon.xml", "units/w40k/dark_eldar/haemonculus.xml", "units/w40k/dark_eldar/scourge.xml",
	# Lote 6: comissário, tecnossacerdote, cultista, fuzileiro do Caos, guerreiro,
	# senhor e senhor supremo Necron, destruidor Skorpekh.
	"units/w40k/imperial/commissar.xml", "units/w40k/imperial/techpriest.xml",
	"units/w40k/chaos/cultist.xml", "units/w40k/chaos/chaos_marine.xml",
	"units/w40k/necron/warrior.xml", "units/w40k/necron/lord.xml", "units/w40k/necron/overlord.xml", "units/w40k/necron/skorpekh.xml",
}

A_GUARD, A_LIGHT, A_MED = (2, 3, 1), (3, 4, 2), (6, 8, 4)
# Orks: muitos e frágeis (vencem pela quantidade, não pela qualidade).
A_ORK = (2, 2, 1)
A_MARINE, A_TERM, A_NECRON = (12, 14, 8), (20, 22, 14), (6, 8, 5)
A_WALKER, A_HEAVY, A_TANK = (18, 20, 8), (24, 26, 12), (30, 30, 14)

P40 = "w40k/"   # retratos pintados (40k_wars) em session/portraits/w40k/

FACTIONS = {}

# ======================================================================= #
FACTIONS["imperial"] = dict(
	name="Guarda Imperial", group="Imperium", emblem="imperial.png", kit="imperial", mode="build",
	extra_builds=["trench"],  # trincheira (pesquisa ig_trenches)
	history="O Astra Militarum: bilhões de soldados, regimentos de mundos inteiros e blindados aos milhares. Cádia e Krieg mandam os seus melhores para a linha.",
	bonuses=[("Pelotões Numerosos", "Esquadrões baratos que crescem até dez guardas."),
		("A Frota Imperial", "Bombardeio Orbital, caças e bombardeiros; os reforços descem da Valkyrie do Lord General."),
		("Padrões STC", "Cada obra recebe do espaço um contêiner STC com o núcleo de dados; os Tecnossacerdotes a erguem a partir dele.")],
	ai=["Regimento de Cádia", "Death Korps de Krieg", "Catachan", "Valhalla", "Mordian", "Tallarn"],
	units=dict(
		engineer=U("Tecnossacerdote", "units/w40k/imperial/techpriest.xml", "astra_inf/enginseer.png", 240, A_MED, 9.0,
			R("Pistola", 40, 1000, Pierce=6), desc="Sacerdote do Deus-Máquina: ergue as obras da Guarda a partir dos contêineres STC que descem do espaço, e repara os veículos."),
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
		kasrkin=U("Kasrkin", "units/w40k/imperial/kasrkin.xml", "units/imperial/imperial_kasrkin_t.png", 320, A_MED, 10.0,
			R("Fuzil infernal", 70, 1100, ammo="las_heavy", snd="lasgun", Pierce=16), M("Baioneta", 1000, Hack=10),
			desc="Tropa de elite de Cádia: carapaça completa e fuzil infernal."),
		commissar=U("Comissário", "units/w40k/imperial/commissar.xml", "astra_inf/r2c0.png", 900, A_MED, 10.0,
			R("Pistola bolter", 45, 900, ammo="bolt", snd="bolt", Pierce=18), M("Espada-serra", 900, Hack=40, Pierce=8),
			desc="Herói: mantém a disciplina dos pelotões à sua volta."),
		# Lord General: herói de comando; com o Operador Vox (Sistemas Vox, no QG)
		# chama a Valkyrie com reforços de paraquedas (tools/dow/mechanics.py).
		lord_general=U("Lord General", "units/imperial/lord_general.xml", "astra_inf/r1c2.png", 1300, A_MED, 9.5,
			R("Pistola de plasma", 50, 1100, ammo="las_heavy", snd="lasgun", Pierce=26, Fire=8), M("Espada de energia", 900, Hack=50, Pierce=12),
			desc="Herói de comando: inspira os pelotões em volta. Com o Operador Vox (pesquisa Sistemas Vox) chama uma Valkyrie que solta um esquadrão de paraquedas onde ele mandar."),
		# Inquisitora (modelo do usuário, inquisitor.glb; armas de sci_fi_weapons_set.glb).
		inquisitor=U("Inquisitora", "units/imperial/inquisitor.xml", "units/imperial/imperial_inquisitor.png", 1100, A_MED, 10.5,
			R("Pistola bolter", 50, 900, ammo="bolt", snd="bolt", Pierce=22, Fire=6), M("Espada energizada", 850, Hack=46, Pierce=12),
			desc="Heroína do Ordo Hereticus: caça hereges e xenos. Revela infiltrados de longe, quebra a moral e a armadura dos condenados e chama o fogo purificador."),
		# Sentinela (modelo Tripo do usuário, GUARDA_VEICULOS.glb): andar mecânico
		# pesado, por cinemática inversa (tools/fps/rig/rig_creature.py).
		sentinel=U("Sentinela", "units/imperial/sentinel_walker.xml", "units/imperial/imperial_sentinel_walker.png", 1100, A_WALKER, 9.0,
			R("Multilaser", 75, 350, ammo="las_heavy", snd="multilaser", Pierce=12, Crush=2), kind="walker"),
		knight=U("Cavaleiro Imperial", "units/w40k/imperial/knight.xml", "astra_veh/r3c2.png", 7000, A_HEAVY, 7.0,
			R("Canhão rotativo", 85, 380, ammo="heavy", snd="bolt", splash=(3, {"Crush": 10}), vs=AT, Pierce=22, Crush=10),
			M("Pisotear", 1800, rng=7, splash=(5, {"Crush": 40}), Crush=70), kind="walker",
			desc="Máquina de guerra de uma casa nobre: a unidade suprema da Guarda."),
		heavy_knight=U("Armadura Pesada", "units/w40k/imperial/heavy_knight.xml", "astra_veh/r2c2.png", 2400, A_HEAVY, 7.0,
			R("Canhão pesado", 100, 4500, ammo="cannon", snd="cannon", splash=(6, {"Crush": 35}), vs=AT, minr=10, Pierce=40, Crush=80),
			kind="walker"),
	),
	turret_vehicles=["vehicle_chimera", "vehicle_leman_russ", "vehicle_basilisk"], aircraft=["aircraft_valkyrie"],
	squads=dict(
		squad_guardsmen=S("Pelotão de Guardas de Cádia", "Guardas de Cádia com fuzil laser. Cresce até dez; o lança-granadas é a arma especial.",
			[("cadian", 8), ("cadian_gl", 2)], 5, (180, 0), (20, 0), profile="assault"),
		squad_krieg=S("Granadeiros de Krieg", "Fuzis infernais, carapaça e lança-chamas: a tropa de choque da Guarda.",
			[("krieg", 6), ("krieg_flamer", 2)], 4, (260, 40), (35, 5), tier=1),
		squad_krieg_riders=S("Cavaleiros da Morte de Krieg", "Esquadrão de cavalaria de Krieg: rápido, carrega com lanças de caça e sabres. Cresce até seis.",
			[("krieg_rider", 6)], 3, (280, 60), (70, 15), at="stable", tier=1, profile="assault"),
		squad_kasrkin=S("Kasrkin", "A elite de Cádia: carapaça completa e fuzis infernais. Cresce até oito.",
			[("kasrkin", 8)], 4, (340, 100), (50, 12), tier=2, profile="assault"),
		squad_ogryn=S("Ogryns", "Ab-humanos enormes e leais: armas ripper e coronhadas que derrubam.",
			[("ogryn", 4)], 2, (300, 80), (110, 25), tier=2, profile="defense"),
	),
	vehicles=dict(sentinel=V("sentinel", (160, 60), at="stable", tier=1, pop=3),
		heavy_knight=V("heavy_knight", (420, 220), at="arsenal", tier=3, pop=6)),
	# Como no Dawn of War: o Comando Mecanizado faz os leves (Sentinela,
	# Chimera, Valkyrie) e o Comando Padrão Marte os blindados pesados.
	vehicle_at=dict(vehicle_leman_russ="arsenal", vehicle_basilisk="arsenal"),
	heroes=dict(commissar=dict(cost=(250, 50), at="barracks", tier=1), inquisitor=dict(cost=(350, 110), at="barracks", tier=2),
		lord_general=dict(cost=(420, 140), at="hq", tier=2)),
	# Sem Bastião: o Cavaleiro sai do Comando Padrão Marte, a estrutura de nível.
	relic=dict(knight=V("knight", (900, 600), at="arsenal", tier=3, pop=12, time=90)),
	# Caças e bombardeiros: não são treinados, são botões de ataque especial no
	# prédio que os treinava (gen_dow.air_strikes; o avião passa e volta).
	air_strikes=[
		dict(key="thunderbolt", at="arsenal", actor="vehicle/imperial/thunderbolt.xml", cooldown=150, tech="phase_city", mission="air_patrol",
			name="Patrulha de Thunderbolts", speed=55, altitude=26, orbit=45, rng=90, patrol={'duration': 45, 'interval': 2200, 'air': 170, 'ground': 60, 'splash': 22, 'splash_range': 5, 'projectile': 'props/units/weapons/ammo/tracer_cannon.xml'},
			tip="Dois caças Thunderbolt decolam do Comando Padrão Marte, circulam sobre o ponto escolhido por 45 s abatendo aeronaves e metralhando veículos e tropas com autocanhões, e voltam para pousar."),
		dict(key="marauder", at="arsenal", actor="vehicle/imperial/marauder.xml", cooldown=240, tech="phase_city",
			name="Bombardeio do Marauder", bombs=22, length=110, speed=38, altitude=34, radius=9, bomb="props/units/weapons/frag_grenade.xml",
			damage={"Crush": 120, "Fire": 40},
			tip="Um bombardeiro pesado Marauder cruza o campo devagar e despeja um tapete longo de bombas: arrasa infantaria em massa e bases. Fere também quem for seu."),
	],
	builder="engineer",
	# Sem cápsula de desembarque: os reforços da Guarda chegam só pela Valkyrie
	# do Lord General ("Chamar Reforços", units/imperial/hero_lord_general).
	powers=dict(armory=[("special_1", 150, "special/dow/powers/imperial_artillery", "Bombardeio de Artilharia",
		"O Controle Tático manda as coordenadas para as baterias Basilisk fora do mapa: uma barragem de obuses cai em arco sobre a área. Fere também quem for seu.",
		None, "orbital_saturation", "artillery")],
		# Valkyrie: ataque de precisão (poucos foguetes fortes num trecho curto);
		# o tapete de bombas é o do Marauder (air_strikes).
		stable=[("special_1", 120, "special/dow/powers/imperial_valkyrie", "Ataque de Precisão da Valkyrie",
		"Uma Valkyrie vem da direção do Comando Mecanizado e dispara uma salva curta de foguetes pesados exatamente sobre o alvo: ótimo contra blindados e estruturas isoladas.",
		None, "strategic_bomber", "valkyrie", 4, 14)],
		arsenal=[("orbital_laser", 240, "special/orbital_laser", "Bombardeio Orbital",
		"Uma nave da frota imperial dispara sua lança contra o ponto escolhido.", None)]),
	names=dict(hq="Comando de Campo", barracks="Comando de Infantaria", generator="Gerador de Plasma",
		armory="Controle Tático", stable="Comando Mecanizado", arsenal="Comando Padrão Marte", turret="Torre de Bólter Pesado",
		listening_post="Posto de Escuta",
		mine="Campo Minado"),
	# Só os prédios da Guarda do usuário (Tripo3D, tools/models/tripo_structures.py):
	# sem termogerador, bateria antitanque nem Bastião. O Comando Padrão Marte é a
	# estrutura de nível (Nível 3) e faz os blindados pesados e o Cavaleiro.
	roles=["hq", "barracks", "generator", "armory", "stable", "arsenal", "turret"],
	structures=dict(hq="imperial_field_command", barracks="imperial_military_barracks", generator="imperial_reator_level_01",
		armory="imperial_tatical_control", stable="imperial_mechanical_control", arsenal="imperial_mars_partner_command",
		turret="imperial_heavy_botter_tower", listening_post="imperial_listerning_outpost"),
	# Sem o termogerador, o gerador rende mais.
	energy=1.5,
	tooltips=dict(
		hq="Comando de Campo: o centro da base. Treina o Tecnossacerdote e pesquisa os Níveis 2 e 3. Gera 2 de Requisição por segundo.",
		barracks="Treina os pelotões de infantaria (Guardas de Cádia, Granadeiros de Krieg, Ogryns) e o Comissário.",
		armory="Controle Tático: arma e treina a infantaria avançada; pesquisa melhorias de armas e armaduras. Exigido pelo Nível 2.",
		generator="Gerador de Plasma: 1,5 de Energia por segundo (a Guarda não tem gerador avançado). Limite de 4, mais 2 por Quartel-General.",
		turret="Torre de Bólter Pesado: a única defesa fixa da Guarda; barata, segura a infantaria. Contra blindados, use os Leman Russ e os lança-granadas.",
		stable="Comando Mecanizado: treina os Cavaleiros da Morte de Krieg e os veículos leves: Sentinela, Chimera e Valkyrie. Poder (Nível 2): Ataque de Precisão da Valkyrie.",
		arsenal="Comando Padrão Marte (Nível 2): forja dos blindados pesados; treina o Leman Russ, a Armadura Pesada e o Cavaleiro Imperial (Nível 3). Exigido pelo Nível 3; libera o Bombardeio Orbital, a Patrulha de Thunderbolts e o Bombardeio do Marauder."),
	tint=None,
)

# ======================================================================= #
FACTIONS["marines"] = dict(
	name="Space Marines", group="Imperium", emblem="ultramarines.png", kit="imperial", mode="orbital",
	history="Os Anjos da Morte do Imperador: super-soldados em armadura energizada, poucos e devastadores. Chegam do céu em cápsulas e não conhecem o medo.",
	bonuses=[("E Eles Não Conhecerão o Medo", "Poucos, caros e devastadores. Cada irmão que cai enche o esquadrão de fúria: mais moral e mais armadura (até +4)."),
		("Assalto Orbital", "Cápsulas de desembarque com esquadras táticas e o Bombardeio Orbital."),
		("Desembarque de Estruturas", "As estruturas descem do espaço em cápsulas e se montam sozinhas, supervisionadas pelos Tecnomarines.")],
	ai=["Ultramarines", "Blood Angels", "Salamanders", "Dark Angels", "Space Wolves", "Imperial Fists"],
	units=dict(
		techmarine=U("Tecnomarine", "units/tripo/marines/techmarine.xml", "imperium/intercessor.png", 520, A_MARINE, 10.0,
			R("Pistola bolter", 45, 900, ammo="bolt", snd="bolt", Pierce=18), desc="Chama do espaço as estruturas do Capítulo em cápsulas de desembarque, supervisiona a montagem (acelera a obra) e as repara."),
		tactical=U("Fuzileiro Tático", "units/w40k/marines/tactical.xml", "ultramarines/r0c0.png", 420, A_MARINE, 10.5,
			R("Bolter", 70, 800, ammo="bolt", snd="bolt", Pierce=20, Crush=5), M("Coronhada", 1000, Hack=18, Crush=8)),
		tactical_flamer=U("Fuzileiro com Lança-chamas", "units/w40k/marines/flamer.xml", "ultramarines/r1c0.png", 440, A_MARINE, 10.0,
			R("Lança-chamas pesado", 26, 600, ammo="flame", snd="flame", splash=(6, {"Fire": 12}), Fire=18)),
		tactical_missile=U("Fuzileiro com Lança-mísseis", "units/w40k/marines/tactical.xml", "ultramarines/r1c1.png", 420, A_MARINE, 9.5,
			R("Lança-mísseis", 95, 3200, ammo="rocket", snd="cannon", splash=(4, {"Crush": 15}), vs=AT, minr=6, Pierce=45, Crush=30)),
		assault=U("Fuzileiro de Assalto", "units/w40k/marines/assault.xml", "ultramarines/r0c1.png", 460, A_MARINE, 13.5,
			None, M("Espada-serra", 900, Hack=46, Pierce=8), jet=J("pack", "sword", (3.3, 1.1, 0.45))),
		terminator=U("Exterminador", "units/w40k/marines/terminator.xml", "imperium/terminator.png", 950, A_TERM, 8.5,
			R("Bolter de assalto", 75, 500, ammo="bolt", snd="bolt", Pierce=30, Crush=10), M("Punho de combate", 1400, Crush=60)),
		captain=U("Capitão", "units/w40k/marines/captain.xml", "ultramarines/r2c3.png", 2200, A_TERM, 9.5,
			R("Bolter de assalto", 75, 450, ammo="bolt", snd="bolt", Pierce=30, Crush=10), M("Punho de combate", 1300, Crush=90),
			desc="Herói: mestre de companhia; inspira os esquadrões por perto."),
		dreadnought=U("Dreadnought", "units/w40k/marines/dreadnought.xml", "units/marines/marines_dreadnought_t.png", 2200, A_WALKER, 8.0,
			R("Canhão de assalto", 75, 250, ammo="heavy", snd="bolt", Pierce=14, Crush=4), M("Punho do Dreadnought", 1800, rng=6,
			splash=(4, {"Crush": 30}), vs=AT, Crush=70), kind="walker"),
		chaplain=U("Capelão", "units/w40k/marines/chaplain.xml", "units/marines/marines_chaplain_t.png", 2000, A_TERM, 11.0,
			R("Pistola bolt", 40, 1000, ammo="bolt", snd="bolt", Pierce=16, Crush=4), M("Crozius Arcanum", 1000, Crush=70, Hack=25),
			desc="Herói: guardião espiritual do Capítulo. Atira correndo e esmaga o inimigo com o crozius.", charge=(1000, 8)),
		librarian=U("Bibliotecário", "units/w40k/marines/librarian.xml", "units/marines/marines_librarian_t.png", 1800, A_TERM, 10.5,
			R("Raio psíquico", 55, 1800, ammo="pulse_heavy", snd="rail", splash=(4, {"Fire": 15}), Fire=40, Crush=15),
			M("Espada de força", 800, Hack=45, Pierce=12), desc="Herói: psíquico do Capítulo. Raios da disformidade de longe, espada de força de perto."),
		sister=U("Irmã de Batalha", "units/w40k/marines/sister.xml", "units/marines/marines_sister_t.png", 260, A_MED, 10.0,
			R("Bolter", 65, 800, ammo="bolt", snd="bolt", Pierce=16, Crush=4), M("Coronhada", 1000, Hack=10, Crush=6),
			desc="Adepta Sororitas: bolter e fé inabalável."),
		seraphim=U("Serafim", "units/w40k/marines/seraphim.xml", "units/marines/marines_seraphim_t.png", 260, A_MED, 14.0,
			R("Pistolas bolt", 40, 700, ammo="bolt", snd="bolt", Pierce=14, Crush=4), M("Coronhada", 900, Hack=12, Crush=6),
			desc="Irmã com mochila de salto e duas pistolas bolt: atira enquanto avança.", charge=(700, 6),
			jet=J("pistols", "pistols", (2.5, 0.6, 0.3))),
		scout=U("Escoteiro", "units/w40k/marines/scout.xml", "units/marines/marines_scout_t.png", 180, A_LIGHT, 12.5,
			R("Fuzil de precisão", 95, 2400, ammo="rifle", snd="rifle", Pierce=34), M("Faca de combate", 1000, Hack=10),
			desc="Neófito do Capítulo, ainda sem a armadura energizada: fuzil de precisão e vista longa.", vision=110),
		land_speeder=U("Land Speeder", "vehicle/marines/land_speeder.xml", "units/marines/land_speeder.png", 800, (8, 10, 6), 18.0,
			R("Bolter pesado e multimelta", 70, 600, ammo="heavy", snd="bolt", Pierce=14, Crush=4), kind="vehicle",
			desc="Veículo antigravitacional de ataque rápido: bolter pesado contra infantaria."),
		land_raider=U("Land Raider", "vehicle/marines/land_raider.xml", "units/marines/land_raider.png", 4200, (34, 34, 16), 8.0,
			R("Canhões laser gêmeos", 95, 2200, ammo="las_heavy", snd="rail", splash=(3, {"Crush": 20}), vs=AT, Pierce=60, Crush=50),
			kind="vehicle", desc="O tanque mais pesado do Capítulo: canhões laser gêmeos e uma blindagem quase impenetrável."),
		# Crânio servidor (modelo Tripo do usuário, servitor_and_drone_weapon.zip):
		# acompanha as esquadras táticas e de escoteiros, ou é treinado sozinho.
		servo_skull=U("Crânio Servidor", "units/drones/servo_skull.xml", "units/drones/servo_skull.png", 150, A_LIGHT, 12.0,
			R("Laser de corte", 50, 1200, ammo="las", snd="lasgun", Pierce=6), None, classes=DRONE, vision=130, heal=(12, 3, 2000),
			desc="Crânio de um servo leal, mantido no ar por suspensores: auspex que enxerga longe, laser de corte e injetores medicae que tratam os Astartes por perto."),
		predator=U("Predator", "units/w40k/marines/predator.xml", "ultramarines/r3c3.png", 2600, A_TANK, 9.0,
			R("Autocanhão e canhões laser", 90, 2500, ammo="cannon", snd="cannon", splash=(4, {"Crush": 20}), vs=AT, Pierce=40, Crush=50),
			kind="vehicle"),
	),
	squads=dict(
		squad_tactical=S("Esquadra Tática", "Fuzileiros com bolter. Cresce até oito fuzileiros; lança-chamas e lança-mísseis são as armas especiais. Um crânio servidor pode ser comprado como reforço.",
			[("tactical", 6), ("tactical_flamer", 1), ("tactical_missile", 1), ("servo_skull", 1)], 5, (460, 40), (95, 10), at="hq", leader="tactical"),
		squad_assault=S("Esquadra de Assalto", "Retrorreatores e espadas-serra: chega rápido ao corpo a corpo.",
			[("assault", 6)], 4, (540, 100), (115, 20), tier=1, profile="assault"),
		squad_scouts=S("Esquadra de Escoteiros", "Neófitos com fuzis de precisão: veem longe e abatem a infantaria antes que ela chegue. Cresce até cinco escoteiros; um crânio servidor pode ser comprado como reforço.",
			[("scout", 5), ("servo_skull", 1)], 4, (200, 20), (35, 5), tier=1, profile="skirmisher", leader="scout"),
		squad_terminator=S("Exterminadores", "A Primeira Companhia em armadura tática dreadnought: quase indestrutíveis.",
			[("terminator", 5)], 3, (820, 420), (260, 120), tier=3, profile="defense", time=40),
		# Apoio da Eclesiarquia: Adepta Sororitas, treinadas no Artefato Sagrado.
		squad_sisters=S("Irmãs de Batalha", "Esquadra de apoio da Adepta Sororitas: bolters e fé. Cresce até oito.",
			[("sister", 8)], 4, (220, 40), (30, 6), at="fortress", tier=2, profile="skirmisher"),
		squad_seraphim=S("Serafins", "Irmãs com mochilas de salto e duas pistolas bolt: rápidas, atiram enquanto avançam. Cresce até seis.",
			[("seraphim", 6)], 3, (260, 80), (45, 12), at="fortress", tier=2, profile="assault"),
	),
	vehicles=dict(servo_skull_solo=V("servo_skull", (60, 20), at="barracks", tier=1, pop=1, time=12),
		land_speeder=V("land_speeder", (180, 80), tier=1, pop=3, time=25), dreadnought=V("dreadnought", (420, 280), tier=2, pop=5),
		predator=V("predator", (460, 360), tier=2, pop=6), land_raider=V("land_raider", (640, 480), tier=3, pop=8, time=55)),
	heroes=dict(captain=dict(cost=(420, 100), at="hq", tier=1), chaplain=dict(cost=(360, 100), at="barracks", tier=2),
		librarian=dict(cost=(380, 140), at="barracks", tier=2)),
	relic=dict(),
	builder="techmarine",
	powers=dict(barracks=[("drop_pod", 150, "special/marines/drop_pod", "Cápsula de Desembarque",
		"Uma cápsula cai no ponto escolhido e libera uma esquadra tática.", ["squad_tactical", "squad_assault"])],
		armory=[("special_1", 160, "special/dow/powers/marines_lance_battery", "Baterias de Lança",
		"A barca de batalha do Capítulo dispara as baterias de lança: poucos impactos azuis, quase verticais e devastadores sobre a área.",
		None, "orbital_saturation", "lance_battery")],
		arsenal=[("orbital_laser", 240, "special/orbital_laser", "Bombardeio Orbital",
		"A barca de batalha do Capítulo dispara contra o ponto escolhido.", None)],
		fortress=[("drop_pod", 150, "special/marines/drop_pod", "Reforços da Eclesiarquia",
		"Uma cápsula da Eclesiarquia cai no ponto escolhido com Irmãs de Batalha ou Serafins.", ["squad_sisters", "squad_seraphim"])]),
	names=dict(hq="Fortaleza", barracks="Capela-Quartel", generator="Reator de Plasma", thermo="Reator Avançado",
		armory="Armaria", stable="Culto da Máquina", arsenal="Relé Orbital", turret="Torre de Bólter Pesado",
		fortress="Artefato Sagrado", listening_post="Posto de Escuta", mine="Campo Minado"),
	# Só os prédios do usuário (Tripo3D, tools/models/tripo_structures.py):
	# sem a torre antitanque. O Artefato Sagrado (santuário da Eclesiarquia)
	# chega no Nível 2 e treina o apoio das Irmãs de Batalha.
	roles=["hq", "barracks", "generator", "thermo", "armory", "stable", "arsenal", "turret", "fortress"],
	structures=dict(hq="marines_stronghold", barracks="marines_chapel_barracks", generator="marines_reator_level1",
		thermo="marines_reator_level2", armory="marines_armoury", stable="marines_machine_cult", arsenal="marines_orbtal_relay",
		turret="marines_heavy_bolter_turret", fortress="marines_sacret_arctefact", listening_post="marines_listerning_post"),
	tiers=dict(fortress=2), costs=dict(fortress=(350, 200, 80)),
	tooltips=dict(fortress="Santuário da Eclesiarquia (Nível 2): treina as Irmãs de Batalha e as Serafins e as chama em cápsulas (poder especial)."),
	tint=None,
)

# ======================================================================= #
# Astartes caros, porém muito fortes (custos acima): +30% de vida, +25% de
# dano e 2 níveis a mais de armadura nos Fuzileiros, Exterminadores, heróis e
# veículos do Capítulo. Irmãs, Escoteiros e o Crânio Servidor ficam como estão.
ASTARTES = ("tactical", "tactical_flamer", "tactical_missile", "assault", "terminator", "captain", "chaplain",
	"librarian", "dreadnought", "predator", "land_raider", "land_speeder", "techmarine")


def _astartes(units):
	for key in ASTARTES:
		u = units[key]
		u["hp"] = int(round(u["hp"] * 1.3 / 10.0)) * 10
		u["armor"] = tuple(a + 2 for a in u["armor"])
		for w in (u["ranged"], u["melee"]):
			if w:
				w["dmg"] = {k: int(round(v * 1.25)) for k, v in w["dmg"].items()}
				if w["splash"]:
					w["splash"] = (w["splash"][0], {k: int(round(v * 1.25)) for k, v in w["splash"][1].items()})


_astartes(FACTIONS["marines"]["units"])

FACTIONS["orks"] = dict(
	name="Orks", group="Xenos", emblem="orks.png", kit="imperial", mode="build",
	history="WAAAGH! Hordas verdes, armas barulhentas e sucata com rodas. Os prédios são saque imperial remendado com chapa e tinta vermelha.",
	bonuses=[("Turbas Enormes", "Esquadrões de garotos baratos que crescem até quinze: frágeis, vencem pelo número."),
		("Mais Dakka", "Bombardeiros e reforços que caem do céu (do jeito Ork).")],
	ai=["Goffs", "Evil Sunz", "Bad Moons", "Blood Axes", "Deathskulls", "Snakebites"],
	units=dict(
		grot=U("Gretchin Construtor", "units/w40k/orks/grot.xml", "orks_inf/r0c2.png", 90, A_GUARD, 11.0,
			R("Blasta de grot", 45, 1000, ammo="rifle", snd="rifle", Pierce=4), desc="Pequeno, covarde e esperto com uma chave inglesa."),
		boy=U("Garoto Ork", "units/w40k/orks/boy.xml", "orks_inf/r0c0.png", 100, A_ORK, 11.5, None, M("Choppa", 900, Hack=10)),
		shoota=U("Garoto com Shoota", "units/w40k/orks/shoota.xml", "orks_inf/r0c1.png", 90, A_ORK, 10.5,
			R("Shoota", 50, 700, ammo="rifle", snd="rifle", Pierce=4), M("Choppa", 900, Hack=7)),
		burna=U("Garoto Burna", "units/w40k/orks/burna.xml", "orks_inf/r2c0.png", 100, A_ORK, 10.0,
			R("Burna", 24, 700, ammo="flame", snd="flame", splash=(4, {"Fire": 6}), Fire=8), M("Choppa", 900, Hack=7)),
		tankbusta=U("Caça-Tanques", "units/w40k/orks/shoota.xml", "orks_inf/r2c2.png", 100, A_ORK, 10.0,
			R("Rokkit", 75, 4500, ammo="rocket", snd="cannon", splash=(2, {"Crush": 6}), vs=("Vehicle Structure", 2.5), minr=6, Pierce=16, Crush=12)),
		nob=U("Nob Ork", "units/w40k/orks/ork_nob.xml", "orks_inf/r1c0.png", 400, (6, 6, 4), 11.0, None,
			M("Big choppa", 1000, Hack=28, Crush=8)),
		meganob=U("Meganob", "units/w40k/orks/nob.xml", "units/orks/ork_meganob_t.png", 800, (12, 14, 8), 9.0,
			R("Kombi-shoota", 50, 700, ammo="rifle", snd="rifle", Pierce=8), M("Garra de força", 1400, rng=5.5, vs=AT, Hack=42, Crush=35)),
		warboss=U("Chefão de Guerra", "units/w40k/orks/warboss.xml", "units/orks/ork_warboss_t.png", 3200, A_TERM, 10.0,
			R("Kustom shoota", 60, 500, ammo="heavy", snd="bolt", Pierce=16), M("Garra de força", 1200, rng=5.5, splash=(3, {"Crush": 20}),
			vs=AT, Hack=80, Crush=60), desc="Herói: o maior e mais forte da WAAAGH!"),
		mad_doc=U("Doutor Maluco", "units/w40k/orks/mad_doc.xml", "units/orks/ork_mad_doc_t.png", 1400, (10, 10, 6), 11.0, None,
			M("Serra e choppa", 900, Hack=28), heal=(14, 10, 1500),
			desc="Herói: o Painboy costura os garotos feridos em volta (cura os aliados próximos) e serra quem chegar perto."),
		killa_kan=U("Killa Kan", "units/w40k/orks/killa_kan.xml", "units/orks/ork_killa_kan_t.png", 650, (14, 16, 6), 9.0,
			R("Big shoota", 50, 500, ammo="heavy", snd="bolt", Pierce=7), M("Garra do Kan", 1300, rng=5, vs=AT, Hack=28, Crush=20), kind="walker",
			desc="Lata andante pilotada por um gretchin: barata, barulhenta e com garra que abre tanques."),
		wartrak=U("Wartrak", "vehicle/orks/wartrak.xml", "units/orks/wartrak.png", 500, (6, 8, 4), 17.0,
			R("Lança-rokkits", 65, 3200, ammo="rocket", snd="cannon", splash=(2, {"Crush": 6}), vs=("Vehicle Structure", 2.5), Pierce=16, Crush=10), kind="vehicle",
			desc="Moto de lagartas com lança-rokkits: rápida, frágil e boa caçadora de veículos."),
		looted_wagon=U("Tanque Saqueado", "vehicle/orks/looted_tank.xml", "units/orks/looted_tank.png", 2200, (26, 26, 12), 8.5,
			R("Kannon", 85, 4800, ammo="cannon", snd="cannon", splash=(5, {"Crush": 25}), vs=AT, minr=8, Pierce=20, Crush=40),
			kind="vehicle", desc="Tanque imperial roubado e 'melhorado' com chapas, espigões e um kannon ainda maior."),
		squigoth=U("Squigoth", "units/orks/squigoth.xml", "units/orks/ork_squigoth.png", 3600, (16, 14, 10), 8.0,
			R("Shootas da torre", 60, 500, ammo="rifle", snd="rifle", Pierce=9),
			M("Presas e pisoteio", 1600, rng=7, splash=(4, {"Crush": 30}), vs=("Vehicle Structure", 2.0), Hack=60, Crush=60), kind="walker",
			desc="Squig gigante com presas que derrubam muralhas e uma torre de garotos atirando das costas."),
	),
	squads=dict(
		squad_boyz=S("Turba de Garotos", "Choppas e entusiasmo: frágeis um a um, vencem pelo número. Cresce até quinze; shootas e burnas são as armas especiais.",
			[("boy", 10), ("shoota", 3), ("burna", 2)], 8, (150, 0), (9, 0), at="hq"),
		squad_shoota=S("Garotos Shoota", "Mais barulho que pontaria; os caça-tanques levam rokkits.",
			[("shoota", 10), ("tankbusta", 2)], 7, (180, 15), (11, 1), tier=1, profile="skirmisher"),
		squad_nobz=S("Nobz", "Os maiores da turba: big choppas e armadura de sucata.",
			[("nob", 6)], 4, (320, 100), (60, 20), tier=2, profile="assault"),
		squad_meganobz=S("Meganobz", "Mega-armadura e garras de força.", [("meganob", 4)], 2, (520, 260), (200, 90), tier=3, profile="defense"),
	),
	vehicles=dict(wartrak=V("wartrak", (140, 60), tier=1, pop=3, time=25), killa_kan=V("killa_kan", (180, 100), tier=2, pop=3, time=30),
		looted_wagon=V("looted_wagon", (380, 280), tier=2, pop=6),
		squigoth=V("squigoth", (450, 220), tier=3, pop=8, time=55)),
	heroes=dict(warboss=dict(cost=(320, 40), at="hq", tier=1), mad_doc=dict(cost=(220, 60), at="barracks", tier=2)),
	# Aeronave própria (gen_civs.aircraft): weapon = (args de ranged, munição de gen_civs, kwargs).
	relic=dict(),
	air_strikes=[
		dict(key="fighta_bommer_strafe", at="stable", actor="vehicle/orks/fighta_bommer.xml", cooldown=170, tech="phase_city", mission="air_patrol",
			name="Patrulha de Fighta-Bommerz", speed=55, altitude=26, orbit=45, rng=90, patrol={'duration': 40, 'interval': 2000, 'air': 130, 'ground': 55, 'splash': 30, 'splash_range': 6, 'projectile': 'props/units/weapons/ammo/sam_interceptor.xml'},
			tip="Dois Fighta-Bommerz decolam da Oficina do Mek, rodam sobre o ponto escolhido por 40 s metralhando com big shootas e rokkits tudo o que se mexe, e voltam (se der)."),
	],
	builder="grot",
	# Os Gretchins vêm em esquadrões de três (pedido do usuário): somados,
	# constroem e atiram como o Gretchin avulso de antes (gen_dow).
	builder_squad=3, builder_hp=0.5, builder_squad_name="Gretchins Construtores",
	powers=dict(banner=[("special_1", 200, "special/dow/powers/orks_fighta_bommer", "Ataque dos Bommerz",
		"Um Fighta-Bommer vem da direção do estandarte e despeja um tapete de bombas sobre o alvo.", None, "strategic_bomber", "bommerz", 12, 70)],
		armory=[("special_1", 170, "special/dow/powers/orks_scrap_meteor", "Chuva de Sucata",
		"Os Meks puxam do céu um enxame de sucata e destroços em chamas: cada pedaço esmaga o que estiver embaixo e fica ardendo no chão. Os Orks não ligam se acertar os próprios garotos.",
		None, "orbital_saturation", "scrap_meteor")],
		# Rok: asteroide adaptado cheio de garotos (special/orks/rok, tools/dow/rok_mesh.py).
		barracks=[("drop_pod", 170, "special/orks/rok", "Lançar Rok",
		"Os Meks puxam do céu um Rok, um asteroide adaptado cheio de garotos: ele cai em chamas no ponto escolhido, esmaga tudo em volta (inclusive garotos, que ninguém liga) e a turba sai pulando de dentro dele.", ["squad_boyz", "squad_shoota"])]),
	names=dict(hq="Forte da Turba", barracks="Kabana dos Garotos", generator="Reator Ork", armory="Pilha di Armas",
		stable="Oficina do Mek", banner="Estandarte da WAAAGH!", listening_post="Posto de Vigia Ork", mine="Bombas-Esquilo"),
	# Só os prédios Ork do usuário (Tripo3D, tools/models/tripo_structures.py):
	# sem termogerador, torres, arsenal nem fortaleza. O estandarte faz o papel
	# de torre (atira), de casa (população) e de estrutura de nível (Nível 3).
	roles=["hq", "barracks", "generator", "armory", "stable", "banner"],
	structures=dict(hq="orks_settlement", barracks="orks_da_boys_hut", generator="orks_power_reator", armory="orks_pile_a_gunz",
		stable="orks_da_mek_shop", banner="orks_wagaag_banner", listening_post="orks_listem_post"),
	# Sem o termogerador, o reator rende mais.
	energy=1.5,
	tooltips=dict(generator="Gera 1,5 de Energia por segundo (os Orks não têm gerador avançado). Limite de 4, mais 2 por Quartel-General."),
	tint=None,
)

# ======================================================================= #
FACTIONS["eldar"] = dict(
	name="Eldar", group="Xenos", emblem="eldar.png", kit="eldar", mode="summon",
	history="Os Aeldari dos mundos-nave: uma raça antiga e moribunda que luta com graça e precisão. As estruturas chegam pela Teia, invocadas pelos Cantores dos Ossos.",
	bonuses=[("Portais da Teia", "As estruturas são invocadas: chegam quase prontas, sem precisar do construtor."),
		("Templos de Aspecto", "Esquadrões pequenos e especializados."),
		("Agilidade Aeldari", "10% mais rápidos, arrancam e viram na hora; imunes a atordoamento, knockback, lentidão, pisoteio e minas.")],
	ai=["Ulthwé", "Biel-Tan", "Saim-Hann", "Iyanden", "Alaitoc"],
	units=dict(
		bonesinger=U("Cantor dos Ossos", "units/w40k/eldar/bonesinger.xml", "units/eldar/eldar_bonesinger_t.png", 260, A_LIGHT, 12.0,
			R("Raio do cajado", 40, 1100, ammo="pulse", snd="pulse", Pierce=8, Fire=4), M("Cajado", 1000, Crush=10),
			desc="Canta as estruturas de osso-espectral através da Teia, de braços erguidos com o cajado."),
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
		fire_dragon=U("Dragão de Fogo", "units/w40k/eldar/fire_dragon.xml", "units/eldar/eldar_fire_dragon_t.png", 210, A_MED, 11.5,
			R("Arma de fusão", 35, 2500, ammo="pulse_heavy", snd="rail", vs=AT, Pierce=90, Fire=30)),
		farseer=U("Vidente", "units/w40k/eldar/farseer.xml", "units/eldar/eldar_farseer_t.png", 1400, A_MED, 12.5,
			R("Raio psíquico", 60, 1800, ammo="pulse", snd="pulse", splash=(4, {"Fire": 12}), Fire=30, Crush=15),
			M("Espada de energia", 650, Hack=40, Pierce=10),
			desc="Herói: o Vidente lê os fios do destino; raio psíquico de longe e espada de energia de perto."),
		avatar=U("Avatar de Khaine", "units/w40k/eldar/avatar.xml", "units/eldar/eldar_avatar_t.png", 6000, A_WALKER, 11.0, None,
			M("Suin Daellae", 1200, rng=7, splash=(4, {"Fire": 30}), Hack=140, Fire=40),
			desc="Herói (Nível 3): o deus da guerra Eldar encarnado em ferro em brasa, com a espada Suin Daellae. Só um em campo."),
		harlequin=U("Arlequim", "units/w40k/eldar/harlequin.xml", "units/eldar/eldar_harlequin_t.png", 230, A_LIGHT, 15.5,
			R("Pistola shuriken", 45, 700, ammo="rifle", snd="splinter", Pierce=12, Hack=3), M("Beijo do Arlequim", 600, Hack=30, Pierce=12),
			desc="Dançarino da guerra do Deus Risonho: acrobata rapidíssimo, pistola shuriken numa mão e o beijo do arlequim."),
		warp_spider=U("Aranha da Disformidade", "units/w40k/eldar/warp_spider.xml", "units/eldar/eldar_warp_spider_t.png", 220, A_MED, 14.0,
			R("Fiandeiro da morte", 50, 900, ammo="rifle", snd="splinter", Pierce=14, Hack=8), M("Lâmina", 900, Hack=10),
			desc="Salta pela Disformidade com o gerador nas costas e tece redes monofilamento com o fiandeiro da morte.",
			jet=J("warp", "rifle", (2.9, 0.9, 0.35))),
		swooping_hawk=U("Gavião Planador", "units/w40k/eldar/swooping_hawk.xml", "units/eldar/eldar_swooping_hawk_t.png", 200, A_LIGHT, 15.0,
			R("Lasblaster", 60, 500, ammo="las", snd="splinter", Pierce=10), M("Coronhada", 900, Hack=8),
			desc="Aspecto do Gavião: plana sobre o campo com as asas e atira com o lasblaster; rápido e frágil, enxerga longe.",
			jet=J("wings", "rifle", (3.4, 0.8, 1.6))),
		reaper=U("Ceifador Sombrio", "units/w40k/eldar/reaper.xml", "eldar/r1c3.png", 210, A_MED, 10.5,
			R("Lançador ceifador", 110, 2200, ammo="cannon", snd="cannon", splash=(3, {"Crush": 15}), Pierce=30, Crush=20)),
		autarch=U("Autarca", "units/w40k/eldar/autarch.xml", "eldar/r2c0.png", 1800, A_MED, 13.0,
			R("Pistola de fusão", 40, 1500, ammo="pulse_heavy", snd="rail", vs=AT, Pierce=60), M("Espada de energia", 650, Hack=60, Pierce=15),
			desc="Herói: mestre de todos os Aspectos."),
		wraithlord=U("Senhor Espectral", "units/w40k/eldar/wraithlord.xml", "units/eldar/eldar_wraithlord_t.png", 2600, A_WALKER, 8.0,
			R("Lança brilhante", 110, 3000, ammo="pulse_heavy", snd="pulse", vs=AT, Pierce=110, Fire=20),
			M("Punhos espectrais", 1600, rng=6, splash=(4, {"Crush": 30}), Crush=80), kind="walker"),
		brightlance_grav=U("Plataforma Grav de Lança Brilhante", "vehicle/eldar/brightlance_grav.xml", "units/eldar/brightlance_grav.png", 650,
			(8, 10, 6), 16.0, R("Lança brilhante", 95, 2800, ammo="pulse_heavy", snd="pulse", vs=AT, Pierce=80, Fire=15), kind="vehicle",
			desc="Plataforma antigravitacional leve com lança brilhante: rápida e frágil, caça blindados de longe."),
		falcon=U("Falcon", "vehicle/eldar/falcon.xml", "units/eldar/falcon.png", 2100, A_TANK, 13.0,
			R("Canhão de pulso e catapulta shuriken", 85, 1800, ammo="pulse_heavy", snd="pulse", splash=(3, {"Pierce": 15}), vs=AT, Pierce=45, Fire=15),
			kind="vehicle", desc="Tanque antigravitacional dos Eldar: rápido para um blindado, laser de pulso contra veículos e infantaria."),
	),
	squads=dict(
		squad_guardians=S("Hoste de Guardiões", "Cidadãos-soldados com catapultas shuriken; a plataforma de arma pesada é a arma especial.",
			[("guardian", 7), ("guardian_heavy", 1)], 4, (200, 0), (30, 0), at="hq", hq_only=True, profile="skirmisher"),
		squad_avengers=S("Vingadores Implacáveis", "Aspecto de Khaine guerreiro: tiro shuriken disciplinado.",
			[("avenger", 6)], 3, (260, 40), (55, 10), tier=1, profile="skirmisher"),
		squad_banshees=S("Banshees Uivantes", "Espadas de energia e o grito que paralisa.", [("banshee", 6)], 3, (280, 40), (55, 10), tier=1),
		squad_scorpions=S("Escorpiões Assaltantes", "Caçadores silenciosos de espada-serra.", [("scorpion", 6)], 3, (320, 60), (65, 15), tier=2),
		squad_harlequins=S("Trupe de Arlequins", "Dançarinos da guerra do Deus Risonho: acrobatas rapidíssimos, pistolas shuriken e o beijo do arlequim.",
			[("harlequin", 5)], 3, (300, 80), (60, 20), tier=2),
		squad_spiders=S("Aranhas da Disformidade", "Saltam pela Disformidade e tecem redes monofilamento com o fiandeiro da morte.",
			[("warp_spider", 5)], 3, (300, 90), (60, 20), tier=2, profile="skirmisher"),
		squad_hawks=S("Gaviões Planadores", "Guerreiros alados: planam sobre o campo atirando com lasblasters, rápidos e frágeis.",
			[("swooping_hawk", 6)], 3, (300, 80), (55, 15), tier=2, profile="skirmisher"),
		squad_dragons=S("Dragões de Fogo", "Armas de fusão: derretem blindados de perto.", [("fire_dragon", 5)], 3, (320, 120), (70, 30), tier=2),
		squad_reapers=S("Ceifadores Sombrios", "Lançadores de mísseis de longo alcance.", [("reaper", 5)], 3, (340, 140), (75, 35), tier=3,
			profile="defense"),
	),
	vehicles=dict(brightlance_grav=V("brightlance_grav", (150, 80), tier=1, pop=3, time=25),
		falcon=V("falcon", (340, 240), tier=2, pop=5), wraithlord=V("wraithlord", (420, 280), tier=3, pop=7)),
	# Aeronave própria (modelo Tripo do usuário, nightwing.zip).
	heroes=dict(autarch=dict(cost=(320, 80), at="barracks", tier=1), farseer=dict(cost=(360, 160), at="armory", tier=2),
		avatar=dict(cost=(800, 600), at="arsenal", tier=3)),
	relic=dict(),
	air_strikes=[
		dict(key="nightwing", at="stable", actor="vehicle/eldar/nightwing.xml", cooldown=150, tech="phase_city", mission="air_patrol",
			name="Patrulha de Nightwings", speed=55, altitude=26, orbit=45, rng=90, patrol={'duration': 50, 'interval': 1800, 'air': 190, 'ground': 50, 'splash': 15, 'splash_range': 4, 'projectile': 'props/units/weapons/ammo/sam_interceptor.xml'},
			tip="Dois caças Nightwing saem do Portal de Apoio e circulam veloz sobre o ponto escolhido por 50 s: lanças brilhantes contra aeronaves e catapultas shuriken no chão. Depois voltam."),
	],
	builder="bonesinger",
	powers=dict(barracks=[("tunnel", 150, "special/dow/webway_exit", "Portal da Teia",
		"Um portal da Teia se abre no ponto escolhido e dele sai uma hoste.", ["squad_guardians", "squad_avengers", "squad_banshees"])],
		armory=[("special_1", 150, "special/dow/powers/eldar_lance", "Lança do Mundo-Nave",
		"O Mundo-Nave em órbita dispara a lança de luz azul sobre o ponto escolhido: um feixe preciso que queima por alguns segundos.",
		None, "orbital_laser", "lance")],
		arsenal=[("sandstorm", 230, "special/dow/powers/eldar_eldritch_storm", "Tempestade Eldritch",
		"Os Videntes conjuram uma tempestade de raios psíquicos no ponto escolhido. Ela vai à deriva, cega e atrasa quem está dentro, e os raios só atingem os inimigos.",
		None, None, "eldritch_storm")]),
	# Papéis como na wiki de Dawn of War (Eldar): a Assembleia da Teia faz os
	# Cantores e os Guardiões, o Portal de Aspecto os Templos de Aspecto, o
	# Santuário das Almas leva ao Nível 2, o Portal de Apoio faz os veículos.
	# Só os prédios Eldar do usuário (Tripo3D, tools/models/tripo_structures.py):
	# o Portal da Teia é a estrutura do Nível 3; sem torre antitanque nem
	# fortaleza (a Plataforma de Lança Brilhante agora é um veículo).
	names=dict(hq="Assembleia da Teia", barracks="Portal de Aspecto", generator="Gerador de Plasma", thermo="Gerador Termoplasma",
		armory="Santuário das Almas", stable="Portal de Apoio", arsenal="Portal da Teia", turret="Plataforma de Apoio",
		listening_post="Santuário de Escuta", mine="Campo Minado"),
	roles=["hq", "barracks", "generator", "thermo", "armory", "stable", "arsenal", "turret"],
	structures=dict(hq="eldar_webway_assembly", barracks="eldar_aspect_portal", generator="eldar_reator_eldar_01",
		thermo="eldar_reator_eldar_02", armory="eldar_soul_shrine", stable="eldar_support_portal", arsenal="eldar_webway_gate",
		turret="eldar_support_plataform", listening_post="eldar_listening_shirine"),
	tooltips=dict(
		hq="Assembleia da Teia: o centro da base. Treina o Cantor dos Ossos e a Hoste de Guardiões; pesquisa os Níveis 2 e 3. Gera 2 de Requisição por segundo.",
		barracks="Portal de Aspecto: treina os Templos de Aspecto (Vingadores, Banshees, Escorpiões, Dragões de Fogo, Ceifadores Sombrios) e o Autarca. Abre o Portal da Teia no ponto escolhido.",
		generator="Gerador de Plasma: 1 de Energia por segundo. Limite de 4, mais 2 por Assembleia da Teia.",
		thermo="Gerador Termoplasma: 3 de Energia por segundo. Limite de 2.",
		armory="Santuário das Almas: guarda as pedras-espírito; pesquisa melhorias de armas e armaduras. Exigido pelo Nível 2.",
		stable="Portal de Apoio: os veículos e constructos espectrais chegam por aqui: a plataforma de lança brilhante, o Falcon e o Senhor Espectral. Poder (Nível 3): Patrulha de Nightwings.",
		arsenal="Portal da Teia: arco de osso-espectral ligado à Teia; o mundo-nave se mobiliza para a guerra. Exigido pelo Nível 3; libera a Tempestade Eldritch.",
		turret="Plataforma de Apoio: plataforma antigravitacional com arma pesada contra infantaria."),
	tint=None,
)

# ======================================================================= #
FACTIONS["dark_eldar"] = dict(
	name="Eldar Sombrios", group="Xenos", emblem="drukhari.png", kit="dark_eldar", mode="summon",
	history="Os Drukhari de Commorragh: piratas rápidos e cruéis, armas de estilhaços envenenados. Os seus portais trazem as estruturas da Cidade Sombria.",
	bonuses=[("Ataque Relâmpago", "Os esquadrões mais rápidos da galáxia."),
		("Portais da Cidade Sombria", "Estruturas invocadas: chegam quase prontas.")],
	ai=["Cabala do Coração Negro", "Culto da Lâmina Maldita", "Cabala da Última Lâmina", "Coven do Prazer Profano"],
	units=dict(
		slave=U("Escravo Construtor", "units/w40k/dark_eldar/slave.xml", "units/dark_eldar/dark_eldar_slave_t.png", 200, A_LIGHT, 12.0,
			R("Pistola de estilhaços", 40, 1000, ammo="rifle", snd="splinter", Pierce=8), desc="Abre os portais por onde chegam as estruturas."),
		kabalite=U("Guerreiro Kabalita", "units/w40k/dark_eldar/kabalite.xml", "units/dark_eldar/dark_eldar_warrior_t.png", 120, A_LIGHT, 12.0,
			R("Fuzil de estilhaços", 65, 900, ammo="rifle", snd="splinter", Pierce=9, Poison=3), M("Lâmina", 900, Hack=8)),
		trueborn=U("Nato Verdadeiro", "units/w40k/dark_eldar/kabalite.xml", "drukhari/r0c1.png", 150, A_LIGHT, 12.0,
			R("Lança escura", 90, 2800, ammo="pulse_heavy", snd="rail", vs=AT, Pierce=70, Fire=10)),
		wych=U("Bruxa", "units/w40k/dark_eldar/wych.xml", "units/dark_eldar/dark_eldar_wych_t.png", 140, A_LIGHT, 14.0, None, M("Lâmina hekatarii", 600, Hack=20, Pierce=4)),
		incubus=U("Íncubo", "units/w40k/dark_eldar/incubus.xml", "drukhari/r1c0.png", 340, A_MED, 11.5, None, M("Klaive", 1000, Hack=60, Pierce=10)),
		archon=U("Arconte", "units/w40k/dark_eldar/archon.xml", "units/dark_eldar/dark_eldar_archon_t.png", 1600, A_MED, 12.5,
			R("Pistola de explosão", 40, 1600, ammo="pulse_heavy", snd="rail", vs=AT, Pierce=60), M("Klaive", 700, Hack=80, Pierce=15),
			desc="Herói: senhor de uma Cabala."),
		# Lote Dark Eldar (modelos Tripo do usuário): Hemónculo e Flagelador.
		haemonculus=U("Hemónculo", "units/w40k/dark_eldar/haemonculus.xml", "units/dark_eldar/dark_eldar_haemonculus_t.png", 1300, A_MED, 11.0, None,
			M("Bisturi e agulhas", 800, Hack=30, Poison=10), heal=(14, 9, 1500), regen=2.0,
			desc="Herói: mestre-torturador do Coven. Refaz a carne dos aliados por perto (cura) e a própria (regenera)."),
		scourge=U("Flagelador", "units/w40k/dark_eldar/scourge.xml", "units/dark_eldar/dark_eldar_scourge_t.png", 170, A_LIGHT, 15.5,
			R("Carabina de estilhaços", 60, 600, ammo="rifle", snd="splinter", Pierce=10, Poison=3), M("Garras", 900, Hack=8),
			desc="Caçador alado de Commorragh: plana sobre o campo com as asas e atira estilhaços envenenados; rápido e frágil, enxerga longe.",
			jet=J("wings", "rifle", (3.4, 0.8, 1.6))),
		# Warp Beast: o Bio-Dragão do mars_wars (modelo Tripo do usuário).
		warp_beast=U("Warp Beast", "units/dark_eldar/warp_beast.xml", "units/dark_eldar/dark_eldar_warp_beast.png", 2400, (14, 12, 8), 9.0,
			R("Fogo da Disformidade", 45, 4000, ammo="dragon", snd="flame", splash=(6, {"Fire": 20}), Fire=40, Crush=20),
			M("Garras e presas", 2000, rng=7, Hack=45, Crush=25), kind="walker",
			desc="Fera da Disformidade criada nos laboratórios dos Hemónculos: cospe fogo roxo e dourado de longe e despedaça quem chega perto."),
	),
	squads=dict(
		squad_kabalites=S("Guerreiros da Cabala", "Fuzis de estilhaços envenenados; a lança escura é a arma especial.",
			[("kabalite", 7), ("trueborn", 1)], 4, (180, 0), (25, 0), at="hq", profile="skirmisher"),
		squad_wyches=S("Culto das Bruxas", "Gladiadoras das arenas: as mais rápidas no corpo a corpo.", [("wych", 8)], 4, (240, 30), (35, 5), tier=1),
		squad_scourges=S("Flageladores", "Caçadores alados: pairam sobre o campo e atiram de cima. Cresce até seis.",
			[("scourge", 6)], 3, (300, 80), (55, 15), tier=2, profile="skirmisher"),
		squad_incubi=S("Templo dos Íncubos", "Mercenários de klaive: partem armaduras.", [("incubus", 5)], 3, (380, 140), (95, 35), tier=2),
	),
	# Sem a Barca de Ataque (a carruagem saiu do mod): a Forja Sombria treina a Warp Beast.
	vehicles=dict(warp_beast=V("warp_beast", (400, 250), tier=2, pop=6, time=50)),
	heroes=dict(archon=dict(cost=(320, 80), at="hq", tier=1), haemonculus=dict(cost=(260, 90), at="armory", tier=2)),
	relic=dict(),
	builder="slave",
	powers=dict(arsenal=[("orbital_saturation", 220, "special/dow/powers/dark_eldar_shards", "Chuva de Estilhaços",
		"Caças Razorwing de Commorragh despejam estilhaços envenenados sobre a área escolhida. Não ferem os seus.", None, None, "shards")],
		armory=[("sandstorm", 170, "special/dow/powers/dark_eldar_darkness", "Véu da Escuridão",
		"Uma nuvem de trevas de Commorragh cobre o ponto escolhido e vai à deriva: lá dentro o inimigo quase não enxerga nem acerta, e raios violeta o atingem.",
		None, None, "darkness")],
		barracks=[("tunnel", 150, "special/dow/webway_exit", "Portal da Cidade Sombria",
		"Um portal se abre no ponto escolhido e dele salta um esquadrão.", ["squad_kabalites", "squad_wyches"])]),
	names=dict(hq="Fortaleza da Cabala", barracks="Salão de Sangue", generator="Gerador de Plasma", thermo="Gerador Termoplasma",
		armory="Laboratório do Hemónculo", stable="Forja Sombria", arsenal="Arena do Culto das Bruxas", turret="Torre do Ódio",
		at_turret="Gaiola de Almas", fortress="Fortaleza de Commorragh", aerodrome="Doca Aérea", listening_post="Câmara dos Escravos",
		mine="Minas de Espinhos"),
	# Prédios Tripo do usuário (darkeldar_01/02.zip; tools/models/tripo_kits.py,
	# textura reassada por peça): sem a fortaleza. A Arena é a estrutura de
	# nível; a Gaiola de Almas, a torre antitanque; a Câmara dos Escravos, o
	# posto de escuta dos pontos estratégicos.
	roles=["hq", "barracks", "generator", "thermo", "armory", "stable", "arsenal", "turret", "at_turret"],
	structures=dict(hq="dark_eldar_kabal_fortress", barracks="dark_eldar_hall_of_blood", generator="dark_eldar_plasma_generator",
		thermo="dark_eldar_thermo_plasma", armory="dark_eldar_haemonculus_lab", stable="dark_eldar_dark_foundry",
		arsenal="dark_eldar_wych_arena", turret="dark_eldar_tower_of_loathing", at_turret="dark_eldar_soul_cage",
		listening_post="dark_eldar_slave_chamber"),
	tooltips=dict(
		hq="Fortaleza da Cabala: o trono do Arconte. Treina o Escravo Construtor, os Guerreiros da Cabala e o Arconte; pesquisa os Níveis 2 e 3. Gera 2 de Requisição por segundo.",
		barracks="Salão de Sangue: treina os cultos e templos: Bruxas, Flageladores e Íncubos.",
		generator="Gerador de Plasma: a esfera violeta queima almas roubadas. 1 de Energia por segundo. Limite de 4, mais 2 por Quartel-General.",
		thermo="Gerador Termoplasma (Nível 2): fornalhas de plasma; 3 de Energia por segundo. Limite de 2.",
		armory="Laboratório do Hemónculo: tanques de carne e de venenos; treina o Hemónculo e pesquisa melhorias de armas e armaduras. Exigido pelo Nível 2.",
		stable="Forja Sombria: os guindastes de Commorragh montam as feras e máquinas de guerra; treina a Warp Beast.",
		arsenal="Arena do Culto das Bruxas (Nível 2): o sangue das arenas alimenta a Cabala. Exigida pelo Nível 3; libera a Chuva de Estilhaços.",
		turret="Torre do Ódio: o olho violeta dispara estilhaços na infantaria que chega perto.",
		at_turret="Gaiola de Almas (Nível 2): o cristal solta raios de almas que perfuram blindados."),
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
		# Humanos do Caos (modelos Tripo do usuário, lote 2026-12-17): Herege
		# trabalhador (o construtor), Cultista (chaos_human_warrior) e Miliciano.
		heretic=U("Herege", "units/w40k/chaos/heretic.xml", "units/chaos/chaos_heretic_t.png", 160, A_GUARD, 9.5,
			R("Pistola laser", 40, 1000, Pierce=6), desc="Escravo que abre as fendas por onde as estruturas chegam."),
		cultist=U("Cultista", "units/w40k/chaos/cultist.xml", "units/chaos/chaos_warrior_t.png", 100, A_GUARD, 10.0,
			R("Fuzil laser", 60, 1300, Pierce=8), M("Faca", 900, Hack=8)),
		militia=U("Miliciano Caótico", "units/w40k/chaos/militia.xml", "units/chaos/chaos_militia_t.png", 130, A_GUARD, 10.0,
			R("Fuzil laser", 75, 1200, Pierce=10), M("Baioneta", 1000, Hack=9),
			desc="Rebelde de um mundo caído: o fuzil laser e o uniforme da antiga Força de Defesa Planetária."),
		# Exterminador do Caos (modelo Tripo do usuário): só a Legião Negra (tools/dow/legions.py tira das outras).
		chaos_terminator=U("Exterminador do Caos", "units/w40k/chaos/chaos_terminator.xml", "units/chaos/chaos_terminator_t.png", 1000, A_TERM, 8.5,
			R("Bolter combinado", 75, 500, ammo="bolt", snd="bolt", Pierce=30, Crush=10), M("Punho de combate", 1400, Crush=65, Hack=10),
			desc="Veterano da Longa Guerra em armadura tática dreadnought: a elite de Abaddon."),
		chaos_marine=U("Fuzileiro do Caos", "units/w40k/chaos/chaos_marine.xml", "chaos/r0c1.png", 420, A_MARINE, 10.5,
			R("Bolter", 70, 800, ammo="bolt", snd="bolt", Pierce=20, Crush=5), M("Coronhada", 1000, Hack=18, Crush=8)),
		havoc=U("Havoc", "units/w40k/chaos/havoc.xml", "chaos/r0c2.png", 430, A_MARINE, 9.5,
			R("Lança-mísseis", 95, 3200, ammo="rocket", snd="cannon", splash=(4, {"Crush": 15}), vs=AT, minr=6, Pierce=45, Crush=30)),
		berserker=U("Berserker de Khorne", "units/w40k/chaos/berserker.xml", "khorne/r0c1.png", 480, A_MARINE, 13.5,
			R("Pistola bolt", 35, 1000, ammo="bolt", snd="bolt", Pierce=14, Crush=4), M("Machado-serra", 900, Hack=55, Pierce=8),
			desc="Corre atirando com a pistola bolt e chega no machado-serra.", charge=(1000, 8)),
		# Lote do Caos (modelos Tripo do usuário): Possuídos, Horrores, Obliteradores
		# (no lugar dos Exterminadores do Caos), Senhor, Feiticeiro, Devorador de Sangue,
		# Príncipe-Demônio alado, Profanador, Predator, Rhino (o Hell Talon é poder do Fosso).
		possessed=U("Possuído", "units/w40k/chaos/possessed.xml", "units/chaos/chaos_possessed_t.png", 620, A_MARINE, 13.0, None,
			M("Garras mutantes", 850, Hack=50, Pierce=10), desc="Fuzileiro tomado por um demônio: rápido e brutal no corpo a corpo.", regen=2),
		horror=U("Horror Rosa", "units/w40k/chaos/horror.xml", "units/chaos/chaos_horror_t.png", 200, A_LIGHT, 10.0,
			R("Fogo da Disformidade", 30, 700, ammo="flame", snd="flame", splash=(5, {"Fire": 10}), Fire=16), M("Garras", 800, Hack=9),
			desc="Demônio de Tzeentch: cospe o fogo da disformidade em leque."),
		obliterator=U("Obliterador", "units/w40k/chaos/obliterator.xml", "units/chaos/chaos_obliterator_t.png", 1100, A_TERM, 8.0,
			R("Canhão-braço", 80, 600, ammo="heavy", snd="bolt", splash=(3, {"Crush": 10}), vs=AT, Pierce=30, Crush=15),
			M("Garras de força", 1400, rng=5.5, Hack=60, Crush=40), desc="Fuzileiro fundido ao vírus tecnológico: as armas brotam da carne."),
		lord=U("Senhor do Caos", "units/w40k/chaos/lord.xml", "units/chaos/chaos_lord_t.png", 2000, A_TERM, 10.0,
			R("Pistola bolt", 40, 1000, ammo="bolt", snd="bolt", Pierce=16, Crush=4), M("Machado demoníaco", 1100, Hack=90, Crush=20),
			desc="Herói: campeão dos Deuses Sombrios. Corre atirando com a pistola bolt e chega no machado demoníaco.", charge=(1000, 8)),
		sorcerer=U("Feiticeiro do Caos", "units/w40k/chaos/sorcerer.xml", "units/chaos/chaos_sorcerer_t.png", 1600, A_TERM, 10.5,
			R("Raio da disformidade", 55, 1800, ammo="pulse_heavy", snd="rail", splash=(4, {"Fire": 15}), Fire=40, Crush=15),
			M("Cajado de força", 900, Hack=40, Crush=15), desc="Herói: sacerdote sombrio. Raios da disformidade de longe, cajado de força de perto."),
		helbrute=U("Helbrute do Caos", "units/w40k/chaos/helbrute.xml", "units/chaos/ch_helbrute.png", 2100, A_WALKER, 8.0,
			R("Canhão Reaper", 60, 700, ammo="heavy", snd="bolt", vs=AT, Pierce=20, Crush=6), M("Punho de energia", 1700, rng=6, splash=(4, {"Crush": 30}), Crush=70),
			kind="walker", desc="Dreadnought corrompido, enlouquecido dentro do sarcófago: canhão Reaper contra blindados e prédios, punho para quebrar a linha."),
		chaos_rhino=U("Rhino do Caos", "vehicle/chaos/chaos_rhino.xml", "units/chaos/chaos_rhino.png", 1800, A_TANK, 12.0,
			R("Bolter combinado", 75, 500, ammo="bolt", snd="bolt", Pierce=22, Crush=6), kind="vehicle",
			desc="Transporte blindado: leva um esquadrão inteiro para a linha de frente."),
		chaos_predator=U("Predator do Caos", "vehicle/chaos/chaos_predator.xml", "units/chaos/chaos_predator.png", 2600, A_TANK, 9.0,
			R("Autocanhão e canhões laser", 90, 2500, ammo="cannon", snd="cannon", splash=(4, {"Crush": 20}), vs=AT, Pierce=40, Crush=50),
			kind="vehicle", desc="Tanque de apoio das Legiões Traidoras."),
		defiler=U("Profanador", "units/w40k/chaos/defiler.xml", "units/chaos/chaos_defiler.png", 2600, A_HEAVY, 7.5,
			R("Canhão de batalha", 100, 4200, ammo="cannon", snd="cannon", splash=(6, {"Crush": 35}), vs=AT, minr=10, Pierce=40, Crush=80),
			M("Garras", 1600, rng=7, Hack=60, Crush=40), kind="walker"),
		daemon_prince=U("Príncipe-Demônio", "units/w40k/chaos/daemon_prince.xml", "units/chaos/chaos_daemon_prince_t.png", 4500, (22, 24, 10), 10.5, None,
			M("Espada demoníaca", 1300, rng=6, splash=(4, {"Crush": 25}), vs=AT, Hack=90, Crush=50), kind="walker",
			desc="Herói: o campeão ascendido, de asas e espada demoníaca."),
		bloodthirster=U("Devorador de Sangue", "units/w40k/chaos/daemon.xml", "units/chaos/chaos_bloodthirster_t.png", 6500, (22, 24, 10), 10.0, None,
			M("Machado de Khorne", 1500, rng=7, splash=(5, {"Crush": 35}), vs=AT, Hack=110, Crush=60), kind="walker",
			desc="Demônio maior de Khorne: a unidade suprema do Caos."),
	),
	squads=dict(
		squad_cultists=S("Bando de Cultistas", "Fanáticos baratos com fuzis laser roubados. Cresce até dez.",
			[("cultist", 9)], 5, (150, 0), (16, 0), at="hq", profile="skirmisher"),
		squad_militia=S("Milícia Caótica", "Rebeldes de um mundo caído com fuzis laser: mais disciplinados que os cultistas. Cresce até dez.",
			[("militia", 10)], 5, (200, 0), (20, 0), tier=1, profile="skirmisher"),
		squad_terminators=S("Exterminadores do Caos", "A elite da Legião Negra em armadura tática dreadnought: bolters combinados e punhos de combate.",
			[("chaos_terminator", 5)], 3, (580, 260), (175, 75), tier=3, profile="defense", time=40),
		squad_marines=S("Fuzileiros do Caos", "Traidores de dez mil anos; o Havoc leva o lança-mísseis.",
			[("chaos_marine", 6), ("havoc", 2)], 4, (320, 0), (65, 0), tier=1),
		squad_berserkers=S("Berserkers de Khorne", "Sangue para o Deus do Sangue!", [("berserker", 6)], 3, (380, 100), (90, 20), tier=2),
		squad_possessed=S("Possuídos", "Fuzileiros tomados por demônios: garras, tentáculos e regeneração.", [("possessed", 5)], 3, (420, 120),
			(100, 25), tier=2),
		squad_horrors=S("Horrores Rosados", "Demônios de Tzeentch que cospem o fogo da disformidade. Cresce até oito.", [("horror", 8)], 4, (240, 80),
			(30, 10), tier=1, profile="skirmisher"),
		squad_obliterators=S("Obliteradores", "Fuzileiros fundidos ao vírus tecnológico: canhões-braço contra tudo o que se mexe.",
			[("obliterator", 4)], 2, (620, 300), (220, 90), tier=3, profile="defense", time=40),
	),
	vehicles=dict(chaos_rhino=V("chaos_rhino", (200, 60), tier=1, pop=3, time=25, garrison=8), helbrute=V("helbrute", (320, 220), tier=2, pop=5),
		chaos_predator=V("chaos_predator", (380, 300), tier=2, pop=6), defiler=V("defiler", (440, 340), tier=3, pop=7)),
	heroes=dict(lord=dict(cost=(300, 60), at="hq", tier=1), sorcerer=dict(cost=(280, 100), at="barracks", tier=2),
		daemon_prince=dict(cost=(700, 500), at="arsenal", tier=3)),
	# Aeronave própria (modelo Tripo do usuário, hell_talon.zip).
	relic=dict(bloodthirster=V("bloodthirster", (900, 650), at="fortress", tier=3, pop=12, time=90)),
	air_strikes=[
		dict(key="hell_talon", at="stable", actor="vehicle/chaos/hell_talon.xml", cooldown=170, tech="phase_city", mission="air_patrol",
			name="Patrulha de Hell Talons", speed=55, altitude=26, orbit=45, rng=90, patrol={'duration': 45, 'interval': 2400, 'air': 150, 'ground': 70, 'splash': 35, 'splash_range': 6, 'projectile': 'props/units/weapons/ammo/tracer_cannon.xml'},
			tip="Dois Hell Talons decolam do Fosso Mecânico, circulam sobre o ponto escolhido por 45 s com autocanhões e bombas infernais, e voltam."),
	],
	builder="heretic",
	powers=dict(arsenal=[("sandstorm", 230, "special/dow/powers/chaos_warp_storm", "Tempestade Disforme",
		"A Disformidade transborda no ponto escolhido: uma tempestade púrpura vai à deriva, e os raios profanos só atingem os inimigos.", None, None, "warp_storm")],
		armory=[("special_1", 170, "special/dow/powers/chaos_hellfire", "Fogo Infernal da Frota Negra",
		"A Frota Negra em órbita despeja fogo infernal sobre a área: projéteis vermelhos que incendeiam tudo, inclusive os seus.",
		None, "orbital_saturation", "hellfire")],
		barracks=[("tunnel", 160, "special/dow/warp_rift", "Fenda Disforme",
		"Uma fenda se abre no ponto escolhido e dela sai um bando.", ["squad_cultists", "squad_marines"])]),
	names=dict(hq="Templo do Caos", barracks="Templo Profano", generator="Gerador Profano", thermo="Gerador Disforme",
		armory="Armaria do Caos", stable="Fosso Mecânico", arsenal="Círculo Sacrificial", turret="Torre de Bólter Profano",
		fortress="Fosso dos Demônios", listening_post="Torre de Escuta Profana", mine="Minas Profanas"),
	# Só os prédios do Caos do usuário (Tripo3D, tools/models/tripo_structures.py):
	# sem a torre antitanque. O Círculo Sacrificial é a estrutura de nível
	# (Nível 2, libera o 3); o Fosso dos Demônios (Nível 3) invoca o Devorador
	# de Sangue. A torre tem a arma separada da base (gira para o alvo).
	roles=["hq", "barracks", "generator", "thermo", "armory", "stable", "arsenal", "turret", "fortress"],
	structures=dict(hq="chaos_stronghould", barracks="chaos_temple_barracks", generator="chaos_reator_lvel_01",
		thermo="chaos_reator_level_02", armory="chaos_armory", stable="chaos_mechanical_pit", arsenal="chaos_sacrificial_cicle",
		turret="chaos_chaos_bolter_tower", fortress="chaos_daemon_pit_portal", listening_post="chaos_listerning_tower"),
	tooltips=dict(
		stable="Fosso Mecânico: forja dos veículos e máquinas demoníacas: Rhino, Helbrute, Predator e Profanador. Poder (Nível 3): Patrulha de Hell Talons.",
		arsenal="Círculo Sacrificial (Nível 2): sangue derramado para os Deuses Sombrios. Exigido pelo Nível 3; treina o Príncipe-Demônio e libera a Tempestade Disforme.",
		fortress="Fosso dos Demônios (Nível 3): um portal para a Disformidade. Invoca o Devorador de Sangue.",
		turret="Torre de Bólter Profano: o bólter pesado gira sobre a base e segue os inimigos. Segura a infantaria."),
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
		scarab=U("Escaravelho Construtor", "units/necron/scarab.xml", "necrons/r2c0.png", 300, A_NECRON, 9.0, None,
			M("Mandíbulas", 1000, Hack=10), regen=1.0, desc="Escaravelho canóptico: desperta as estruturas da rocha."),
		warrior=U("Guerreiro Necron", "units/w40k/necron/warrior.xml", "necrons/r0c0.png", 210, A_NECRON, 8.0,
			R("Esfolador gauss", 65, 1350, ammo="gauss", snd="gauss", Pierce=13, Hack=3), M("Coronhada", 1000, Hack=12), regen=0.5),
		immortal=U("Imortal", "units/w40k/necron/immortal.xml", "necrons/r0c1.png", 330, (7, 11, 5), 8.0,
			R("Desintegrador gauss", 75, 1400, ammo="gauss", snd="gauss", vs=("Vehicle", 1.5), Pierce=22, Hack=6), M("Coronhada", 1000, Hack=14), regen=0.6),
		flayed=U("Esfolado", "units/w40k/necron/flayed.xml", "necrons/r0c3.png", 200, A_NECRON, 11.5, None,
			M("Garras esfoladoras", 800, Hack=20, Pierce=4), regen=0.5),
		lord=U("Senhor Necron", "units/w40k/necron/lord.xml", "necrons/r1c3.png", 1900, (10, 16, 8), 8.5,
			R("Cajado de luz", 80, 900, ammo="gauss", snd="gauss", splash=(3, {"Fire": 8}), Pierce=26, Fire=8),
			M("Gadanha de guerra", 1300, rng=5.5, splash=(3, {"Hack": 30}), Hack=70, Pierce=18), regen=2.0, desc="Herói: nobre de uma dinastia."),
		skorpekh=U("Destruidor Skorpekh", "units/w40k/necron/skorpekh.xml", "necrons/r2c3.png", 560, (9, 10, 7), 10.5, None,
			M("Lâminas hiperfásicas", 1200, rng=5.0, splash=(2.5, {"Hack": 16}), Hack=48, Pierce=10), regen=0.6,
			desc="Destruidor sobre pernas de aranha: lâminas hiperfásicas no lugar das mãos."),
		destroyer=U("Destruidor Pesado", "units/necron/destroyer.xml", "necrons/r3c0.png", 900, (12, 16, 8), 11.0,
			R("Canhão gauss pesado", 85, 2600, ammo="gauss_heavy", snd="gauss", vs=AT, Pierce=55, Hack=10), kind="hover", regen=1.0,
			desc="Destruidor sobre a base flutuante: o canhão gauss pesado atravessa blindagem."),
		void_dragon=U("Dragão do Vácuo", "units/necron/void_dragon.xml", "necrons/void_dragon.png", 5000, (20, 26, 12), 9.0,
			R("Lança do Vácuo", 90, 1500, ammo="gauss_heavy", snd="gauss", splash=(4, {"Fire": 20}), vs=AT, Pierce=45, Fire=25),
			M("Garras e lança", 1500, rng=7, splash=(4, {"Hack": 40}), Hack=90, Pierce=20), kind="hover", regen=3.0,
			desc="Fragmento do C'tan das máquinas, preso em necrodermes: ninguém resiste à Lança do Vácuo."),
		tomb_spyder=U("Aranha Canóptica", "units/w40k/necron/tomb_spyder.xml", "necrons/r2c2.png", 1700, A_WALKER, 9.0,
			R("Projetor de partículas", 70, 900, ammo="gauss", snd="gauss", splash=(3, {"Fire": 8}), Pierce=20, Fire=12),
			M("Pisotear", 1800, rng=6, Crush=70), kind="vehicle", regen=1.2),
		monolith=U("Monólito", "units/w40k/necron/monolith.xml", "necrons/r3c3.png", 4500, A_TANK, 5.0,
			R("Raio mortal", 100, 3000, ammo="gauss_heavy", snd="gauss", splash=(6, {"Fire": 35}), vs=AT, Pierce=40, Fire=40), kind="vehicle", regen=2.5,
			desc="Fortaleza voadora com o raio mortal."),
	),
	squads=dict(
		squad_warriors=S("Falange de Guerreiros", "Esfoladores gauss e corpos que se reconstroem. Cresce até dez.",
			[("warrior", 10)], 5, (280, 0), (45, 0), at="hq", profile="defense"),
		squad_flayed=S("Esfolados", "Necrons enlouquecidos pela maldição da carne.", [("flayed", 6)], 3, (290, 70), (60, 12), tier=1),
		squad_skorpekh=S("Destruidores Skorpekh", "Destruidores que vivem para matar: corpo a corpo rápido e devastador.",
			[("skorpekh", 3)], 2, (360, 140), (135, 50), at="stable", tier=2, profile="assault"),
		squad_immortals=S("Imortais", "Guarda de elite com blasters gauss.", [("immortal", 6)], 3, (400, 180), (95, 40), at="stable", tier=2, profile="defense"),
	),
	vehicles=dict(tomb_spyder=V("tomb_spyder", (300, 200), tier=2, pop=5),
		destroyer=V("destroyer", (240, 160), tier=2, pop=3)),
	heroes=dict(lord=dict(cost=(360, 100), at="hq", tier=1)),
	# Relíquia: um por vez (Monólito ou Dragão do Vácuo).
	relic=dict(monolith=V("monolith", (900, 700), at="fortress", tier=3, pop=12, time=90),
		void_dragon=V("void_dragon", (1000, 800), at="fortress", tier=3, pop=12, time=100)),
	builder="scarab",
	autobuild=0.35,
	powers=dict(barracks=[("tunnel", 120, "special/necron/tomb_exit", "Despertar das Tumbas",
		"Uma tumba se abre no ponto escolhido e dela emerge uma falange.", ["squad_warriors", "squad_immortals"])],
		armory=[("special_1", 150, "special/dow/powers/necron_lance", "Feixe de Transposição",
		"Uma nave tumular em órbita varre o ponto escolhido com um feixe verde que desfaz a matéria.",
		None, "orbital_laser", "lance")],
		arsenal=[("orbital_saturation", 240, "special/dow/powers/necron_celestial", "Tempestade Celestial",
		"Naves tumulares em órbita disparam uma salva de raios gauss sobre a área escolhida.", None, None, "celestial")]),
	# Papéis como na wiki de Dawn of War (Necrons): o Monólito é a base, o
	# Núcleo de Invocação desperta a infantaria, o Maior as tropas fortes.
	names=dict(hq="Monólito Adormecido", barracks="Núcleo de Invocação", generator="Gerador de Plasma", thermo="Gerador Termoplasma",
		armory="Arquivo Proibido", stable="Núcleo de Invocação Maior", arsenal="Núcleo de Energia", turret="Torre Gauss",
		at_turret="Pilone de Lança Gauss", fortress="Cripta da Restauração", aerodrome="Portal Celestial", listening_post="Obelisco",
		mine="Escaravelhos Ocultos"),
	tooltips=dict(
		hq="Monólito Adormecido: o coração da base. Desperta o Construtor Canóptico, a Falange de Guerreiros e o Senhor Necron; pesquisa os Níveis 2 e 3. Gera 2 de Requisição por segundo.",
		barracks="Núcleo de Invocação: desperta a infantaria (Guerreiros e Esfolados). Abre as tumbas no ponto escolhido (Despertar das Tumbas).",
		generator="Gerador de Plasma: 1 de Energia por segundo. Limite de 4, mais 2 por Monólito.",
		thermo="Gerador Termoplasma: 3 de Energia por segundo. Limite de 2.",
		armory="Arquivo Proibido: guarda os artefatos da dinastia; pesquisa melhorias de armas e corpos. Exigido pelo Nível 2.",
		stable="Núcleo de Invocação Maior (Nível 2): desperta as tropas fortes: Imortais, Destruidores Skorpekh, Destruidores Pesados e a Aranha Canóptica.",
		arsenal="Núcleo de Energia: alimenta as armas mais poderosas. Exigido pelo Nível 3; libera a Tempestade Celestial.",
		turret="Torre Gauss: defesa contra infantaria.",
		at_turret="Pilone de Lança Gauss: raios que atravessam blindagem.",
		fortress="Cripta da Restauração (Nível 3): desperta o Monólito, a arma suprema móvel com um canhão gauss de cada lado, ou o Dragão do Vácuo, fragmento de um C'tan."),
	models=dict(fortress="arsenal", thermo="field"),
	tint=None,
)

# ======================================================================= #
FACTIONS["tau"] = dict(
	name="Império Tau", group="Xenos", emblem="tau.png", kit="tau", mode="build",
	history="Pelo Bem Maior: armas de pulso de longo alcance, drones e trajes de batalha. Auxiliares Kroot e Vespid lutam ao lado da Casta do Fogo.",
	bonuses=[("Pelo Bem Maior", "O melhor alcance da galáxia."),
		("Auxiliares", "Kroot (a pé, em Knarlocs e Krootox) e Vespid completam o exército.")],
	ai=["Seita de Vior'la", "Seita de T'au", "Seita de Sa'cea", "Enclave de Farsight", "Seita de Dal'yth"],
	units=dict(
		drone=U("Drone Construtor", "units/w40k/tau/drone.xml", "tau/r1c3.png", 200, A_LIGHT, 13.0,
			R("Carabina de pulso", 50, 900, ammo="pulse", snd="pulse", Pierce=8), desc="Ergue e repara as estruturas da Casta da Terra."),
		# Drone de combate (modelo Tripo do usuário, servitor_and_drone_weapon.zip):
		# acompanha a Equipe de Fogo, ou é treinado sozinho.
		combat_drone=U("Drone de Combate", "units/drones/tau_gun_drone.xml", "units/drones/tau_gun_drone.png", 160, A_LIGHT, 15.0,
			R("Carabinas de pulso gêmeas", 60, 900, ammo="pulse", snd="pulse", Pierce=11), None, classes=DRONE, vision=100,
			desc="Drone MV1 com duas carabinas de pulso: voa ao lado dos Guerreiros do Fogo e cobre o avanço."),
		fire_warrior=U("Guerreiro do Fogo", "units/w40k/tau/fire_warrior.xml", "tau/r0c0.png", 140, A_LIGHT, 10.0,
			R("Fuzil de pulso", 85, 1100, ammo="pulse", snd="pulse", Pierce=16), M("Coronhada", 1000, Hack=6)),
		pathfinder=U("Desbravador", "units/w40k/tau/pathfinder.xml", "tau/r0c2.png", 130, A_LIGHT, 10.5,
			R("Fuzil de trilho", 120, 3500, ammo="pulse_heavy", snd="rail", vs=("Vehicle", 2.0), prep=600, Pierce=70)),
		kroot=U("Caçador Kroot", "units/w40k/tau/kroot.xml", "tau/r0c3.png", 180, A_LIGHT, 12.5,
			R("Fuzil kroot", 60, 1200, ammo="rifle", snd="rifle", Pierce=12), M("Lâminas do fuzil", 850, Hack=18)),
		vespid=U("Vespid Stingwing", "units/w40k/tau/vespid.xml", "tau/r1c0.png", 160, A_LIGHT, 13.5,
			R("Blaster de nêutrons", 55, 1000, ammo="pulse", snd="pulse", Pierce=18, Crush=4), M("Garras", 800, Hack=9),
			jet=J("wings", "tau", (3.0, 0.8, 1.6))),
		breacher=U("Rompedor Blindado", "units/w40k/tau/breacher.xml", "tau/r0c1.png", 320, A_MED, 9.0,
			R("Rifle de pulso pesado", 60, 900, ammo="pulse", snd="pulse", Pierce=22), M("Coronhada", 1000, Hack=12)),
		commander=U("Shas'el", "units/w40k/tau/commander.xml", "tau/r2c1.png", 1500, A_MED, 10.5,
			R("Fuzil de pulso", 85, 600, ammo="pulse", snd="pulse", Pierce=24), M("Coronhada", 1000, Hack=14), desc="Herói: oficial veterano da Casta do Fogo."),
		crisis=U("Traje Crisis XV8", "units/tau/xv8.xml", "units/tau/xv8_crisis.png", 1300, A_WALKER, 10.0,
			R("Canhão de rajada", 75, 250, ammo="pulse", snd="pulse", Pierce=12), kind="walker", jet=J("suit", "rifle", (5.0, 1.8, 0.7))),
		battlesuit=U("Traje Broadside", "units/tau/broadside.xml", "units/tau/broadside.png", 2400, A_HEAVY, 8.0,
			R("Canhão de trilho pesado", 120, 4500, ammo="pulse_heavy", snd="rail", vs=AT, minr=8, Pierce=120, Crush=60), kind="walker"),
		# Lote de 2026-12-27 (tools/dow/tau_units.py).
		guevesa=U("Auxiliar Gue'vesa", "units/tau/guevesa.xml", "units/tau/guevesa.png", 120, A_LIGHT, 10.0,
			R("Fuzil de pulso Gue'vesa", 70, 1100, ammo="pulse", snd="pulse", Pierce=13), M("Coronhada", 1000, Hack=8),
			desc="Humano que abraçou o Bem Maior: tropa de linha barata com fuzil de pulso."),
		shasui=U("Guarda-Costas Shas'Ui", "units/tau/shasui.xml", "units/tau/bodyguard.png", 420, A_MED, 9.5,
			R("Fuzil de pulso", 75, 900, ammo="pulse", snd="pulse", Pierce=22), M("Coronhada", 1000, Hack=14),
			desc="Veterano de armadura pesada que protege os comandantes da Casta do Fogo."),
		stealth=U("Traje Stealth XV15", "units/tau/stealth.xml", "units/tau/stealth.png", 520, A_MED, 11.5,
			R("Canhão de rajada", 65, 300, ammo="pulse", snd="pulse", Pierce=12),
			desc="Traje de infiltração com campo de camuflagem: chega perto sem ser visto e despeja rajadas."),
		ethereal=U("Etéreo", "units/tau/ethereal.xml", "units/tau/ethereal.png", 1200, A_LIGHT, 9.5,
			R("Onda do Tau'va", 50, 1600, ammo="pulse_heavy", snd="pulse", splash=(3, {"Pierce": 12}), Pierce=30), heal=(20, 8, 2000),
			desc="Herói: líder espiritual dos T'au. Inspira e cura as tropas em volta."),
		walker_tank=U("Tanque Andador", "units/tau/walker_tank.xml", "tau/walker_tank.png", 3200, A_TANK, 8.5,
			R("Canhão de íons", 100, 2200, ammo="pulse_heavy", snd="rail", splash=(4, {"Fire": 15}), vs=AT, Pierce=60, Fire=15), kind="walker",
			desc="Plataforma de quatro pernas da Casta da Terra: canhão de íons na torre."),
		# Veículos antigravitacionais (modelos Tripo do usuário, um GLB com os
		# quatro: refs/vehicles/tau/; tools/models/tripo_structures.py).
		attack_drone=U("Drone de Ataque", "vehicle/tau/attack_drone.xml", "units/tau/attack_drone.png", 240, A_LIGHT, 17.0,
			R("Carabinas de pulso gêmeas", 70, 800, ammo="pulse", snd="pulse", Pierce=12), None, classes=DRONE, vision=110,
			desc="Drone de ataque: rápido, frágil e sempre em bando."),
		devilfish=U("Devilfish", "vehicle/tau/devilfish.xml", "units/tau/devilfish.png", 2200, A_TANK, 15.0,
			R("Canhão de rajada", 75, 350, ammo="pulse", snd="pulse", Pierce=12), kind="vehicle",
			desc="Transporte antigravitacional: leva até 10 soldados ao combate e os cobre com o canhão de rajada."),
		skyray=U("Skyray", "vehicle/tau/skyray.xml", "units/tau/skyray.png", 1800, A_TANK, 14.0,
			R("Mísseis buscadores", 150, 3800, ammo="rocket", snd="cannon", splash=(3, {"Crush": 20}), vs=AT, minr=10, prep=500,
				Pierce=90, Crush=40), kind="vehicle",
			desc="Canhoneira de mísseis buscadores guiados por marcadores de luz: destrói blindados e aeronaves de muito longe."),
		harbinger=U("Drone Harbinger", "vehicle/tau/harbinger.xml", "units/tau/harbinger.png", 3200, A_TANK, 10.0,
			R("Enxame de drones de pulso", 95, 300, ammo="pulse", snd="pulse", Pierce=16), kind="vehicle", regen=6,
			desc="Plataforma pesada da Casta da Terra: o enxame de drones varre a infantaria e repara o próprio casco."),
		# Lote 2 (refs/vehicles/tau/TAU_UNITS_VEIC_02.glb): o canhão de trilho
		# é a torre (gen_dow: torre separada do casco, gira sozinha).
		# Montarias Kroot (o mesmo GLB; tools/fps/rig/rig_creature.py tau_krootox
		# e tau_knarloc, pele com pesos suavizados nas juntas).
		krootox=U("Krootox", "units/tau/krootox.xml", "units/tau/tau_krootox.png", 900, A_MED, 9.5,
			R("Canhão kroot", 90, 2600, ammo="cannon", snd="cannon", splash=(3, {"Crush": 12}), vs=("Vehicle Structure", 1.5), Pierce=35, Crush=25),
			M("Punhos do krootox", 1500, rng=4, Hack=10, Crush=30), kind="cavalry",
			desc="Besta enorme dos Kroot: o atirador nas costas dispara o canhão kroot, e os punhos derrubam quem chegar perto."),
		knarloc=U("Cavaleiro Knarloc", "units/tau/knarloc.xml", "units/tau/tau_knarloc.png", 420, A_LIGHT, 16.0,
			mel=M("Bico e garras", 1100, rng=4, Hack=26, Pierce=6), kind="cavalry",
			desc="Kroot montado num Knarloc: cavalaria de choque rápida, que dilacera a infantaria."),
		hammerhead=U("Hammerhead", "vehicle/tau/hammerhead.xml", "units/tau/hammerhead.png", 2600, A_TANK, 13.0,
			R("Canhão de trilho", 110, 4200, ammo="pulse_heavy", snd="rail", splash=(2, {"Crush": 20}), vs=AT, minr=6, prep=700,
				Pierce=140, Crush=40), kind="vehicle",
			desc="Tanque antigravitacional de caça: o canhão de trilho na torre atravessa qualquer blindagem de muito longe."),
		shaso=U("Shas'O", "units/w40k/tau/shaso.xml", "tau/r2c3.png", 6500, (24, 32, 12), 8.5,
			R("Canhões de rajada", 80, 180, ammo="pulse", snd="pulse", vs=("Vehicle", 1.5), Pierce=16, Fire=4), kind="walker",
			desc="O comandante supremo em traje pesado: a unidade suprema dos Tau."),
	),
	squads=dict(
		squad_fire=S("Equipe de Fogo", "Guerreiros do Fogo com fuzis de pulso, cobertos por dois drones de combate. Cresce até oito guerreiros; o desbravador leva o fuzil de trilho.",
			[("combat_drone", 2), ("fire_warrior", 7), ("pathfinder", 1)], 6, (260, 0), (35, 0), at="hq", profile="skirmisher",
			leader="fire_warrior"),
		squad_kroot=S("Bando Kroot", "Mercenários rápidos: fuzis kroot e lâminas para o corpo a corpo.", [("kroot", 10)], 5, (200, 0), (22, 0), tier=1,
			at="auxiliary"),
		squad_vespid=S("Vespid Stingwing", "Auxiliares alados com blasters de nêutrons.", [("vespid", 6)], 3, (260, 60), (55, 12), at="hq", hq_only=True, tier=2),
		squad_breachers=S("Rompedores Blindados", "Infantaria pesada de abordagem.", [("breacher", 6)], 3, (320, 120), (70, 25), tier=2,
			profile="defense"),
		squad_knarloc=S("Cavaleiros Knarloc", "Kroot montados em Knarlocs: carga rápida, bicos e garras. Cresce até cinco.",
			[("knarloc", 5)], 3, (260, 40), (60, 10), at="auxiliary", tier=1, profile="assault", spacing=11.0),
		squad_krootox=S("Krootox", "Bestas de carga com o canhão kroot: artilharia leve que também briga de perto. Cresce até três.",
			[("krootox", 3)], 2, (320, 120), (120, 40), at="auxiliary", tier=2, profile="defense", spacing=13.0),
		squad_guevesa=S("Auxiliares Gue'vesa", "Humanos a serviço do Bem Maior: baratos e numerosos.", [("guevesa", 10)], 5, (170, 0), (18, 0),
			at="barracks"),
		squad_shasui=S("Guarda-Costas Shas'Ui", "Veteranos de armadura pesada: linha firme da Casta do Fogo.", [("shasui", 5)], 3, (320, 100),
			(60, 20), at="barracks", tier=2, profile="defense"),
		squad_stealth=S("Equipe Stealth XV15", "Trajes camuflados com canhões de rajada: infiltram e atacam pelas costas.", [("stealth", 3)], 2,
			(300, 120), (90, 40), at="stable", tier=1, profile="skirmisher"),
		squad_drones=S("Esquadrão de Drones", "Drones de ataque com carabinas de pulso gêmeas: batedores rápidos que flanqueiam a infantaria.",
			[("attack_drone", 6)], 3, (180, 60), (40, 12), at="stable", tier=1, profile="skirmisher"),
	),
	vehicles=dict(combat_drone_solo=V("combat_drone", (70, 25), at="barracks", tier=1, pop=1, time=12), crisis=V("crisis", (300, 180), tier=2, pop=5), battlesuit=V("battlesuit", (440, 320), tier=3, pop=7),
		walker_tank=V("walker_tank", (480, 340), tier=3, pop=8, time=55),
		devilfish=V("devilfish", (280, 140), tier=2, pop=4, garrison=10), skyray=V("skyray", (360, 260), tier=2, pop=5),
		harbinger=V("harbinger", (500, 360), tier=3, pop=8, time=55), hammerhead=V("hammerhead", (420, 320), tier=3, pop=6, time=50)),
	heroes=dict(commander=dict(cost=(300, 60), at="barracks", tier=1), ethereal=dict(cost=(350, 200), at="hq", tier=1)),
	relic=dict(shaso=V("shaso", (900, 650), at="fortress", tier=3, pop=12, time=90)),
	air_strikes=[
		dict(key="barracuda", at="stable", actor="vehicle/tau/barracuda.xml", cooldown=150, tech="phase_city", mission="air_patrol",
			name="Patrulha de Barracudas", speed=55, altitude=26, orbit=45, rng=90, patrol={'duration': 50, 'interval': 2200, 'air': 200, 'ground': 65, 'splash': 15, 'splash_range': 4, 'projectile': 'props/units/weapons/ammo/sam_interceptor.xml'},
			tip="Dois caças Barracuda decolam do Farol de Veículos e circulam sobre o ponto escolhido por 50 s: canhão de íons e mísseis buscadores, primeiro nas aeronaves, depois no chão. Voltam para pousar."),
	],
	builder="drone",
	powers=dict(arsenal=[("orbital_laser", 240, "special/orbital_laser", "Golpe Mont'ka",
		"Uma nave da Casta do Ar dispara contra o ponto escolhido.", None)],
		armory=[("special_1", 130, "special/dow/powers/tau_seekers", "Mísseis Buscadores",
		"Marcadores de luz guiam uma salva de mísseis buscadores disparada de longe: poucos mísseis, quase sem erro e sem fogo amigo.",
		None, "orbital_saturation", "seekers")],
		barracks=[("drop_pod", 150, "special/tau/orca", "Desembarque do Orca",
		"Um Orca desce em diagonal, pousa no ponto escolhido, desembarca uma equipe pela rampa e decola.", ["squad_fire", "squad_kroot"])],
		fortress=[("special_1", 300, "special/tau/manta", "Manta",
		"O Manta paira sobre o ponto por 30 s, bombardeando com canhões de íons e torretas, e vai embora. A defesa aérea pode abatê-lo.",
		None, "gunship", "manta", None, None, "phase_city")]),
	# Papéis como na wiki de Dawn of War (Tau): o Quadro faz construtores e
	# Vespid, a Caserna a Casta do Fogo e os Kroot, o Farol os trajes.
	names=dict(hq="Quartel-General do Quadro", barracks="Caserna Tau", generator="Gerador de Plasma", thermo="Gerador Termoplasma",
		armory="Caminho da Iluminação", stable="Farol de Veículos", arsenal="Posto de Comando Mont'ka", turret="Posto de Comando Kauyon",
		at_turret="Torre de Trilho", fortress="Centro de Coalizão", aerodrome="Plataforma Aérea", listening_post="Posto de Escuta",
		auxiliary="Centro de Moldagem Kroot", mine="Minas de Fótons"),
	# Prédios Tripo do usuário (tau01/02/03.zip; tools/models/tripo_kits.py,
	# textura reassada por peça): sem a torre de trilho. O Posto Kauyon é a
	# defesa (doutrina da emboscada paciente); o Centro de Moldagem Kroot, o
	# segundo quartel (papel auxiliary), treina os Kroot.
	roles=["hq", "barracks", "auxiliary", "generator", "thermo", "armory", "stable", "arsenal", "turret", "fortress"],
	structures=dict(hq="tau_cadre_hq", barracks="tau_fire_barracks", auxiliary="tau_kroot_center", generator="tau_plasma_generator",
		thermo="tau_thermo_plasma", armory="tau_path_enlightenment", stable="tau_vehicle_beacon", arsenal="tau_montka_post",
		turret="tau_kauyon_post", fortress="tau_coalition_center", listening_post="tau_listening_post"),
	tooltips=dict(
		hq="Quartel-General do Quadro: treina o Drone Construtor, a Equipe de Fogo, o Etéreo e os Vespid (Nível 2); pesquisa os Níveis 2 e 3. Gera 2 de Requisição por segundo.",
		barracks="Caserna Tau: treina a Equipe de Fogo com o Desbravador, os Auxiliares Gue'vesa, os Rompedores, os Guarda-Costas Shas'Ui e o Shas'el. Chama o Desembarque do Orca.",
		auxiliary="Centro de Moldagem Kroot: os Moldadores escolhem a carne que os Kroot devoram; treina o Bando Kroot, os Cavaleiros Knarloc e os Krootox (Nível 2).",
		generator="Gerador de Plasma: 1 de Energia por segundo. Limite de 4, mais 2 por Quadro.",
		thermo="Gerador Termoplasma: 3 de Energia por segundo. Limite de 2.",
		armory="Caminho da Iluminação: pesquisa as melhorias da Casta da Terra. Exigido pelo Nível 2.",
		stable="Farol de Veículos: o Esquadrão de Drones e a Equipe Stealth XV15; e monta o Devilfish, o Skyray e o Crisis XV8 (Nível 2), o Broadside, o Tanque Andador, o Hammerhead e o Drone Harbinger (Nível 3). Poder (Nível 3): Patrulha de Barracudas.",
		arsenal="Posto de Comando Mont'ka: doutrina do golpe mortal. Exigido pelo Nível 3; libera o Golpe Mont'ka.",
		turret="Posto de Comando Kauyon: doutrina da emboscada paciente; armas de pulso seguram a infantaria que chega perto.",
		fortress="Centro de Coalizão (Nível 3): reúne as castas, treina o Shas'O e chama o Manta."),
	tint=None,
)

# ======================================================================= #
# Tirânidas: o básico inicial. Modelos do usuário (Tripo): as cinco criaturas
# de refs/vehicles/tyranids/TYRANID_BASIC UNITS.glb, separadas e pintadas por
# tools/models/tyranid_units.py e rigadas por tools/fps/rig/rig_creature.py
# (tyranid_*); os dez prédios de TYRANID_01/02.glb (tools/models/glb_split.py
# e tripo_structures.py). Retratos pintados do 40k_wars (tyranids/rNcM.png).
FACTIONS["tyranids"] = dict(
	name="Tirânidas", group="Xenos", emblem="tyranids.png", kit="chaos", mode="build", color=(120, 40, 140),
	history="A Grande Devoradora: frotas-colmeia vindas de fora da galáxia, ligadas pela Mente de Colmeia. Ninhadas sem fim avançam sob a sombra disforme, e as estruturas brotam da biomassa como órgãos vivos.",
	bonuses=[("Mente de Colmeia", "Ninhadas baratas e numerosas, pagas em Requisição e biomassa (Energia); os Guerreiros sinápticos farejam os infiltrados."),
		("Biomassa", "As estruturas brotam sozinhas da terra (devagar); o Gaunt Operário as faz crescer mais rápido."),
		("Corpos Vivos", "Os Guerreiros e o Primo regeneram a carne ferida.")],
	ai=["Frota-Colmeia Leviatã", "Frota-Colmeia Kraken", "Frota-Colmeia Behemoth", "Frota-Colmeia Gorgon", "Frota-Colmeia Jormungandr"],
	units=dict(
		worker=U("Gaunt Operário", "units/tyranids/worker.xml", "units/tyranids/tyranid_worker.png", 220, A_LIGHT, 12.0, None,
			M("Garras", 1000, Hack=8), regen=0.5, desc="Bioforma operária: faz a biomassa brotar e crescer em estruturas da colmeia."),
		termagant=U("Termagante", "units/tyranids/termagant.xml", "tyranids/r0c0.png", 120, A_LIGHT, 11.0,
			R("Perfurador de carne", 55, 1100, ammo="rifle", snd="splinter", Pierce=12), M("Garras", 1000, Hack=6),
			desc="Atirador frágil e barato: o perfurador de carne dispara larvas-broca."),
		hormagaunt=U("Hormagante", "units/tyranids/hormagaunt.xml", "tyranids/r0c1.png", 135, A_LIGHT, 14.0, None,
			M("Garras-foice", 700, Hack=14, Pierce=2), desc="Corpo a corpo muito rápido: salta sobre o inimigo com as glândulas adrenais."),
		genestealer=U("Genestealer", "units/tyranids/genestealer.xml", "tyranids/r0c3.png", 260, A_MED, 13.5, None,
			M("Garras dilacerantes", 800, Hack=26, Pierce=10), desc="Especialista em combate fechado: infiltra-se parado e rasga qualquer armadura."),
		warrior=U("Guerreiro Tirânida", "units/tyranids/warrior.xml", "tyranids/r1c0.png", 700, (8, 10, 5), 9.5,
			R("Devorador", 60, 1000, ammo="rifle", snd="splinter", Pierce=14), M("Foices ósseas", 1100, rng=5, Hack=34, Pierce=8), regen=1.0,
			desc="Linha de frente versátil e resistente: nó sináptico que fareja os infiltrados."),
		ravener=U("Ravener", "units/tyranids/ravener.xml", "tyranids/r1c1.png", 560, (6, 8, 5), 13.0, None,
			M("Foices e garras", 900, rng=5, Hack=36, Pierce=8), desc="Assalto de alto dano: escava por baixo da terra e surge entre o inimigo."),
		prime=U("Primo Tirânida", "units/tyranids/prime.xml", "units/tyranids/tyranid_prime.png", 1700, (10, 14, 8), 10.0,
			R("Devorador", 70, 800, ammo="rifle", snd="splinter", Pierce=20),
			M("Foices de osso", 1000, rng=5.5, splash=(3, {"Hack": 25}), Hack=60, Pierce=14), regen=2.0,
			desc="Herói: o maior dos Guerreiros, voz da Mente de Colmeia no campo de batalha."),
		# Bioformas novas (tools/models/tyranid_split.py + rig_creature.py).
		ripper=U("Ripper", "units/tyranids/ripper.xml", "units/tyranids/tyranid_ripper.png", 55, A_GUARD, 12.5, None,
			M("Mandíbulas", 800, rng=3.5, Hack=5), desc="Enxame barato de vermes: ótimo para capturar pontos e atrapalhar o inimigo."),
		spore_mine=U("Mina de Esporos", "units/tyranids/spore_mine.xml", "units/tyranids/tyranid_spore_mine.png", 40, A_GUARD, 6.5, None,
			M("Estouro", 1000, rng=3.0, Hack=20, Pierce=20), classes="SporeMine",
			desc="Bolsa flutuante de ácido: flutua até o inimigo e estoura, ferindo todos em volta (inclusive guarnições apertadas)."),
		lictor=U("Lictor", "units/tyranids/lictor.xml", "units/tyranids/tyranid_lictor.png", 720, (6, 8, 4), 13.5, None,
			M("Foices e garras", 900, rng=5, Hack=42, Pierce=12), regen=1.0,
			desc="Caçador infiltrado: invisível até atacar, fareja os infiltrados do inimigo e rasga heróis e armas pesadas."),
		carnifex=U("Carnifex", "units/tyranids/carnifex.xml", "units/tyranids/tyranid_carnifex.png", 3400, (16, 18, 10), 8.5,
			R("Bio-plasma", 45, 3000, ammo="rifle", snd="splinter", splash=(3, {"Fire": 20}), vs=AT, Fire=40, Pierce=10),
			M("Foices esmagadoras", 1500, rng=7, splash=(4, {"Crush": 30}), vs=("Vehicle Structure", 2.0), Hack=70, Crush=60),
			kind="walker", regen=3.0,
			desc="Monstro pesado: aguenta armas leves, esmaga infantaria e derruba veículos e muralhas com as foices."),
		swarmlord=U("Senhor do Enxame", "units/tyranids/swarmlord.xml", "units/tyranids/tyranid_swarmlord.png", 3800, (14, 16, 10), 9.5,
			R("Raio psíquico", 60, 1500, ammo="rifle", snd="splinter", splash=(3, {"Fire": 20}), Fire=40, Pierce=20),
			M("Quatro espadas ósseas", 900, rng=6.5, splash=(4, {"Hack": 40}), Hack=110, Pierce=30), regen=4.0,
			desc="Herói supremo: o maior dos Tiranos, mente tática da frota-colmeia; quatro espadas ósseas e sinapse avançada."),
		# Modelos de 2026-12-27 (tools/dow/tyranid_dow.py).
		zoanthrope=U("Zoanthrope", "units/tyranids/zoanthrope.xml", "units/tyranids/ty_zoanthrope.png", 650, (8, 10, 6), 9.0,
			R("Descarga psíquica", 70, 3200, ammo="dragon", snd="splinter", splash=(2.5, {"Fire": 30}), vs=AT, Fire=70, Pierce=40),
			regen=1.5, desc="Psíquico flutuante: a descarga da Mente de Colmeia rompe blindagens de longe. Frágil de perto."),
		gargoyle=U("Gárgula", "units/tyranids/gargoyle.xml", "units/tyranids/ty_gargoyle.png", 120, A_LIGHT, 14.0,
			R("Perfurador de carne", 55, 1100, ammo="rifle", snd="splinter", Pierce=11), M("Garras e cauda", 900, Hack=9),
			jet=J("wings", "rifle", (4.8, 0.2, 1.6)),
			desc="Termagante alado: voa sobre o campo atirando; rápida e frágil, enxerga longe."),
		venom=U("Venom Brood", "units/tyranids/venom.xml", "units/tyranids/ty_venom.png", 480, (5, 8, 4), 10.5,
			R("Cuspe de veneno", 55, 1600, ammo="gauss", snd="splinter", splash=(3.5, {"Poison": 8}), Pierce=14, Poison=8),
			desc="Flutua sobre os tentáculos e encharca a infantaria de veneno; derruba grupos, quase não arranha veículos."),
		broodlord=U("Broodlord", "units/tyranids/broodlord.xml", "units/tyranids/ty_broodlord.png", 2100, (10, 12, 8), 13.0, None,
			M("Garras de patriarca", 750, rng=5, splash=(3, {"Hack": 25}), Hack=75, Pierce=25), regen=2.5,
			desc="Herói: o patriarca dos Genestealers; infiltra-se parado e rasga heróis e blindagens."),
	),
	squads=dict(
		squad_zoanthropes=S("Zoanthropes", "Artilharia psíquica contra veículos e estruturas. Cresce até três.",
			[("zoanthrope", 3)], 1, (220, 180), (180, 140), at="stable", tier=2, profile="skirmisher", spacing=8.0),
		squad_gargoyles=S("Revoada de Gárgulas", "Voadoras de assédio: atravessam o terreno e atiram de cima. Cresce até dez.",
			[("gargoyle", 10)], 5, (190, 60), (30, 10), at="barracks", tier=2, profile="skirmisher", spacing=6.5),
		squad_venom=S("Venom Brood", "Assédio e controle de área com veneno, contra infantaria. Cresce até três.",
			[("venom", 3)], 2, (240, 120), (110, 60), at="stable", tier=1, profile="skirmisher", spacing=8.0),
		squad_termagants=S("Ninhada de Termagantes", "Atiradores frágeis para desgastar à distância. Cresce até doze.",
			[("termagant", 12)], 6, (150, 40), (12, 4), at="hq", profile="skirmisher", spacing=6.0),
		squad_hormagaunts=S("Ninhada de Hormagantes", "Infantaria de corpo a corpo muito rápida. Cresce até doze.",
			[("hormagaunt", 12)], 6, (160, 50), (13, 5), profile="assault", spacing=6.0),
		squad_genestealers=S("Genestealers", "Especialistas em combate fechado; infiltram-se quando parados. Cresce até seis.",
			[("genestealer", 6)], 3, (240, 110), (45, 22), profile="assault", spacing=6.5),
		squad_warriors=S("Guerreiros Tirânidas", "Linha de frente sináptica: devoradores e foices ósseas. Cresce até três.",
			[("warrior", 3)], 2, (280, 200), (110, 80), at="stable", tier=2, profile="defense", spacing=9.0),
		squad_raveners=S("Raveners", "Serpentes de assalto que surgem do chão no meio do inimigo. Cresce até três.",
			[("ravener", 3)], 2, (260, 180), (100, 70), at="stable", tier=2, profile="assault", spacing=9.0),
		squad_rippers=S("Enxame de Rippers", "Enxame barato para capturar pontos e atrapalhar o inimigo. Cresce até dezesseis.",
			[("ripper", 16)], 8, (90, 0), (6, 0), at="hq", profile="assault", spacing=3.5),
		squad_spore_mines=S("Minas de Esporos", "Bolsas de ácido que flutuam até o inimigo e estouram. Cresce até seis.",
			[("spore_mine", 6)], 3, (80, 60), (15, 10), profile="assault", spacing=4.0),
		squad_lictors=S("Lictor", "Caçador solitário e infiltrado; pode vir com um segundo. Cresce até dois.",
			[("lictor", 2)], 1, (240, 160), (180, 120), at="stable", tier=2, profile="assault", spacing=8.0),
	),
	vehicles=dict(carnifex=V("carnifex", (480, 260), tier=3, pop=8, time=55)),
	heroes=dict(prime=dict(cost=(260, 160), at="hq", tier=1), broodlord=dict(cost=(340, 200), at="barracks", tier=2), swarmlord=dict(cost=(600, 320), at="fortress", tier=3)),
	relic=dict(),
	builder="worker",
	autobuild=0.5,
	powers=dict(barracks=[("tunnel", 140, "special/dow/trygon_exit", "Emboscada da Colmeia",
		"Um túnel de Trygon se abre no ponto escolhido e dele brota uma ninhada.", ["squad_hormagaunts", "squad_genestealers"])],
		fortress=[("tunnel", 180, "special/dow/trygon_exit", "Túnel do Trygon",
		"A Toca do Trygon cava até o ponto escolhido: Raveners e Guerreiros surgem do chão.", ["squad_raveners", "squad_warriors"])]),
	names=dict(hq="Agulha da Colmeia", barracks="Colmeia de Ninhada", generator="Poço de Reclamação", thermo="Fenda de Magma",
		armory="Útero de Xenótipos", stable="Câmara de Bioformas", arsenal="Agulha Tyranicus", turret="Torre Capilar",
		at_turret="Torre Capilar", fortress="Toca do Trygon", aerodrome="Agulha de Esporos", listening_post="Chaminé de Esporos",
		mine="Minas de Esporos"),
	roles=["hq", "barracks", "generator", "thermo", "armory", "stable", "arsenal", "turret", "fortress"],
	structures=dict(hq="tyranids_hive_spire", barracks="tyranids_gaunt_hive", generator="tyranids_reclamation_pool",
		thermo="tyranids_magma_vent", armory="tyranids_brood_womb", stable="tyranids_carnifex_chamber", arsenal="tyranids_brood_spire",
		turret="tyranids_capillary_tower", fortress="tyranids_trygon_warren", listening_post="tyranids_spore_chimney"),
	tooltips=dict(
		hq="Agulha da Colmeia: o coração da colmeia. Faz brotar o Gaunt Operário, a Ninhada de Termagantes, o Enxame de Rippers e o Primo Tirânida; pesquisa os Níveis 2 e 3. Gera 2 de Requisição por segundo.",
		barracks="Colmeia de Ninhada: choca as ninhadas de Termagantes, Hormagantes, os Genestealers, as Minas de Esporos e, no Nível 2, as Gárgulas; no Nível 2, o Broodlord. Abre a Emboscada da Colmeia.",
		generator="Poço de Reclamação: digere a biomassa em 1 de Energia por segundo. Limite de 4, mais 2 por Agulha da Colmeia.",
		thermo="Fenda de Magma: suga o calor do planeta, 3 de Energia por segundo. Limite de 2.",
		armory="Útero de Xenótipos: gesta novas bioformas. Exigido pelo Nível 2.",
		stable="Câmara de Bioformas (Nível 2): choca o Venom Brood, os Zoanthropes, os Guerreiros Tirânidas, os Raveners, o Lictor e o Carnifex (Nível 3).",
		arsenal="Agulha Tyranicus: estrutura de nível, exigida pelo Nível 3.",
		turret="Torre Capilar: dispara espinhos ácidos na infantaria que chega perto.",
		fortress="Toca do Trygon (Nível 3): cava túneis até o inimigo (Túnel do Trygon) e desperta o Senhor do Enxame."),
	tint=None,
)

# Vozes (tools/audio/gen_voices.py): unidade -> voz; "_" é a voz das outras
# unidades da facção e "vehicles" a dos veículos com torre e aeronaves.
# "{phenotype}" na voz: cada soldado sorteia masculino ou feminino.
VOICES = {
	"imperial": dict(_="guard_{phenotype}", krieg="krieg", krieg_flamer="krieg", krieg_rider="krieg", ogryn="ogryn", kasrkin="kasrkin",
		commissar="commissar", lord_general="commissar", inquisitor="sister", sentinel="guard_crew", knight="knight", heavy_knight="knight", vehicles="guard_crew"),
	"marines": dict(_="marine", servo_skull="drone", terminator="marine_elite", captain="marine_elite", dreadnought="dreadnought", predator="marine_crew",
		chaplain="chaplain", librarian="librarian", sister="sister", seraphim="sister"),
	"orks": dict(_="ork", grot="grot", nob="ork_boss", meganob="ork_boss", warboss="ork_boss",
		looted_wagon="ork_machine",
		mad_doc="painboy", squigoth="ork_boss", killa_kan="ork_machine", wartrak="ork_machine", vehicles="ork_machine"),
	"eldar": dict(_="eldar_{phenotype}", bonesinger="eldar_female", banshee="banshee", scorpion="eldar_male", fire_dragon="eldar_male",
		reaper="eldar_male", wraithlord="wraith"),
	"dark_eldar": dict(_="dark_eldar_{phenotype}", slave="slave", wych="wych", incubus="dark_eldar_male", archon="dark_eldar_male", haemonculus="dark_eldar_male",
		scourge="dark_eldar_{phenotype}",
		warp_beast="daemon"),
	"chaos": dict(_="chaos", heretic="cultist", cultist="cultist", militia="cultist", berserker="berserker", helbrute="daemon", defiler="daemon",
		daemon_prince="daemon", bloodthirster="daemon", possessed="daemon", horror="daemon"),
	"necron": dict(_="necron", scarab="scarab", lord="necron_lord", monolith="necron_lord", flayed="flayed", void_dragon="ctan"),
	"tau": dict(_="tau_{phenotype}", drone="drone", combat_drone="drone", kroot="kroot", krootox="kroot", knarloc="kroot", vespid="vespid", commander="tau_suit", crisis="tau_suit",
		battlesuit="tau_suit", walker_tank="tau_suit", shaso="tau_suit", attack_drone="drone", devilfish="tau_suit", skyray="tau_suit",
		harbinger="drone", hammerhead="tau_suit", stealth="tau_suit", vehicles="tau_suit"),
	# Tirânidas: o zumbido de inseto dos Vespid nas ninhadas, o escaravelho no
	# operário e o rugido de demônio nas bioformas grandes.
	"tyranids": dict(_="vespid", worker="scarab", warrior="daemon", ravener="daemon", prime="daemon", genestealer="flayed", zoanthrope="daemon", broodlord="daemon"),
}

ORDER = ["imperial", "marines", "orks", "eldar", "dark_eldar", "chaos", "necron", "tau", "tyranids"]

# Capítulos dos Space Marines (subfacções; tools/dow/chapters.py): civs
# marines_<capítulo> logo depois dos Ultramarines.
import os as _os
import sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import chapters as CHAPTERS  # noqa: E402
CHAPTERS.derive(FACTIONS, VOICES, ORDER)
# Legiões do Caos (tools/dow/legions.py): civs chaos_<legião> logo depois da
# Legião Negra (a civ "chaos").
import legions as LEGIONS  # noqa: E402
# Unidades próprias das Legiões (tools/dow/legion_units.py) usam U, S, V, M, R e as armaduras daqui.
import legion_units as LEGION_UNITS  # noqa: E402
LEGION_UNITS.setup(_sys.modules[__name__])
LEGIONS.derive(FACTIONS, VOICES, ORDER)
# Veículos antigravitacionais dos Dark Eldar (tools/dow/drukhari_vehicles.py).
import drukhari_vehicles as DRUKHARI_VEHICLES  # noqa: E402
DRUKHARI_VEHICLES.setup(_sys.modules[__name__])
DRUKHARI_VEHICLES.apply(FACTIONS["dark_eldar"])
import necron_tomb as NECRON_TOMB  # noqa: E402
NECRON_TOMB.setup(_sys.modules[__name__])
NECRON_TOMB.apply(FACTIONS["necron"])
# Badab: facção própria do Tirano (tools/dow/badab.py), sobre as tabelas dos Space Marines.
import badab as BADAB  # noqa: E402
BADAB.derive(FACTIONS, VOICES, ORDER)
# Vraks: facção própria do Arqui-Diácono Xaphan (tools/dow/vraks.py), sobre as tabelas da Guarda Imperial.
import vraks as VRAKS  # noqa: E402
VRAKS.derive(FACTIONS, VOICES, ORDER)
# Adepta Sororitas: facção própria das Irmãs de Batalha (tools/dow/sororitas.py), sobre as tabelas da Guarda Imperial.
import sororitas as SORORITAS  # noqa: E402
SORORITAS.derive(_sys.modules[__name__])
# Adeptus Mechanicus: os Mecânicos de Marte (tools/dow/mechanicus.py), sobre as tabelas da Guarda Imperial.
import mechanicus as MECHANICUS  # noqa: E402
MECHANICUS.derive(_sys.modules[__name__])
# Ratlings, Riptide e Tiger Shark (tools/dow/kit_units.py): depois das derivadas.
import kit_units as KIT_UNITS  # noqa: E402
KIT_UNITS.setup(_sys.modules[__name__])
KIT_UNITS.apply(FACTIONS)
SUBFACTIONS = {CHAPTERS.BASE: CHAPTERS, LEGIONS.BASE: LEGIONS}


def base(civ):
	"""Civ de origem (capítulos e Legiões usam as tabelas da facção-mãe)."""
	return FACTIONS[civ].get("parent", civ)


def sub_module(civ):
	"""Módulo das subfacções da família da civ (chapters ou legions), ou None."""
	return SUBFACTIONS.get(base(civ))

# Funções das estruturas (papel -> modelo padrão do kit e regras).
ROLES = ["hq", "barracks", "generator", "thermo", "armory", "stable", "arsenal", "turret", "at_turret", "fortress"]
ROLE_MODEL = dict(hq="civil_centre", barracks="barracks", generator="field", thermo="reactor", armory="forge", stable="stable",
	arsenal="arsenal", turret="sentry_tower", at_turret="at_position", fortress="fortress", aerodrome="range",
	listening_post="comms_centre", outpost="outpost", auxiliary="barracks", archive="arsenal")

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
