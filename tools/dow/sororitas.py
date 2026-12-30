"""Adepta Sororitas: a facção das Irmãs de Batalha (civ "sororitas").

Aparece sozinha no seletor (grupo Imperium). Por baixo usa as tabelas da
Guarda Imperial (parent "imperial": contêineres STC, tecnologias, poderes),
com:
  - os prédios do usuário (pranchas adeptas_01..03.png; church.glb,
    gothic_cathedral.glb e sci_fi_religious_buildings.glb, separados por
    tools/models/legion_kits.py e importados por tools/models/tripo_structures.py);
  - as Irmãs de Batalha e as Serafins (modelos Tripo do usuário que já
    eram o apoio da Eclesiarquia dos Space Marines), com Retribuidoras,
    Celestinas, a Canonisa, o Pregador do Ministorum e a Santa Viva;
  - os modelos do usuário de 2026-12-23 (GLBs triverse.ai: peças de
    tools/models/legion_kits.py com o AO da malha inteira na cor,
    tools/models/kit_ao.py; bípedes de tools/fps/rig/rig_infantry.py sor_*_t,
    veículos de rig_creature.py): Repentia, Celestina, Canonisa, Missionária,
    o monge servidor (construtor), a Serafim de asas, a Santa Viva, o Penitent
    Engine, o Immolator e o Exorcist; as Irmãs com o bolter, o lança-chamas e
    o fuzil de fusão de sororita_weapons.glb (tools/fps/rig/tripo_weapons.py);
  - a Fé Inabalável (doutrina): infantaria com +10% de vida e veículos 10%
    mais baratos.

Lido por tools/dow/factions.py (derive), tools/dow/gen_dow.py (assets) e
tools/dow/mechanics.py (faction_data).
"""
import copy
import os


import chapters as CH
import legion_units as LU

MOD = CH.MOD
CIV = "sororitas"
NAME = "Adepta Sororitas"
LEADER = "Canonisa"
COLOR = (124, 18, 24)          # vermelho do manto da Ordem da Rosa Ensanguentada
P = "sororitas/"               # retratos pintados (art/textures/ui/wh40k/portraits/sororitas)
# Bandeira do seletor: a Santa Viva (retrato pintado), recortada na largura da faixa.
BANNER = ("art/textures/ui/wh40k/portraits/sororitas/r2c0.png", (0, 60, 256, 194))

HISTORY = ("As Irmãs de Batalha: o braço armado da Eclesiarquia. Órfãs da Schola Progenium criadas na fé do Imperador, "
	"vestem armadura energizada, queimam o herege com bolters, lança-chamas e fuzis de fusão, e marcham atrás das relíquias "
	"das santas. Quando a fé basta, a Santa Viva desce para lutar ao lado delas.")
BONUSES = [
	("Fé Inabalável", "As Irmãs não recuam: a infantaria tem +10% de vida e os veículos da Ordem custam 10% menos."),
	("Purgar pelo Fogo", "Cada Esquadra de Irmãs leva um lança-chamas e um fuzil de fusão; o Immolator e o Exorcist queimam o que sobrar."),
	("A Santa Viva", "No Nível 3, o Santuário da Santa Viva chama a enviada do Imperador: voa, cura a fé das Irmãs e derruba heróis."),
]

# ------------------------------------------------------------------ arte
# Modelos do lote de 2026-12-23: actors em art/actors/units/sororitas/.
SKEL = "skeletal/sororitas/"
A = "units/sororitas/%s.xml"
_SIS = "skeletal/marines/"     # Irmã de Batalha e Retribuidora: a malha que já era a das Irmãs (marines_sister_t)
ACTOR_TEXT = {
	"sister": LU._biped("marines_sister_t", "assault_rifle", [("tripo_sororitas_bolter", "weapon_R")],
		"Irmã de Batalha: o bolter da Ordem", True, skel=_SIS),
	"sister_flamer": LU._biped("marines_sister_t", "assault_rifle", [("tripo_sororitas_flamer", "weapon_R")],
		"Irmã de Batalha com o lança-chamas", True, skel=_SIS),
	"sister_melta": LU._biped("marines_sister_t", "assault_rifle", [("tripo_sororitas_melta", "weapon_R")],
		"Irmã de Batalha com o fuzil de fusão", True, skel=_SIS),
	"repentia": LU._biped("sor_repentia_t", "sword_2h", [("sororitas_eviscerator", "weapon_R")], "Irmã Repentia: o eviscerador (o machado-serra do Caos na escala humana)", skel=SKEL),
	"celestian": LU._biped("sor_celestian_t", "axe_pistol", [("tripo_celestian_mace", "weapon_R"), ("tripo_celestian_shield", "weapon_L")],
		"Celestina Sacresanta: maça e escudo", skel=SKEL),
	"canoness": LU._biped("sor_canoness_t", "axe_pistol", [("tripo_imperial_power_sword", "weapon_R"), ("tripo_marines_bolt_pistol", "weapon_L")],
		"Canonisa: espada de energia e pistola", skel=SKEL),
	"missionary": LU._biped("sor_missionary_t", "axe_pistol", [("tripo_celestian_mace", "weapon_R"), ("tripo_marines_bolt_pistol", "weapon_L")],
		"Missionária do Ministorum: maça e pistola bolt", skel=SKEL),
	"servitor": LU._biped("sor_servitor_t", "brute", [], "Monge servidor da Eclesiarquia: garras e a lanterna (constrói)", skel=SKEL),
	"seraphim": LU._biped("sor_seraphim_t", "axe_pistol", [("tripo_marines_bolt_pistol", "weapon_R"), ("tripo_marines_bolt_pistol", "weapon_L")],
		"Serafim: asas, auréola e duas pistolas bolt", skel=SKEL),
	"living_saint": LU._biped("sor_living_saint_t", "blade_1h", [("tripo_imperial_power_sword", "weapon_R")],
		"A Santa Viva: asas douradas e a Lâmina Ardente", skel=SKEL),
	"penitent": LU._biped("sor_penitent_t", "brute", [], "Penitent Engine: serras e lança-chamas nos braços", skel=SKEL),
	"immolator": LU._creature("sor_immolator", "Immolator: lança-chamas pesados gêmeos na torre gótica", walk_speed=9, run_speed=12,
		melee=False, shoot="attack", death_fx="particle/destruction_smoke_small.xml", skel=SKEL),
	"exorcist": LU._creature("sor_exorcist", "Exorcist: o órgão de mísseis", walk_speed=8, run_speed=11,
		melee=False, shoot="attack", death_fx="particle/destruction_smoke_small.xml", skel=SKEL),
}
FOOTPRINT = {"sororitas:immolator": (6.5, 10.5, 9.0), "sororitas:exorcist": (6.5, 11.0, 9.0), "sororitas:penitent": (5.0, 4.5, 7.5)}

# Prédios do usuário (relatório tools/models/export_report.json, "sororitas_<nome>").
STRUCTURES = dict(hq="sororitas_ecclesiarchal_chapel", barracks="sororitas_sororitas_convent",
	generator="sororitas_sacred_plasma_generator", thermo="sororitas_thermo_plasma_shrine", armory="sororitas_holy_reliquary",
	stable="sororitas_manufactorum", arsenal="sororitas_pristine_sanctuary", turret="sororitas_sororitas_turret",
	fortress="sororitas_living_saint_shrine", listening_post="sororitas_sororitas_listening_post")
DROP_UNITS = ("sentinel", "ratling", "cadian", "cadian_gl", "krieg", "krieg_flamer", "krieg_rider", "ogryn", "kasrkin", "commissar", "lord_general", "inquisitor",
	"knight", "heavy_knight")


# ------------------------------------------------------------ facção
def derive(F):
	"""FACTIONS["sororitas"] a partir da Guarda Imperial; entra no ORDER logo depois dela.
	F: o módulo tools/dow/factions.py (U, R, M, S, V, J e as armaduras)."""
	FACTIONS, VOICES, ORDER = F.FACTIONS, F.VOICES, F.ORDER
	U, R, M, S, V, J = F.U, F.R, F.M, F.S, F.V, F.J
	A_MED, A_MARINE, A_WALKER = F.A_MED, F.A_MARINE, F.A_WALKER
	f = copy.deepcopy(FACTIONS["imperial"])
	marines = FACTIONS["marines"]["units"]
	f.update(name=NAME, group="Imperium", emblem=os.path.join(MOD, "art/textures/ui/wh40k/emblems/sororitas.png"), history=HISTORY,
		bonuses=list(BONUSES), ai=["Ordem da Rosa Ensanguentada", "Ordem do Cálice de Ébano", "Ordem da Mártir", "Ordem do Manto Prateado",
		"Ordem da Pena Sagrada", "Ordem da Rosa Argêntea"], parent="imperial", primarch=LEADER, color=COLOR, standalone=True,
		art_parent="imperial", banner=BANNER)
	u = f["units"]
	for key in DROP_UNITS:
		u.pop(key, None)
	u["engineer"].update(name="Monge Servidor da Eclesiarquia", model=A % "servitor", portrait="units/sororitas/sor_servitor_t.png",
		desc="Servidor de túnica e garras a serviço da Ordem: ergue os conventos e santuários a partir dos contêineres STC e repara os veículos.")
	u["sister"] = dict(copy.deepcopy(marines["sister"]), model=A % "sister", portrait=P + "r0c2.png",
		desc="Irmã de Batalha: armadura energizada, bolter e a fé que não recua.")
	u["sister_flamer"] = U("Irmã com Lança-chamas", A % "sister_flamer", P + "r0c0.png", 260, A_MED, 10.0,
		R("Lança-chamas", 26, 700, ammo="flame", snd="flame", splash=(5, {"Fire": 10}), Fire=14),
		desc="Purga o herege pelo fogo: chamas em leque contra infantaria escondida.")
	u["sister_melta"] = U("Irmã com Fuzil de Fusão", A % "sister_melta", P + "r1c1.png", 260, A_MED, 10.0,
		R("Fuzil de fusão", 40, 1800, ammo="las_heavy", snd="rail", vs=F.AT, Fire=40, Pierce=30),
		desc="Fuzil de fusão de curto alcance: derrete blindados e portões.")
	# Serafim de asas (modelo do usuário): o voo curto vira o das asas.
	u["seraphim"] = dict(copy.deepcopy(marines["seraphim"]), model=A % "seraphim", portrait=P + "r2c1.png",
		jet=J("wings", "pistols", (3.0, 0.8, 1.5)), desc="Serafim: as asas da Ordem. Voa curto e atira com as duas pistolas bolt enquanto avança.")
	u["repentia"] = U("Irmã Repentia", A % "repentia", P + "r1c2.png", 220, F.A_LIGHT, 12.5, None,
		M("Eviscerador", 1000, splash=(2.5, {"Hack": 12}), Hack=48, Pierce=8), charge=None,
		desc="Irmã penitente que busca a morte em batalha: sem armadura, corre para o inimigo com o eviscerador de duas mãos.")
	u["retributor"] = U("Retribuidora", A % "sister", P + "r0c3.png", 300, A_MED, 9.0,
		R("Bolter pesado", 75, 400, ammo="heavy", snd="bolt", Pierce=14, Crush=4),
		desc="Esquadra de armas pesadas: bolters pesados que varrem a infantaria de longe.")
	u["celestian"] = U("Celestina Sacresanta", A % "celestian", P + "r1c3.png", 420, A_MARINE, 10.0,
		R("Bolter", 65, 800, ammo="bolt", snd="bolt", Pierce=18, Crush=4), M("Maça e escudo", 900, Crush=30, Hack=12),
		desc="A guarda de honra da Canonisa: escudo, maça e a melhor armadura da Ordem.")
	u["canoness"] = U(LEADER, A % "canoness", P + "r1c0.png", 1500, A_MARINE, 10.0,
		R("Pistola de inferno", 40, 1000, ammo="las_heavy", snd="lasgun", Pierce=22, Fire=10), M("Espada de energia", 900, Hack=55, Pierce=12),
		desc="Herói de comando: a líder da Ordem inspira as Irmãs à sua volta e corta heróis com a espada de energia.", charge=(900, 6))
	u["priest"] = U("Missionária do Ministorum", A % "missionary", P + "r2c3.png", 900, A_MED, 10.0,
		R("Pistola bolt", 40, 1000, ammo="bolt", snd="bolt", Pierce=16), M("Maça sagrada", 1100, Crush=50, Hack=15),
		desc="Herói: prega a fé do Imperador na linha de frente, com o cajado-relicário nas costas e a maça na mão.")
	u["living_saint"] = U("A Santa Viva", A % "living_saint", P + "r2c0.png", 4500, A_MARINE, 15.0,
		R("Chamas sagradas", 45, 900, ammo="flame", snd="flame", splash=(5, {"Fire": 25}), Fire=40),
		M("Lâmina Ardente", 800, Hack=110, Fire=40), charge=(800, 6), heal=(18, 12, 2000), jet=J("wings", "sword", (3.6, 0.8, 1.8)),
		desc="A enviada do Imperador: voa sobre as linhas, queima o inimigo com chamas sagradas e cura as Irmãs por perto.")
	u["penitent"] = U("Penitent Engine", A % "penitent", P + "r3c1.png", 1300, A_WALKER, 10.0,
		R("Lança-chamas gêmeos", 24, 700, ammo="flame", snd="flame", splash=(5, {"Fire": 12}), Fire=16),
		M("Serras de penitência", 1100, rng=5, Hack=60, Crush=20), kind="walker",
		desc="Um pecador preso num andador de serras e lança-chamas: corre para o inimigo em busca de redenção.")
	# Immolator e Exorcist: modelos próprios (antes o Chimera e o Basilisk com outro nome).
	u["immolator"] = U("Immolator", A % "immolator", P + "r3c3.png", 2200, F.A_TANK, 12.0,
		R("Lança-chamas pesados gêmeos", 30, 800, ammo="flame", snd="flame", splash=(6, {"Fire": 14}), Fire=22, Pierce=6), kind="vehicle",
		desc="Transporte da Ordem: leva até oito Irmãs e queima a infantaria com os lança-chamas pesados gêmeos da torre.")
	u["exorcist"] = U("Exorcist", A % "exorcist", P + "r2c2.png", 2600, F.A_TANK, 8.5,
		R("Mísseis do órgão Exorcist", 120, 4200, ammo="cannon", snd="cannon", splash=(6, {"Crush": 30, "Fire": 15}), vs=F.AT, minr=14,
			Pierce=45, Crush=55, Fire=15), kind="vehicle",
		desc="O órgão de mísseis da Eclesiarquia: salvas de muito longe, fortes contra blindados e prédios.")
	sq = f["squads"]
	sq.clear()
	sq["squad_sisters"] = S("Esquadra de Irmãs de Batalha",
		"Irmãs com bolter. Cresce até dez; o lança-chamas e o fuzil de fusão são as armas especiais.",
		[("sister", 8), ("sister_flamer", 1), ("sister_melta", 1)], 5, (300, 20), (45, 5), at="hq", leader="sister")
	sq["squad_seraphim"] = dict(copy.deepcopy(FACTIONS["marines"]["squads"]["squad_seraphim"]), at="barracks", tier=1,
		desc="Irmãs com asas e duas pistolas bolt: rápidas, atiram enquanto avançam. Cresce até seis.")
	sq["squad_repentia"] = S("Irmãs Repentia", "Penitentes com eviscerador e sem armadura: rápidas e letais no corpo a corpo. Cresce até oito.",
		[("repentia", 8)], 4, (240, 40), (35, 8), tier=1, profile="assault")
	sq["squad_retributors"] = S("Retribuidoras", "Esquadra de armas pesadas: bolters pesados contra a infantaria. Cresce até seis.",
		[("retributor", 6)], 3, (300, 80), (60, 15), tier=2, profile="defense")
	sq["squad_celestians"] = S("Celestinas Sacresantas", "A guarda de honra da Ordem: escudos, maças e bolters. Cresce até seis.",
		[("celestian", 6)], 3, (420, 120), (80, 20), tier=2, profile="assault")
	f["vehicles"] = dict(penitent=V("penitent", (180, 80), at="stable", tier=1, pop=3),
		immolator=V("immolator", (260, 120), at="stable", tier=1, pop=4, time=30, garrison=8),
		exorcist=V("exorcist", (420, 320), at="arsenal", tier=2, pop=6, time=45))
	f["turret_vehicles"] = []
	f["aircraft"] = []
	f.pop("vehicle_at", None)
	f.pop("vehicle_names", None)
	f["heroes"] = dict(canoness=dict(cost=(400, 120), at="hq", tier=1), priest=dict(cost=(250, 50), at="barracks", tier=1))
	f["relic"] = dict(living_saint=V("living_saint", (800, 500), at="fortress", tier=3, pop=10, time=80))
	f["air_strikes"] = []
	powers = f["powers"]
	powers.pop("stable", None)
	f["powers"] = powers
	f["roles"] = ["hq", "barracks", "generator", "thermo", "armory", "stable", "arsenal", "turret", "fortress"]
	f["structures"] = dict(STRUCTURES)
	f["tiers"] = dict(fortress=2)
	f["costs"] = dict(fortress=(400, 250, 80))
	f.pop("energy", None)
	f["names"] = dict(hq="Capela Eclesiárquica", barracks="Convento da Adepta Sororitas", generator="Gerador de Plasma",
		thermo="Gerador Termoplasma", armory="Relicário Sagrado", stable="Manufactorum", arsenal="Santuário Imaculado",
		turret="Torre de Bólter Pesado", fortress="Santuário da Santa Viva", listening_post="Posto de Escuta", mine="Campo Minado")
	f["tooltips"] = dict(
		hq="Capela Eclesiárquica: o centro da missão. Treina o Monge Servidor, as Irmãs de Batalha e a Canonisa e pesquisa os Níveis 2 e 3. Gera 2 de Requisição por segundo.",
		barracks="Convento da Adepta Sororitas: treina as Irmãs, as Serafins, as Repentia, a Missionária do Ministorum e, no Nível 2, as Retribuidoras e as Celestinas.",
		generator="Gerador de Plasma: 1 de Energia por segundo. Limite de 4, mais 2 por Quartel-General.",
		thermo="Gerador Termoplasma: o fogo sagrado do planeta, 3 de Energia por segundo. Limite de 2.",
		armory="Relicário Sagrado: guarda as relíquias da Ordem; pesquisa melhorias de armas e armaduras. Exigido pelo Nível 2.",
		stable="Manufactorum: treina o Penitent Engine e o Immolator.",
		arsenal="Santuário Imaculado (Nível 2): treina o Exorcist. Exigido pelo Nível 3; libera o Bombardeio Orbital.",
		turret="Torre de Bólter Pesado: o canhão gira atrás da infantaria que se aproxima.",
		fortress="Santuário da Santa Viva (Nível 2): no Nível 3, chama a Santa Viva.")
	f["tint"] = None
	FACTIONS[CIV] = f
	# O Missionário e o Monge Servidor (construtor) são homens: a voz do
	# Capelão (o pregador) e a do guarda masculino (sem sortear o feminino).
	voices = dict(VOICES["imperial"], _="sister", engineer="guard_male", priest="chaplain", penitent="guard_crew",
		immolator="guard_crew", exorcist="guard_crew", vehicles="guard_crew")
	VOICES[CIV] = voices
	ORDER.insert(ORDER.index("imperial") + 1, CIV)


# --------------------------------------------------------- mecânicas
def faction_data():
	"""simulation/data/factions/sororitas.json: a Fé Inabalável (doutrina)."""
	return {
		"Name": NAME,
		"Doctrine": [
			{"affects": ["Infantry"], "modifications": [{"value": "Health/Max", "multiply": 1.1}]},
			{"affects": ["Vehicle"], "modifications": [
				{"value": "Cost/Resources/requisition", "multiply": 0.9}, {"value": "Cost/Resources/energy", "multiply": 0.9}]},
		],
	}


# ------------------------------------------------------------- arquivos
def assets(write):
	"""Actors dos modelos do usuário (units/sororitas/*)."""
	for name, text in ACTOR_TEXT.items():
		write("art/actors/" + A % name, text)
