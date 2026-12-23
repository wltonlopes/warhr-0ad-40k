"""Veículos antigravitacionais dos Dark Eldar (modelos triverse.ai de
2026-12-22, atlas "Atlas Ortofráfico das Unidades Drukhari"): Raider,
Ravager e Raven. Peças separadas por tools/models/legion_kits.py, esqueleto
e animações de flutuar por tools/fps/rig/rig_creature.py (de_*), retratos
por tools/models/render_icons.py.

  Raider   transporte: leva um esquadrão (10) e atira com a lança escura.
  Ravager  plataforma de armas pesadas: três lanças escuras contra blindados.
  Raven    nave de ataque: voa alto e rápido, metralha com canhões de estilhaços.
  Reaver   motos a jato (esquadrão de 3 a 6): atiram correndo e passam
           rasgando com as lâminas. Modelo de tools/models/drukhari_engines.py.
  Talos    a Máquina de Dor do Hemónculo (Laboratório): garras de foice e
           ferrões; carne viva, regenera e não é consertada. Mesmo script.

Lote de 2026-12-23 (GLBs triverse.ai do usuário; AO da malha inteira na cor
por tools/models/kit_ao.py): o Raider (raider.glb, com mastro e vela) e o
Reaver (jetbike_darkeldar.glb) novos, a Bruxa nova (rig_infantry.py
de_wych_t), o Mandrake (de_mandrake_t) e o Hellion na prancha de voo
(rig_creature.py de_hellion).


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
	"reaver": LU._creature("de_reaver", "Reaver Jetbike dos Drukhari: moto a jato com o piloto", walk_speed=18, run_speed=24,
		melee=True, shoot="shoot", death_fx="particle/destruction_smoke_small.xml", skel=SKEL),
	"wych": LU._biped("de_wych_t", "axe_pistol", [("tripo_eldar_power_sword", "weapon_R"), ("tripo_eldar_shuriken_pistol", "weapon_L")],
		"Bruxa dos Cultos: lâmina hekatarii e pistola de estilhaços", skel=SKEL),
	"mandrake": LU._biped("de_mandrake_t", "blade_1h", [("tripo_eldar_dagger", "weapon_R")], "Mandrake: a lâmina de aço-sombra", skel=SKEL),
	"hellion": LU._creature("de_hellion", "Hellion na prancha de voo: a glaive e as cápsulas de estilhaços", walk_speed=17, run_speed=23,
		melee=True, shoot="shoot", death_fx="particle/destruction_dust_small.xml", skel=SKEL),
	"talos": LU._creature("de_talos", "Talos dos Drukhari: a Máquina de Dor do Hemónculo", walk_speed=9, run_speed=12,
		melee=True, shoot="shoot", death_fx="particle/destruction_dust_small.xml", skel=SKEL),
}
FOOTPRINT = {"dark_eldar:raider": (6.0, 12.0, 10.0), "dark_eldar:ravager": (7.0, 12.0, 8.0), "dark_eldar:raven": (8.0, 10.0, 14.0),
	"dark_eldar:talos": (6.0, 5.0, 8.0), "dark_eldar:hellion": (3.5, 6.0, 5.0)}
# Carne viva: não entra no conserto dos construtores (gen_dow.CREATURES).
ORGANIC = {"talos"}


def apply(f):
	U, R, M, V = H.U, H.R, H.M, H.V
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
	u["reaver"] = U("Reaver", actor("reaver"), "units/dark_eldar/de_reaver.png", 260, H.A_LIGHT, 22.0,
		R("Fuzil de estilhaços", 55, 800, ammo="rifle", snd="splinter", Pierce=9, Poison=3), M("Lâminas da moto", 900, rng=5, Hack=26, Pierce=6),
		kind="cavalry", charge=(800, 8),
		desc="Moto a jato dos cultos das arenas: a unidade mais rápida da galáxia. Atira correndo e passa rasgando com as lâminas.")
	u["talos"] = U("Talos", actor("talos"), "units/dark_eldar/de_talos.png", 2600, (14, 12, 10), 9.5,
		R("Canhão de estilhaços", 60, 700, ammo="rifle", snd="splinter", Pierce=12, Poison=4),
		M("Garras de foice e macro-escalpelos", 1500, rng=7, splash=(4, {"Hack": 25}), Hack=70, Pierce=15, Poison=10), kind="walker", regen=4.0,
		desc="Máquina de Dor do Hemónculo: carne costurada em carapaça roxa. Corta com as garras de foice e se refaz sozinha.")
	# Bruxa nova (modelo do usuário) e as unidades novas do lote de 2026-12-23.
	u["wych"].update(model=actor("wych"), portrait="units/dark_eldar/de_wych_t.png",
		ranged=R("Pistola de estilhaços", 30, 1000, ammo="rifle", snd="splinter", Pierce=6, Poison=3), charge=(1000, 8))
	u["mandrake"] = U("Mandrake", actor("mandrake"), "units/dark_eldar/de_mandrake_t.png", 260, H.A_LIGHT, 13.0,
		R("Chama da ruína", 45, 1400, ammo="pulse_heavy", snd="rail", Fire=18, Pierce=6), M("Lâmina de aço-sombra", 700, Hack=30, Pierce=8),
		charge=(1400, 8), desc="Assassino que sai das sombras do Aelindrach: lança a chama da ruína gelada e termina com a lâmina.")
	u["hellion"] = U("Hellion", actor("hellion"), "units/dark_eldar/de_hellion.png", 240, H.A_LIGHT, 19.0,
		R("Cápsulas de estilhaços", 45, 900, ammo="rifle", snd="splinter", Pierce=8, Poison=3), M("Glaive hellion", 800, rng=4.5, Hack=30, Pierce=6),
		kind="cavalry", charge=(900, 8), desc="Gangue de rua de Commorragh nas pranchas de voo: atira passando e corta de lado com a glaive.")
	f["squads"]["squad_mandrakes"] = H.S("Mandrakes", "Assassinos das sombras: chama da ruína de longe, lâminas de perto. Cresce até seis.",
		[("mandrake", 6)], 3, (300, 80), (60, 15), tier=2, profile="assault")
	f["squads"]["squad_hellions"] = H.S("Hellions", "Gangues nas pranchas de voo: rápidas, atiram passando e cortam com as glaives. Cresce até seis.",
		[("hellion", 6)], 3, (300, 70), (65, 15), at="stable", tier=1, profile="assault")
	f["squads"]["squad_reavers"] = H.S("Reavers", "Motos a jato: atiram correndo e passam rasgando com as lâminas. Cresce até seis.",
		[("reaver", 6)], 3, (280, 60), (70, 15), at="stable", tier=1, profile="assault")
	f["vehicles"]["talos"] = V("talos", (380, 220), at="armory", tier=2, pop=5, time=45)
	f["vehicles"]["raider"] = V("raider", (240, 100), tier=1, pop=4, time=30, garrison=10)
	f["vehicles"]["ravager"] = V("ravager", (360, 260), tier=2, pop=6)
	f["vehicles"]["raven"] = V("raven", (420, 300), tier=3, pop=6)
	f["tooltips"]["stable"] = ("Forja Sombria: os guindastes de Commorragh montam as feras e máquinas de guerra: Reavers, Hellions, Raider (transporte), "
		"Warp Beast, Ravager e a nave Raven.")
	f["tooltips"]["barracks"] = f["tooltips"]["barracks"].rstrip(".") + "; no Nível 2, também os Mandrakes."
	f["tooltips"]["armory"] = f["tooltips"]["armory"].replace("treina o Hemónculo", "treina o Hemónculo e o Talos (Máquina de Dor)")


def assets(write):
	for name, text in ACTOR_TEXT.items():
		write("art/actors/" + actor(name), text)
