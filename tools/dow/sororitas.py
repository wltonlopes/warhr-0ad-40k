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
  - o Penitent Engine (o andador da Sentinela), o Immolator (o Chimera) e o
    Exorcist (o Basilisk);
  - a Fé Inabalável (doutrina): infantaria com +10% de vida e veículos 10%
    mais baratos.

Lido por tools/dow/factions.py (derive), tools/dow/gen_dow.py (assets) e
tools/dow/mechanics.py (faction_data).
"""
import copy
import os


import chapters as CH
import vraks as VRAKS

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
SISTER = "units/w40k/marines/sister.xml"
SERAPHIM = "units/w40k/marines/seraphim.xml"
# Pregador do Ministorum: a malha e as animações do Comissário, com a túnica
# carmim de Xaphan (a mesma textura, vraks.xaphan_texture) e o cajado-relicário, sem a mitra.
PRIEST = "units/sororitas/priest.xml"
PRIEST_TEX = VRAKS.XAPHAN_TEX
PRIEST_ACTOR = VRAKS.XAPHAN_ACTOR.replace(VRAKS.XAPHAN_TEX, PRIEST_TEX).replace(
	'\t\t\t\t<prop actor="props/units/vraks/vraks_xaphan_mitre.xml" attachpoint="helmet"/>\n', "").replace(
	"Vraks: o Arqui-Diácono Xaphan (tools/dow/vraks.py)", "Adepta Sororitas: o Pregador do Ministorum (tools/dow/sororitas.py)")

# Prédios do usuário (relatório tools/models/export_report.json, "sororitas_<nome>").
STRUCTURES = dict(hq="sororitas_ecclesiarchal_chapel", barracks="sororitas_sororitas_convent",
	generator="sororitas_sacred_plasma_generator", thermo="sororitas_thermo_plasma_shrine", armory="sororitas_holy_reliquary",
	stable="sororitas_manufactorum", arsenal="sororitas_pristine_sanctuary", turret="sororitas_sororitas_turret",
	fortress="sororitas_living_saint_shrine", listening_post="sororitas_sororitas_listening_post")
DROP_UNITS = ("cadian", "cadian_gl", "krieg", "krieg_flamer", "krieg_rider", "ogryn", "kasrkin", "commissar", "lord_general",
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
	u["engineer"].update(name="Tecnossacerdote da Eclesiarquia",
		desc="Sacerdote do Deus-Máquina a serviço da Ordem: ergue os conventos e santuários a partir dos contêineres STC e repara os veículos.")
	u["sister"] = dict(copy.deepcopy(marines["sister"]), portrait=P + "r0c2.png",
		desc="Irmã de Batalha: armadura energizada, bolter e a fé que não recua.")
	u["sister_flamer"] = U("Irmã com Lança-chamas", SISTER, P + "r0c0.png", 260, A_MED, 10.0,
		R("Lança-chamas", 26, 700, ammo="flame", snd="flame", splash=(5, {"Fire": 10}), Fire=14),
		desc="Purga o herege pelo fogo: chamas em leque contra infantaria escondida.")
	u["sister_melta"] = U("Irmã com Fuzil de Fusão", SISTER, P + "r1c1.png", 260, A_MED, 10.0,
		R("Fuzil de fusão", 40, 1800, ammo="las_heavy", snd="rail", vs=F.AT, Fire=40, Pierce=30),
		desc="Fuzil de fusão de curto alcance: derrete blindados e portões.")
	u["seraphim"] = dict(copy.deepcopy(marines["seraphim"]), portrait=P + "r2c1.png")
	u["retributor"] = U("Retribuidora", SISTER, P + "r0c3.png", 300, A_MED, 9.0,
		R("Bolter pesado", 75, 400, ammo="heavy", snd="bolt", Pierce=14, Crush=4),
		desc="Esquadra de armas pesadas: bolters pesados que varrem a infantaria de longe.")
	u["celestian"] = U("Celestina Sacresanta", SISTER, P + "r1c3.png", 420, A_MARINE, 10.0,
		R("Bolter", 65, 800, ammo="bolt", snd="bolt", Pierce=18, Crush=4), M("Maça e escudo", 900, Crush=30, Hack=12),
		desc="A guarda de honra da Canonisa: escudo, maça e a melhor armadura da Ordem.")
	u["canoness"] = U(LEADER, SISTER, P + "r1c0.png", 1500, A_MARINE, 10.0,
		R("Pistola de inferno", 40, 1000, ammo="las_heavy", snd="lasgun", Pierce=22, Fire=10), M("Espada de energia", 900, Hack=55, Pierce=12),
		desc="Herói de comando: a líder da Ordem inspira as Irmãs à sua volta e corta heróis com a espada de energia.", charge=(900, 6))
	u["priest"] = U("Pregador do Ministorum", PRIEST, P + "r2c3.png", 900, A_MED, 10.0,
		R("Pistola bolt", 40, 1000, ammo="bolt", snd="bolt", Pierce=16), M("Eviscerador", 1100, Hack=55, Crush=15),
		desc="Herói: prega a fé do Imperador na linha de frente; o eviscerador abre caminho no corpo a corpo.")
	u["living_saint"] = U("A Santa Viva", SERAPHIM, P + "r2c0.png", 4500, A_MARINE, 15.0,
		R("Chamas sagradas", 45, 900, ammo="flame", snd="flame", splash=(5, {"Fire": 25}), Fire=40),
		M("Lâmina Ardente", 800, Hack=110, Fire=40), charge=(800, 6), heal=(18, 12, 2000), jet=J("pack", "sword", (3.0, 0.8, 0.4)),
		desc="A enviada do Imperador: voa sobre as linhas, queima o inimigo com chamas sagradas e cura as Irmãs por perto.")
	u["penitent"] = U("Penitent Engine", "units/imperial/sentinel_walker.xml", P + "r3c1.png", 1300, A_WALKER, 10.0,
		R("Lança-chamas gêmeos", 24, 700, ammo="flame", snd="flame", splash=(5, {"Fire": 12}), Fire=16),
		M("Serras de penitência", 1100, rng=5, Hack=60, Crush=20), kind="walker",
		desc="Um pecador preso num andador de serras e lança-chamas: corre para o inimigo em busca de redenção.")
	sq = f["squads"]
	sq.clear()
	sq["squad_sisters"] = S("Esquadra de Irmãs de Batalha",
		"Irmãs com bolter. Cresce até dez; o lança-chamas e o fuzil de fusão são as armas especiais.",
		[("sister", 8), ("sister_flamer", 1), ("sister_melta", 1)], 5, (300, 20), (45, 5), at="hq", leader="sister")
	sq["squad_seraphim"] = dict(copy.deepcopy(FACTIONS["marines"]["squads"]["squad_seraphim"]), at="barracks", tier=1)
	sq["squad_retributors"] = S("Retribuidoras", "Esquadra de armas pesadas: bolters pesados contra a infantaria. Cresce até seis.",
		[("retributor", 6)], 3, (300, 80), (60, 15), tier=2, profile="defense")
	sq["squad_celestians"] = S("Celestinas Sacresantas", "A guarda de honra da Ordem: escudos, maças e bolters. Cresce até seis.",
		[("celestian", 6)], 3, (420, 120), (80, 20), tier=2, profile="assault")
	f["vehicles"] = dict(penitent=V("penitent", (180, 80), at="stable", tier=1, pop=3))
	f["turret_vehicles"] = ["vehicle_chimera", "vehicle_basilisk"]
	f["aircraft"] = []
	f["vehicle_at"] = dict(vehicle_basilisk="arsenal")
	f["vehicle_names"] = dict(
		vehicle_chimera=dict(generic="Transporte Lança-chamas", specific="Immolator", icon=P + "r3c3.png",
			comment="Immolator: o transporte da Ordem; leva uma esquadra e a torre de bolters pesados gêmeos atira.",
			tooltip="Transporte da Ordem: leva até 8 Irmãs. Torre de bolters pesados gêmeos contra infantaria.",
			turret_attack=lambda G: G["ranged"]("Bolters pesados gêmeos", 16, 3, 60, 500, "Human", **G["BOLTER"])),
		vehicle_basilisk=dict(generic="Órgão de Mísseis", specific="Exorcist", icon=P + "r2c2.png",
			comment="Exorcist: o órgão de mísseis da Eclesiarquia; salvas de longe contra blindados e prédios.",
			tooltip="Artilharia sagrada (Santuário Imaculado): salvas de mísseis de muito longe, fortes contra veículos e estruturas."))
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
		hq="Capela Eclesiárquica: o centro da missão. Treina o Tecnossacerdote, as Irmãs de Batalha e a Canonisa e pesquisa os Níveis 2 e 3. Gera 2 de Requisição por segundo.",
		barracks="Convento da Adepta Sororitas: treina as Irmãs, as Serafins, o Pregador do Ministorum e, no Nível 2, as Retribuidoras e as Celestinas.",
		generator="Gerador de Plasma: 1 de Energia por segundo. Limite de 4, mais 2 por Quartel-General.",
		thermo="Gerador Termoplasma: o fogo sagrado do planeta, 3 de Energia por segundo. Limite de 2.",
		armory="Relicário Sagrado: guarda as relíquias da Ordem; pesquisa melhorias de armas e armaduras. Exigido pelo Nível 2.",
		stable="Manufactorum: treina o Penitent Engine e o Immolator.",
		arsenal="Santuário Imaculado (Nível 2): treina o Exorcist. Exigido pelo Nível 3; libera o Bombardeio Orbital.",
		turret="Torre de Bólter Pesado: o canhão gira atrás da infantaria que se aproxima.",
		fortress="Santuário da Santa Viva (Nível 2): no Nível 3, chama a Santa Viva.")
	f["tint"] = None
	FACTIONS[CIV] = f
	voices = dict(VOICES["imperial"], _="sister", engineer=VOICES["imperial"]["_"], priest="commissar", penitent="guard_crew",
		vehicles="guard_crew")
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
	"""Actor do Pregador do Ministorum (a textura é a de Xaphan, gravada por vraks.assets)."""
	write("art/actors/" + PRIEST, PRIEST_ACTOR)
