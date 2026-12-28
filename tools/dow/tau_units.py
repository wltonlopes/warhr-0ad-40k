"""Unidades T'au dos modelos do usuário de 2026-12-27 (pranchas em refs/fichas/,
GLBs em refs/legions/tau_*.glb): XV15 Stealth, Guarda-Costas Shas'Ui,
Gue'vesa e o Etéreo (novas); XV8 Crisis, XV88 Broadside, Skyray e Drone
Harbinger (no lugar dos modelos antigos). Malhas: tools/fps/rig/rig_infantry.py
(tau_*_t) e rig_creature.py (tau_xv8, tau_broadside, tau_ethereal,
tau_skyray, tau_harbinger). As regras das unidades ficam em factions.py.
"""
import legion_units as LU

SKEL = "skeletal/tau/"
# chave "civ:unidade": (largura, profundidade, altura) para a seleção
FOOTPRINT = {"tau:crisis": (6.0, 4.0, 8.0), "tau:battlesuit": (7.5, 5.0, 9.0), "tau:ethereal": (3.0, 3.0, 5.6),
	"tau:skyray": (10.0, 13.0, 7.0), "tau:harbinger": (10.0, 15.0, 7.0)}
MELEE = '\t\t<variant file="biped/assault_rifle/attack_melee_rifleman.xml"/>\n'


def _trooper(mesh, weapon, note):
	text = LU._biped(mesh, "tau_rifle", [(weapon, "weapon_R")], note, skel=SKEL)
	return text.replace('\t\t<variant file="biped/attack_capture.xml"/>', MELEE + '\t\t<variant file="biped/attack_capture.xml"/>')


def _machine(mesh, note, walk, run, shoot="attack"):
	return LU._creature(mesh, note, walk_speed=walk, run_speed=run, melee=False, shoot=shoot,
		death_fx="particle/destruction_smoke_small.xml", skel=SKEL)


def actors():
	xv8 = _machine("tau_xv8", "Traje Crisis XV8", 10, 13)
	broadside = _machine("tau_broadside", "Traje Broadside XV88 com o canhão de trilho", 8, 10)
	return {
		"units/tau/guevesa.xml": _trooper("tau_guevesa_t", "tripo_tau_pulse_rifle", "Auxiliar Gue'vesa"),
		"units/tau/shasui.xml": _trooper("tau_shasui_t", "tripo_tau_pulse_rifle", "Guarda-Costas Shas'Ui"),
		"units/tau/stealth.xml": _trooper("tau_stealth_t", "tripo_tau_pulse_rifle", "Traje Stealth XV15"),
		"units/tau/ethereal.xml": _machine("tau_ethereal", "Etéreo", 9, 12),
		"units/tau/xv8.xml": xv8,
		"units/tau/broadside.xml": broadside,
		# a campanha usa os templates antigos (units/w40k/tau/*): o mesmo modelo
		"units/w40k/tau/crisis.xml": xv8,
		"units/w40k/tau/battlesuit.xml": broadside,
		"vehicle/tau/skyray.xml": _machine("tau_skyray", "Skyray", 14, 18),
		"vehicle/tau/harbinger.xml": _machine("tau_harbinger", "Drone Harbinger", 10, 13),
		# aeronaves de apoio (simulation/templates/special/tau/)
		"vehicle/tau/orca.xml": _machine("tau_orca", "Orca: nave de desembarque", 8, 8, shoot=None),
		"vehicle/tau/manta.xml": _machine("tau_manta", "Manta: nave de apoio pesada", 8, 8, shoot=None),
	}


def assets(write):
	for path, text in actors().items():
		write("art/actors/" + path, text)
