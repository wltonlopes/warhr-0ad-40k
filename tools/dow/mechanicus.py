"""Adeptus Mechanicus: os Mecânicos de Marte (civ "mechanicus").

Aparece sozinha no seletor (grupo Imperium). Por baixo usa as tabelas da
Guarda Imperial (parent "imperial": contêineres STC, tecnologias, poderes),
com:
  - os prédios do usuário (pranchas mechanico_01..04.png; mechanic_01..04.glb,
    três por GLB, separados por tools/models/legion_kits.py e feitos em low
    poly por tools/models/lowpoly_bake.py, modo "repack");
  - as figuras de scifi_robed_figure.glb (peças de legion_kits.py com o AO da
    malha inteira na cor, tools/models/kit_ao.py; bípedes am_*_t de
    tools/fps/rig/rig_infantry.py): o Skitarii, o Enginseer (construtor) e o
    Tecno-Sacerdote Dominus;
  - as armas de steampunk_weapons.glb (tools/fps/rig/tripo_weapons.py
    --sheet=steampunk): fuzil galvânico, calibre de plasma, lâmina
    transônica e as pistolas de arco, rádio e volkite;
  - a Bênção do Omnissiah (doutrina): prédios com +15% de vida e veículos
    10% mais baratos.

Primeiro lote (2026-12-23): só as unidades com modelo do usuário; o
Manufactorum e o Nexo Cybernetica ficam prontos para os veículos e robôs
dos próximos lotes. Os doze prédios das pranchas estão em uso: o Santuário
do Culto Mechanicus é o segundo quartel (papel auxiliary, treina os
Sicarianos) e o Arquivo Archaeotech (papel archive, Nível 2) pesquisa as
tecnologias de artilharia e fortificação (techs.WHERE).

Segundo lote (2026-12-23): veículos e robôs dos GLBs do usuário
(legion_kits.py, kit_ao.py; tanques, andador e nave por
tools/fps/rig/rig_creature.py am_*, robôs por rig_infantry.py am_*_t):
  Manufactorum        Hell Stalker (transporte), Sydonian Dragoon, Leman Russ
                      da Forja, Onager Dunecrawler e a nave Aetos (Nível 2);
  Santuário           o Guerreiro do Omnissiah (andador, Nível 2);
  Nexo Cybernetica    o Robô Kataphron e o Palatir (Nível 3);
  Escudo de Vácuo     o Tanque-Catedral (relíquia, Nível 3).

Lido por tools/dow/factions.py (derive), tools/dow/gen_dow.py (assets) e
tools/dow/mechanics.py (faction_data).
"""
import copy
import os

import chapters as CH
import legion_units as LU

MOD = CH.MOD
CIV = "mechanicus"
NAME = "Adeptus Mechanicus"
LEADER = "Tecno-Sacerdote Dominus"
COLOR = (168, 46, 30)          # o vermelho de Marte
P = "mechanicus/"              # retratos pintados (art/textures/ui/wh40k/portraits/mechanicus)
# Bandeira do seletor: o Dominus (retrato pintado), recortado na largura da faixa.
BANNER = ("art/textures/ui/wh40k/portraits/mechanicus/r2c0.png", (0, 50, 256, 184))

HISTORY = ("O Culto da Máquina de Marte: tecno-sacerdotes que veneram o Omnissiah e guardam o segredo de toda a tecnologia do "
	"Imperium. Suas legiões Skitarii, mais máquina que homem, marcham com fuzis galvânicos e calibres de plasma; o Enginseer "
	"ergue as forjas e desperta os espíritos das máquinas, e o Dominus conduz a guerra com a fé fria do cálculo.")
BONUSES = [
	("Bênção do Omnissiah", "Os espíritos das máquinas protegem a forja: prédios com +15% de vida e veículos 10% mais baratos."),
	("Legiões Skitarii", "Cada Coorte Skitarii leva um calibre de plasma; os Sicarianos se infiltram e caçam com a lâmina transônica."),
	("Noosfera", "O Retransmissor da Noosfera liga a forja: os Enginseers erguem e reparam prédios e máquinas."),
]

# ------------------------------------------------------------------ arte
# Actors em art/actors/units/mechanicus/ (malhas de rig_infantry.py, am_*_t).
SKEL = "skeletal/mechanicus/"
A = "units/mechanicus/%s.xml"
ACTOR_TEXT = {
	"skitarii": LU._biped("am_skitarii_t", "assault_rifle", [("tripo_mechanicus_galvanic_rifle", "weapon_R")],
		"Skitarii Ranger: o fuzil galvânico", True, skel=SKEL),
	"skitarii_plasma": LU._biped("am_skitarii_t", "assault_rifle", [("tripo_mechanicus_plasma_caliver", "weapon_R")],
		"Skitarii com o calibre de plasma", True, skel=SKEL),
	"sicarian": LU._biped("am_skitarii_t", "axe_pistol", [("tripo_mechanicus_transonic_blade", "weapon_R"),
		("tripo_mechanicus_radium_pistol", "weapon_L")], "Sicariano: lâmina transônica e pistola de rádio", skel=SKEL),
	"enginseer": LU._biped("am_enginseer_t", "axe_pistol", [("tripo_celestian_mace", "weapon_R"), ("tripo_mechanicus_arc_pistol", "weapon_L")],
		"Enginseer: o martelo de energia, a pistola de arco e o braço servo (constrói)", skel=SKEL),
	"dominus": LU._biped("am_dominus_t", "axe_pistol", [("tripo_mechanicus_transonic_blade", "weapon_R"),
		("tripo_mechanicus_volkite_pistol", "weapon_L")], "Tecno-Sacerdote Dominus: o machado nas costas, lâmina e pistola volkite", skel=SKEL),
	"kataphron": LU._biped("am_kataphron_t", "kastelan", [], "Robô Kataphron: os punhos de esmagar", skel=SKEL),
	"palatir": LU._biped("am_palatir_t", "palatir", [], "Palatir: espada de energia e canhão de plasma nos braços", skel=SKEL),
	"leman_russ_forge": LU._creature("am_leman_russ", "Leman Russ da Forja: o canhão de batalha", walk_speed=9, run_speed=12,
		melee=False, shoot="attack", death_fx="particle/destruction_smoke_small.xml", skel=SKEL),
	"hell_stalker": LU._creature("am_hell_stalker", "Hell Stalker: transporte com a lâmina de trator", walk_speed=10, run_speed=13,
		melee=False, shoot="attack", death_fx="particle/destruction_smoke_small.xml", skel=SKEL),
	"cathedral_tank": LU._creature("am_cathedral_tank", "Tanque-Catedral: a catedral do Omnissiah sobre esteiras", walk_speed=7, run_speed=9,
		melee=False, shoot="attack", death_fx="particle/destruction_smoke_small.xml", skel=SKEL),
	"omnissiah": LU._creature("am_omnissiah", "Guerreiro do Omnissiah: andador de duas pernas com o canhão", walk_speed=9, run_speed=12,
		melee=False, shoot="shoot", death_fx="particle/destruction_smoke_small.xml", skel=SKEL),
	"onager": LU._creature("am_onager", "Onager Dunecrawler: o tanque de quatro patas com o laser de nêutrons", walk_speed=11, run_speed=15,
		melee=False, shoot="attack", death_fx="particle/destruction_smoke_small.xml", skel=SKEL),
	"dragoon": LU._creature("am_dragoon", "Sydonian Dragoon: cavalaria mecânica com a lança taser", walk_speed=14, run_speed=18,
		death_fx="particle/destruction_smoke_small.xml", skel=SKEL),
	"aetos": LU._creature("am_aetos", "Aetos: a nave de ataque da forja", walk_speed=20, run_speed=26,
		melee=False, shoot="attack", death_fx="particle/destruction_smoke_small.xml", skel=SKEL),
}
FOOTPRINT = {"mechanicus:leman_russ": (6.0, 9.5, 7.0), "mechanicus:hell_stalker": (7.5, 10.0, 7.5), "mechanicus:cathedral_tank": (12.5, 13.0, 12.0),
	"mechanicus:omnissiah": (5.0, 5.0, 6.0), "mechanicus:aetos": (10.0, 7.0, 13.0),
	"mechanicus:onager": (10.5, 10.5, 11.25), "mechanicus:dragoon": (4.0, 6.0, 7.5), "mechanicus:palatir": (11.0, 8.0, 16.0),
	"mechanicus:kataphron": (4.0, 3.5, 5.0)}
U_ = "units/mechanicus/am_%s.png"   # retratos de tools/models/render_icons.py

# Prédios do usuário (relatório tools/models/export_report.json, "mechanicus_<nome>").
STRUCTURES = dict(hq="mechanicus_dominus_forge_temple", barracks="mechanicus_skitarii_war_foundry",
	generator="mechanicus_mars_plasma_generator", thermo="mechanicus_thermic_plasma_reactor", armory="mechanicus_mechanicus_armoury",
	stable="mechanicus_forge_manufactorum", arsenal="mechanicus_cybernetica_control_nexus", turret="mechanicus_cognis_defence_platform",
	fortress="mechanicus_void_shield_generator", listening_post="mechanicus_noosphere_relay",
	auxiliary="mechanicus_cult_mechanicus_sanctum", archive="mechanicus_archaeotech_archive")
# Da Guarda não fica nenhuma unidade com modelo próprio dela.
DROP_UNITS = ("sentinel", "ratling", "cadian", "cadian_gl", "krieg", "krieg_flamer", "krieg_rider", "ogryn", "kasrkin", "commissar",
	"lord_general", "inquisitor", "knight", "heavy_knight", "guardsman", "veteran", "heavy_weapon", "sniper", "priest")


# ------------------------------------------------------------ facção
def derive(F):
	"""FACTIONS["mechanicus"] a partir da Guarda Imperial; entra no ORDER logo depois das Sororitas.
	F: o módulo tools/dow/factions.py (U, R, M, S, V, J e as armaduras)."""
	FACTIONS, VOICES, ORDER = F.FACTIONS, F.VOICES, F.ORDER
	U, R, M, S = F.U, F.R, F.M, F.S
	A_MED, A_LIGHT, A_MARINE = F.A_MED, F.A_LIGHT, F.A_MARINE
	A_WALKER, A_HEAVY, A_TANK, AT, V = F.A_WALKER, F.A_HEAVY, F.A_TANK, F.AT, F.V
	f = copy.deepcopy(FACTIONS["imperial"])
	f.update(name=NAME, group="Imperium", emblem=os.path.join(MOD, "art/textures/ui/wh40k/emblems/mechanicus.png"), history=HISTORY,
		bonuses=list(BONUSES), ai=["Forja de Marte", "Forja de Metalica", "Forja de Ryza", "Forja de Lucius", "Forja de Graia",
		"Forja de Stygies VIII"], parent="imperial", primarch=LEADER, color=COLOR, standalone=True, art_parent="imperial", banner=BANNER)
	u = f["units"]
	for key in DROP_UNITS:
		u.pop(key, None)
	u["engineer"].update(name="Enginseer", model=A % "enginseer", portrait=P + "r2c1.png",
		desc="Tecno-sacerdote construtor: o braço servo ergue as forjas a partir dos contêineres STC e desperta o espírito dos veículos avariados.")
	u["skitarii"] = U("Skitarii Ranger", A % "skitarii", P + "r0c0.png", 180, A_MED, 9.5,
		R("Fuzil galvânico", 42, 900, ammo="rifle", snd="rifle", Pierce=16, Fire=4),
		desc="Soldado cibernético das legiões de Marte: o fuzil galvânico mira o espírito da máquina e acerta de longe.")
	u["skitarii_plasma"] = U("Skitarii com Calibre de Plasma", A % "skitarii_plasma", P + "r0c1.png", 200, A_MED, 9.5,
		R("Calibre de plasma", 34, 1600, ammo="las_heavy", snd="rail", vs=F.AT, Fire=24, Pierce=26),
		desc="Arma especial da coorte: rajadas de plasma que furam armaduras pesadas e veículos leves.")
	u["sicarian"] = U("Sicariano Infiltrador", A % "sicarian", P + "r0c3.png", 260, A_MED, 12.0,
		R("Pistola de rádio", 22, 800, ammo="las", snd="lasgun", Pierce=10, Fire=4),
		M("Lâmina transônica", 900, Hack=40, Pierce=14), charge=(900, 5),
		desc="Caçador silencioso: chega oculto às linhas inimigas e corta com a lâmina transônica, que vibra até atravessar a armadura.")
	u["dominus"] = U(LEADER, A % "dominus", P + "r2c0.png", 1500, A_MARINE, 9.5,
		R("Pistola volkite", 45, 1000, ammo="las_heavy", snd="rail", splash=(2.5, {"Fire": 10}), Fire=26, Pierce=12),
		M("Lâmina transônica", 1000, Hack=45, Pierce=15), heal=(14, 10, 2500),
		desc="Herói de comando: senhor da forja, conserta as máquinas e os Skitarii por perto e queima o inimigo com a pistola volkite.")
	# Segundo lote: veículos e robôs.
	u["hell_stalker"] = U("Hell Stalker", A % "hell_stalker", U_ % "hell_stalker", 2400, A_TANK, 12.0,
		R("Bolter pesado da torreta", 60, 450, ammo="heavy", snd="bolt", Pierce=14, Crush=4), kind="vehicle",
		desc="Transporte blindado da forja: leva dez Skitarii até a linha inimiga e abre caminho com a lâmina de trator.")
	u["leman_russ"] = U("Leman Russ da Forja", A % "leman_russ_forge", U_ % "leman_russ", 3200, A_TANK, 9.0,
		R("Canhão de batalha", 90, 3200, ammo="cannon", snd="cannon", splash=(5, {"Crush": 25}), vs=AT, Pierce=50, Crush=60),
		kind="vehicle", desc="O tanque de batalha do Imperium, abençoado pelos tecno-sacerdotes de Marte: blindagem grossa e o canhão de batalha.")
	u["dragoon"] = U("Sydonian Dragoon", A % "dragoon", U_ % "dragoon", 1100, A_WALKER, 15.0,
		mel=M("Lança taser", 1100, rng=5, Hack=30, Pierce=32, Crush=10), charge=None, kind="walker",
		desc="Cavalaria mecânica de Marte: o andador de pernas longas cruza o campo depressa e o cavaleiro Skitarii crava a lança taser no inimigo.")
	u["onager"] = U("Onager Dunecrawler", A % "onager", U_ % "onager", 2800, A_TANK, 9.0,
		R("Laser de nêutrons", 85, 3200, ammo="las_heavy", snd="rail", splash=(3, {"Fire": 20}), vs=AT, Fire=60, Pierce=60),
		kind="walker", desc="Tanque de suporte sobre quatro patas: atravessa qualquer terreno e o laser de nêutrons derruba tanques e andadores de longe.")
	u["aetos"] = U("Aetos", A % "aetos", U_ % "aetos", 1500, (10, 12, 8), 21.0,
		R("Canhões rotativos gêmeos", 65, 450, ammo="heavy", snd="bolt", splash=(2.5, {"Pierce": 8}), Pierce=18, Crush=4), kind="hover", vision=110,
		desc="Nave de ataque da forja: voa alto e rápido e varre a infantaria com os canhões rotativos gêmeos.")
	u["omnissiah"] = U("Guerreiro do Omnissiah", A % "omnissiah", P + "r3c1.png", 1500, A_WALKER, 10.0,
		R("Autocanhão", 60, 900, ammo="heavy", snd="cannon", splash=(2, {"Crush": 8}), vs=AT, Pierce=28, Crush=10), kind="walker",
		desc="Andador sagrado do Culto da Máquina: as pernas longas cruzam o campo e o autocanhão fura veículos leves.")
	u["kataphron"] = U("Robô Kataphron", A % "kataphron", P + "r3c0.png", 1800, A_HEAVY, 8.0,
		R("Lança-fósforo", 30, 900, ammo="flame", snd="flame", splash=(4, {"Fire": 10}), Fire=16, Pierce=6),
		M("Punhos de esmagar", 1200, rng=4, splash=(2.5, {"Crush": 20}), Crush=70), kind="walker",
		desc="Autômato de guerra do Legio Cybernetica: anda pesado, queima com o lança-fósforo e esmaga com os punhos.")
	u["palatir"] = U("Palatir", A % "palatir", U_ % "palatir_t", 5200, A_HEAVY, 8.0,
		R("Canhão de plasma", 75, 2200, ammo="las_heavy", snd="rail", splash=(4, {"Fire": 20}), vs=AT, Fire=40, Pierce=45),
		M("Espada de energia", 1400, rng=6, splash=(4, {"Hack": 30}), Hack=110, Crush=30), kind="walker",
		desc="O guardião-cavaleiro da forja: canhão de plasma num braço e a espada de energia no outro. Derruba tanques e heróis.")
	u["cathedral_tank"] = U("Tanque-Catedral", A % "cathedral_tank", U_ % "cathedral_tank", 9000, A_TANK, 6.5,
		R("Canhão de vácuo da nave", 140, 5000, ammo="cannon", snd="cannon", splash=(8, {"Crush": 45, "Fire": 20}), vs=AT, minr=14,
			Pierce=70, Crush=90, Fire=20), kind="vehicle", vision=110,
		desc="A catedral móvel do Omnissiah: a relíquia da forja. Atira de muito longe e arrasa blindados e prédios.")
	sq = f["squads"]
	sq.clear()
	sq["squad_skitarii"] = S("Coorte Skitarii Ranger",
		"Skitarii com fuzil galvânico. Cresce até dez; o calibre de plasma é a arma especial.",
		[("skitarii", 9), ("skitarii_plasma", 1)], 5, (250, 20), (40, 5), at="hq", leader="skitarii")
	sq["squad_skitarii_plasma"] = S("Manípulo de Plasma Skitarii", "Skitarii com calibres de plasma contra blindados. Cresce até cinco.",
		[("skitarii_plasma", 5)], 3, (240, 90), (50, 18), at="barracks", tier=1, profile="defense")
	sq["squad_sicarians"] = S("Infiltradores Sicarianos", "Caçadores ocultos com lâmina transônica e pistola de rádio. Cresce até seis.",
		[("sicarian", 6)], 3, (300, 80), (55, 15), at="auxiliary", tier=1, profile="assault")
	f["vehicles"] = dict(hell_stalker=V("hell_stalker", (280, 120), at="stable", tier=1, pop=4, time=30, garrison=10),
		dragoon=V("dragoon", (240, 100), at="stable", tier=1, pop=3, time=28),
		onager=V("onager", (420, 280), at="stable", tier=2, pop=6, time=45),
		leman_russ=V("leman_russ", (400, 260), at="stable", tier=2, pop=6, time=45),
		aetos=V("aetos", (380, 240), at="stable", tier=2, pop=5, time=40),
		omnissiah=V("omnissiah", (300, 160), at="auxiliary", tier=2, pop=4, time=35),
		kataphron=V("kataphron", (340, 200), at="arsenal", tier=2, pop=5, time=40),
		palatir=V("palatir", (700, 450), at="arsenal", tier=3, pop=10, time=70))
	f["turret_vehicles"] = []
	f["aircraft"] = []
	f.pop("vehicle_at", None)
	f.pop("vehicle_names", None)
	f["heroes"] = dict(dominus=dict(cost=(400, 150), at="hq", tier=1))
	f["relic"] = dict(cathedral_tank=V("cathedral_tank", (900, 600), at="fortress", tier=3, pop=12, time=90))
	f["air_strikes"] = []
	f["powers"].pop("stable", None)
	f["roles"] = ["hq", "barracks", "auxiliary", "generator", "thermo", "armory", "stable", "arsenal", "archive", "turret", "fortress"]
	f["structures"] = dict(STRUCTURES)
	f["tiers"] = dict(fortress=2)
	f["costs"] = dict(fortress=(400, 250, 80))
	f.pop("energy", None)
	f["names"] = dict(hq="Templo-Forja do Dominus", barracks="Fundição de Guerra Skitarii", generator="Gerador de Plasma",
		thermo="Reator Termoplasma", armory="Arsenal do Mechanicus", stable="Manufactorum", arsenal="Nexo de Controle Cybernetica",
		turret="Plataforma de Defesa Cognis", fortress="Gerador de Escudo de Vácuo", listening_post="Retransmissor da Noosfera",
		auxiliary="Santuário do Culto Mechanicus", archive="Arquivo Archaeotech", mine="Campo Minado")
	f["tooltips"] = dict(
		hq="Templo-Forja do Dominus: o coração da forja. Treina o Enginseer, as Coortes Skitarii e o Dominus e pesquisa os Níveis 2 e 3. Gera 2 de Requisição por segundo.",
		barracks="Fundição de Guerra Skitarii: treina os Manípulos de Plasma Skitarii.",
		auxiliary="Santuário do Culto Mechanicus: o templo do Omnissiah. Treina os Infiltradores Sicarianos e, no Nível 2, o Guerreiro do Omnissiah.",
		archive="Arquivo Archaeotech (Nível 2): guarda os segredos da Era Sombria da Tecnologia. Pesquisa a artilharia, os bunkers e as fortificações da forja.",
		generator="Gerador de Plasma: 1 de Energia por segundo. Limite de 4, mais 2 por Quartel-General.",
		thermo="Reator Termoplasma: a energia do planeta, 3 de Energia por segundo. Limite de 2.",
		armory="Arsenal do Mechanicus: pesquisa melhorias de armas e armaduras. Exigido pelo Nível 2.",
		stable="Manufactorum: a linha de montagem da forja. Monta o Hell Stalker e o Sydonian Dragoon e, no Nível 2, o Onager Dunecrawler, o Leman Russ da Forja e a nave Aetos.",
		arsenal="Nexo de Controle Cybernetica (Nível 2): comanda os autômatos de guerra: o Robô Kataphron e, no Nível 3, o Palatir. Exigido pelo Nível 3; libera o Bombardeio Orbital.",
		turret="Plataforma de Defesa Cognis: os canhões gêmeos giram atrás do inimigo que se aproxima.",
		fortress="Gerador de Escudo de Vácuo (Nível 2): a fortaleza da forja, com defesas próprias e lugar para dez guarnições. No Nível 3, monta a relíquia: o Tanque-Catedral.")
	f["tint"] = None
	FACTIONS[CIV] = f
	voices = dict(VOICES["imperial"], skitarii=VOICES["imperial"]["_"], dominus=VOICES["imperial"]["_"], vehicles="guard_crew",
		**{k: "guard_crew" for k in ("hell_stalker", "dragoon", "onager", "leman_russ", "aetos", "omnissiah", "kataphron", "palatir", "cathedral_tank")})
	VOICES[CIV] = voices
	ORDER.insert(ORDER.index("sororitas") + 1 if "sororitas" in ORDER else ORDER.index("imperial") + 1, CIV)


# --------------------------------------------------------- mecânicas
def faction_data():
	"""simulation/data/factions/mechanicus.json: a Bênção do Omnissiah (doutrina)."""
	return {
		"Name": NAME,
		"Doctrine": [
			{"affects": ["Structure"], "modifications": [{"value": "Health/Max", "multiply": 1.15}]},
			{"affects": ["Vehicle"], "modifications": [
				{"value": "Cost/Resources/requisition", "multiply": 0.9}, {"value": "Cost/Resources/energy", "multiply": 0.9}]},
		],
	}


# ------------------------------------------------------------- arquivos
def assets(write):
	"""Actors dos modelos do usuário (units/mechanicus/*)."""
	for name, text in ACTOR_TEXT.items():
		write("art/actors/" + A % name, text)
