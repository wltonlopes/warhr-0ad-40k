"""Necrons, lote de 2026-12-22 (GLB triverse.ai do usuário):

  - Triarch Stalker ("necron tripod.glb"): andador de duas pernas bifurcadas
    com o raio térmico, despertado no Núcleo de Invocação Maior. Peça por
    tools/models/legion_kits.py, esqueleto e animações por
    tools/fps/rig/rig_creature.py (nc_triarch_stalker).
  - Prédios próprios (becron_structures.glb e necron_strutures01.glb, pranchas
    "Dormant Monolith..." e "Forbidden Archive..."): peças por legion_kits.py,
    acabamento por tools/models/tripo_structures.py (modelos necron_<nome> do
    relatório), que substituem todos os do kit antigo.

Lido por tools/dow/factions.py (setup/apply, sobre FACTIONS["necron"]) e
tools/dow/gen_dow.py (assets, FOOTPRINT).
"""
import heat_ray
import legion_units as LU

SKEL = "skeletal/necron/"
H = None

STRUCTURES = dict(hq="necron_dormant_monolith", barracks="necron_summoning_core", stable="necron_greater_summoning_core",
	generator="necron_plasma_generator", thermo="necron_thermo_plasma", armory="necron_forbidden_archive",
	arsenal="necron_energy_core", turret="necron_gauss_turret", listening_post="necron_obelisk",
	# Sem prancha própria: o Pilone de Lança Gauss é a Torre Gauss inteira, maior
	# e sem a arma giratória (gauss_pylon); a Cripta da Restauração usa o portal
	# do Núcleo de Invocação Maior.
	at_turret="necron_gauss_pylon", fortress="necron_greater_summoning_core")

ACTOR_TEXT = {
	"triarch_stalker": LU._creature("nc_triarch_stalker", "Triarch Stalker dos Necrons: o raio térmico", walk_speed=10, run_speed=13,
		melee=False, shoot="shoot", death_fx="particle/destruction_smoke_small.xml", skel=SKEL).replace(
		'\t\t\t<props>\n\t\t\t\t<prop actor="particle/muzzleflash_1.xml" attachpoint="root"/>\n\t\t\t</props>\n', ""),  # o brilho da boca vem com o feixe
	# Imortal (immortal.glb e "Blasters Gauss.glb" do usuário, 2026-12-31).
	"immortal": LU._biped("nc_immortal_t", "assault_rifle", [("tripo_necron_immortal_blaster", "weapon_R")], "Imortal dos Necrons: blaster gauss",
		skel=SKEL).replace('name="ready"/>\n', 'name="ready"/>\n\t\t<variant file="biped/assault_rifle/attack_melee_rifleman.xml"/>\n'),
}
FOOTPRINT = {"necron:triarch_stalker": (6.0, 7.0, 11.0)}


def setup(module):
	global H
	H = module


def actor(name):
	return "units/necron/%s.xml" % name


def apply(f):
	U, R, V = H.U, H.R, H.V
	f["units"]["triarch_stalker"] = U("Triarch Stalker", actor("triarch_stalker"), "units/necron/nc_triarch_stalker.png", 2000, H.A_WALKER, 10.0,
		R("Raio térmico", 75, 2800, ammo="gauss_heavy", snd="heat_ray", vs=H.AT, splash=(4, {"Fire": 35}), Pierce=100, Fire=60),
		kind="walker", regen=1.0, vision=100,
		desc="Andador da Guarda Triarca: caminha sobre as pernas bifurcadas e derrete blindados com um feixe de luz contínuo, que deixa o chão em chamas.")
	f["units"]["triarch_stalker"]["beam"] = heat_ray.beam_xml()
	f["units"]["immortal"].update(model=actor("immortal"), portrait="units/necron/nc_immortal_t.png")
	f["units"]["immortal"]["ranged"]["name"] = "Blaster gauss"
	f["vehicles"]["triarch_stalker"] = V("triarch_stalker", (380, 240), at="stable", tier=2, pop=5, time=45)
	f["structures"] = dict(f.get("structures", {}), **STRUCTURES)
	f["tooltips"]["stable"] = f["tooltips"]["stable"].replace("e a Aranha Canóptica", ", a Aranha Canóptica e o Triarch Stalker")


def assets(write):
	heat_ray.assets(write)
	for name, text in ACTOR_TEXT.items():
		write("art/actors/" + actor(name), text)
