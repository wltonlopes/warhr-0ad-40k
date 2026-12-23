"""Unidades novas da Guarda Imperial e dos T'au com os modelos do usuário de
2026-12-23 (GLBs triverse.ai da raiz do mod; peças de
tools/models/legion_kits.py com o AO da malha inteira na cor por
tools/models/kit_ao.py; retratos de tools/models/render_icons.py):

  Guarda Imperial  Scions do Militarum Tempestus (rig_infantry.py ig_scion_t):
                   a elite aerotransportada, só pela Valkyrie do Lord General.
                   Ratlings: atiradores de elite meio-homens com o fuzil de
                   precisão steampunk (rig_infantry.py ig_ratling_t; arma de
                   tools/fps/rig/tripo_weapons.py --sheet=steampunk).
  T'au             Riptide XV104 (rig_creature.py tau_riptide): o traje
                   gigante com o canhão de íons pesado e o escudo.
                   Tiger Shark (tau_tiger_shark): o bombardeiro pesado, voa alto.

As da Adepta Sororitas ficam em tools/dow/sororitas.py e as dos Dark Eldar em
tools/dow/drukhari_vehicles.py. O Tecnomarine novo (sm_techmarine_t) entra
pelo actor de origem art/actors/units/tripo/marines/techmarine.xml.

Lido por tools/dow/factions.py (setup/apply, depois das facções derivadas: a
Vraks e as Sororitas não herdam os Ratlings) e tools/dow/gen_dow.py (assets).
"""
import legion_units as LU

H = None


def setup(module):
	global H
	H = module


ACTOR_TEXT = {
	"units/imperial/ratling.xml": LU._biped("ig_ratling_t", "assault_rifle", [("tripo_ratling_sniper_rifle", "weapon_R")],
		"Ratling: o fuzil de precisão steampunk", True, skel="skeletal/imperial/"),
	"units/imperial/scion.xml": LU._biped("ig_scion_t", "assault_rifle", [("tripo_imperial_lasgun", "weapon_R")],
		"Scion do Militarum Tempestus: o fuzil infernal", True, skel="skeletal/imperial/"),
	"units/tau/riptide.xml": LU._creature("tau_riptide", "Riptide XV104: canhão de íons pesado e escudo", walk_speed=8, run_speed=11,
		melee=False, shoot="shoot", death_fx="particle/destruction_smoke_small.xml", skel="skeletal/tau/"),
	"units/tau/tiger_shark.xml": LU._creature("tau_tiger_shark", "Tiger Shark: bombardeiro pesado dos T'au", walk_speed=20, run_speed=26,
		melee=False, shoot="attack", death_fx="particle/destruction_smoke_small.xml", skel="skeletal/tau/"),
}
FOOTPRINT = {"tau:riptide": (8.0, 6.5, 10.0), "tau:tiger_shark": (12.0, 10.0, 14.0)}


def apply(FACTIONS):
	U, R, M, S, V = H.U, H.R, H.M, H.S, H.V
	ig = FACTIONS["imperial"]
	ig["units"]["ratling"] = U("Ratling", "units/imperial/ratling.xml", "units/imperial/ig_ratling_t.png", 110, H.A_GUARD, 10.0,
		R("Fuzil de precisão", 110, 3000, ammo="las", snd="lasgun", prep=600, Pierce=45), M("Faca", 900, Hack=6), vision=120,
		desc="Meio-homem de Bakhtor: frágil, mas o melhor atirador da Guarda. Acerta os heróis e os líderes de esquadra de muito longe.")
	ig["squads"]["squad_ratlings"] = S("Atiradores Ratlings", "Atiradores de elite com fuzis de precisão: muito alcance, pouca vida. Cresce até cinco.",
		[("ratling", 5)], 3, (220, 60), (40, 12), tier=2, profile="skirmisher", time=30)
	ig["tooltips"]["barracks"] = ig["tooltips"]["barracks"].rstrip(".") + "; no Nível 2, também os Atiradores Ratlings."
	# Scions do Militarum Tempestus: nenhum prédio treina; só descem de
	# paraquedas da Valkyrie do Lord General ("Chamar Reforços",
	# tools/dow/mechanics.py LORD_GENERAL_VOX).
	ig["units"]["scion"] = U("Scion do Tempestus", "units/imperial/scion.xml", "units/imperial/ig_scion_t.png", 360, H.A_MED, 11.0,
		R("Fuzil infernal", 75, 1000, ammo="las_heavy", snd="lasgun", Pierce=20), M("Faca de combate", 900, Hack=12),
		desc="Tropa de choque do Militarum Tempestus: carapaça completa, fuzil infernal e salto de paraquedas da Valkyrie no meio da linha inimiga.")
	ig["squads"]["squad_scions"] = S("Scions do Tempestus", "A elite aerotransportada da Guarda: desce de paraquedas da Valkyrie, nunca de um quartel. Cresce até seis.",
		[("scion", 6)], 5, (360, 120), (60, 16), at="airdrop", tier=2, profile="assault", time=30)
	tau = FACTIONS["tau"]
	tau["units"]["riptide"] = U("Riptide XV104", "units/tau/riptide.xml", "units/tau/tau_riptide.png", 3600, H.A_HEAVY, 9.0,
		R("Canhão de íons pesado", 70, 1800, ammo="pulse_heavy", snd="rail", splash=(5, {"Pierce": 20}), vs=H.AT, Pierce=55, Fire=20),
		M("Punho do traje", 1500, rng=6, Crush=60), kind="walker",
		desc="O maior traje de batalha dos T'au: canhão de íons pesado contra blindados e esquadras, escudo de energia no outro braço.")
	tau["units"]["tiger_shark"] = U("Tiger Shark", "units/tau/tiger_shark.xml", "units/tau/tau_tiger_shark.png", 2400, H.A_TANK, 20.0,
		R("Mísseis buscadores e canhões de íons", 80, 1500, ammo="pulse_heavy", snd="rail", splash=(5, {"Pierce": 14}), vs=H.AT, Pierce=40,
			Fire=12), kind="hover", vision=120,
		desc="Bombardeiro pesado da Casta do Ar: voa alto sobre o campo e despeja mísseis buscadores nos blindados.")
	tau["vehicles"]["riptide"] = V("riptide", (520, 400), at="stable", tier=3, pop=8, time=55)
	tau["vehicles"]["tiger_shark"] = V("tiger_shark", (560, 440), at="stable", tier=3, pop=8, time=55)
	tau["tooltips"]["stable"] = tau["tooltips"]["stable"].replace("o Hammerhead e o Drone Harbinger (Nível 3)",
		"o Hammerhead, o Drone Harbinger, o Riptide XV104 e o Tiger Shark (Nível 3)")


def assets(write):
	for path, text in ACTOR_TEXT.items():
		write("art/actors/" + path, text)
