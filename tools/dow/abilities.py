"""Poderes especiais dos heróis e melhorias de esquadrão (chamado por
mechanics.apply, depois dos templates gerados).

Grava:
  simulation/data/abilities.json        poderes (simulation/components/Abilities.js)
  simulation/data/squad_upgrades.json   melhorias (BattalionTactics.BuyUpgrade)

e devolve os blocos XML que mechanics.py injeta nos templates:
  <Abilities> nos heróis (e nas Aranhas da Disformidade);
  <BattalionTactics><Upgrades>... nos esquadrões de infantaria.

Textos em inglês, como as tecnologias (tools/dow/techs.py).
"""
import json

DAMAGE = ("Hack", "Pierce", "Crush", "Fire")


def mul(*paths, value):
	return {p: [{"multiply": value}] for p in paths}


def add(*paths, value):
	return {p: [{"add": value}] for p in paths}


def dmg(kind, value):
	"""kind: Ranged, Melee ou both."""
	kinds = ("Ranged", "Melee") if kind == "both" else (kind,)
	return mul(*["Attack/%s/Damage/%s" % (k, d) for k in kinds for d in DAMAGE], value=value)


def armor(value, types=("Hack", "Pierce", "Crush", "Fire")):
	return add(*["Resistance/Entity/Damage/" + t for t in types], value=value)


def merge(*dicts):
	out = {}
	for d in dicts:
		for k, v in d.items():
			out.setdefault(k, []).extend(v)
	return out


SPREAD = "Attack/Ranged/Projectile/Spread"
RRATE = "Attack/Ranged/RepeatTime"
MRATE = "Attack/Melee/RepeatTime"
RANGE = "Attack/Ranged/MaxRange"
WALK = "UnitMotion/WalkSpeed"
REGEN = "Health/RegenRate"
HP = "Health/Max"
VISION = "Vision/Range"

BOOM = "props/units/explosions/air_burst.xml"
WARP = "particle/warp_lightning_flash_ground.xml"
WARP_BLUE = "particle/blue_orbital_laser_sparks.xml"
NECRON_FX = "particle/green_orbital_laser_sparks.xml"


def icon(fam, n):
	return "technologies/w40k/%s/%02d.png" % (fam, n)


def A(name, desc, ico, kind, cooldown, duration=0, radius=0, rng=0, targets="allies", modifiers=None,
		heal=0, morale=0, damage=None, knockback=0, effect=None, ai_min=1, heal_mech=False):
	a = dict(name=name, description=desc, icon=ico, kind=kind, cooldown=cooldown, duration=duration,
		radius=radius, range=rng, targets=targets, effect=effect, aiMinEnemies=ai_min)
	if modifiers:
		a["modifiers"] = modifiers
	if heal:
		a["heal"] = heal
		a["healMechanical"] = heal_mech
	if morale:
		a["morale"] = morale
	if damage:
		a["damage"] = damage
	if knockback:
		a["knockback"] = knockback
	return {k: v for k, v in a.items() if v not in (None, 0, "") or k in ("cooldown",)}


ABILITIES = {
	# --- Guarda Imperial
	"summary_execution": A("Summary Execution", "The commissar shoots a coward in front of the ranks: nearby squads regain 60 morale and fire faster and straighter for 15 s.",
		icon("imperial", 28), "aura", 60, 15, radius=30, morale=60, modifiers=merge(mul(RRATE, value=0.8), mul(SPREAD, value=0.8))),
	"for_the_emperor": A("For the Emperor!", "Nearby Guardsmen hold the line: +2 armour against all damage for 20 s.",
		icon("imperial", 27), "aura", 90, 20, radius=30, morale=30, modifiers=armor(2)),
	"excommunicate_traitoris": A("Excommunicate Traitoris", "The inquisitor condemns the heretic and the xenos: enemies nearby lose 3 armour against all damage and 40 morale for 15 s.",
		icon("imperial", 29), "aura", 70, 15, radius=30, targets="enemies", morale=40, modifiers=armor(-3), ai_min=3),
	"purge_the_unclean": A("Purge the Unclean", "Holy fire falls on the chosen point: fire damage and knockback in a 7 m radius.",
		icon("imperial", 30), "blast", 40, radius=7, rng=50, damage={"Fire": 140}, knockback=4, effect=BOOM, ai_min=2),
	# --- Space Marines
	"rites_of_battle": A("Rites of Battle", "The captain directs the battle: allies nearby deal 20% more damage for 20 s.",
		icon("marines", 15), "aura", 75, 20, radius=30, modifiers=dmg("both", 1.2)),
	"iron_halo": A("Iron Halo", "The captain's iron halo flares: +5 armour against all damage for 12 s.",
		icon("marines", 14), "aura", 60, 12, targets="self", modifiers=armor(5), ai_min=3),
	"litany_of_hate": A("Litany of Hate", "Battle hymns of the chaplain: allies nearby hit 30% harder and faster in melee for 20 s, and regain 40 morale.",
		icon("marines", 17), "aura", 70, 20, radius=30, morale=40, modifiers=merge(dmg("Melee", 1.3), mul(MRATE, value=0.85))),
	"crozius_smite": A("Crozius Smite", "The crozius strikes the ground: heavy damage around the chaplain, throwing enemies back.",
		icon("marines", 16), "blast", 30, radius=7, damage={"Crush": 120}, knockback=6, effect=BOOM, ai_min=3),
	"smite": A("Smite", "A bolt of psychic lightning on the chosen point: fire damage and knockback in a 6 m radius.",
		icon("marines", 18), "blast", 35, radius=6, rng=50, damage={"Fire": 150}, knockback=5, effect=WARP, ai_min=2),
	"psychic_shield": A("Psychic Shield", "The librarian projects a psychic dome: allies nearby gain +4 armour for 15 s.",
		icon("marines", 19), "aura", 80, 15, radius=20, modifiers=armor(4), effect=WARP_BLUE, ai_min=4),
	# --- Orks
	"waaagh": A("WAAAGH!", "The warboss bellows: boyz nearby hit 30% harder in melee, run 20% faster and regain 50 morale for 20 s.",
		icon("orks", 13), "aura", 90, 20, radius=35, morale=50, modifiers=merge(dmg("Melee", 1.3), mul(WALK, value=1.2))),
	"ere_we_go": A("'Ere We Go!", "The warboss smashes into the enemy: crushing damage around him, throwing enemies away.",
		icon("orks", 8), "blast", 25, radius=6, damage={"Crush": 100}, knockback=7, effect=BOOM, ai_min=3),
	"dok_patch_up": A("Patch 'Em Up", "The painboy stitches the boyz back together: allies nearby recover 150 hit points.",
		icon("orks", 9), "aura", 45, radius=20, heal=150, ai_min=2),
	"fightin_juice": A("Fightin' Juice", "Squig-brewed stimulants: allies nearby attack 20% faster in melee and regenerate 3 HP/s for 20 s.",
		icon("orks", 11), "aura", 70, 20, radius=25, modifiers=merge(mul(MRATE, value=0.8), add(REGEN, value=3))),
	# --- Eldar
	"path_of_command": A("Path of Command", "The autarch coordinates the aspects: allies nearby shoot 25% straighter and 15% faster for 20 s.",
		icon("eldar", 29), "aura", 75, 20, radius=30, modifiers=merge(mul(SPREAD, value=0.75), mul(RRATE, value=0.85))),
	"banshee_mask": A("Banshee Mask", "A psychic shriek: enemies nearby attack 30% slower, walk 20% slower and lose 30 morale for 10 s.",
		icon("eldar", 0), "aura", 60, 10, radius=20, targets="enemies", morale=30, modifiers=merge(mul(RRATE, MRATE, value=1.3), mul(WALK, value=0.8)), ai_min=3),
	"guide": A("Guide", "The farseer reads the skeins of fate: allies nearby shoot 40% straighter for 20 s.",
		icon("eldar", 1), "aura", 60, 20, radius=30, modifiers=mul(SPREAD, value=0.6)),
	"eldritch_storm": A("Eldritch Storm", "A psychic storm on the chosen point: damage and enemies thrown in a 10 m radius.",
		icon("eldar", 2), "blast", 50, radius=10, rng=60, damage={"Fire": 90}, knockback=8, effect=WARP, ai_min=3),
	"khaine_awakened": A("Khaine Awakened", "The Avatar's presence fills the Eldar with fury: allies nearby deal 25% more melee damage and regain 100 morale for 20 s.",
		icon("eldar", 4), "aura", 90, 20, radius=35, morale=100, modifiers=dmg("Melee", 1.25)),
	"wailing_doom": A("The Wailing Doom", "The Avatar hurls its spear at the chosen point: huge fire damage in a 5 m radius.",
		icon("eldar", 28), "blast", 30, radius=5, rng=40, damage={"Fire": 200}, knockback=4, effect=BOOM),
	"warp_jump": A("Warp Jump", "The squad teleports through the Warp to the chosen point, up to 45 m away.",
		icon("eldar", 15), "teleport", 20, rng=45, effect=WARP_BLUE),
	# --- Dark Eldar
	"shadow_field": A("Shadow Field", "The archon's shadow field: +6 armour against all damage for 12 s.",
		icon("dark_eldar", 10), "aura", 60, 12, targets="self", modifiers=armor(6), ai_min=3),
	"power_from_pain": A("Power from Pain", "Feeding on suffering: allies nearby deal 25% more melee damage and walk 15% faster for 20 s.",
		icon("dark_eldar", 7), "aura", 75, 20, radius=30, modifiers=merge(dmg("Melee", 1.25), mul(WALK, value=1.15))),
	"pain_tokens": A("Pain Tokens", "The haemonculus' arts: allies nearby regenerate 4 HP/s and gain +1 armour for 20 s.",
		icon("dark_eldar", 15), "aura", 60, 20, radius=25, modifiers=merge(add(REGEN, value=4), armor(1)), ai_min=2),
	"fear": A("Fear", "Nightmare visions: enemies nearby lose 40 morale and attack 25% slower for 12 s.",
		icon("dark_eldar", 8), "aura", 60, 12, radius=25, targets="enemies", morale=40, modifiers=mul(RRATE, MRATE, value=1.25), ai_min=3),
	# --- Caos
	"mark_of_chaos": A("Mark of Chaos", "The lord invokes the Dark Gods: allies nearby deal 20% more damage and regain 40 morale for 20 s.",
		icon("chaos", 16), "aura", 75, 20, radius=30, morale=40, modifiers=dmg("both", 1.2)),
	"daemon_weapon": A("Daemon Weapon", "The bound daemon awakens: the lord deals 50% more melee damage and regenerates 10 HP/s for 10 s.",
		icon("chaos", 15), "aura", 50, 10, targets="self", modifiers=merge(dmg("Melee", 1.5), add(REGEN, value=10)), ai_min=2),
	"warp_bolt": A("Warp Bolt", "A bolt of raw Warp energy on the chosen point: fire damage and knockback in a 6 m radius.",
		icon("chaos", 14), "blast", 35, radius=6, rng=55, damage={"Fire": 140}, knockback=5, effect=WARP, ai_min=2),
	"warptime": A("Warptime", "The sorcerer bends time: allies nearby walk 30% faster and shoot 15% faster for 15 s.",
		icon("chaos", 17), "aura", 70, 15, radius=25, modifiers=merge(mul(WALK, value=1.3), mul(RRATE, value=0.85))),
	"unholy_might": A("Unholy Might", "The daemon prince swells with power: 40% more melee damage and +3 armour for 15 s.",
		icon("chaos", 12), "aura", 60, 15, targets="self", modifiers=merge(dmg("Melee", 1.4), armor(3)), ai_min=2),
	"terrifying_roar": A("Terrifying Roar", "Enemies nearby lose 50 morale and walk 25% slower for 10 s.",
		icon("chaos", 13), "aura", 60, 10, radius=25, targets="enemies", morale=50, modifiers=mul(WALK, value=0.75), ai_min=3),
	# --- Necrons
	"resurrection_orb": A("Resurrection Orb", "Living metal knits itself: allies nearby recover 100 hit points, then regenerate 6 HP/s with +2 armour for 20 s.",
		icon("necron", 1), "aura", 80, 20, radius=25, heal=100, heal_mech=True, modifiers=merge(add(REGEN, value=6), armor(2)), effect=NECRON_FX, ai_min=2),
	"nightmare_shroud": A("Nightmare Shroud", "Enemies nearby lose 40 morale and attack 25% slower for 12 s.",
		icon("necron", 5), "aura", 60, 12, radius=25, targets="enemies", morale=40, modifiers=mul(RRATE, MRATE, value=1.25), ai_min=3),
	# --- Tau
	"coordinated_fire": A("Coordinated Fire", "The commander links the cadre's targeting: allies nearby shoot 40% straighter, 15% faster and 10% farther for 20 s.",
		icon("tau", 16), "aura", 70, 20, radius=35, modifiers=merge(mul(SPREAD, value=0.6), mul(RRATE, value=0.85), mul(RANGE, value=1.1))),
	"markerlight": A("Markerlight Designation", "Marks the chosen point: enemies there lose 3 armour against all damage for 15 s.",
		icon("tau", 11), "aura", 50, 15, radius=15, rng=70, targets="enemies", modifiers=armor(-3), ai_min=3),
}

# Família -> {arquivo em units/<civ>/: poderes}.
UNIT_ABILITIES = {
	"imperial": {"hero_commissar": ["summary_execution", "for_the_emperor"],
		"hero_inquisitor": ["excommunicate_traitoris", "purge_the_unclean"]},
	"marines": {"hero_captain": ["rites_of_battle", "iron_halo"], "hero_chaplain": ["litany_of_hate", "crozius_smite"],
		"hero_librarian": ["smite", "psychic_shield"]},
	"orks": {"hero_warboss": ["waaagh", "ere_we_go"], "hero_mad_doc": ["dok_patch_up", "fightin_juice"]},
	"eldar": {"hero_autarch": ["path_of_command", "banshee_mask"], "hero_farseer": ["guide", "eldritch_storm"],
		"hero_avatar": ["khaine_awakened", "wailing_doom"], "squad_spiders": ["warp_jump"]},
	"dark_eldar": {"hero_archon": ["shadow_field", "power_from_pain"], "hero_haemonculus": ["pain_tokens", "fear"]},
	"chaos": {"hero_lord": ["mark_of_chaos", "daemon_weapon"], "hero_sorcerer": ["warp_bolt", "warptime"],
		"hero_daemon_prince": ["unholy_might", "terrifying_roar"],
		# Lord Invocatus no Juggernaut (World Eaters, tools/dow/legion_units.py).
		"hero_invocatus": ["mark_of_chaos", "terrifying_roar"]},
	"necron": {"hero_lord": ["resurrection_orb", "nightmare_shroud"]},
	"tau": {"hero_commander": ["coordinated_fire", "markerlight"]},
}

# ------------------------------------------------------------ melhorias


def U(slot, name, desc, ico, cost, modifiers=None, leader=None, resist=0, recovery=0):
	u = dict(slot=slot, name=name, description=desc, icon=ico, cost=cost)
	if modifiers:
		u["modifiers"] = modifiers
	if leader:
		u["leaderModifiers"] = leader
	if resist:
		u["moraleResist"] = resist
	if recovery:
		u["moraleRecovery"] = recovery
	return u


def C(req, energy=0):
	return {"requisition": req, "energy": energy}


UPGRADES = {
	"imperial": {
		"ig_sergeant": U("leader", "Veteran Sergeant", "A hardened sergeant leads the squad: morale losses -25%, the squad aims 10% better and the sergeant has +100 HP.",
			icon("imperial", 33), C(60), mul(SPREAD, value=0.9), add(HP, value=100), resist=0.25),
		"ig_junior_commissar": U("leader", "Junior Commissar", "A commissar walks with the squad: morale losses -45% and morale recovers 50% faster.",
			icon("imperial", 28), C(90, 20), resist=0.45, recovery=0.5),
		"ig_hotshot": U("weapon", "Hot-shot Lasguns", "Overcharged las-packs: ranged damage +20%.",
			icon("imperial", 1), C(80, 40), dmg("Ranged", 1.2)),
		"ig_sniper_scopes": U("weapon", "Targeting Scopes", "Long-las optics: range +12% and aim +15%.",
			icon("imperial", 13), C(70, 30), merge(mul(RANGE, value=1.12), mul(SPREAD, value=0.85))),
		"ig_carapace": U("equipment", "Carapace Armour", "Heavier plates: +2 pierce armour and +1 hack armour.",
			icon("imperial", 4), C(80, 20), merge(add("Resistance/Entity/Damage/Pierce", value=2), add("Resistance/Entity/Damage/Hack", value=1))),
		"ig_medipack": U("equipment", "Medi-pack", "A field medic's kit: soldiers regenerate 1.5 HP/s.",
			icon("imperial", 30), C(60, 20), add(REGEN, value=1.5)),
	},
	"marines": {
		"sm_veteran_sergeant": U("leader", "Veteran Sergeant", "A battle-brother of a hundred wars: morale losses -30%, +200 HP and +15% melee damage on the sergeant.",
			icon("marines", 14), C(80, 20), leader=merge(add(HP, value=200), dmg("Melee", 1.15)), resist=0.3),
		"sm_kraken": U("weapon", "Kraken Rounds", "Special-issue bolts: ranged damage +20%.",
			icon("marines", 15), C(100, 50), dmg("Ranged", 1.2)),
		"sm_chainswords": U("weapon", "Chainswords", "Close-combat weapons: melee damage +25% and attacks 10% faster.",
			icon("marines", 19), C(80, 30), merge(dmg("Melee", 1.25), mul(MRATE, value=0.9))),
		"sm_auspex": U("equipment", "Auspex", "Scanners: vision +20% and aim +15%.",
			icon("marines", 16), C(70, 30), merge(mul(VISION, value=1.2), mul(SPREAD, value=0.85))),
		"sm_purity_seals": U("equipment", "Purity Seals", "Blessed litanies: morale losses -25% and +1 HP/s.",
			icon("marines", 17), C(70, 30), add(REGEN, value=1), resist=0.25),
	},
	"orks": {
		"ork_nob": U("leader", "Nob", "A big Ork keeps the mob in line: morale losses -30%, +250 HP and +30% melee damage on the Nob.",
			icon("orks", 11), C(70), leader=merge(add(HP, value=250), dmg("Melee", 1.3)), resist=0.3),
		"ork_big_shootas": U("weapon", "More Dakka", "Bigger shootas: ranged attacks 15% faster.",
			icon("orks", 1), C(70, 20), mul(RRATE, value=0.85)),
		"ork_choppas": U("weapon", "Big Choppas", "Melee damage +25%.",
			icon("orks", 2), C(70, 20), dmg("Melee", 1.25)),
		"ork_eavy_armour": U("equipment", "'Eavy Armour", "Scrap plates: +2 pierce and hack armour, 5% slower.",
			icon("orks", 4), C(80, 20), merge(armor(2, ("Hack", "Pierce")), mul(WALK, value=0.95))),
		"ork_glyphs": U("equipment", "Glyph Banner", "Morale losses -35% and morale recovers 50% faster.",
			icon("orks", 17), C(60, 20), resist=0.35, recovery=0.5),
	},
	"eldar": {
		"el_exarch": U("leader", "Exarch", "An Exarch of the shrine leads the squad: aim +15%, morale losses -25% and +200 HP on the Exarch.",
			icon("eldar", 4), C(80, 30), mul(SPREAD, value=0.85), add(HP, value=200), resist=0.25),
		"el_shuriken_mastery": U("weapon", "Aspect Weapons", "Masterwork weapons: ranged and melee damage +15%.",
			icon("eldar", 25), C(100, 50), dmg("both", 1.15)),
		"el_runes": U("equipment", "Runes of Warding", "+1 armour against all damage and +1 HP/s.",
			icon("eldar", 7), C(80, 30), merge(armor(1), add(REGEN, value=1))),
		"el_holo_fields": U("equipment", "Anti-grav Harness", "Walk 10% faster.",
			icon("eldar", 21), C(60, 20), mul(WALK, value=1.1)),
	},
	"dark_eldar": {
		"de_sybarite": U("leader", "Sybarite", "A cruel sergeant: morale losses -25%, +150 HP and +20% melee damage on the Sybarite.",
			icon("dark_eldar", 16), C(70, 20), leader=merge(add(HP, value=150), dmg("Melee", 1.2)), resist=0.25),
		"de_toxins": U("weapon", "Refined Toxins", "Ranged and melee damage +15%.",
			icon("dark_eldar", 3), C(90, 40), dmg("both", 1.15)),
		"de_combat_drugs": U("equipment", "Combat Drugs", "Walk 10% faster and attack 10% faster in melee.",
			icon("dark_eldar", 15), C(70, 30), merge(mul(WALK, value=1.1), mul(MRATE, value=0.9))),
		"de_ghostplate": U("equipment", "Ghostplate Armour", "+2 pierce and hack armour.",
			icon("dark_eldar", 10), C(80, 30), armor(2, ("Hack", "Pierce"))),
	},
	"chaos": {
		"cs_champion": U("leader", "Aspiring Champion", "A champion seeking the gods' favour: morale losses -30%, +200 HP and +20% melee damage on the champion.",
			icon("chaos", 12), C(80, 20), leader=merge(add(HP, value=200), dmg("Melee", 1.2)), resist=0.3),
		"cs_bolters": U("weapon", "Hellfire Rounds", "Ranged damage +20%.",
			icon("chaos", 13), C(100, 50), dmg("Ranged", 1.2)),
		"cs_chain_axes": U("weapon", "Chain Axes", "Melee damage +25%.",
			icon("chaos", 15), C(80, 30), dmg("Melee", 1.25)),
		"cs_icon": U("equipment", "Icon of Chaos", "Morale losses -40% and morale recovers 50% faster.",
			icon("chaos", 16), C(70, 30), resist=0.4, recovery=0.5),
	},
	"necron": {
		"nec_royal_warden": U("leader", "Royal Warden", "A warden directs the phalanx: aim +15%, morale losses -25% and +200 HP on the warden.",
			icon("necron", 2), C(80, 30), mul(SPREAD, value=0.85), add(HP, value=200), resist=0.25),
		"nec_tesla": U("weapon", "Tesla Discharge", "Ranged damage +20%.",
			icon("necron", 0), C(100, 50), dmg("Ranged", 1.2)),
		"nec_phase_shield": U("equipment", "Phase Shielding", "+2 armour against all damage.",
			icon("necron", 3), C(90, 40), armor(2)),
	},
	"tau": {
		"tau_shasui": U("leader", "Shas'ui Team Leader", "A veteran team leader: aim +15%, morale losses -30% and +100 HP on the leader.",
			icon("tau", 16), C(60, 20), mul(SPREAD, value=0.85), add(HP, value=100), resist=0.3),
		"tau_markerlight": U("weapon", "Markerlight", "The leader paints targets: the squad aims 25% better.",
			icon("tau", 11), C(70, 30), mul(SPREAD, value=0.75)),
		"tau_pulse_upgrade": U("weapon", "Pulse Accelerators", "Ranged damage +20%.",
			icon("tau", 1), C(90, 40), dmg("Ranged", 1.2)),
		"tau_shield_drone": U("equipment", "Shield Generator", "+2 armour against pierce and fire damage.",
			icon("tau", 10), C(80, 30), armor(2, ("Pierce", "Fire"))),
		"tau_target_lock": U("equipment", "Target Lock", "Range +10%.",
			icon("tau", 3), C(70, 30), mul(RANGE, value=1.1)),
	},
}

# Esquadrões sem melhorias (drones, veículos montados como esquadrão).
NO_UPGRADES = {"squad_drones"}

# Guarda e Tau ganham mais XP e mais efeito por nível (pedido do usuário).
VETERAN = {"imperial": (1.5, 1.5), "tau": (1.5, 1.5)}

# Space Marines: cada baixa dá moral e armadura ao esquadrão (moral, níveis
# de armadura por baixa, máximo de acúmulos). BattalionTactics.CasualtyResolve.
RESOLVE = {"marines": (8, 1, 4)}


def squad_block(fam, name):
	xp_rate, bonus = VETERAN.get(fam, (1, 1))
	upgrades = [] if name in NO_UPGRADES else list(UPGRADES.get(fam, {}))
	inner = ""
	if xp_rate != 1:
		inner += "    <XpRate>%s</XpRate>\n    <VeteranBonus>%s</VeteranBonus>\n" % (xp_rate, bonus)
	if upgrades:
		inner += '    <Upgrades datatype="tokens">%s</Upgrades>\n' % " ".join(upgrades)
	if fam in RESOLVE:
		inner += "    <CasualtyResolve>\n      <Morale>%s</Morale>\n      <Armor>%s</Armor>\n      <MaxStacks>%d</MaxStacks>\n    </CasualtyResolve>\n" % RESOLVE[fam]
	return "  <BattalionTactics>\n%s  </BattalionTactics>\n" % inner if inner else ""


def abilities_block(ids):
	return '  <Abilities>\n    <List datatype="tokens">%s</List>\n  </Abilities>\n' % " ".join(ids)


def write_data(write):
	write("simulation/data/abilities.json", json.dumps(ABILITIES, ensure_ascii=False, indent="\t") + "\n")
	upgrades = {}
	for fam in UPGRADES.values():
		upgrades.update(fam)
	write("simulation/data/squad_upgrades.json", json.dumps(upgrades, ensure_ascii=False, indent="\t") + "\n")
