#!/usr/bin/env python3
"""Tecnologias das facções do warhr, uma por ícone dos atlas de refs/techs/
(recortados por tools/dow/tech_icons.py). Substituem as melhorias genéricas
de armas e armaduras do jogo base (soldier_attack_* e soldier_resistance_*).

Grava:
  simulation/data/technologies/w40k_<id>.json   uma por tecnologia
  a lista <Researcher> dos prédios em simulation/templates/structures/<civ>/
  (tools/dow/gen_dow.py também a usa, via researcher_xml(), ao refazer os prédios)

Nomes, descrições e tooltips em inglês (pedido do usuário). O tooltip sai
dos efeitos, para não ficar diferente do que a tecnologia faz.

Uso (na pasta do mod):
  python3 tools/dow/techs.py
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import tech_icons  # noqa: E402

TECH_DIR = "simulation/data/technologies"
# Técnicas antigas que saem dos prédios (e cujos .json do mod são apagados).
OLD = ["soldier_%s_%s_0%d" % (k, t, n) for k, t in (("attack", "ranged"), ("attack", "melee"),
	("resistance", "hack"), ("resistance", "pierce")) for n in (1, 2, 3)]
# O que o QG já pesquisava.
HQ_BASE = ["phase_town_{civ}", "phase_city_{civ}", "unlock_shared_los"]

TIERS = {
	1: ({"requisition": 150, "energy": 50}, 30, None),
	2: ({"requisition": 250, "energy": 125}, 40, "phase_town"),
	3: ({"requisition": 400, "energy": 250}, 55, "phase_city"),
}
TIER_TIP = {2: "Requires Tier 2.", 3: "Requires Tier 3."}

DAMAGE = ("Hack", "Pierce", "Crush", "Fire", "Poison")

# Efeitos: (classes, chave, valor). "classes" separa por espaço os alvos
# alternativos (cada um vira uma modificação própria; não repita uma classe
# que já contenha outra da mesma lista, como Infantry e Hero).
#   rdmg / mdmg[:Tipo]   dano à distância / corpo a corpo (multiplica)
#   rrate / mrate        intervalo entre ataques (multiplica; < 1 = mais rápido)
#   range spread         alcance e dispersão dos tiros (multiplica)
#   armor:Tipo           resistência (soma níveis)
#   hp speed run vision capture time cost build autobuild heal territory capregen  (multiplica)
#   regen pop garrison   (soma)
#   req energy           renda de Requisição / Energia (multiplica)
PATHS = {
	"rrate": ["Attack/Ranged/RepeatTime"], "mrate": ["Attack/Melee/RepeatTime"],
	"range": ["Attack/Ranged/MaxRange"], "spread": ["Attack/Ranged/Projectile/Spread"],
	"hp": ["Health/Max"], "regen": ["Health/RegenRate"], "speed": ["UnitMotion/WalkSpeed"],
	"run": ["UnitMotion/RunMultiplier"], "vision": ["Vision/Range"], "capture": ["Attack/Capture/Capture"],
	"time": ["Cost/BuildTime"], "cost": ["Cost/Resources/requisition", "Cost/Resources/energy"],
	"build": ["Builder/Rate"], "autobuild": ["AutoBuildable/Rate"], "heal": ["Heal/Health"],
	"territory": ["TerritoryInfluence/Radius"], "capregen": ["Capturable/RegenRate"],
	"pop": ["Population/Bonus"], "garrison": ["GarrisonHolder/Max"],
	"req": ["ResourceTrickle/Rates/requisition"], "energy": ["ResourceTrickle/Rates/energy"],
}
ADD = ("armor", "regen", "pop", "garrison")

LABEL = {
	"Infantry": "Infantry", "Vehicle": "Vehicles", "VehicleTurret": None, "Hero": "Heroes", "Walker": "Walkers",
	"Tank": "Tanks", "Drone": "Drones", "Healer": "Healers", "DowBuilder": "Builders", "Structure": "Structures",
	"DowTurret": "Turrets", "DowHq": "Headquarters", "DowGenerator": "Generators", "DowThermo": "Advanced generators",
	"StrategicPoint": "Strategic points",
}
PHRASE = {
	"rdmg": "ranged damage", "mdmg": "melee damage", "rrate": "ranged attack speed", "mrate": "melee attack speed",
	"range": "range", "spread": "accuracy", "hp": "health", "regen": "health regeneration", "speed": "movement speed",
	"run": "running speed", "vision": "vision range", "capture": "capture rate", "time": "training/build time",
	"cost": "cost", "build": "build rate", "autobuild": "self-construction rate", "heal": "healing",
	"territory": "territory radius", "capregen": "capture resistance", "pop": "population", "garrison": "garrison capacity",
	"req": "Requisition income", "energy": "Energy income",
}

# Atalhos de efeitos repetidos.
INF, VEH, VEH_ALL = "Infantry", "Vehicle", "Vehicle VehicleTurret"
GEN = "DowGenerator DowThermo"


def T(slug, name, icon, where, tier, desc, effects, after=None):
	return dict(slug=slug, name=name, icon=icon, where=where, tier=tier, desc=desc, effects=effects, after=after)


# ------------------------------------------------------------ Space Marines
SM_GENERAL = [
	T("sm_power_armour", "Power Armour", 14, "armory", 1, "Ceramite plates and fibre bundles turn las and blade alike.",
		[(INF, "armor:Hack", 1), (INF, "armor:Pierce", 1)]),
	T("sm_bolters", "Bolters", 15, "armory", 1, "Mass-reactive rounds blessed by the Chapter's Techmarines.",
		[(INF, "rdmg", 1.15)]),
	T("sm_auspex", "Auspex Scanners", 16, "hq", 1, "Handheld scanners reveal the foe long before he reveals himself.",
		[(INF + " " + VEH, "vision", 1.2)]),
	T("sm_medicae", "Medicae Systems", 17, "hq", 2, "Apothecaries and the Larraman organ keep the battle-brothers fighting.",
		[(INF, "regen", 1.0), ("Healer", "heal", 1.25)]),
	T("sm_orbital_signals", "Orbital Signals", 18, "hq", 2, "The strike cruiser in orbit relays supplies to every held position.",
		[("StrategicPoint", "req", 1.2)]),
	T("sm_munitions", "Munitorum Supplies", 19, "armory", 2, "Full magazines and spare power cells for every squad and vehicle.",
		[(INF + " " + VEH_ALL, "rrate", 0.9)]),
]
SM_CHAPTER = {
	"salamanders": [
		T("sal_incendiary", "Incendiary Weapons", 0, "armory", 2, "Promethium forged on Nocturne burns through cover and flesh.",
			[(INF, "rdmg", 1.15), (INF, "rdmg:Fire", 1.3)]),
		T("sal_thermal_armour", "Thermal-Resistant Armour", 1, "armory", 2, "Armour tempered in the volcanoes of Nocturne.",
			[(INF, "armor:Fire", 3), (INF, "armor:Hack", 1)]),
	],
	"ultramarines": [
		T("ultra_cogitator", "Tactical Cogitator", 2, "hq", 2, "The Codex Astartes, distilled into battlefield calculations.",
			[(INF + " " + VEH_ALL, "range", 1.08), (INF, "capture", 1.25)]),
		T("ultra_bolter_discipline", "Bolter Discipline", 3, "armory", 2, "Controlled fire, as Guilliman taught.",
			[(INF, "rdmg", 1.1), (INF, "spread", 0.8)]),
	],
	"blood_angels": [
		T("ba_jump_packs", "Jump Pack Assault", 4, "armory", 2, "The sons of Sanguinius descend on wings of fire.",
			[(INF, "speed", 1.15)]),
		T("ba_power_weapons", "Power Weapons", 5, "armory", 2, "Disruption fields that cleave armour like parchment.",
			[(INF, "mdmg", 1.25)]),
	],
	"dark_angels": [
		T("da_terminator_armour", "Terminator Armour", 6, "armory", 3, "Tactical Dreadnought Armour from the Rock's vaults.",
			[(INF, "hp", 1.15), (INF, "armor:Pierce", 1)]),
		T("da_plasma", "Plasma Weapons", 7, "armory", 3, "Ancient plasma weapons, as deadly to the foe as they are unstable.",
			[(INF + " " + VEH_ALL, "rdmg", 1.2)]),
	],
	"space_wolves": [
		T("sw_frost_blades", "Frost Blades", 8, "armory", 2, "Fenrisian blades for warriors who fight like beasts.",
			[(INF, "mdmg", 1.25), (INF, "mrate", 0.9)]),
		T("sw_tracking", "Tracking Augmetics", 9, "hq", 2, "Bionic senses that hunt like the wolves of Fenris.",
			[(INF, "vision", 1.25), (INF, "speed", 1.05)]),
	],
	"imperial_fists": [
		T("if_fortification", "Fortification Engineering", 10, "hq", 1, "Dorn's sons raise walls faster than any foe can breach them.",
			[("Structure", "hp", 1.25), ("DowBuilder", "build", 1.2), ("Structure", "autobuild", 1.2)]),
		T("if_siege_defence", "Siege Defence Systems", 11, "arsenal", 2, "Heavy bolters and lascannons on every rampart.",
			[("Structure", "rdmg", 1.25), ("Structure", "range", 1.1)]),
	],
	"black_templars": [
		T("bt_crusade_relics", "Crusade Relics", 12, "hq", 2, "Holy relics carried into battle stir the zeal of the Crusade.",
			[(INF, "capture", 1.25), (INF, "hp", 1.1)]),
		T("bt_assault_gear", "Assault Equipment", 13, "armory", 2, "Chainswords and grenades for the charge.",
			[(INF, "mdmg", 1.2), (INF, "speed", 1.05)]),
	],
}
# Badab (Astral Claws do Tirano, civ "badab", tools/dow/badab.py): as fortalezas da Fenda de Maelstrom e a tomada
# do setor. Reaproveitam tecnologias de outros capítulos (cada ícone do atlas
# é usado uma vez só; civ_techs_by_slug junta as repetidas).
SM_CHAPTER["astral_claws"] = [SM_CHAPTER["imperial_fists"][0], SM_CHAPTER["ultramarines"][0]]

# --------------------------------------------------------------------- Caos
CSM_GENERAL = [
	T("csm_corrupted_armour", "Corrupted Power Armour", 12, "armory", 1, "Armour fused with the Warp, ten thousand years old.",
		[(INF, "armor:Hack", 1), (INF, "armor:Pierce", 1)]),
	T("csm_chaos_bolters", "Chaos Bolters", 13, "armory", 1, "Bolters inscribed with runes of the Dark Gods.",
		[(INF, "rdmg", 1.15)]),
	T("csm_warp_reactors", "Warp Reactors", 14, "hq", 2, "Daemon-bound reactors that feed on the Immaterium.",
		[(GEN, "energy", 1.2)]),
	T("csm_daemon_engines", "Daemon Engines", 15, "stable", 2, "Machines possessed by hungry daemons.",
		[(VEH, "hp", 1.15), (VEH_ALL, "rdmg", 1.1), (VEH, "mdmg", 1.1)]),
	T("csm_dark_rituals", "Dark Rituals", 16, "hq", 2, "Blood sacrifices bind the favour of the Gods to the champions.",
		[("Hero", "hp", 1.2), ("Hero", "regen", 2.0)]),
	T("csm_mutation", "Mutation Enhancements", 17, "armory", 3, "The gifts of Chaos: claws, hide and unnatural vigour.",
		[(INF, "hp", 1.15)]),
]
CSM_LEGION = {
	"black_legion": [
		T("bl_command_armour", "Command Armour", 0, "hq", 2, "The war-plate of Abaddon's chosen lieutenants.",
			[("Hero", "armor:Hack", 2), ("Hero", "armor:Pierce", 2), ("Hero", "hp", 1.15)]),
		T("bl_warp_weapons", "Warp-Forged Weapons", 1, "armory", 2, "Weapons quickened by the power of the Warp.",
			[(INF, "rdmg", 1.1), (INF, "mdmg", 1.15)]),
	],
	"word_bearers": [
		T("wb_scriptures", "Relics and Scriptures of Chaos", 2, "hq", 2, "Lorgar's litanies drive the faithful forward.",
			[(INF, "capture", 1.3), (INF, "armor:Hack", 1)]),
		T("wb_daemon_summoning", "Daemon Summoning", 3, "barracks", 2, "Dark pacts that pull warriors from the Warp.",
			[(INF, "time", 0.85), ("Structure", "autobuild", 1.2)]),
	],
	"death_guard": [
		T("dg_plague_armour", "Plague-Ridden Armour", 4, "armory", 2, "Bloated flesh and rotting plate that shrug off wounds.",
			[(INF, "armor:Poison", 3), (INF, "armor:Hack", 1), (INF, "regen", 1.0)]),
		T("dg_toxic_weapons", "Toxic and Biological Weapons", 5, "armory", 2, "Plague bolts and blight grenades of Nurgle.",
			[(INF, "rdmg", 1.1), (INF, "rdmg:Poison", 1.5)]),
	],
	"emperors_children": [
		T("ec_sonic_weapons", "Sonic Weapons", 6, "armory", 2, "Screaming blasts of sound that shatter armour and minds.",
			[(INF, "rdmg", 1.15), (INF, "range", 1.05)]),
		T("ec_decadent_enhancements", "Decadent Combat Enhancements", 7, "armory", 2, "Stimms and surgery for perfect, excessive violence.",
			[(INF, "speed", 1.1), (INF, "mrate", 0.9)]),
	],
	"world_eaters": [
		T("we_chainaxes", "Chainaxes and Butcher Weapons", 8, "armory", 2, "Blood for the Blood God!",
			[(INF, "mdmg", 1.3)]),
		T("we_butchers_nails", "Berserker Fury Implants", 9, "armory", 2, "The Butcher's Nails burn away all but rage.",
			[(INF, "mrate", 0.85), (INF, "hp", 1.1)]),
	],
	"thousand_sons": [
		T("ts_warp_sorcery", "Warp Sorcery", 10, "hq", 2, "The sorcerers of Prospero unleash the raw Warp.",
			[("Hero", "rdmg", 1.25), ("Hero", "range", 1.1)]),
		T("ts_rubric_automata", "Rubric Automata", 11, "armory", 2, "Dust-filled armour that will not fall.",
			[(INF, "armor:Pierce", 2), (INF, "armor:Hack", 1)]),
	],
}

# ----------------------------------------------------------- Guarda Imperial
IMPERIAL = [
	T("ig_lasguns", "Lasguns", 0, "armory", 1, "The reliable lasgun, issued by the trillion.", [(INF, "rdmg", 1.1)]),
	T("ig_improved_lasguns", "Improved Lasguns", 1, "armory", 2, "Overcharged power packs and better focusing lenses.",
		[(INF, "rdmg", 1.15)], after="ig_lasguns"),
	T("ig_heavy_las", "Heavy Las Weapons", 2, "armory", 2, "Lascannons and multi-lasers for the heavy weapon teams.",
		[(INF, "rdmg:Crush", 1.3), (INF, "rdmg:Pierce", 1.1)]),
	T("ig_grenades", "Grenades (Krak/Frag)", 3, "armory", 1, "Frag against infantry, krak against armour.",
		[(INF, "rdmg:Crush", 1.2), (INF, "rdmg:Hack", 1.2)]),
	T("ig_flak_armour", "Flak Armour", 4, "armory", 1, "Standard-issue flak vests and helmets.",
		[(INF, "armor:Pierce", 1), (INF, "armor:Hack", 1)]),
	T("ig_recon", "Recon Equipment", 5, "armory", 1, "Magnoculars and scouting gear for every squad.", [(INF, "vision", 1.25)]),
	T("ig_vox", "Vox Systems", 6, "hq", 1, "Vox-casters link every squad to command. The Lord General gains his Vox Operator: Call Reinforcements (a Valkyrie drops a squad by parachute).", [(INF + " " + VEH, "vision", 1.1), (INF, "capture", 1.15)]),
	T("ig_command_post", "Command Post (C2)", 7, "hq", 2, "A fortified command centre to coordinate the regiment.",
		[("DowHq", "hp", 1.25), ("DowHq", "pop", 10)]),
	T("ig_tactical_planning", "Tactical Planning", 8, "hq", 3, "Officers plan firing lanes and fields of fire.",
		[(INF + " " + VEH_ALL, "range", 1.06)]),
	T("ig_chimera", "Armoured Transport (Chimera)", 9, "stable", 2, "Production lines for the Chimera and its kin.",
		[(VEH, "time", 0.8)]),
	T("ig_leman_russ", "Leman Russ Battle Tank", 10, "stable", 2, "The backbone of the Imperial armoured companies.",
		[(VEH_ALL, "rdmg", 1.15)]),
	T("ig_vehicle_armour", "Improved Armour (Vehicles)", 11, "stable", 2, "Extra plating welded on by the Enginseers.",
		[(VEH, "armor:Pierce", 2), (VEH, "armor:Crush", 1)]),
	T("ig_engines", "Reinforced Engines", 12, "stable", 2, "Overhauled engines for speed on the battlefield.", [(VEH, "speed", 1.15)]),
	T("ig_targeting", "Targeting Systems", 13, "stable", 2, "Auspex-linked gunsights for every main gun.",
		[(VEH_ALL, "spread", 0.75), (VEH_ALL, "range", 1.05)]),
	T("ig_artillery_batteries", "Artillery Batteries", 14, "arsenal", 2, "Field guns dug in behind the lines.", [("Structure", "rdmg", 1.2)]),
	T("ig_rocket_artillery", "Rocket Artillery", 15, "arsenal", 2, "Multiple rocket launchers saturate the target area.",
		[(VEH_ALL, "rrate", 0.9), ("Structure", "rrate", 0.9)]),
	T("ig_indirect_fire", "Indirect Fire", 16, "arsenal", 2, "Forward observers correct every salvo.",
		[(VEH_ALL + " Structure", "range", 1.1)]),
	T("ig_he_shells", "High-Explosive Shells", 17, "arsenal", 3, "Shells packed with high explosive.",
		[(VEH_ALL + " Structure", "rdmg:Crush", 1.3)]),
	T("ig_trenches", "Trenches and Defence Lines", 18, "arsenal", 1, "Dig in. The Emperor protects those who dig. Unlocks the Trench for the builder.",
		[("Structure", "armor:Pierce", 2)]),
	T("ig_obstacles", "Obstacles (Wire, Mines, Stakes)", 19, "arsenal", 2, "Razor wire and mines around every position.",
		[("Structure", "capregen", 2.0), ("Structure", "armor:Hack", 2)]),
	T("ig_bunkers", "Bunkers", 20, "arsenal", 2, "Rockcrete bunkers for the defence turrets.",
		[("DowTurret", "hp", 1.3), ("DowTurret", "garrison", 2)]),
	T("ig_reinforced_fortifications", "Reinforced Fortifications", 21, "arsenal", 3, "Fixed positions rebuilt with ferrocrete.",
		[("Structure", "hp", 1.2)]),
	T("ig_anti_air", "Anti-Air Defence", 22, "arsenal", 2, "Hydra flak batteries on every turret.",
		[("DowTurret", "rdmg", 1.2), ("DowTurret", "range", 1.1)]),
	T("ig_supply_chain", "Supply Chain", 23, "hq", 2, "The Departmento Munitorum keeps the front supplied.", [("StrategicPoint", "req", 1.2)]),
	T("ig_mass_recruitment", "Mass Recruitment", 24, "barracks", 1, "Billions of willing (and unwilling) recruits.", [(INF, "time", 0.8)]),
	T("ig_military_transport", "Military Transport", 25, "barracks", 2, "Cargo-8 trucks bring reinforcements to the front.",
		[(INF, "speed", 1.1)]),
	T("ig_reserves", "Reserves", 26, "barracks", 2, "Fresh troops are always waiting in reserve.", [(INF, "cost", 0.9)]),
	T("ig_discipline", "Discipline (Cohesion)", 27, "armory", 1, "Drill and discipline keep the lines firm.", [(INF, "hp", 1.1)]),
	T("ig_commissariat", "Commissariat (Morale)", 28, "armory", 2, "Commissars ensure no one breaks. Ever.",
		[("Hero", "hp", 1.2), (INF, "capture", 1.15)]),
	T("ig_forced_march", "Forced March", 29, "armory", 2, "Hard marching drills for every regiment.", [(INF, "run", 1.15)]),
	T("ig_carrying_capacity", "Carrying Capacity (Support)", 30, "armory", 2, "More ammunition carried into battle.",
		[(INF, "rrate", 0.92)]),
	T("ig_vehicle_maintenance", "Vehicle Maintenance", 31, "stable", 2, "Tech-priests keep the machine spirits appeased.",
		[(VEH, "regen", 2.0)]),
	T("ig_military_production", "Military Production (Efficiency)", 32, "hq", 2, "Forge worlds and manufactoria work day and night.",
		[(GEN, "energy", 1.2)]),
	T("ig_infantry_doctrine", "Infantry Doctrine", 33, "barracks", 3, "The doctrine of the massed infantry assault.",
		[(INF, "rdmg", 1.1), (INF, "armor:Pierce", 1)]),
	T("ig_armoured_doctrine", "Armoured Doctrine (Offensive)", 34, "stable", 3, "Armoured spearheads break the enemy line.",
		[(VEH_ALL, "rdmg", 1.15)]),
	T("ig_artillery_doctrine", "Artillery Doctrine (Fire Support)", 35, "arsenal", 3, "Massed guns, as the Tactica Imperium demands.",
		[("Structure", "rdmg", 1.15), ("Structure", "range", 1.1)]),
	T("ig_defensive_doctrine", "Defensive Doctrine (Fortification)", 36, "hq", 3, "Hold the line at any cost.",
		[("Structure", "rdmg", 1.2), ("Structure", "hp", 1.15)]),
]

# --------------------------------------------------------------------- Orks
ORKS = [
	T("ork_dakka", "Brutal Dakka", 0, "armory", 1, "Big gunz that go dakka.", [(INF, "rdmg", 1.1)]),
	T("ork_more_dakka", "More Dakka!", 1, "armory", 2, "More barrels, more boolits, more dakka!", [(INF, "rrate", 0.85)], after="ork_dakka"),
	T("ork_improvised_weapons", "Improvised Weapons", 2, "armory", 1, "Anyfing can be a choppa if you hit hard enough.",
		[(INF, "mdmg", 1.15)]),
	T("ork_kustom_vehicles", "Kustom Vehicles", 3, "stable", 2, "Mekboyz bolt on spikes, rams and red paint.", [(VEH, "hp", 1.15)]),
	T("ork_scrap_plating", "Scrap Plating", 4, "stable", 2, "More scrap welded on means more protection. Probably.",
		[(VEH, "armor:Pierce", 2)]),
	T("ork_turbo_engines", "Turbo-Charged Engines", 5, "stable", 2, "Red wunz go fasta. Turbo ones go even fasta.", [(VEH, "speed", 1.2)]),
	T("ork_bombs", "Bombs and Explosives", 6, "armory", 1, "Stikkbombz for everyone!", [(INF, "rdmg:Crush", 1.2)]),
	T("ork_mega_bombs", "Mega-Bombs", 7, "stable", 3, "Bigger bombs strapped to every wagon.", [(VEH_ALL, "rdmg", 1.15)]),
	T("ork_bigger_kaboom", "Bigger Kaboom!", 8, "armory", 3, "If it don't blow up, use more boom.",
		[(INF, "rdmg:Crush", 1.25), (INF, "rdmg", 1.05)], after="ork_bombs"),
	T("ork_bionik_augments", "Bionik Augments", 9, "barracks", 2, "The Painboy fixes it with metal bits.", [(INF, "hp", 1.1)]),
	T("ork_bionik_upgrades", "Bionik Upgrades", 10, "barracks", 3, "Power klaws and iron jaws for da bosses.",
		[("Hero", "hp", 1.25), ("Hero", "armor:Hack", 1)]),
	T("ork_tougher_orkz", "Tougher Orkz", 11, "barracks", 2, "Bigger, greener and harder to kill.",
		[(INF, "armor:Hack", 1), (INF, "armor:Pierce", 1), (INF, "regen", 0.5)]),
	T("ork_kustom_force_field", "Kustom Force Field", 12, "hq", 2, "A shimmering kustom field over da base.",
		[("Structure", "armor:Pierce", 2), ("Structure", "armor:Crush", 1)]),
	T("ork_bigger_kampoz", "Bigger Kampoz", 13, "hq", 3, "Bigger kamps wiv bigger walls.", [("Structure", "hp", 1.25)],
		after="ork_kustom_force_field"),
	T("ork_tellyporta", "Tellyporta", 14, "hq", 2, "Zap da boyz where da fightin' is.", [(INF, "speed", 1.1)]),
	T("ork_unstable_tellyporta", "Unstable Tellyporta", 15, "hq", 3, "Mostly safe. Mostly.", [(INF, "time", 0.8)], after="ork_tellyporta"),
	T("ork_scrap_recycling", "Scrap Recycling", 16, "hq", 2, "Wot da enemy leaves behind becomes wagons.", [(VEH, "cost", 0.85)]),
	T("ork_engineering", "Ork Engineering", 17, "hq", 1, "Mekboyz build it quick, if not pretty.",
		[("DowBuilder", "build", 1.25), ("Structure", "autobuild", 1.25)]),
]

# -------------------------------------------------------------------- Eldar
ELDAR = [
	T("el_psychic_discipline", "Psychic Discipline", 0, "arsenal", 1, "Rune-guided meditation hones the seers' minds.", [("Hero", "hp", 1.15)]),
	T("el_precognition", "Precognition", 1, "arsenal", 1, "The farseers glimpse the threads of the future.", [(INF, "vision", 1.2)]),
	T("el_psychic_storm", "Psychic Storm", 2, "arsenal", 2, "Lightning of the mind tears through the foe.", [("Hero", "rdmg", 1.25)]),
	T("el_psychic_barrier", "Psychic Barrier", 3, "arsenal", 2, "A shield of will around every warrior.",
		[(INF, "armor:Pierce", 1), (INF, "armor:Hack", 1)]),
	T("el_mind_mastery", "Mastery of the Mind", 4, "arsenal", 3, "Perfect psychic focus.", [("Hero", "range", 1.15), ("Hero", "rrate", 0.9)],
		after="el_psychic_storm"),
	T("el_wraithbone_architecture", "Wraithbone Architecture", 5, "hq", 1, "Bonesingers sing structures into being.",
		[("Structure", "autobuild", 1.25), ("DowBuilder", "build", 1.2)]),
	T("el_advanced_infrastructure", "Advanced Infrastructure", 6, "hq", 2, "Psychic conduits carry energy across the craftworld.",
		[(GEN, "energy", 1.2)]),
	T("el_wraithbone_armour", "Wraithbone Armour", 7, "armory", 2, "Armour grown from living psychoplastic.",
		[(INF, "hp", 1.1), (INF, "armor:Crush", 1)]),
	T("el_wraithbone_fortifications", "Wraithbone Fortifications", 8, "hq", 2, "Walls that bend but never break.",
		[("Structure", "hp", 1.2), ("Structure", "armor:Pierce", 1)]),
	T("el_self_repairing", "Self-Repairing Structures", 9, "hq", 3, "Wraithbone slowly heals its own wounds.", [("Structure", "regen", 2.0)]),
	T("el_spirit_link", "Spirit Link", 10, "barracks", 1, "The warrior's spirit stone guards against the Thirsting God.", [(INF, "hp", 1.08)]),
	T("el_soul_recovery", "Soul Recovery", 11, "barracks", 2, "Spirit stones mend body and soul.", [(INF, "regen", 1.0)]),
	T("el_consciousness_preservation", "Consciousness Preservation", 12, "barracks", 2, "The great heroes never truly die.",
		[("Hero", "hp", 1.2), ("Hero", "regen", 2.0)]),
	T("el_spirit_recycling", "Spirit Recycling", 13, "barracks", 2, "No soul of the craftworld is ever wasted.", [(INF, "cost", 0.9)]),
	T("el_ancestral_matrix", "Ancestral Spirit Matrix", 14, "barracks", 3, "The infinity circuit wakes the wraith constructs.",
		[("Walker", "hp", 1.2), ("Walker", "rdmg", 1.15)]),
	T("el_webway_access", "Webway Access", 15, "arsenal", 1, "Hidden gates into the labyrinth dimension.", [(INF, "speed", 1.08)]),
	T("el_webway_expansion", "Webway Expansion", 16, "arsenal", 2, "New gates extend the craftworld's reach.", [("Structure", "territory", 1.15)]),
	T("el_transport_nodes", "Transport Nodes", 17, "arsenal", 2, "Warriors step from the Webway ready to fight.", [(INF, "time", 0.85)]),
	T("el_webway_logistics", "Webway Logistics", 18, "arsenal", 2, "Supplies flow through the Webway.", [("StrategicPoint", "req", 1.2)]),
	T("el_portal_control", "Portal Control", 19, "arsenal", 3, "Control the gates, control the battlefield.", [(INF, "capture", 1.3)]),
	T("el_antigrav", "Anti-Grav Propulsion", 20, "stable", 2, "Grav-plates lift the war machines above the ground.", [(VEH, "speed", 1.1)]),
	T("el_levitation_engines", "Levitation Engines", 21, "stable", 2, "Refined engines for even faster grav-tanks.", [(VEH, "speed", 1.1)],
		after="el_antigrav"),
	T("el_manoeuvrability", "Advanced Manoeuvrability", 22, "stable", 2, "Grav-tanks dance away from enemy fire.", [(VEH, "armor:Pierce", 1)]),
	T("el_high_velocity", "High-Velocity Vectors", 23, "stable", 3, "Speed and sensors in perfect harmony.",
		[(VEH, "vision", 1.2), (VEH, "run", 1.15)]),
	T("el_heavy_grav", "Heavy Anti-Grav Platforms", 24, "stable", 3, "Heavier hulls for the grav-tanks.", [("Tank", "hp", 1.2)]),
	T("el_shuriken", "Shuriken Technology", 25, "armory", 1, "Monomolecular discs that slice through flesh.", [(INF, "rdmg", 1.1)]),
	T("el_beam_weapons", "Aeldari Beam Weapons", 26, "armory", 2, "Focused beams of coherent light.", [(INF + " " + VEH_ALL, "rdmg:Pierce", 1.15)]),
	T("el_particle_lances", "Particle Lances", 27, "armory", 2, "Bright lances that pierce any armour.", [(VEH_ALL, "rdmg", 1.15)]),
	T("el_plasma", "Aeldari Plasma Weapons", 28, "armory", 3, "Stable plasma, as only the Aeldari can forge.", [(INF, "rdmg", 1.15)]),
	T("el_precision_targeting", "Precision Targeting Systems", 29, "armory", 2, "Every shot finds its mark.",
		[(INF + " " + VEH_ALL, "spread", 0.75), (INF + " " + VEH_ALL, "range", 1.05)]),
]

# ------------------------------------------------------------- Eldar Sombrios
DARK_ELDAR = [
	T("de_webway_portals", "Webway Portals", 0, "hq", 1, "Commorragh's hidden gates open on every world.", [(INF, "speed", 1.08)]),
	T("de_webway_raids", "Webway Raids", 1, "hq", 2, "Strike, take slaves, vanish.", [(INF, "capture", 1.25)]),
	T("de_poisoned_blades", "Poisoned Blades", 2, "armory", 1, "Blades coated in the Haemonculi's poisons.", [(INF, "mdmg", 1.2)]),
	T("de_refined_toxins", "Refined Toxins", 3, "armory", 2, "Toxins brewed to prolong the agony.",
		[(INF, "mdmg", 1.1), (INF, "rdmg", 1.1), (INF, "mdmg:Poison", 1.5), (INF, "rdmg:Poison", 1.5)], after="de_poisoned_blades"),
	T("de_splinter_weapons", "Splinter Weapons", 4, "armory", 1, "Splinter rifles firing crystal shards of poison.", [(INF, "rdmg", 1.1)]),
	T("de_splinter_ammo", "Splinter Ammunition", 5, "armory", 2, "Faster-loading shard magazines.", [(INF, "rrate", 0.9)], after="de_splinter_weapons"),
	T("de_pain_engines", "Pain Engines", 6, "stable", 2, "Constructs that grow stronger with each scream.", [(VEH, "hp", 1.15)]),
	T("de_pain_amplification", "Pain Amplification", 7, "stable", 3, "Agony focused into raw power.",
		[(VEH_ALL, "rdmg", 1.15), (VEH, "mdmg", 1.15)], after="de_pain_engines"),
	T("de_torture_engines", "Torture Engines", 8, "stable", 2, "Bladed engines built by the Haemonculi.", [(VEH, "armor:Hack", 1), (VEH, "armor:Pierce", 1)]),
	T("de_disguise", "Disguise Technology", 9, "barracks", 2, "Shadowfields make the raiders hard to hit.", [(INF, "armor:Pierce", 1)]),
	T("de_cloaking_fields", "Cloaking Fields", 10, "stable", 3, "Flickerfields hide the skimmers.", [(VEH, "armor:Pierce", 2)]),
	T("de_infiltration", "Infiltration and Sabotage", 11, "barracks", 2, "Mandrakes and Incubi slip through the lines.", [(INF, "time", 0.85)]),
	T("de_soul_harvest", "Soul Harvest", 12, "barracks", 2, "Stolen souls stave off the Thirst.", [(INF, "regen", 1.0)]),
	T("de_soul_storage", "Soul Storage", 13, "hq", 2, "Captured souls fuel the generators of the Dark City.", [(GEN, "energy", 1.2)]),
	T("de_soul_siphon", "Soul Siphon", 14, "hq", 3, "The Archon drinks the life of the fallen.", [("Hero", "hp", 1.2), ("Hero", "rdmg", 1.1)]),
	T("de_vitality", "Vitality Boost", 15, "barracks", 2, "Stolen vitality pumped into the warriors.", [(INF, "hp", 1.1)]),
	T("de_bio_enhancements", "Biological Enhancements", 16, "barracks", 3, "Grafted muscle and combat drugs.",
		[(INF, "mrate", 0.9), (INF, "speed", 1.05)]),
	T("de_cloning", "Cloning and Replacement", 17, "hq", 3, "The Haemonculi regrow what was lost.", [(INF, "cost", 0.9)]),
]

# ------------------------------------------------------------------ Necrons
NECRON = [
	T("nec_gauss", "Gauss Weapons", 0, "armory", 1, "Flaying beams that strip matter atom by atom.", [(INF + " " + VEH_ALL, "rdmg", 1.12)]),
	T("nec_reanimation", "Reanimation Protocols", 1, "armory", 2, "Broken bodies knit themselves back together.", [(INF, "regen", 1.5), (INF, "hp", 1.1)]),
	T("nec_living_metal", "Living Metal Armour", 2, "armory", 2, "Necrodermis that repairs every wound.",
		[(INF + " " + VEH, "armor:Hack", 1), (INF + " " + VEH, "armor:Pierce", 1), (VEH, "regen", 1.0)]),
	T("nec_teleport_beacons", "Teleport Beacons", 3, "hq", 2, "Dimensional beacons fold space for the legions.", [(INF, "speed", 1.1)]),
	T("nec_scarab_swarms", "Scarab Swarms", 4, "hq", 1, "Canoptek scarabs raise the tomb structures.",
		[("DowBuilder Drone", "build", 1.25), ("Structure", "autobuild", 1.25)]),
	T("nec_tomb_cores", "Tomb World Energy Cores", 5, "hq", 2, "Ancient cores wake to full power.", [(GEN, "energy", 1.25)]),
]

# --------------------------------------------------------------------- T'au
TAU = [
	T("tau_pulse_rifles", "Pulse Rifles", 0, "armory", 1, "Plasma pulse rifles for the Fire Warriors.", [(INF, "rdmg", 1.1)]),
	T("tau_advanced_pulse", "Advanced Pulse Weapons", 1, "armory", 2, "Higher rate of fire for every pulse weapon.", [(INF, "rrate", 0.9)],
		after="tau_pulse_rifles"),
	T("tau_heavy_pulse", "Heavy Pulse Weapons", 2, "armory", 2, "Pulse weapons tuned for breaching hard targets.", [(INF, "rdmg:Crush", 1.3)]),
	T("tau_targeting", "Targeting Systems", 3, "armory", 2, "Drone-linked sights for pinpoint accuracy.",
		[(INF, "spread", 0.75), (INF, "range", 1.05)]),
	T("tau_battle_armour", "T'au Battle Armour", 4, "armory", 1, "Light composite armour of the Fire caste.",
		[(INF, "armor:Pierce", 1), (INF, "armor:Hack", 1)]),
	T("tau_advanced_mobility", "Advanced Mobility", 5, "armory", 2, "Jet packs and better movement doctrine.", [(INF, "speed", 1.1)]),
	T("tau_battlesuit_systems", "Battlesuit Systems", 6, "arsenal", 2, "Earth caste refinements for the XV8 and XV25.", [("Walker", "hp", 1.15)]),
	T("tau_battlesuit_upgrades", "Battlesuit Upgrades", 7, "arsenal", 2, "New weapons and support systems.", [("Walker", "rdmg", 1.15)]),
	T("tau_heavy_battlesuits", "Heavy Battlesuits", 8, "arsenal", 3, "XV88 and XV104 firepower.",
		[("Walker", "armor:Pierce", 2), ("Walker", "rdmg", 1.1)], after="tau_battlesuit_systems"),
	T("tau_drone_network", "Drone Network", 9, "hq", 1, "Recon drones share everything they see.", [("Drone", "vision", 1.3), (INF, "vision", 1.1)]),
	T("tau_advanced_drones", "Advanced Drone Systems", 10, "hq", 2, "Shield, repair and supply drones.",
		[("Drone", "hp", 1.25), ("Healer", "heal", 1.25)]),
	T("tau_markerlights", "Markerlights", 11, "armory", 2, "Marked targets are struck harder by every unit.",
		[(INF + " " + VEH_ALL, "range", 1.08), (INF + " " + VEH_ALL, "rdmg", 1.05)]),
	T("tau_railgun", "Railgun", 12, "stable", 2, "Hypervelocity slugs that pierce any armour.", [(VEH_ALL, "rdmg:Pierce", 1.25)]),
	T("tau_advanced_railgun", "Advanced Railgun", 13, "stable", 3, "Longer rails, higher velocity.",
		[(VEH_ALL, "range", 1.1), (VEH_ALL, "rdmg", 1.1)], after="tau_railgun"),
	T("tau_grav_vehicles", "Grav Vehicles", 14, "stable", 2, "Anti-grav engines for speed and manoeuvre.", [(VEH, "speed", 1.15)]),
	T("tau_grav_armour", "Grav Armour", 15, "stable", 2, "Reinforced hulls for the grav-tanks.",
		[(VEH, "armor:Pierce", 2), (VEH, "armor:Crush", 1), (VEH, "hp", 1.1)]),
	T("tau_cadre_coordination", "Cadre Coordination", 16, "hq", 2, "Command and control across the whole cadre.",
		[(INF, "capture", 1.2), ("Hero", "hp", 1.15)]),
	T("tau_greater_good", "Expansion of the Greater Good", 17, "hq", 3, "Economy and technology for the whole empire.",
		[("StrategicPoint", "req", 1.15), (GEN, "energy", 1.15)]),
]


def civ_techs(civ):
	"""(atlas, lista de tecnologias) da civ. Os capítulos e legiões levam as
	gerais da facção-mãe mais as duas próprias; a civ de origem é o capítulo
	ou a legião padrão (Ultramarines, Black Legion)."""
	if civ == "badab":
		# Badab (tools/dow/badab.py): as gerais dos Space Marines e as do Tirano.
		return "marines", SM_GENERAL + SM_CHAPTER["astral_claws"]
	if civ in ("vraks", "sororitas", "mechanicus"):
		# Vraks, Adepta Sororitas e Adeptus Mechanicus (tools/dow/vraks.py, sororitas.py, mechanicus.py): as da Guarda Imperial.
		return "imperial", IMPERIAL
	if civ.startswith("marines"):
		chapter = civ[len("marines_"):] or "ultramarines"
		return "marines", SM_GENERAL + SM_CHAPTER[chapter]
	if civ.startswith("chaos"):
		legion = civ[len("chaos_"):] or "black_legion"
		return "chaos", CSM_GENERAL + CSM_LEGION[legion]
	# Tirânidas (o básico inicial): só as fases no QG, por enquanto.
	return civ, {"imperial": IMPERIAL, "orks": ORKS, "eldar": ELDAR, "dark_eldar": DARK_ELDAR, "necron": NECRON, "tau": TAU}.get(civ, [])


CIVS = ["imperial", "marines", "marines_salamanders", "marines_blood_angels", "marines_dark_angels", "marines_space_wolves",
	"marines_imperial_fists", "marines_black_templars", "badab", "vraks", "sororitas", "mechanicus", "orks", "eldar", "dark_eldar", "chaos", "chaos_death_guard",
	"chaos_world_eaters", "chaos_thousand_sons", "chaos_emperors_children", "chaos_word_bearers", "necron", "tau"]


def tech_id(t):
	return "w40k_" + t["slug"]


def modifications(effects):
	out = []
	for classes, key, value in effects:
		key, _, dtype = key.partition(":")
		if key in ("rdmg", "mdmg"):
			atk = "Ranged" if key == "rdmg" else "Melee"
			paths = ["Attack/%s/Damage/%s" % (atk, d) for d in ((dtype,) if dtype else DAMAGE)]
		elif key == "armor":
			paths = ["Resistance/Entity/Damage/%s" % dtype]
		else:
			paths = PATHS[key]
		op = "add" if key in ADD else "multiply"
		for c in classes.split():
			for p in paths:
				out.append({"value": p, op: value, "affects": c})
	return out


def tooltip(effects):
	"""Frases curtas agrupadas por alvo: "Infantry +15% ranged damage, +1 hack armour."."""
	groups = {}
	for classes, key, value in effects:
		key, _, dtype = key.partition(":")
		if key == "armor":
			text = "+%g %s armour" % (value, dtype.lower())
		elif key in ADD:
			text = "+%g %s" % (value, PHRASE[key] + (" HP/s" if key == "regen" else ""))
		else:
			name = PHRASE[key]
			if dtype:
				name = "%s %s" % (dtype.lower(), name)
			if key in ("rrate", "mrate", "time", "cost", "spread"):
				pct = round((1 - value) * 100)
				text = ("+%d%% %s" % (pct, name)) if key in ("rrate", "mrate", "spread") else ("-%d%% %s" % (pct, name))
			else:
				pct = round((value - 1) * 100)
				text = "%+d%% %s" % (pct, name)
		names = [LABEL[c] for c in classes.split() if LABEL.get(c)]
		label = " and ".join(names)
		groups.setdefault(label, [])
		if text not in groups[label]:
			groups[label].append(text)
	return " ".join("%s %s." % (label, ", ".join(texts)) for label, texts in groups.items())


def tech_json(atlas, t):
	cost, time, phase = TIERS[t["tier"]]
	req = []
	if phase:
		req.append({"tech": phase})
	if t["after"]:
		req.append({"tech": "w40k_" + t["after"]})
	data = {
		"genericName": t["name"],
		"description": t["desc"],
		"cost": dict(cost),
		"icon": tech_icons.icon_path(atlas, t["icon"]),
		"researchTime": time,
		"tooltip": tooltip(t["effects"]),
		"modifications": modifications(t["effects"]),
		"soundComplete": "interface/alarm/alarm_upgradearmory.xml",
	}
	if req:
		data["requirements"] = req[0] if len(req) == 1 else {"all": req}
		tips = [TIER_TIP[t["tier"]]] if phase else []
		if t["after"]:
			tips.append("Requires %s." % next(x["name"] for x in civ_techs_by_slug(atlas) if x["slug"] == t["after"]))
		data["requirementsTooltip"] = " ".join(tips)
	return data


def civ_techs_by_slug(atlas):
	techs = {"marines": SM_GENERAL + [t for v in SM_CHAPTER.values() for t in v],
		"chaos": CSM_GENERAL + [t for v in CSM_LEGION.values() for t in v]}.get(atlas) or civ_techs(atlas)[1]
	return list({t["slug"]: t for t in techs}.values())


# Civs que pesquisam parte das tecnologias da facção-mãe em outro prédio:
# o Adeptus Mechanicus estuda as do arsenal da Guarda (artilharia e
# fortificações) no Arquivo Archaeotech (papel archive).
WHERE = {"mechanicus": {"arsenal": "archive"}}


def research_lists(civ):
	"""{papel do prédio: [ids]} da civ."""
	_, techs = civ_techs(civ)
	moved = WHERE.get(civ, {})
	lists = {}
	for t in techs:
		lists.setdefault(moved.get(t["where"], t["where"]), []).append(tech_id(t))
	return lists


def researcher_xml(civ, role):
	"""Bloco <Researcher> do prédio (None: o prédio não pesquisa nada novo)."""
	items = research_lists(civ).get(role, [])
	if role == "hq":
		items = HQ_BASE + items
	if not items:
		return None
	if len(items) > 10:
		sys.exit("%s/%s: %d tecnologias (o painel mostra 10)" % (civ, role, len(items)))
	return '  <Researcher>\n    <Technologies datatype="tokens" replace="">\n%s    </Technologies>\n  </Researcher>\n' % "".join(
		"      %s\n" % i for i in items)


EMPTY = '  <Researcher>\n    <Technologies datatype="tokens" replace=""/>\n  </Researcher>\n'
BLOCK = re.compile(r"  <Researcher>.*?</Researcher>\n|  <Researcher>\n    <Technologies[^>]*/>\n  </Researcher>\n", re.S)


def patch_structures():
	"""Troca o <Researcher> dos prédios já gerados (sem rodar o gen_dow)."""
	changed = 0
	for civ in CIVS:
		d = os.path.join(MOD, "simulation/templates/structures", civ)
		for role in ("hq", "barracks", "armory", "stable", "arsenal", "fortress", "banner", "auxiliary", "archive"):
			path = os.path.join(d, role + ".xml")
			if not os.path.exists(path):
				continue
			src = open(path, encoding="utf-8").read()
			block = researcher_xml(civ, role)
			if block is None:
				# arsenal e fortaleza herdavam as técnicas de cerco e de forte do jogo base.
				block = EMPTY
			if BLOCK.search(src):
				out = BLOCK.sub(lambda m: block, src, count=1)
			else:
				out = src.replace("  </Identity>\n", "  </Identity>\n" + block, 1)
			if out != src:
				open(path, "w", encoding="utf-8").write(out)
				changed += 1
	return changed


def check_coverage():
	"""Todo ícone dos atlas usado uma vez, e o papel do prédio existe na civ."""
	for atlas in tech_icons.BOXES:
		techs = civ_techs_by_slug(atlas)
		used = sorted(t["icon"] for t in techs)
		if used != list(range(len(tech_icons.BOXES[atlas]))):
			sys.exit("%s: ícones usados %s" % (atlas, used))
	for civ in CIVS:
		for role in research_lists(civ):
			if not os.path.exists(os.path.join(MOD, "simulation/templates/structures", civ, role + ".xml")):
				sys.exit("%s: sem prédio %s" % (civ, role))


def main():
	check_coverage()
	print("ícones:", tech_icons.write_all())
	out = os.path.join(MOD, TECH_DIR)
	for f in os.listdir(out):
		if f.startswith("w40k_"):
			os.remove(os.path.join(out, f))
	count = 0
	for atlas in tech_icons.BOXES:
		for t in civ_techs_by_slug(atlas):
			with open(os.path.join(out, tech_id(t) + ".json"), "w", encoding="utf-8") as fh:
				fh.write(json.dumps(tech_json(atlas, t), indent="\t", ensure_ascii=False) + "\n")
			count += 1
	print("tecnologias:", count)
	for name in OLD:
		path = os.path.join(MOD, "simulation/data/technologies/%s.json" % name)
		if os.path.exists(path):
			os.remove(path)
	print("prédios alterados:", patch_structures())


if __name__ == "__main__":
	main()
