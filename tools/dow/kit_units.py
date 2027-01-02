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

Super unidades de 2026-12-24 (rig_creature.py): o Stompa dos Orks (relíquia
da Oficina do Mek), o Baneblade da Guarda (relíquia do Comando Padrão Marte,
no lugar do Cavaleiro) e, dos Necrons, a Doomsday Ark (relíquia da Cripta) e
a Annihilation Barge (veículo do Nível 2).

Lote de 2026-12-25 (rig_creature.py): a Moto dos Space Marines (esticada no
comprimento; veículo do Nível 1 de todos os capítulos e de Badab), a Jetbike
dos Eldar (Nível 1) e o Deff Dread dos Orks (andador do Nível 2).

Feras dos mapas (gaia/w40k/fauna, espalhadas por maps/random/w40k/*.js): o
Enslaver e o Psychneuein (psíquicos, muito fortes e agressivos), o Grox (gado
pesado, revida) e o sapo-latidor (foge).

As da Adepta Sororitas ficam em tools/dow/sororitas.py e as dos Dark Eldar em
tools/dow/drukhari_vehicles.py. O Tecnomarine novo (sm_techmarine_t) entra
pelo actor de origem art/actors/units/tripo/marines/techmarine.xml.

Lido por tools/dow/factions.py (setup/apply, depois das facções derivadas: a
Vraks e as Sororitas não herdam os Ratlings) e tools/dow/gen_dow.py (assets).
"""
import heat_ray
import copy
import legion_units as LU

H = None


def setup(module):
	global H
	H = module


def _ridden(text, rider):
	"""Máquina com o piloto no ponto "rider" (rig_creature.py prop_rider)."""
	return text.replace("</mesh>\n", '</mesh>\n\t\t\t<props>\n\t\t\t\t<prop actor="%s" attachpoint="rider"/>\n\t\t\t</props>\n' % rider, 1)


def _rider(note, mesh, style, tex=None):
	"""Só o piloto (vai no ponto "rider" da máquina): animações de
	tools/animation/gen_biped_anims.py riders_main (biped/rider/<style>.xml),
	ajustadas à malha por tools/animation/retarget_actors.py. As animações
	seguem as da máquina (Idle, Walk, Run, attack_ranged, death)."""
	return ('<?xml version="1.0" encoding="utf-8"?>\n<!-- %s: só o piloto, montado na máquina (tools/dow/kit_units.py). -->\n'
		'<actor version="1">\n\t<castshadow/>\n\t<group>\n\t\t<variant file="biped/rider/%s.xml" frequency="1" name="Base">\n'
		'\t\t\t<mesh>%s.dae</mesh>\n\t\t\t<textures>\n\t\t\t\t<texture file="%s.png" name="baseTex"/>\n\t\t\t</textures>\n'
		'\t\t</variant>\n\t</group>\n\t<material>player_trans.xml</material>\n</actor>\n') % (note, style, mesh, tex or mesh)


ACTOR_TEXT = {
	"units/imperial/ratling.xml": LU._biped("ig_ratling_t", "assault_rifle", [("tripo_ratling_sniper_rifle", "weapon_R")],
		"Ratling: o fuzil de precisão steampunk", True, skel="skeletal/imperial/"),
	"units/imperial/scion.xml": LU._biped("ig_scion_t", "assault_rifle", [("tripo_imperial_lasgun", "weapon_R")],
		"Scion do Militarum Tempestus: o fuzil infernal", True, skel="skeletal/imperial/"),
	"units/tau/riptide.xml": LU._creature("tau_riptide", "Riptide XV104: canhão de íons pesado e escudo", walk_speed=8, run_speed=11,
		melee=False, shoot="shoot", death_fx="particle/destruction_smoke_small.xml", skel="skeletal/tau/"),
	"units/tau/tiger_shark.xml": LU._creature("tau_tiger_shark", "Tiger Shark: bombardeiro pesado dos T'au", walk_speed=20, run_speed=26,
		melee=False, shoot="attack", death_fx="particle/destruction_smoke_small.xml", skel="skeletal/tau/"),
	"units/orks/stompa.xml": LU._creature("ork_stompa", "Stompa: o gigante de sucata dos Orks, supa-gatler e garra", walk_speed=6, run_speed=8,
		melee=True, shoot="shoot", death_fx="particle/destruction_smoke_small.xml", skel="skeletal/orks/").replace(
		'file="creature/ork_stompa/attack.dae" name="attack_melee"', 'file="creature/ork_stompa/melee.dae" name="attack_melee"'),
	"units/imperial/baneblade.xml": LU._creature("ig_baneblade", "Baneblade: o tanque superpesado da Guarda", walk_speed=5, run_speed=7,
		melee=False, shoot="attack", death_fx="particle/destruction_smoke_small.xml", skel="skeletal/imperial/"),
	"units/necron/doomsday_ark.xml": LU._creature("nc_doomsday_ark", "Doomsday Ark: o canhão do juízo final dos Necrons", walk_speed=7, run_speed=9,
		melee=False, shoot="attack", death_fx="particle/destruction_smoke_small.xml", skel="skeletal/necron/"),
	"units/necron/annihilation_barge.xml": LU._creature("nc_annihilation_barge", "Annihilation Barge: destruidor tesla", walk_speed=10, run_speed=13,
		melee=False, shoot="attack", death_fx="particle/destruction_smoke_small.xml", skel="skeletal/necron/"),
	"units/marines/bike.xml": _ridden(LU._creature("sm_bike", "Moto dos Space Marines: bolters gêmeos", walk_speed=12, run_speed=16,
		melee=False, shoot="attack", death_fx="particle/destruction_smoke_small.xml", skel="skeletal/marines/"), "units/marines/bike_rider.xml"),
	"units/marines/bike_rider.xml": _rider("Fuzileiro na moto", "skeletal/marines/marines_marine_t", "bike"),
	"units/eldar/jetbike.xml": _ridden(LU._creature("el_jetbike", "Jetbike dos Eldar: catapulta shuriken gêmea", walk_speed=10, run_speed=14,
		melee=False, shoot="shoot", death_fx="particle/destruction_smoke_small.xml", skel="skeletal/eldar/"), "units/eldar/jetbike_rider.xml"),
	"units/eldar/jetbike_rider.xml": _rider("Guardião na jetbike", "skeletal/eldar/eldar_aspect_warrior", "jetbike",
		tex="skeletal/w40k/eldar_guardian"),
	"units/orks/deff_dread.xml": LU._creature("ork_deff_dread", "Deff Dread: o andador de sucata dos Orks", walk_speed=8, run_speed=11,
		melee=True, shoot="shoot", death_fx="particle/destruction_smoke_small.xml", skel="skeletal/orks/"),
	# Super unidades de 2026-12-25 (relíquias: uma por vez, Nível 3).
	"units/dark_eldar/drazhar.xml": LU._biped("de_drazhar_t", "blade_1h", [("tripo_drazhar_blade_r", "weapon_R"), ("tripo_drazhar_blade_l", "weapon_L")],
		"Drazhar, Mestre das Lâminas: as duas lâminas demiklaive", skel="skeletal/dark_eldar/"),
	"units/chaos/daemon_princess.xml": LU._biped("ec_daemon_princess_t", "blade_1h", [("tripo_daemon_ecstasy_blade", "weapon_R"),
		("tripo_daemon_whip", "weapon_L")], "Princesa-Demônio de Slaanesh: lâmina do êxtase e chicote", skel="skeletal/chaos/"),
	"units/chaos/nurgle_prince.xml": LU._biped("dg_daemon_prince_t", "axe_1h", [("tripo_daemon_plague_cleaver", "weapon_R")],
		"Príncipe-Demônio de Nurgle: o cutelo da peste", skel="skeletal/chaos/"),
	"units/chaos/lord_of_change.xml": LU._biped("ts_lord_of_change_t", "psyker", [("tripo_daemon_tzeentch_staff", "weapon_R")],
		"Senhor da Mudança: o cajado de Tzeentch", skel="skeletal/chaos/"),
	"units/sororitas/paragon.xml": LU._creature("sor_paragon", "Paragon Warsuit: o traje de guerra da Ordem", walk_speed=6, run_speed=8,
		melee=True, shoot="shoot", death_fx="particle/destruction_smoke_small.xml", skel="skeletal/sororitas/").replace(
		'file="creature/sor_paragon/attack.dae" name="attack_melee"', 'file="creature/sor_paragon/melee.dae" name="attack_melee"'),
	"units/tau/taunar.xml": LU._creature("tau_taunar", "Ta'unar Supremacy: o traje supremo dos T'au", walk_speed=5, run_speed=7,
		melee=False, shoot="shoot", death_fx="particle/destruction_smoke_small.xml", skel="skeletal/tau/"),
	"units/necron/seraptek.xml": LU._creature("nc_seraptek", "Seraptek Heavy Construct: a aranha de guerra dos Necrons", walk_speed=6, run_speed=8,
		melee=True, shoot="shoot", death_fx="particle/destruction_smoke_small.xml", skel="skeletal/necron/").replace(
		'file="creature/nc_seraptek/attack.dae" name="attack_melee"', 'file="creature/nc_seraptek/melee.dae" name="attack_melee"').replace(
		'\t\t\t<props>\n\t\t\t\t<prop actor="particle/muzzleflash_1.xml" attachpoint="root"/>\n\t\t\t</props>\n', ""),  # o brilho da boca vem com o feixe
	"units/tyranids/hierophant.xml": LU._creature("ty_hierophant", "Hierofante: o bio-titã Tyranid", walk_speed=5, run_speed=7,
		melee=True, shoot="shoot", skel="skeletal/tyranids/").replace(
		'file="creature/ty_hierophant/attack.dae" name="attack_melee"', 'file="creature/ty_hierophant/melee.dae" name="attack_melee"'),
	"units/mechanicus/ordinatus.xml": LU._creature("am_ordinatus", "Ordinatus: o canhão sagrado da forja", walk_speed=4, run_speed=6,
		melee=False, shoot="attack", death_fx="particle/destruction_smoke_small.xml", skel="skeletal/mechanicus/"),
}
FOOTPRINT = {"tau:riptide": (8.0, 6.5, 10.0), "tau:tiger_shark": (12.0, 10.0, 14.0),
	"orks:stompa": (11.0, 9.0, 13.0), "imperial:baneblade": (10.0, 15.0, 6.5), "necron:doomsday_ark": (7.0, 17.0, 9.0), "necron:monolith": (20.0, 16.0, 18.0),
	"necron:annihilation_barge": (8.0, 9.0, 6.0), "marines:bike": (2.5, 8.0, 3.5), "eldar:jetbike": (2.5, 7.0, 3.5),
	"orks:deff_dread": (6.0, 4.0, 7.5),
	"daemon_princess": (5.0, 4.0, 11.6), "nurgle_prince": (7.0, 6.0, 13.7), "lord_of_change": (8.0, 5.0, 14.5),
	"sororitas:paragon": (7.0, 4.0, 8.5), "tau:taunar": (12.0, 7.0, 16.0), "necron:seraptek": (11.0, 9.0, 12.0),
	"tyranids:hierophant": (18.0, 17.0, 18.0), "mechanicus:ordinatus": (10.0, 15.0, 11.0),
	"astraeus": (12.5, 19.0, 7.0)}

# Feras: (malha, nome, nome científico, postura, vida, armadura (Hack, Pierce,
# Crush), velocidade, ataque, xp, nota do actor, vida -> barra)
FAUNA = {
	"enslaver": dict(mesh="fauna_enslaver", name="Enslaver", specific="Parasita psíquico da Disformidade", stance="violent", hp=4500,
		armor=(14, 16, 10), speed=7.0, xp=400, height=8.5, walk=7, run=10, note="Enslaver: o parasita psíquico flutuante",
		ranged=dict(name="Dominação psíquica", rng=45, repeat=2200, dmg={"Fire": 90, "Crush": 40}, splash=(6, {"Fire": 40})),
		melee=dict(name="Tentáculos", repeat=1600, dmg={"Hack": 70, "Crush": 30})),
	"psychneuein": dict(mesh="fauna_psychneuein", name="Psychneuein", specific="Inseto psíquico de Prolatia", stance="violent", hp=2600,
		armor=(10, 12, 8), speed=12.0, xp=250, height=7.5, walk=12, run=16, note="Psychneuein: o inseto psíquico que voa",
		ranged=dict(name="Grito psíquico", rng=35, repeat=1800, dmg={"Fire": 60, "Pierce": 20}, splash=(4, {"Fire": 25})),
		melee=dict(name="Ferrão e garras", repeat=1200, dmg={"Hack": 55, "Pierce": 30})),
	"grox": dict(mesh="fauna_grox", name="Grox", specific="Gado-lagarto das colônias imperiais", stance="defensive", hp=900,
		armor=(6, 4, 4), speed=6.0, xp=40, height=4.5, walk=6, run=12, note="Grox: o gado-lagarto pesado",
		melee=dict(name="Chifrada", repeat=2000, dmg={"Crush": 40, "Hack": 15})),
	"barking_toad": dict(mesh="fauna_barking_toad", name="Sapo-latidor", specific="Sapo gigante dos mundos-pântano", stance="passive", hp=180,
		armor=(2, 2, 2), speed=7.0, xp=10, height=2.6, walk=8, run=14, note="Sapo-latidor: o sapo gigante",
		melee=dict(name="Mordida", repeat=1500, dmg={"Hack": 8})),
}


def _dmg(d, indent):
	return "".join("%s<%s>%s</%s>\n" % (indent, k, v, k) for k, v in d.items())


def fauna_template(key, f):
	out = ('<?xml version="1.0" encoding="utf-8"?>\n<!-- Fera dos mapas do 40K (tools/dow/kit_units.py FAUNA; malha de\n'
		'     tools/fps/rig/rig_creature.py %s). -->\n<Entity parent="template_unit_fauna_wild_%s">\n  <Attack>\n') % (f["mesh"], f["stance"])
	m = f["melee"]
	out += ("    <Melee>\n      <AttackName>%s</AttackName>\n      <Damage>\n%s      </Damage>\n      <MaxRange>%s</MaxRange>\n"
		"      <PrepareTime>%d</PrepareTime>\n      <RepeatTime>%d</RepeatTime>\n    </Melee>\n") % (
		m["name"], _dmg(m["dmg"], "        "), max(3.0, f["height"] * 0.6), m["repeat"] // 2, m["repeat"])
	r = f.get("ranged")
	if r:
		out += ("    <Ranged>\n      <AttackName>%s</AttackName>\n      <Damage>\n%s      </Damage>\n      <MaxRange>%d</MaxRange>\n"
			"      <MinRange>0</MinRange>\n      <PrepareTime>%d</PrepareTime>\n      <RepeatTime>%d</RepeatTime>\n      <Projectile>\n"
			"        <ActorName>props/units/weapons/ammo/pulse_bolt_heavy.xml</ActorName>\n"
			"        <ImpactActorName>props/units/weapons/ammo/pulse_impact.xml</ImpactActorName>\n"
			"        <ImpactAnimationLifetime>0.6</ImpactAnimationLifetime>\n        <Speed>120</Speed>\n        <Spread>1.5</Spread>\n"
			"        <Gravity>9.81</Gravity>\n        <FriendlyFire>false</FriendlyFire>\n        <LaunchPoint y=\"%.1f\"/>\n      </Projectile>\n"
			"      <Splash>\n        <Shape>Circular</Shape>\n        <Range>%d</Range>\n        <FriendlyFire>false</FriendlyFire>\n"
			"        <Damage>\n%s        </Damage>\n      </Splash>\n    </Ranged>\n") % (
			r["name"], _dmg(r["dmg"], "        "), r["rng"], r["repeat"] // 2, r["repeat"], f["height"] * 0.7, r["splash"][0],
			_dmg(r["splash"][1], "          "))
	out += "  </Attack>\n"
	big = max(3.0, f["height"])
	out += ('  <Footprint replace="">\n    <Square width="%.1f" depth="%.1f"/>\n    <Height>%.1f</Height>\n  </Footprint>\n'
		'  <Health>\n    <Max>%d</Max>\n  </Health>\n  <Identity>\n    <GenericName>%s</GenericName>\n    <SpecificName>%s</SpecificName>\n'
		'    <Icon>units/gaia/%s.png</Icon>\n  </Identity>\n  <Loot>\n    <xp>%d</xp>\n  </Loot>\n'
		'  <Resistance>\n    <Entity>\n      <Damage>\n        <Hack>%d</Hack>\n        <Pierce>%d</Pierce>\n        <Crush>%d</Crush>\n'
		'      </Damage>\n    </Entity>\n  </Resistance>\n  <StatusBars>\n    <HeightOffset>%.1f</HeightOffset>\n  </StatusBars>\n'
		'  <UnitMotion>\n    <PassabilityClass>%s</PassabilityClass>\n    <WalkSpeed>%.1f</WalkSpeed>\n  </UnitMotion>\n'
		'  <Vision>\n    <Range>%d</Range>\n  </Vision>\n  <VisualActor>\n    <Actor>fauna/w40k/%s.xml</Actor>\n  </VisualActor>\n</Entity>\n') % (
		big * 0.6, big * 0.8, big, f["hp"], f["name"], f["specific"], f["mesh"], f["xp"], f["armor"][0], f["armor"][1], f["armor"][2], f["height"] + 1.5,
		"large" if f["height"] > 4 else "default", f["speed"], 70 if f.get("ranged") else 50, key)
	return out


def apply(FACTIONS):
	U, R, M, S, V = H.U, H.R, H.M, H.S, H.V
	ig = FACTIONS["imperial"]
	# A Armadura Pesada (andador-meca) fica só com Vraks (já derivada da Guarda).
	ig["units"].pop("heavy_knight", None)
	ig["vehicles"].pop("heavy_knight", None)
	ig["tooltips"]["arsenal"] = ig["tooltips"]["arsenal"].replace("o Leman Russ, a Armadura Pesada e o Cavaleiro", "o Leman Russ e o Cavaleiro")
	ig["units"]["ratling"] = U("Ratling", "units/imperial/ratling.xml", "units/imperial/ig_ratling_t.png", 110, H.A_GUARD, 10.0,
		R("Fuzil de precisão", 110, 3000, ammo="las", snd="lasgun", prep=600, Pierce=45), M("Faca", 900, Hack=6), vision=120,
		desc="Meio-homem de Bakhtor: frágil, mas o melhor atirador da Guarda. Acerta os heróis e os líderes de esquadra de muito longe.")
	ig["squads"]["squad_ratlings"] = S("Atiradores Ratlings", "Atiradores de elite com fuzis de precisão: muito alcance, pouca vida. Cresce até cinco.",
		[("ratling", 5)], 3, (220, 60), (40, 12), tier=2, profile="skirmisher", time=30)
	ig["tooltips"]["barracks"] = ig["tooltips"]["barracks"].rstrip(".") + "; no Nível 2, também os Atiradores Ratlings e a Inquisitora."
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
	# Ataques do Nível 3 da Guarda (2026-12-24; só a Guarda: as Sororitas, os
	# Mecânicos e Vraks já copiaram os poderes dela em factions.py). Baterias de
	# saturação no Controle Tático; o lançador Death Strike no Comando Padrão
	# Marte: o Alto Comando autoriza, o míssil sobe do prédio e leva meio minuto
	# até o alvo (todos veem a contagem e a defesa aérea pode abatê-lo). Duas
	# ogivas, cada uma com a sua recarga.
	ig["powers"]["armory"].append(("special_2", 200, "special/dow/powers/imperial_saturation", "Baterias de Saturação",
		"Nível 3. As baterias de foguetes Manticore e Praetor e os morteiros pesados Stormshard cobrem uma área larga com setenta disparos ao longo de vinte segundos: suprimem e desgastam esquadras e bases inteiras. Fere também quem for seu.",
		None, "orbital_saturation", "saturation", 0, 0, "phase_city"))
	ig["powers"]["arsenal"] += [
		("icbm", 480, "special/dow/powers/imperial_death_strike", "Death Strike: plasma",
		"Nível 3. Com a autorização do Alto Comando, o lançador Death Strike dispara um míssil de longo alcance com ogiva de plasma: depois de uma longa contagem, uma explosão enorme incinera tudo num raio de 30 metros, inclusive os seus. A defesa aérea inimiga pode abatê-lo. Recarga longa.",
		None, None, "death_strike", 0, 0, "phase_city"),
		("special_3", 600, "special/dow/powers/imperial_death_strike_vortex", "Death Strike: vórtice",
		"Nível 3. A ogiva mais temida do Imperium: o míssil abre um vórtice na realidade que apaga tudo num raio de 16 metros, até veículos superpesados e prédios. Contagem longa; a defesa aérea inimiga pode abatê-lo. Recarga muito longa.",
		None, "icbm", "death_strike_vortex", 0, 0, "phase_city")]
	ig["tooltips"]["arsenal"] = ig["tooltips"]["arsenal"].replace(" e o Bombardeio do Marauder.",
		", o Bombardeio do Marauder e o lançador Death Strike (ogivas de plasma e de vórtice).")
	# Super unidades (2026-12-24). Relíquias: uma por vez (categoria Relic).
	orks = FACTIONS["orks"]
	orks["units"]["stompa"] = U("Stompa", "units/orks/stompa.xml", "units/orks/ork_stompa.png", 8000, H.A_HEAVY, 6.0,
		R("Supa-gatler", 80, 260, ammo="heavy", snd="rifle", splash=(3, {"Pierce": 8}), Pierce=20, Crush=6),
		M("Garra de demolição", 2000, rng=8, splash=(5, {"Crush": 45}), vs=("Vehicle Structure", 2.0), Crush=95), kind="walker",
		desc="Um deus-ídolo de sucata construído pelos Meks à imagem de Gork (ou Mork): a supa-gatler varre esquadras inteiras e a garra derruba muralhas e tanques.")
	orks["relic"]["stompa"] = V("stompa", (950, 650), at="stable", tier=3, pop=12, time=90)
	orks["tooltips"]["stable"] = orks["tooltips"].get("stable", "Oficina do Mek: veículos dos Orks.").rstrip(".") + "; no Nível 3, a relíquia Stompa."
	ig["units"]["baneblade"] = U("Baneblade", "units/imperial/baneblade.xml", "units/imperial/ig_baneblade.png", 8500, H.A_HEAVY, 5.5,
		R("Canhão Baneblade", 110, 3500, ammo="cannon", snd="cannon", splash=(8, {"Crush": 60}), vs=H.AT, minr=10, Pierce=60, Crush=140),
		kind="vehicle", vision=110,
		desc="O tanque superpesado do Imperium: o canhão Baneblade arrasa bases e blindados de longe, os canhões laterais e as torretas atiram sozinhos em quem chega perto e a blindagem aguenta quase tudo. Uma relíquia por vez (ou o Cavaleiro).")
	# Sub-armas: os canhões dos cantos dianteiros e as torretas ao lado da
	# torre; atiram sozinhos junto com o canhão principal.
	ammo = "props/units/weapons/ammo/"
	side_weapons = []
	for side, tag in ((1, "Left"), (-1, "Right")):
		side_weapons.append({"name": "Sponson" + tag, "Range": 60, "Interval": 1800, "Direction": side * 40, "Arc": 65,
			"Muzzle": "%s,2.3,5.8" % (side * 5.3), "Damage": {"Pierce": 40, "Crush": 30}, "Radius": 3,
			"Projectile": ammo + "tracer_heavy.xml", "ProjectileSpeed": 150, "ImpactActor": ammo + "cannon_impact.xml",
			"Sound": "attack/weapon/cannon_heavy.xml"})
		side_weapons.append({"name": "Turret" + tag, "Range": 55, "Interval": 500, "Direction": side * 45, "Arc": 100,
			"Muzzle": "%s,4.7,2.2" % (side * 3.2), "Damage": {"Pierce": 12}, "Radius": 1.2,
			"Projectile": ammo + "tracer_rifle.xml", "ProjectileSpeed": 140, "ImpactActor": ammo + "bullet_impact.xml",
			"Sound": "attack/weapon/machine_gun.xml"})
	ig["units"]["baneblade"]["side_weapons"] = side_weapons
	ig["relic"]["baneblade"] = V("baneblade", (900, 650), at="arsenal", tier=3, pop=12, time=95)
	nc = FACTIONS["necron"]
	nc["units"]["doomsday_ark"] = U("Doomsday Ark", "units/necron/doomsday_ark.xml", "units/necron/nc_doomsday_ark.png", 5200, H.A_TANK, 7.0,
		R("Canhão do Juízo Final", 130, 4000, ammo="gauss_heavy", snd="gauss", splash=(8, {"Fire": 60}), vs=H.AT, minr=12, Pierce=70, Fire=90),
		kind="hover", regen=2.0, vision=120,
		desc="A barca de guerra com o Canhão do Juízo Final ao longo de todo o casco: o maior alcance dos Necrons, um disparo que apaga esquadras e veículos.")
	# Monólito novo (2026-12-31, monolito.glb): a arma suprema móvel.
	import monolith_fx
	nc["units"]["monolith"] = U("Monólito", "units/necron/monolith.xml", "units/necron/nc_monolith.png", 7500, H.A_TANK, 4.5,
		R("Raio mortal", 100, 2800, ammo="gauss_heavy", snd="heat_ray", splash=(6, {"Fire": 35}), vs=H.AT, Pierce=100, Fire=60),
		kind="hover", regen=3.0, vision=110,
		desc="A arma suprema dos Necrons: uma fortaleza flutuante com quatro canhões de raio térmico, um em cada lado. Cada canhão atira sozinho, mas só em quem estiver até 30 graus do centro do seu lado; o cristal do topo dispara o raio mortal. Todos os feixes deixam o chão em chamas. Uma relíquia por vez.")
	nc["units"]["monolith"].update(side_weapons=monolith_fx.cannons(), launch=15, beam=heat_ray.beam_xml(monolith_fx.CRYSTAL))
	nc["relic"]["monolith"] = V("monolith", (1100, 850), at="fortress", tier=3, pop=12, time=110)
	nc["relic"]["doomsday_ark"] = V("doomsday_ark", (950, 750), at="fortress", tier=3, pop=12, time=95)
	nc["units"]["annihilation_barge"] = U("Annihilation Barge", "units/necron/annihilation_barge.xml", "units/necron/nc_annihilation_barge.png",
		1900, H.A_TANK, 10.0, R("Destruidor tesla", 70, 900, ammo="gauss", snd="gauss", splash=(4, {"Fire": 12}), Pierce=18, Fire=18),
		kind="hover", regen=1.5,
		desc="Barca antigravitacional com o destruidor tesla: os raios saltam de um alvo para os vizinhos e derretem a infantaria.")
	ig["tooltips"]["arsenal"] = ig["tooltips"]["arsenal"].replace("e o Cavaleiro Imperial (Nível 3)",
		"e a relíquia do Nível 3: o Cavaleiro Imperial ou o tanque superpesado Baneblade")
	nc["tooltips"]["stable"] = nc["tooltips"]["stable"].replace("e a Aranha Canóptica.", ", a Aranha Canóptica e a Annihilation Barge.")
	nc["tooltips"]["fortress"] = nc["tooltips"]["fortress"].replace("ou o Dragão do Vácuo, fragmento de um C'tan.",
		"o Dragão do Vácuo, fragmento de um C'tan, ou a Doomsday Ark, com o Canhão do Juízo Final.")
	nc["vehicles"]["annihilation_barge"] = V("annihilation_barge", (320, 220), tier=2, pop=5, time=40)
	# Lote de 2026-12-25. Moto: os capítulos e Badab já copiaram os Space
	# Marines (derive), então ela entra em todos.
	import badab as BADAB
	import chapters as CH
	for civ, f in FACTIONS.items():
		if civ == "marines" or f.get("parent") == "marines":
			model = "units/marines/bike.xml"
			model = CH.chapter_model(f["chapter"], model) if civ.startswith("marines_") else BADAB.astral_model(model) if civ == "badab" else model
			f["units"]["bike"] = U("Moto de Assalto", model, "units/marines/sm_bike.png", 750, (10, 12, 6), 17.0,
				R("Bolters gêmeos", 60, 450, ammo="bolt", snd="bolt", Pierce=14, Crush=3), kind="vehicle",
				desc="A moto de batalha dos Astartes: rápida, blindada e com bolters gêmeos; caça a infantaria e chega antes de todos.")
			f["vehicles"]["bike"] = V("bike", (160, 50), tier=1, pop=2, time=22)
	el = FACTIONS["eldar"]
	el["units"]["jetbike"] = U("Jetbike", "units/eldar/jetbike.xml", "units/eldar/el_jetbike.png", 480, (6, 8, 4), 22.0,
		R("Catapultas shuriken gêmeas", 45, 300, ammo="pulse", snd="pulse", Pierce=9), kind="hover",
		desc="Moto antigravitacional dos Ventos Guardiões: a mais rápida do campo, ataca e some antes da resposta.")
	el["vehicles"]["jetbike"] = V("jetbike", (130, 50), tier=1, pop=2, time=20)
	el["tooltips"]["stable"] = el["tooltips"]["stable"].replace("a plataforma de lança brilhante, o Falcon", "a Jetbike, a plataforma de lança brilhante, o Falcon")
	orks["units"]["deff_dread"] = U("Deff Dread", "units/orks/deff_dread.xml", "units/orks/ork_deff_dread.png", 1800, (14, 16, 8), 8.5,
		R("Big shootas", 55, 350, ammo="heavy", snd="bolt", Pierce=9, Crush=2), M("Garras do Dread", 1500, rng=6, vs=H.AT, splash=(3, {"Crush": 15}),
		Hack=40, Crush=35), kind="walker",
		desc="Um Ork enlatado numa carcaça de sucata com garras enormes e big shootas: entra na linha inimiga e abre tanques no braço.")
	orks["vehicles"]["deff_dread"] = V("deff_dread", (320, 180), tier=2, pop=5, time=40)
	orks["tooltips"]["stable"] = orks["tooltips"]["stable"].replace("veículos dos Orks;", "veículos dos Orks; no Nível 2, o Deff Dread;")
	tau["tooltips"]["stable"] = tau["tooltips"]["stable"].replace("o Hammerhead e o Drone Harbinger (Nível 3)",
		"o Hammerhead, o Drone Harbinger, o Riptide XV104 e o Tiger Shark (Nível 3)")
	super_units(FACTIONS)
	astraeus(FACTIONS)


def _tip(f, building, text, sep="; "):
	f["tooltips"][building] = f["tooltips"].get(building, "").rstrip(".") + (sep if f["tooltips"].get(building) else "") + text


def super_units(FACTIONS):
	"""Super unidades de 2026-12-25 (GLBs do usuário): relíquias, uma por vez
	(categoria Relic, ao lado das que a facção já tem), no Nível 3."""
	U, R, M, V = H.U, H.R, H.M, H.V
	HUGE = (26, 28, 12)
	de = FACTIONS["dark_eldar"]
	de["units"]["drazhar"] = U("Drazhar", "units/dark_eldar/drazhar.xml", "units/dark_eldar/de_drazhar_t.png", 5200, (20, 22, 10), 14.0, None,
		M("Lâminas demiklaive", 700, rng=5, splash=(3, {"Hack": 40}), vs=H.AT, Hack=120, Pierce=30), kind="infantry", regen=3.0,
		desc="Herói supremo: o Mestre das Lâminas, o maior dos Íncubos. Rápido e letal, corta esquadras e heróis com as duas demiklaives. Uma relíquia por vez.")
	de["relic"]["drazhar"] = V("drazhar", (850, 600), at="arsenal", tier=3, pop=10, time=80)
	_tip(de, "arsenal", "no Nível 3, chama Drazhar, o Mestre das Lâminas (relíquia).")
	# Demônios maiores do Caos: a Legião Negra e os Portadores da Palavra
	# invocam os três; cada Legião o do seu deus (o Devorador de Sangue fica).
	daemons = dict(
		daemon_princess=(U("Princesa-Demônio de Slaanesh", "units/chaos/daemon_princess.xml", "units/chaos/ec_daemon_princess_t.png", 5600,
			(20, 22, 10), 13.0, None, M("Lâmina do êxtase e chicote", 800, rng=7, splash=(4, {"Hack": 30}), vs=H.AT, Hack=95, Pierce=35),
			kind="walker", regen=2.0, desc="Demônio maior de Slaanesh: veloz e graciosa, a lâmina do êxtase e o chicote alcançam longe. Uma relíquia por vez."),
			V("daemon_princess", (900, 650), at="fortress", tier=3, pop=12, time=90)),
		nurgle_prince=(U("Príncipe-Demônio de Nurgle", "units/chaos/nurgle_prince.xml", "units/chaos/dg_daemon_prince_t.png", 8000, (26, 26, 12),
			8.0, None, M("Cutelo da peste", 1600, rng=7, splash=(6, {"Hack": 40, "Poison": 20}), vs=H.AT, Hack=110, Poison=50), kind="walker",
			regen=6.0, desc="Demônio maior de Nurgle: lento e quase indestrutível, regenera as feridas e o cutelo espalha a peste em volta. Uma relíquia por vez."),
			V("nurgle_prince", (900, 650), at="fortress", tier=3, pop=12, time=90)),
		lord_of_change=(U("Senhor da Mudança", "units/chaos/lord_of_change.xml", "units/chaos/ts_lord_of_change_t.png", 5000, (18, 20, 14), 11.0,
			R("Fogo da Mudança", 70, 2200, ammo="dragon", snd="flame", splash=(7, {"Fire": 45}), vs=("Structure", 1.5), Fire=110, Crush=30),
			M("Cajado de Tzeentch", 1500, rng=7, Crush=70, Fire=30), kind="walker", regen=2.0,
			desc="Demônio maior de Tzeentch: o feiticeiro alado lança o fogo da mudança de longe e queima esquadras inteiras. Uma relíquia por vez."),
			V("lord_of_change", (950, 700), at="fortress", tier=3, pop=12, time=90)))
	who = dict(chaos=("daemon_princess", "nurgle_prince", "lord_of_change"), chaos_word_bearers=("daemon_princess", "nurgle_prince", "lord_of_change"),
		chaos_emperors_children=("daemon_princess",), chaos_death_guard=("nurgle_prince",), chaos_thousand_sons=("lord_of_change",))
	names = dict(daemon_princess="a Princesa-Demônio de Slaanesh", nurgle_prince="o Príncipe-Demônio de Nurgle", lord_of_change="o Senhor da Mudança")
	for civ, keys in who.items():
		f = FACTIONS.get(civ)
		if not f:
			continue
		for k in keys:
			u, v = daemons[k]
			f["units"][k] = copy.deepcopy(u)
			f["relic"][k] = dict(v)
		f["tooltips"]["fortress"] = f["tooltips"].get("fortress", "").rstrip(".") + (", " if len(keys) > 1 else " ou ") + \
			(", ".join(names[k] for k in keys[:-1]) + " ou " + names[keys[-1]] if len(keys) > 1 else names[keys[0]]) + "."
	sor = FACTIONS["sororitas"]
	sor["units"]["paragon"] = U("Paragon Warsuit", "units/sororitas/paragon.xml", "units/sororitas/sor_paragon.png", 7500, HUGE, 7.0,
		R("Multi-meltas e bólter pesado", 70, 900, ammo="las_heavy", snd="multilaser", splash=(3, {"Fire": 20}), vs=H.AT, Fire=60, Pierce=30),
		M("Lâmina sagrada", 1500, rng=6, vs=H.AT, Hack=90, Crush=40), kind="walker",
		desc="O traje de guerra dos campeões da Ordem: blindagem de Cavaleiro, multi-meltas nos dois braços que derretem tanques e a lâmina sagrada. Uma relíquia por vez.")
	sor["relic"]["paragon"] = V("paragon", (900, 650), at="fortress", tier=3, pop=12, time=90)
	_tip(sor, "fortress", "ou o Paragon Warsuit.", " ")
	tau = FACTIONS["tau"]
	tau["units"]["taunar"] = U("Ta'unar Supremacy", "units/tau/taunar.xml", "units/tau/tau_taunar.png", 9000, HUGE, 5.5,
		R("Canhões de íons pesados e mísseis", 120, 2600, ammo="pulse_heavy", snd="rail", splash=(7, {"Pierce": 40, "Fire": 20}), vs=H.AT,
			minr=8, Pierce=90, Fire=40), kind="walker", vision=130,
		desc="O maior traje de batalha dos T'au, do tamanho de um titã: canhões de íons nos braços e as casamatas de mísseis arrasam exércitos de longe. Uma relíquia por vez.")
	tau["relic"]["taunar"] = V("taunar", (1000, 750), at="fortress", tier=3, pop=12, time=100)
	_tip(tau, "fortress", "ou o Ta'unar Supremacy.", " ")
	nc = FACTIONS["necron"]
	nc["units"]["seraptek"] = U("Seraptek Heavy Construct", "units/necron/seraptek.xml", "units/necron/nc_seraptek.png", 8500, HUGE, 6.5,
		R("Lança de singularidade", 100, 2800, ammo="gauss_heavy", snd="heat_ray", splash=(6, {"Fire": 45}), vs=H.AT, Pierce=100, Fire=70),
		M("Lâminas dos arcos", 1600, rng=8, splash=(5, {"Hack": 40}), Hack=90, Crush=50), kind="walker", regen=3.0,
		desc="O constructo de guerra dos C'tan: anda sobre quatro patas, a lança de singularidade é um feixe de luz contínuo que derrete blindados e deixa o chão em chamas, e os arcos cortam o que chegar perto. Uma relíquia por vez.")
	nc["units"]["seraptek"]["beam"] = heat_ray.beam_xml((0.0, 6.9, 2.1))  # o olho verde do corpo
	nc["relic"]["seraptek"] = V("seraptek", (1000, 800), at="fortress", tier=3, pop=12, time=100)
	nc["tooltips"]["fortress"] = nc["tooltips"]["fortress"].replace(", ou a Doomsday Ark", ", a Doomsday Ark")
	_tip(nc, "fortress", "ou o Seraptek Heavy Construct, a aranha de guerra.", ", ")
	ty = FACTIONS["tyranids"]
	ty["units"]["hierophant"] = U("Hierofante", "units/tyranids/hierophant.xml", "units/tyranids/ty_hierophant.png", 11000, (24, 24, 12), 6.0,
		R("Bio-canhões", 90, 2000, ammo="dragon", snd="splinter", splash=(6, {"Pierce": 35, "Poison": 20}), vs=H.AT, Pierce=70, Poison=40),
		M("Patas de foice", 1800, rng=9, splash=(7, {"Hack": 50}), vs=("Vehicle Structure", 2.0), Hack=120, Crush=60), kind="walker", regen=8.0,
		desc="Bio-titã da Frota-Colmeia: as patas de foice esmagam tanques e muralhas e os bio-canhões cospem ácido nas esquadras. Regenera. Uma relíquia por vez.")
	ty["relic"]["hierophant"] = V("hierophant", (1000, 800), at="fortress", tier=3, pop=12, time=100)
	_tip(ty, "fortress", "e o bio-titã Hierofante.", " ")
	mc = FACTIONS["mechanicus"]
	mc["units"]["ordinatus"] = U("Ordinatus", "units/mechanicus/ordinatus.xml", "units/mechanicus/am_ordinatus.png", 9000, (30, 30, 14), 4.5,
		R("Canhão Ordinatus", 140, 5000, ammo="cannon", snd="cannon", splash=(10, {"Crush": 80}), vs=H.AT, minr=14, Pierce=80, Crush=180),
		kind="vehicle", vision=140,
		desc="A arma sagrada da forja: o canhão gigante sobre esteiras atira mais longe do que qualquer outra coisa no campo e arrasa bases e superpesados. Lento. Uma relíquia por vez.")
	mc["relic"]["ordinatus"] = V("ordinatus", (1000, 750), at="fortress", tier=3, pop=12, time=100)
	_tip(mc, "fortress", "ou o Ordinatus.", " ")


def astraeus(FACTIONS):
	"""Astraeus (2027-01-01): a arma suprema de todos os capítulos dos Space
	Marines e de Badab, cada um com a sua cor."""
	import astraeus_fx as A
	import badab as BADAB
	import chapters as CH
	U, R, V = H.U, H.R, H.V
	for civ, f in FACTIONS.items():
		if civ != "marines" and f.get("parent") != "marines":
			continue
		model = CH.chapter_model(f["chapter"], A.MODEL) if civ.startswith("marines_") else BADAB.astral_model(A.MODEL) if civ == "badab" else A.MODEL
		f["units"]["astraeus"] = U("Astraeus", model, "units/marines/sm_astraeus.png", 9500, (28, 30, 14), 6.0,
			R("Canhões macroaceleradores gêmeos", 120, 2800, ammo="cannon", snd="cannon", splash=(7, {"Crush": 50}), vs=H.AT, minr=10, Pierce=90, Crush=130),
			kind="vehicle", vision=120,
			desc="A arma suprema dos Astartes: o tanque superpesado Astraeus. A torre gira e atira em qualquer direção, mesmo em movimento: os canhões macroaceleradores gêmeos arrasam bases e blindados de longe. Os canhões laser dos flancos e o bólter pesado do casco atiram sozinhos em quem chega perto. Uma relíquia por vez.")
		f["units"]["astraeus"].update(side_weapons=A.side_weapons(), tank_turret=A.tank_turret())
		f["relic"]["astraeus"] = V("astraeus", (1000, 750), at="stable", tier=3, pop=12, time=100)
		f["tooltips"].setdefault("stable", "Treina veículos e andadores")
		_tip(f, "stable", "no Nível 3, o tanque superpesado Astraeus (relíquia).")


def assets(write):
	import astraeus_fx
	import monolith_fx
	write("art/actors/" + astraeus_fx.MODEL, astraeus_fx.actor())
	write("art/actors/" + astraeus_fx.turret_model(), astraeus_fx.turret_actor())
	write("art/actors/units/necron/monolith.xml", monolith_fx.actor())
	for path, text in ACTOR_TEXT.items():
		write("art/actors/" + path, text)
	for key, f in FAUNA.items():
		write("art/actors/fauna/w40k/%s.xml" % key, LU._creature(f["mesh"], f["note"], walk_speed=f["walk"], run_speed=f["run"], melee=True,
			shoot="attack" if f.get("ranged") else None, death_fx="particle/destruction_dust_small.xml", skel="skeletal/gaia/"))
		write("simulation/templates/gaia/w40k/fauna/%s.xml" % key, fauna_template(key, f))
