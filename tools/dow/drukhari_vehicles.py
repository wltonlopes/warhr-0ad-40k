"""Veículos antigravitacionais dos Dark Eldar (modelos triverse.ai de
2026-12-22, atlas "Atlas Ortofráfico das Unidades Drukhari"): Raider,
Ravager e Raven. Peças separadas por tools/models/legion_kits.py, esqueleto
e animações de flutuar por tools/fps/rig/rig_creature.py (de_*), retratos
por tools/models/render_icons.py.

  Raider   transporte: leva um esquadrão (10) e atira com a lança escura.
  Ravager  plataforma de armas pesadas: três lanças escuras contra blindados.
  Raven    nave de ataque: voa alto e rápido, metralha com canhões de estilhaços.


Lido por tools/dow/factions.py (setup/apply, sobre FACTIONS["dark_eldar"]) e
tools/dow/gen_dow.py (assets).
"""
import legion_units as LU

SKEL = "skeletal/dark_eldar/"
H = None


def setup(module):
	global H
	H = module


def actor(name):
	return "units/dark_eldar/%s.xml" % name


ACTOR_TEXT = {
	"raider": LU._creature("de_raider", "Raider dos Drukhari: transporte com a tripulação a bordo", walk_speed=14, run_speed=18,
		melee=False, shoot="attack", death_fx="particle/destruction_smoke_small.xml", skel=SKEL),
	"ravager": LU._creature("de_ravager", "Ravager dos Drukhari: plataforma de lanças escuras", walk_speed=13, run_speed=17,
		melee=False, shoot="attack", death_fx="particle/destruction_smoke_small.xml", skel=SKEL),
	"raven": LU._creature("de_raven", "Raven dos Drukhari: nave de ataque", walk_speed=20, run_speed=26,
		melee=False, shoot="attack", death_fx="particle/destruction_smoke_small.xml", skel=SKEL),
}
FOOTPRINT = {"dark_eldar:raider": (6.0, 12.0, 10.0), "dark_eldar:ravager": (7.0, 12.0, 8.0), "dark_eldar:raven": (8.0, 10.0, 14.0)}


def apply(f):
	U, R, V = H.U, H.R, H.V
	u = f["units"]
	u["raider"] = U("Raider", actor("raider"), "units/dark_eldar/de_raider.png", 1500, (8, 10, 6), 17.0,
		R("Lança escura", 85, 2600, ammo="pulse_heavy", snd="rail", vs=H.AT, Pierce=65, Fire=10), kind="hover",
		desc="Barca antigravitacional de Commorragh: leva um esquadrão inteiro à toda velocidade e atira com a lança escura.")
	u["ravager"] = U("Ravager", actor("ravager"), "units/dark_eldar/de_ravager.png", 1900, (10, 12, 8), 15.0,
		R("Três lanças escuras", 95, 2200, ammo="pulse_heavy", snd="rail", vs=H.AT, Pierce=85, Fire=15), kind="hover",
		desc="Plataforma de armas pesadas: três lanças escuras caçam os blindados inimigos.")
	u["raven"] = U("Raven", actor("raven"), "units/dark_eldar/de_raven.png", 1300, (8, 8, 6), 22.0,
		R("Canhões de estilhaços", 70, 500, ammo="rifle", snd="splinter", splash=(3, {"Pierce": 8}), Pierce=22, Poison=6), kind="hover",
		desc="Nave de ataque: voa alto e rápido sobre o campo e metralha a infantaria com estilhaços envenenados.", vision=110)
	f["vehicles"]["raider"] = V("raider", (240, 100), tier=1, pop=4, time=30, garrison=10)
	f["vehicles"]["ravager"] = V("ravager", (360, 260), tier=2, pop=6)
	f["vehicles"]["raven"] = V("raven", (420, 300), tier=3, pop=6)
	f["tooltips"]["stable"] = ("Forja Sombria: os guindastes de Commorragh montam as feras e máquinas de guerra: Raider (transporte), "
		"Warp Beast, Ravager e a nave Raven.")


def assets(write):
	for name, text in ACTOR_TEXT.items():
		write("art/actors/" + actor(name), text)
