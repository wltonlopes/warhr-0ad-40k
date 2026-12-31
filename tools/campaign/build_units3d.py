#!/usr/bin/env python3
"""Campanha (vinda do mod 40k_wars): batalha 3D com os modelos deste mod.

A campanha lê campaigns/wh40k/data/units3d.json para saber que template 3D
cada batalhão vira na partida (maps/scripts/WH40KBattle.js). No 40k_wars os
templates eram os units/w40k/* (modelos do 30000k_fps). Aqui cada unidade da
campanha aponta para a unidade equivalente do nosso mod (units/<civ>/<chave>,
os modelos Tripo/DoW com animação), e cada facção joga com a nossa civ
(legiões e capítulos com a sua cor).

Entrada: tools/campaign/units3d_40kwars.json (a tabela original, para contar
os soldados de cada batalhão) e campaigns/wh40k/data/units.json (de que
facção é cada unidade). Saída: campaigns/wh40k/data/units3d.json.

    python3 tools/campaign/build_units3d.py
"""
import json
import os
import sys

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
DATA = os.path.join(MOD, "campaigns/wh40k/data")
TEMPLATES = os.path.join(MOD, "simulation/templates")

# Template antigo (units/w40k/<família>/<nome>) -> (família, chave) nossa.
TRANS = {
	"imperial/cadian": ("imperial", "cadian"), "imperial/grenadier": ("imperial", "kasrkin"),
	"imperial/guardsman": ("imperial", "krieg"), "imperial/commissar": ("imperial", "hero_commissar"),
	"imperial/ogryn": ("imperial", "ogryn"), "imperial/sentinel": ("imperial", "sentinel"),
	"imperial/leman_russ": ("imperial", "vehicle_leman_russ"), "imperial/heavy_knight": ("imperial", "baneblade"),
	"imperial/knight": ("imperial", "knight"),
	"marines/tactical": ("marines", "tactical"), "marines/assault": ("marines", "assault"),
	"marines/terminator": ("marines", "terminator"), "marines/dreadnought": ("marines", "dreadnought"),
	"marines/predator": ("marines", "predator"), "marines/flamer": ("marines", "tactical_flamer"),
	"marines/captain": ("marines", "hero_captain"),
	"orks/boy": ("orks", "boy"), "orks/shoota": ("orks", "shoota"), "orks/ork_nob": ("orks", "nob"),
	"orks/nob": ("orks", "meganob"), "orks/grot": ("orks", "grot"), "orks/burna": ("orks", "burna"),
	"orks/looted_wagon": ("orks", "looted_wagon"), "orks/deff_dread": ("orks", "killa_kan"),
	"orks/warboss": ("orks", "hero_warboss"),
	"chaos/zombie": ("chaos", "militia"), "chaos/cultist": ("chaos", "cultist"),
	"chaos/chaos_marine": ("chaos", "chaos_marine"), "chaos/berserker": ("chaos", "berserker"),
	"chaos/chaos_terminator": ("chaos", "chaos_terminator"), "chaos/daemon": ("chaos", "possessed"),
	"chaos/defiler": ("chaos", "chaos_predator"), "chaos/helbrute": ("chaos", "helbrute"),
	"chaos/daemon_prince": ("chaos", "hero_daemon_prince"),
	"eldar/guardian": ("eldar", "guardian"), "eldar/dire_avenger": ("eldar", "avenger"),
	"eldar/banshee": ("eldar", "banshee"), "eldar/scorpion": ("eldar", "scorpion"),
	"eldar/fire_dragon": ("eldar", "fire_dragon"), "eldar/reaper": ("eldar", "reaper"),
	"eldar/wraithlord": ("eldar", "wraithlord"), "eldar/autarch": ("eldar", "hero_autarch"),
	"necron/warrior": ("necron", "warrior"), "necron/immortal": ("necron", "immortal"),
	"necron/flayed": ("necron", "flayed"), "necron/tomb_spyder": ("necron", "tomb_spyder"),
	"necron/monolith": ("necron", "monolith"), "necron/lord": ("necron", "hero_lord"),
	"necron/overlord": ("necron", "hero_lord"),
	"tau/fire_warrior": ("tau", "fire_warrior"), "tau/breacher": ("tau", "breacher"),
	"tau/pathfinder": ("tau", "pathfinder"), "tau/kroot": ("tau", "kroot"), "tau/vespid": ("tau", "vespid"),
	"tau/drone": ("tau", "gun_drone"), "tau/crisis": ("tau", "crisis"), "tau/battlesuit": ("tau", "battlesuit"),
	"tau/commander": ("tau", "hero_commander"), "tau/shaso": ("tau", "shaso"),
	"dark_eldar/kabalite": ("dark_eldar", "kabalite"), "dark_eldar/wych": ("dark_eldar", "wych"),
	"dark_eldar/incubus": ("dark_eldar", "incubus"), "dark_eldar/archon": ("dark_eldar", "hero_archon"),
	"dark_eldar/chaos_carriage": ("dark_eldar", "warp_beast"),
}

# Unidades com um modelo nosso mais fiel do que o da tabela antiga.
OVERRIDE = {
	# Guarda Imperial e aliados
	"chimera": ("imperial", "vehicle_chimera"), "tl_chimera": ("imperial", "vehicle_chimera"),
	"vr_chimera": ("imperial", "vehicle_chimera"), "kr_centaur": ("imperial", "vehicle_chimera"),
	"hellhound": ("imperial", "vehicle_chimera"), "hydra": ("imperial", "vehicle_chimera"),
	"valkyrie": ("imperial", "vehicle_chimera"), "vendetta": ("imperial", "vehicle_chimera"),
	"vr_truck": ("imperial", "vehicle_chimera"), "mc_serberys": ("imperial", "krieg_rider"),
	"field_artillery": ("imperial", "vehicle_basilisk"), "manticore": ("imperial", "vehicle_basilisk"),
	"kr_earthshaker": ("imperial", "vehicle_basilisk"), "vr_basilisk": ("imperial", "vehicle_basilisk"),
	"exorcist": ("imperial", "vehicle_basilisk"), "kr_hades": ("imperial", "vehicle_chimera"),
	"kr_riders": ("imperial", "krieg_rider"), "flamers": ("imperial", "krieg_flamer"),
	"kr_flamers": ("imperial", "krieg_flamer"), "special_weapons": ("imperial", "cadian_gl"),
	"kr_plasma": ("imperial", "cadian_gl"), "kr_grenadiers": ("imperial", "kasrkin"),
	"onager": ("imperial", "sentinel"), "mc_onager": ("imperial", "sentinel"),
	"mc_kastelan": ("imperial", "sentinel"), "mc_ironstrider": ("imperial", "sentinel"),
	"sr_penitent": ("imperial", "sentinel"), "sr_mortifier": ("imperial", "sentinel"),
	"battle_sisters": ("marines", "sister"), "retributors": ("marines", "sister"),
	"seraphim": ("marines", "seraphim"), "sr_novitiates": ("marines", "sister"),
	"sr_militants": ("marines", "sister"), "sr_battle_sisters": ("marines", "sister"),
	"sr_dominions": ("marines", "sister"), "sr_veterans": ("marines", "sister"),
	"sr_celestians": ("marines", "sister"), "sr_repentia": ("marines", "seraphim"),
	"sr_crusaders": ("marines", "sister"), "sr_geminae": ("marines", "seraphim"),
	"sr_castigator": ("imperial", "vehicle_leman_russ"),
	"devastators": ("marines", "tactical_missile"), "ac_devastators": ("marines", "tactical_missile"),
	"um_eradicators": ("marines", "tactical_missile"), "sal_eradicators": ("marines", "tactical_missile"),
	"um_scouts": ("marines", "scout"), "ba_scouts": ("marines", "scout"), "sal_scouts": ("marines", "scout"),
	"mw_scouts": ("marines", "scout"), "um_snipers": ("marines", "scout"), "mw_snipers": ("marines", "scout"),
	"um_repulsor": ("marines", "land_raider"), "gk_land_raider": ("marines", "land_raider"),
	"ex_land_raider": ("marines", "land_raider"), "ba_stormraven": ("marines", "land_raider"),
	"gk_stormraven": ("marines", "land_raider"), "sal_redeemer": ("marines", "land_raider"),
	"mw_speeder": ("marines", "land_speeder"), "cu_vertus": ("marines", "land_speeder"),
	"gk_librarian": ("marines", "hero_librarian"), "gk_chaplain": ("marines", "hero_chaplain"),
	"lm_priest": ("marines", "hero_chaplain"), "um_apothecary": ("marines", "hero_chaplain"),
	"sal_apothecary": ("marines", "hero_chaplain"), "ac_apothecary": ("marines", "hero_chaplain"),
	# Orks
	"trukk": ("orks", "wartrak"), "warbikers": ("orks", "wartrak"), "deffkoptas": ("orks", "wartrak"),
	"tankbustas": ("orks", "tankbusta"), "meganobz": ("orks", "meganob"), "killa_kans": ("orks", "killa_kan"),
	"deff_dread": ("orks", "killa_kan"), "gorkanaut": ("orks", "squigoth"), "stompa": ("orks", "stompa"),
	# Tirânidas: as criaturas do mod (tools/models/tyranid_units.py e
	# tyranid_split.py); as bioformas que ainda não têm modelo usam a mais
	# parecida, e os monstros grandes o Carnifex.
	"termagants": ("tyranids", "termagant"), "gargoyles": ("tyranids", "termagant"), "zoanthropes": ("tyranids", "warrior"),
	"hormagaunts": ("tyranids", "hormagaunt"), "genestealers": ("tyranids", "genestealer"), "warriors": ("tyranids", "warrior"),
	"lictor": ("tyranids", "lictor"), "hive_guard": ("tyranids", "warrior"), "tyrant_guard": ("tyranids", "warrior"),
	"raveners": ("tyranids", "ravener"), "carnifex": ("tyranids", "carnifex"), "haruspex": ("tyranids", "carnifex"),
	"mawloc": ("tyranids", "carnifex"), "tervigon": ("tyranids", "carnifex"),
	"rippers": ("tyranids", "ripper"), "ripper_swarm": ("tyranids", "ripper"), "spore_mines": ("tyranids", "spore_mine"),
	# Caos e legiões
	"chaos_rhino": ("chaos", "chaos_rhino"), "we_rhino": ("chaos", "chaos_rhino"), "dg_rhino": ("chaos", "chaos_rhino"),
	"ts_rhino": ("chaos", "chaos_rhino"), "ec_rhino": ("chaos", "chaos_rhino"), "predator": ("chaos", "chaos_predator"),
	"ec_predator": ("chaos", "chaos_predator"), "ec_land_raider": ("chaos", "chaos_predator"),
	"obliterators": ("chaos", "obliterator"), "havocs": ("chaos", "havoc"), "possessed": ("chaos", "possessed"),
	"defiler": ("chaos", "defiler"), "ts_defiler": ("chaos", "defiler"), "dg_bloat_drone": ("chaos", "defiler"),
	"we_forgefiend": ("chaos", "defiler"), "we_maulerfiend": ("chaos", "defiler"), "ts_mutalith": ("chaos", "defiler"),
	"ec_maulerfiend": ("chaos", "defiler"), "ec_keeper": ("chaos", "bloodthirster"),
	"ts_horrors": ("chaos", "horror"), "ts_screamers": ("chaos", "horror"), "ts_shaman": ("chaos", "hero_sorcerer"),
	"vr_alpha": ("chaos", "chaos_marine"), "vr_cultists": ("chaos", "cultist"), "vr_preachers": ("chaos", "cultist"),
	"dg_poxwalkers": ("chaos", "cultist"),  # os Poxwalkers da Death Guard (não tem a Milícia Caótica)
	# Eldar e Drukhari
	"swooping_hawks": ("eldar", "swooping_hawk"), "warp_spiders": ("eldar", "warp_spider"),
	"rangers": ("eldar", "guardian_heavy"), "jetbikes": ("eldar", "brightlance_grav"), "falcon": ("eldar", "falcon"),
	"dk_trueborn": ("dark_eldar", "trueborn"), "dk_scourges": ("dark_eldar", "scourge"),
	# Necrons
	"scarabs": ("necron", "canoptek_scarab"), "canoptek_wraiths": ("necron", "skorpekh"),
	"skorpekh": ("necron", "skorpekh"), "destroyers": ("necron", "destroyer"), "doomsday_ark": ("necron", "doomsday_ark"),
	# T'au
	"devilfish": ("tau", "devilfish"), "piranha": ("tau", "devilfish"), "hammerhead": ("tau", "hammerhead"),
	"sky_ray": ("tau", "skyray"), "riptide": ("tau", "walker_tank"), "drones": ("tau", "attack_drone"),
}

# Facção da campanha -> civ nossa (jogador) e pastas que trocam a família
# pela variante da legião/capítulo, quando ela tem a mesma unidade.
FACTIONS = {
	"imperial": ("imperial", {}), "krieg": ("imperial", {}), "vraks": ("imperial", {}),
	"mechanicus": ("imperial", {}), "sororitas": ("imperial", {}),
	"orks": ("orks", {}), "eldar": ("eldar", {}), "necrons": ("necron", {}), "tau": ("tau", {}),
	"drukhari": ("dark_eldar", {}), "tyranids": ("tyranids", {}), "chaos": ("chaos", {}),
	"world_eaters": ("chaos_world_eaters", {"chaos": "chaos_world_eaters"}),
	"death_guard": ("chaos_death_guard", {"chaos": "chaos_death_guard"}),
	"thousand_sons": ("chaos_thousand_sons", {"chaos": "chaos_thousand_sons"}),
	"emperors_children": ("chaos_emperors_children", {"chaos": "chaos_emperors_children"}),
	"ultramarines": ("marines", {}), "grey_knights": ("marines", {}), "astral_claws": ("marines", {}),
	"blood_angels": ("marines_blood_angels", {"marines": "marines_blood_angels"}),
	"salamanders": ("marines_salamanders", {"marines": "marines_salamanders"}),
	"custodes": ("marines_imperial_fists", {"marines": "marines_imperial_fists"}),
}
# Grupos dentro de uma facção que têm a sua cor (Lamenters: sucessores dos Blood Angels).
GROUP_DIRS = {"lamenters": {"marines": "marines_blood_angels"}}

# General e reforço da cápsula/teleporte de cada facção (família, chave).
GENERAL = {"imperial": ("imperial", "hero_commissar"), "orks": ("orks", "hero_warboss"),
	"eldar": ("eldar", "hero_farseer"), "necron": ("necron", "hero_lord"), "tau": ("tau", "hero_commander"),
	"dark_eldar": ("dark_eldar", "hero_archon"), "chaos": ("chaos", "hero_lord"), "marines": ("marines", "hero_captain"), "tyranids": ("tyranids", "hero_swarmlord")}
POD = {"imperial": ("imperial", "cadian"), "orks": ("orks", "boy"), "eldar": ("eldar", "avenger"),
	"necron": ("necron", "warrior"), "tau": ("tau", "fire_warrior"), "dark_eldar": ("dark_eldar", "kabalite"),
	"chaos": ("chaos", "chaos_marine"), "marines": ("marines", "tactical"), "tyranids": ("tyranids", "hormagaunt")}
FACTION_SPECIAL = {"tyranids": {"general": ("tyranids", "hero_swarmlord"), "pod": ("tyranids", "hormagaunt")},
	"krieg": {"pod": ("imperial", "krieg")}, "sororitas": {"pod": ("marines", "sister")},
	"mechanicus": {"pod": ("imperial", "kasrkin")}, "grey_knights": {"pod": ("marines", "terminator")}}


def exists(rel):
	return os.path.exists(os.path.join(TEMPLATES, rel + ".xml"))


def template(fam_key, dirs):
	fam, key = fam_key
	d = dirs.get(fam, fam)
	if exists("units/%s/%s" % (d, key)):
		return "units/%s/%s" % (d, key)
	rel = "units/%s/%s" % (fam, key)
	if not exists(rel):
		sys.exit("build_units3d: falta o template %s" % rel)
	return rel


def squads_by_leader():
	"""units/<civ>/<soldado> -> units/<civ>/squad_* cujo líder é esse soldado
	(Entity parent="dow_squad|units/<civ>/<soldado>"); senão, o esquadrão que o
	tem entre os membros (member_<soldado>)."""
	import re
	lead, member = {}, {}
	root = os.path.join(TEMPLATES, "units")
	for civ in sorted(os.listdir(root)):
		d = os.path.join(root, civ)
		if not os.path.isdir(d):
			continue
		for fname in sorted(os.listdir(d)):
			if not fname.startswith("squad_") or not fname.endswith(".xml"):
				continue
			text = open(os.path.join(d, fname), encoding="utf-8").read()
			rel = "units/%s/%s" % (civ, fname[:-4])
			m = re.search(r'<Entity parent="dow_squad\|([^"]+)"', text)
			if m:
				lead.setdefault(m.group(1), rel)
			mm = re.search(r"<MemberTemplates>([^<]+)</MemberTemplates>", text)
			for tok in (mm.group(1).split() if mm else []):
				soldier = tok.split(":")[0].replace("/member_", "/")
				member.setdefault(soldier, rel)
	return lead, member


def family(civ):
	return civ.split("_")[0] if civ.startswith(("chaos_", "marines_")) else civ


def main():
	src = json.load(open(os.path.join(MOD, "tools/campaign/units3d_40kwars.json"), encoding="utf-8"))
	units = json.load(open(os.path.join(DATA, "units.json"), encoding="utf-8"))
	owner = {}
	for fac, lst in units.items():
		if fac == "Description":
			continue
		for u in lst:
			owner.setdefault(u["id"], (fac, u.get("group")))
	by_lead, by_member = squads_by_leader()
	out_units = {}
	squads = 0
	for uid, old in src["units"].items():
		fac, group = owner.get(uid, ("imperial", None))
		dirs = dict(FACTIONS.get(fac, ("imperial", {}))[1])
		dirs.update(GROUP_DIRS.get(group, {}))
		base = OVERRIDE.get(uid) or TRANS[old["template"][len("units/w40k/"):]]
		entry = {"template": template(base, dirs), "count": old["count"]}
		# Esquadrão do nosso mod (líder + membros, moral, táticas, reforços):
		# a batalha cria o esquadrão e ajusta o tamanho pela força do batalhão.
		squad = by_lead.get(entry["template"]) or by_member.get(entry["template"])
		if squad and old["count"] > 1:
			entry["squad"] = squad
			squads += 1
		if old.get("lead"):
			entry["lead"] = template(TRANS[old["lead"][len("units/w40k/"):]], dirs)
		out_units[uid] = entry
	out_fac = {}
	for fac, old in src["factions"].items():
		civ, dirs = FACTIONS[fac]
		fam = family(civ)
		spec = FACTION_SPECIAL.get(fac, {})
		out_fac[fac] = {"race": old["race"], "civ": civ,
			"general": template(spec.get("general", GENERAL[fam]), dirs),
			"pod": template(spec.get("pod", POD[fam]), dirs)}
	out = {"Description": "Gerado por tools/campaign/build_units3d.py: unidades da batalha 3D com os modelos do "
		"warhr-0ad-40k. units: template e soldados de um batalhão completo, e squad: o esquadrão do mod que a batalha cria; factions: civ do jogador, general e "
		"reforço da cápsula.", "units": out_units, "factions": out_fac}
	with open(os.path.join(DATA, "units3d.json"), "w", encoding="utf-8") as fh:
		json.dump(out, fh, ensure_ascii=False, indent="\t")
		fh.write("\n")
	used = sorted({e["template"] for e in out_units.values()})
	print("units3d: %d unidades (%d em esquadrões), %d facções, %d templates nossos" % (len(out_units), squads, len(out_fac), len(used)))


if __name__ == "__main__":
	main()
