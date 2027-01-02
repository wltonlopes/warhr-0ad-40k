"""Unidades próprias das Legiões do Caos (modelos do lote de 2026-12-22).

As Legiões (tools/dow/legions.py) começam como cópias da Legião Negra; aqui
cada uma ganha as unidades dos atlas de referência do usuário, com os modelos
triverse.ai da raiz do mod (peças separadas por tools/models/legion_kits.py,
bípedes rigados por tools/fps/rig/rig_infantry.py, bestas e máquinas por
tools/fps/rig/rig_creature.py, retratos por tools/models/render_icons.py):

  Death Guard        Plague Marines no lugar dos fuzileiros, Poxwalkers no
                     lugar dos cultistas, Blightlords e Deathshroud (Nível 3),
                     Foetid Bloat-drone e Plagueburst Crawler.
  World Eaters       Berzerkers de Khorne novos, Jakhals no lugar dos
                     cultistas, Eightbound (Nível 3) e o herói Lord Invocatus
                     no Juggernaut no lugar do Feiticeiro (Khorne odeia bruxos).
  Word Bearers       Apóstolo Negro no lugar do Senhor, Possuídos novos,
                     Cultistas Malditos, Comunhão Negra (cura) e Gal Vorbak.
  Thousand Sons      Rubric Marines, Feiticeiro Exaltado, Mestre Infernal no
                     lugar do Senhor, autômatos Sekhetar, Scarab Occult e a
                     Mutalith Vortex Beast. Em 2026-12-30: Rubric novo,
                     Tzaangors (lâminas de tools/models/tzaangor_blade.py) e
                     Screamers (tools/fps/rig/creatures_tzeentch.py).

Saem as esquadras dos deuses rivais (RIVALS): Berserkers de Khorne da Death
Guard, dos Thousand Sons e dos Emperor's Children, Horrores de Tzeentch da Death
Guard, dos World Eaters e dos Emperor's Children.

  Emperor's Children Legionários no lugar dos fuzileiros, o Noise Marine com o
                     Blastmaster (modelo próprio), Infractors e Flawless Blades.

A Legião Negra é a civ "chaos" (a base): fica com as unidades de sempre.

Os actors ficam em art/actors/units/legions/<legião>/ (gravados por assets(),
chamado por legions.assets); as variantes biped/<estilo>/ viram as da malha
quando tools/animation/retarget_actors.py roda no fim do gen_dow.
"""
import os

# Construtores e armaduras de tools/dow/factions.py (setup(), chamado por ele).
H = None


def setup(module):
	global H
	H = module


MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SKEL = "skeletal/chaos/"
# Peças do mesmo kit com o mesmo atlas: uma textura só (a da primeira peça).
SHARED_TEXTURE = {"ts_exalted_sorcerer_t": "ts_rubric_t", "ts_scarab_occult_t": "ts_rubric_t", "dg_poxwalker_t": "dg_plague_marine_t",
	"wb_cultist_t": "wb_dark_apostle_t", "wb_dark_commune_t": "wb_dark_apostle_t", "ts_mutalith": "ts_infernal_master_t",
	"ts_sekhetar_t": "ts_infernal_master_t", "we_eightbound_t": "we_berzerker_t", "we_jakhal_t": "we_berzerker_t",
	"ec_tormentor_t": "ec_noise_marine_t", "ec_infractor_t": "ec_noise_marine_t", "ec_flawless_blade_t": "ec_noise_marine_t",
	"de_raven": "de_ravager"}
ACTORS = "units/legions/%s/%s.xml"
WEAPONS = "props/units/weapons/"


# ------------------------------------------------------------- actors
def _biped(mesh, style, props, note, melee_rifle=False, skel=SKEL, build="biped/build.xml"):
	"""Actor bípede no padrão dos actors do Caos (units/tripo/chaos/*):
	style = assault_rifle, axe_pistol, psyker ou brute."""
	relax, ready = ("assault_rifle/relax_1", "assault_rifle/ready_1") if style == "assault_rifle" else (style + "/relax", style + "/ready")
	props_xml = ""
	if props:
		props_xml = "\t\t\t<props>\n%s\t\t\t</props>\n" % "".join(
			'\t\t\t\t<prop actor="%s%s.xml" attachpoint="%s"/>\n' % (WEAPONS if "/" not in p else "", p, at) for p, at in props)
	extra = '\t\t<variant file="biped/attack_melee_chainsword_chaos.xml"/>\n' if melee_rifle else ""
	return ('<?xml version="1.0" encoding="utf-8"?>\n<!-- %s (tools/dow/legion_units.py; malha de tools/fps/rig/rig_infantry.py %s). -->\n'
		'<actor version="1">\n\t<castshadow/>\n\t<group>\n\t\t<variant file="biped/%s.xml">\n\t\t\t<mesh>%s%s.dae</mesh>\n%s'
		'\t\t\t<textures>\n\t\t\t\t<texture file="%s%s.png" name="baseTex"/>\n\t\t\t</textures>\n\t\t</variant>\n\t</group>\n'
		'\t<group>\n\t\t<variant frequency="1" name="Idle"/>\n\t\t<variant file="biped/%s.xml" name="ready"/>\n%s'
		'\t\t<variant file="biped/attack_capture.xml"/>\n\t\t<variant file="%s"/>\n'
		'\t\t<variant file="biped/death_infantry.xml"/>\n\t\t<variant file="biped/jump_infantry.xml"/>\n\t</group>\n'
		'\t<material>player_trans.xml</material>\n</actor>\n') % (note, mesh, relax, skel, mesh, props_xml, skel, SHARED_TEXTURE.get(mesh, mesh),
		ready, extra, build)


def _creature(mesh, note, walk_speed=8, run_speed=11, melee=True, shoot=None, death_fx="particle/destruction_dust_small.xml", skel=SKEL):
	"""Actor de criatura/máquina de tools/fps/rig/rig_creature.py (animações próprias).

	As partículas de death_fx ficam presas ao cadáver e o motor não para de as
	emitir enquanto ele existe (minutos, na infantaria): só para máquinas, cujo
	destroço some logo. Bioforma Tirânida morre sem poeira."""
	if skel == "skeletal/tyranids/":
		death_fx = None
	anim = "creature/%s/" % mesh
	out = ('<?xml version="1.0" encoding="utf-8"?>\n<!-- %s (tools/dow/legion_units.py; malha de tools/fps/rig/rig_creature.py %s). -->\n'
		'<actor version="1">\n\t<castshadow/>\n\t<group>\n\t\t<variant frequency="1" name="Base">\n\t\t\t<mesh>%s%s.dae</mesh>\n'
		'\t\t\t<textures>\n\t\t\t\t<texture file="%s%s.png" name="baseTex"/>\n\t\t\t</textures>\n\t\t</variant>\n\t</group>\n\t<group>\n'
		'\t\t<variant frequency="1" name="Idle">\n\t\t\t<animations>\n\t\t\t\t<animation file="%sidle.dae" name="Idle" speed="100"/>\n'
		'\t\t\t</animations>\n\t\t</variant>\n') % (note, mesh, skel, mesh, skel, SHARED_TEXTURE.get(mesh, mesh), anim)
	# veículo refinado (rig_creature.bake_relief): relevo da malha alta e especular
	tex = skel + SHARED_TEXTURE.get(mesh, mesh)
	refined = os.path.isfile(os.path.join(MOD, "art", "textures", "skins", tex + "_norm.png"))
	if refined:
		out = out.replace('name="baseTex"/>\n', 'name="baseTex"/>\n\t\t\t\t<texture file="%s_norm.png" name="normTex"/>\n'
			'\t\t\t\t<texture file="%s_spec.png" name="specTex"/>\n' % (tex, tex), 1)
	out += ('\t\t<variant name="Walk">\n\t\t\t<animations>\n\t\t\t\t<animation file="%swalk.dae" name="Walk" speed="%d"/>\n\t\t\t</animations>\n\t\t</variant>\n'
		'\t\t<variant name="Run">\n\t\t\t<animations>\n\t\t\t\t<animation file="%swalk.dae" name="Run" speed="%d"/>\n\t\t\t</animations>\n\t\t</variant>\n') % (
		anim, walk_speed, anim, run_speed)
	if melee:
		out += ('\t\t<variant name="attack_melee">\n\t\t\t<animations>\n\t\t\t\t<animation event="0.5" file="%sattack.dae" name="attack_melee" speed="100"/>\n'
			'\t\t\t</animations>\n\t\t</variant>\n') % anim
	if shoot:
		out += ('\t\t<variant name="attack_ranged">\n\t\t\t<animations>\n\t\t\t\t<animation event="0.4" load="0.8" file="%s%s.dae" name="attack_ranged" speed="100"/>\n'
			'\t\t\t</animations>\n\t\t\t<props>\n\t\t\t\t<prop actor="particle/muzzleflash_1.xml" attachpoint="root"/>\n\t\t\t</props>\n\t\t</variant>\n') % (anim, shoot)
	out += ('\t\t<variant name="death">\n\t\t\t<animations>\n\t\t\t\t<animation file="%sdeath.dae" name="Death" speed="100"/>\n\t\t\t</animations>\n'
		'%s\t\t</variant>\n\t</group>\n'
		'\t<material>player_trans.xml</material>\n</actor>\n') % (anim,
		'\t\t\t<props>\n\t\t\t\t<prop actor="%s" attachpoint="root"/>\n\t\t\t</props>\n' % death_fx if death_fx else "")
	if refined:
		# altura plana no alfa do normal: o parallax não entorta a textura
		out = out.replace("player_trans.xml", "player_trans_parallax_spec.xml")
	return out


BOLTER = [("tripo_chaos_bolter", "weapon_R")]
LAUNCHER = [("tripo_chaos_missile_launcher", "weapon_R")]

# legião -> {arquivo do actor: texto}
ACTOR_TEXT = {
	"death_guard": {
		"plague_marine": _biped("dg_plague_marine_t", "assault_rifle", BOLTER, "Plague Marine da Death Guard: bolter de praga", True),
		"plague_marine_launcher": _biped("dg_plague_marine_t", "assault_rifle", LAUNCHER, "Plague Marine com o lança-pragas pesado", True),
		"poxwalker": _biped("dg_poxwalker_t", "brute", [], "Poxwalker: morto-vivo da Praga do Andarilho"),
		"blightlord": _biped("dg_blightlord_t", "assault_rifle", BOLTER, "Exterminador Blightlord: bolter combinado", True),
		"deathshroud": _biped("dg_deathshroud_t", "psyker", [("props/units/legions/legion_manreaper", "weapon_R")],
			"Exterminador Deathshroud: a foice Manreaper"),
		"bloat_drone": _creature("dg_bloat_drone", "Foetid Bloat-drone: rotores e lança-pragas", walk_speed=10, run_speed=13, melee=False,
			shoot="attack", death_fx="particle/destruction_smoke_small.xml"),
		"plagueburst_crawler": _creature("dg_crawler", "Plagueburst Crawler: morteiro de praga", walk_speed=7, run_speed=9, melee=False,
			shoot="attack", death_fx="particle/destruction_smoke_small.xml"),
	},
	"world_eaters": {
		"berzerker": _biped("we_berzerker_t", "axe_pistol", [("chaos_chainaxe", "weapon_R"), ("tripo_marines_bolt_pistol", "weapon_L")],
			"Berzerker de Khorne dos World Eaters: machado-serra e pistola bolt"),
		"jakhal": _biped("we_jakhal_t", "axe_pistol", [("tripo_chaos_chainsword", "weapon_R"), ("tripo_imperial_laspistol", "weapon_L")],
			"Jakhal: espada-serra e pistola laser"),
		"eightbound": _biped("we_eightbound_t", "brute", [], "Eightbound: oito demônios presos na armadura, garras-serra"),
		"invocatus": _creature("we_invocatus", "Lord Invocatus no Juggernaut de Khorne", walk_speed=8, run_speed=12),
	},
	"word_bearers": {
		"dark_apostle": _biped("wb_dark_apostle_t", "axe_pistol", [("marines_crozius", "weapon_R"), ("tripo_marines_bolt_pistol", "weapon_L")],
			"Apóstolo Negro: crozius maldito e pistola bolt"),
		"word_possessed": _biped("wb_possessed_t", "brute", [], "Possuído dos Word Bearers"),
		"gal_vorbak": _biped("wb_gal_vorbak_t", "brute", [], "Gal Vorbak: os primeiros possuídos, filhos de Lorgar"),
		"accursed": _biped("wb_cultist_t", "brute", [], "Cultista Maldito: mutante de garras e tentáculos"),
		"commune": _biped("wb_dark_commune_t", "psyker", [("tripo_chaos_staff", "weapon_R")], "Comunhão Negra: discípulos com o cajado profano"),
	},
	"thousand_sons": {
		"rubric": _biped("ts_rubric2_t", "assault_rifle", BOLTER, "Rubric Marine: bolter inferno", True),
		"rubric_launcher": _biped("ts_rubric2_t", "assault_rifle", LAUNCHER, "Rubric Marine com lança-mísseis", True),
		"exalted_sorcerer": _biped("ts_exalted_sorcerer_t", "psyker", [("tripo_chaos_sorcerer_staff", "weapon_R")],
			"Feiticeiro Exaltado: cajado de força"),
		"infernal_master": _biped("ts_infernal_master_t", "psyker", [("tripo_chaos_staff", "weapon_R")], "Mestre Infernal: cajado"),
		"sekhetar": _biped("ts_sekhetar_t", "assault_rifle", BOLTER, "Autômato Sekhetar: bolter inferno", True),
		"scarab_occult": _biped("ts_scarab_occult_t", "assault_rifle", BOLTER, "Exterminador Scarab Occult: bolter combinado inferno", True),
		"mutalith": _creature("ts_mutalith", "Mutalith Vortex Beast", walk_speed=8, run_speed=11, shoot="shoot"),
		"tzaangor": _biped("ts_tzaangor_t", "blade_1h", [("tzaangor_blade", "weapon_R"), ("tzaangor_blade", "weapon_L")],
			"Tzaangor: homem-fera de Tzeentch com duas lâminas rituais"),
		"screamer": _creature("ts_screamer", "Screamer de Tzeentch", walk_speed=6, run_speed=4, death_fx=None),
	},
	"emperors_children": {
		"tormentor": _biped("ec_legionary_t", "assault_rifle", BOLTER, "Legionário dos Emperor's Children: bolter", True),
		"noise_marine": _biped("ec_noise_marine2_t", "assault_rifle", LAUNCHER, "Noise Marine: o Blastmaster sônico", True),
		"infractor": _biped("ec_infractor_t", "axe_pistol", [("tripo_imperial_power_sword", "weapon_R"), ("tripo_marines_bolt_pistol", "weapon_L")],
			"Infractor: espada de duelo e pistola bolt"),
		"flawless_blade": _biped("ec_legionary_t", "axe_pistol", [("tripo_eldar_power_sword", "weapon_R")],
			"Flawless Blade: o sabre dos duelistas perfeitos"),
		"daemonette": _biped("ec_daemonette_t", "brute", [], "Daemonette de Slaanesh: as garras de caranguejo"),
		"seeker": _creature("ec_seeker", "Seeker de Slaanesh: a montaria de língua comprida com a Daemonette", walk_speed=16, run_speed=22,
			death_fx="particle/destruction_dust_small.xml"),
	},
}


def actor(lg, name):
	return ACTORS % (lg, name)


def portrait(mesh):
	return "units/chaos/%s.png" % mesh


# ------------------------------------------------------------- unidades
def _death_guard(f):
	U, M, R, S, V = H.U, H.M, H.R, H.S, H.V
	u = f["units"]
	u["chaos_marine"].update(name="Plague Marine", model=actor("death_guard", "plague_marine"), portrait=portrait("dg_plague_marine_t"))
	h = u["havoc"]
	h.update(name="Plague Marine (lança-pragas)", model=actor("death_guard", "plague_marine_launcher"), portrait=portrait("dg_plague_marine_t"))
	h["ranged"] = dict(h["ranged"], name="Lança-pragas pesado", dmg=dict(h["ranged"]["dmg"], Poison=15))
	f["squads"]["squad_marines"]["name"] = "Plague Marines"
	# A horda da Death Guard: Poxwalkers no lugar dos cultistas.
	u["cultist"] = U("Poxwalker", actor("death_guard", "poxwalker"), portrait("dg_poxwalker_t"), 150, H.A_GUARD, 8.0, None,
		M("Mordidas e garras", 1100, Hack=10, Poison=6), desc="Morto-vivo da Praga do Andarilho: lento, mas se levanta de novo.", regen=1)
	f["squads"]["squad_cultists"].update(name="Horda de Poxwalkers", members=[("cultist", 12)], profile="assault",
		desc="Mortos-vivos da Praga do Andarilho: baratos, lentos e infecciosos. Cresce até doze.")
	# Sem hereges humanos na Death Guard (pedido do usuário, 2026-12-25): sai a
	# Milícia Caótica e o construtor deixa de ser o Herege: um Poxwalker
	# escravo da praga abre as fendas.
	f["squads"].pop("squad_militia", None)
	u.pop("militia", None)
	u["heretic"].update(name="Poxwalker Escravo", model=actor("death_guard", "poxwalker"), portrait=portrait("dg_poxwalker_t"), ranged=None,
		melee=M("Garras", 1100, Hack=6, Poison=3),
		desc="Morto-vivo escravizado pela praga: abre as fendas por onde as estruturas da Death Guard chegam.")
	u["blightlord"] = U("Exterminador Blightlord", actor("death_guard", "blightlord"), portrait("dg_blightlord_t"), 1250, H.A_TERM, 8.0,
		R("Bolter combinado de praga", 75, 500, ammo="bolt", snd="bolt", Pierce=30, Crush=10, Poison=10), M("Mangual de praga", 1400, Crush=60, Poison=15),
		desc="Exterminador da Death Guard: armadura tática dreadnought corroída pela praga.", regen=2)
	u["deathshroud"] = U("Exterminador Deathshroud", actor("death_guard", "deathshroud"), portrait("dg_deathshroud_t"), 1300, H.A_TERM, 8.5, None,
		M("Foice Manreaper", 1300, rng=5.5, splash=(3, {"Hack": 25}), Hack=80, Poison=15),
		desc="Guarda-costas silenciosos de Mortarion: a foice Manreaper ceifa vários de uma vez.", regen=2)
	f["squads"]["squad_blightlords"] = S("Exterminadores Blightlord", "A elite da Death Guard em armadura dreadnought: bolters combinados de praga e manguais.",
		[("blightlord", 5)], 3, (600, 260), (180, 75), tier=3, profile="defense", time=40)
	f["squads"]["squad_deathshroud"] = S("Deathshroud", "A guarda de Mortarion: três exterminadores com a foice Manreaper.",
		[("deathshroud", 3)], 2, (560, 280), (220, 100), at="arsenal", tier=3, time=40)
	u["bloat_drone"] = U("Foetid Bloat-drone", actor("death_guard", "bloat_drone"), portrait("dg_bloat_drone"), 1700, H.A_TANK, 11.0,
		R("Lança-pragas", 30, 900, ammo="flame", snd="flame", splash=(5, {"Poison": 12}), Poison=24, Fire=8), kind="hover",
		desc="Máquina-demônio inchada que flutua sob dois rotores e cospe a praga em leque.")
	u["plagueburst_crawler"] = U("Plagueburst Crawler", actor("death_guard", "plagueburst_crawler"), portrait("dg_crawler"), 3000, H.A_TANK, 7.0,
		R("Morteiro Plagueburst", 110, 4500, ammo="cannon", snd="cannon", splash=(7, {"Crush": 30, "Poison": 20}), vs=H.AT, minr=12, Pierce=30, Crush=70,
			Poison=20), kind="vehicle", desc="Tanque de esteiras da Death Guard: o morteiro de praga cobre a área de pestilência.")
	f["vehicles"]["bloat_drone"] = H.V("bloat_drone", (300, 200), tier=2, pop=5)
	f["vehicles"]["plagueburst_crawler"] = H.V("plagueburst_crawler", (460, 360), tier=3, pop=7)


def _world_eaters(f):
	U, M, R, S = H.U, H.M, H.R, H.S
	u = f["units"]
	u["berserker"].update(model=actor("world_eaters", "berzerker"), portrait=portrait("we_berzerker_t"))
	u["cultist"] = U("Jakhal", actor("world_eaters", "jakhal"), portrait("we_jakhal_t"), 130, H.A_GUARD, 11.5,
		R("Pistola laser", 30, 1100, Pierce=6), M("Espada-serra", 900, Hack=16, Pierce=4),
		desc="Escravo de guerra com os Pregos do Açougueiro: corre atirando e chega na espada-serra.", charge=(1100, 8))
	f["squads"]["squad_cultists"].update(name="Matilha de Jakhals", profile="assault",
		desc="Escravos de guerra enlouquecidos pelos Pregos do Açougueiro: correm para o corpo a corpo. Cresce até dez.")
	u["eightbound"] = U("Eightbound", actor("world_eaters", "eightbound"), portrait("we_eightbound_t"), 900, H.A_MARINE, 13.5, None,
		M("Garras-serra", 800, splash=(3, {"Hack": 15}), Hack=60, Pierce=12), regen=2,
		desc="Oito demônios de Khorne presos na armadura: fúria pura, rápidos e quase imparáveis.")
	f["squads"]["squad_eightbound"] = S("Eightbound", "Fuzileiros com oito demônios de Khorne presos na armadura: garras-serra e regeneração.",
		[("eightbound", 4)], 2, (560, 240), (200, 80), tier=3, time=35)
	# Khorne odeia feiticeiros: o Lord Invocatus no Juggernaut no lugar do Feiticeiro.
	f["units"].pop("sorcerer", None)
	f["heroes"].pop("sorcerer", None)
	u["invocatus"] = U("Lord Invocatus", actor("world_eaters", "invocatus"), portrait("we_invocatus"), 3200, H.A_TERM, 13.0, None,
		M("Machado de Khorne e chifres do Juggernaut", 1200, rng=5.5, splash=(4, {"Crush": 25}), Hack=95, Crush=35), kind="cavalry",
		desc="Herói: o arauto de Angron no Juggernaut de bronze de Khorne, atropela o que estiver na frente.")
	f["heroes"]["invocatus"] = dict(cost=(400, 160), at="barracks", tier=2)


def _word_bearers(f):
	U, M, R, S = H.U, H.M, H.R, H.S
	u = f["units"]
	u["lord"].update(name="Apóstolo Negro", model=actor("word_bearers", "dark_apostle"), portrait=portrait("wb_dark_apostle_t"),
		desc="Herói: sacerdote de Lorgar. Pistola bolt de longe, o crozius maldito de perto; a Palavra inflama os fiéis.")
	u["lord"]["melee"] = dict(u["lord"]["melee"], name="Crozius maldito")
	u["possessed"].update(model=actor("word_bearers", "word_possessed"), portrait=portrait("wb_possessed_t"))
	u["accursed"] = U("Cultista Maldito", actor("word_bearers", "accursed"), portrait("wb_cultist_t"), 260, H.A_LIGHT, 11.0, None,
		M("Garras e tentáculos", 900, Hack=22, Pierce=4), regen=1, desc="Fiel deformado pelos dons do Caos: garras, tentáculos e nenhuma dor.")
	u["commune"] = U("Discípulo da Comunhão Negra", actor("word_bearers", "commune"), portrait("wb_dark_commune_t"), 220, H.A_GUARD, 9.5,
		R("Raio profano", 55, 1500, ammo="pulse_heavy", snd="rail", Fire=14), M("Cajado", 1000, Crush=8), heal=(18, 10, 1500),
		desc="Discípulo de um Apóstolo Negro: as preces fecham as feridas dos fiéis em volta.")
	u["gal_vorbak"] = U("Gal Vorbak", actor("word_bearers", "gal_vorbak"), portrait("wb_gal_vorbak_t"), 1000, H.A_TERM, 12.5, None,
		M("Garras demoníacas", 850, splash=(3, {"Hack": 15}), Hack=65, Pierce=12), regen=3,
		desc="Os primeiros possuídos, filhos de sangue de Lorgar: o demônio e o fuzileiro viraram um só.")
	f["squads"]["squad_accursed"] = S("Cultistas Malditos", "Fiéis deformados pelos dons do Caos: corpo a corpo e regeneração. Cresce até oito.",
		[("accursed", 8)], 4, (260, 60), (35, 10), tier=2, time=25)
	f["squads"]["squad_commune"] = S("Comunhão Negra", "Três discípulos que rezam pelos fiéis: curam a infantaria em volta e atiram raios profanos.",
		[("commune", 3)], 2, (180, 60), (60, 20), at="hq", tier=1, profile="skirmisher")
	f["squads"]["squad_gal_vorbak"] = S("Gal Vorbak", "Os primeiros possuídos de Lorgar: garras demoníacas e regeneração.",
		[("gal_vorbak", 4)], 2, (600, 280), (210, 90), tier=3, time=40)


def _thousand_sons(f):
	U, M, R, S = H.U, H.M, H.R, H.S
	u = f["units"]
	u["chaos_marine"].update(model=actor("thousand_sons", "rubric"), portrait=portrait("ts_rubric2_t"))
	u["havoc"].update(name="Rubric Marine (lança-mísseis)", model=actor("thousand_sons", "rubric_launcher"), portrait=portrait("ts_rubric2_t"))
	u["sorcerer"].update(name="Feiticeiro Exaltado", model=actor("thousand_sons", "exalted_sorcerer"), portrait=portrait("ts_exalted_sorcerer_t"),
		desc="Herói: feiticeiro de Prospero à frente dos Rubric. Raios da disformidade de longe, cajado de força de perto.")
	u["lord"].update(name="Mestre Infernal", model=actor("thousand_sons", "infernal_master"), portrait=portrait("ts_infernal_master_t"),
		ranged=R("Fogo de Tzeentch", 50, 1500, ammo="pulse_heavy", snd="rail", splash=(4, {"Fire": 12}), Fire=35, Crush=10),
		desc="Herói: mestre dos demônios de Tzeentch. Fogo da disformidade de longe, o cajado de perto.", charge=None)
	u["sekhetar"] = U("Autômato Sekhetar", actor("thousand_sons", "sekhetar"), portrait("ts_sekhetar_t"), 520, H.A_MARINE, 9.5,
		R("Bolter inferno", 70, 850, ammo="bolt", snd="bolt", Pierce=16, Fire=12), M("Punhos", 1100, Crush=20), classes="Mechanical",
		desc="Robô de guerra de Prospero, guiado por um feiticeiro: bolter inferno.")
	u["scarab_occult"] = U("Exterminador Scarab Occult", actor("thousand_sons", "scarab_occult"), portrait("ts_scarab_occult_t"), 1150, H.A_TERM, 8.5,
		R("Bolter combinado inferno", 75, 500, ammo="bolt", snd="bolt", Pierce=26, Fire=16), M("Khopesh de força", 1300, Hack=55, Crush=15),
		desc="A elite dos Thousand Sons: Rubric em armadura dreadnought, liderados por um feiticeiro.")
	u["mutalith"] = U("Mutalith Vortex Beast", actor("thousand_sons", "mutalith"), portrait("ts_mutalith"), 2600, H.A_WALKER, 9.5,
		R("Vórtice de mutação", 45, 3000, ammo="pulse_heavy", snd="rail", splash=(6, {"Fire": 20}), Fire=40, Crush=20),
		M("Garras e bico", 1500, rng=6, splash=(4, {"Crush": 25}), Hack=70, Crush=40), kind="walker",
		desc="Besta de Tzeentch: o vórtice da Disformidade no peito muda a carne dos inimigos em volta.")
	f["squads"]["squad_sekhetar"] = S("Autômatos Sekhetar", "Robôs de guerra de Prospero com bolters inferno. Cresce até quatro.",
		[("sekhetar", 4)], 2, (360, 120), (120, 40), tier=2, profile="defense")
	f["squads"]["squad_scarab_occult"] = S("Exterminadores Scarab Occult", "Rubric em armadura dreadnought: bolters combinados inferno e khopesh.",
		[("scarab_occult", 5)], 3, (600, 300), (180, 85), tier=3, profile="defense", time=40)
	f["vehicles"]["mutalith"] = H.V("mutalith", (420, 320), tier=3, pop=6)
	u["tzaangor"] = U("Tzaangor", actor("thousand_sons", "tzaangor"), portrait("ts_tzaangor_t"), 260, H.A_LIGHT, 12.0, None,
		M("Lâminas rituais", 800, Hack=26, Pierce=6),
		desc="Homem-fera de Tzeentch, de bico e chifres: corre para o corpo a corpo com duas lâminas rituais.")
	u["screamer"] = U("Screamer de Tzeentch", actor("thousand_sons", "screamer"), portrait("ts_screamer"), 420, H.A_LIGHT, 16.0, None,
		M("Mandíbulas e chifres", 1000, rng=5.5, vs=("Vehicle Structure", 2.0), Hack=30, Crush=22), regen=1, jet=H.J("wings", "rifle", (3.6, 0.2, 2.2), glide=(5, 3)),
		desc="Arraia demoníaca: voa sobre o campo e mergulha com os chifres, que rasgam blindagens.")
	f["squads"]["squad_tzaangors"] = S("Tzaangors", "Homens-fera de Tzeentch: assalto corpo a corpo com lâminas rituais. Cresce até dez.",
		[("tzaangor", 10)], 5, (250, 50), (32, 8), tier=1)
	f["squads"]["squad_screamers"] = S("Screamers de Tzeentch", "Arraias demoníacas voadoras: ataque rápido contra veículos e retaguarda. Cresce até cinco.",
		[("screamer", 5)], 3, (340, 130), (95, 35), tier=2, spacing=9.0)


def _emperors_children(f):
	U, M, R, S = H.U, H.M, H.R, H.S
	u = f["units"]
	u["chaos_marine"].update(name="Legionário", model=actor("emperors_children", "tormentor"), portrait=portrait("ec_legionary_t"))
	# O Havoc já virou Noise Marine com o Blastmaster na doutrina (legions._emperors_children).
	u["havoc"].update(model=actor("emperors_children", "noise_marine"), portrait=portrait("ec_noise_marine2_t"))
	f["squads"]["squad_marines"]["name"] = "Legionários"
	u["infractor"] = U("Infractor", actor("emperors_children", "infractor"), portrait("ec_infractor_t"), 460, H.A_MARINE, 12.5,
		R("Pistola bolt", 35, 1000, ammo="bolt", snd="bolt", Pierce=14, Crush=4), M("Espada de duelo", 700, Hack=40, Pierce=10),
		desc="Duelista veloz dos Filhos do Imperador: atira correndo e chega na espada.", charge=(1000, 8))
	u["flawless_blade"] = U("Flawless Blade", actor("emperors_children", "flawless_blade"), portrait("ec_legionary_t"), 900, H.A_TERM, 12.0, None,
		M("Sabre perfeito", 600, splash=(3, {"Hack": 15}), Hack=55, Pierce=15),
		desc="A elite de Fulgrim: duelistas que buscam a perfeição em cada golpe, rápidos e letais.")
	f["squads"]["squad_infractors"] = S("Infractors", "Duelistas velozes com espada e pistola bolt: atiram correndo até o corpo a corpo.",
		[("infractor", 6)], 3, (360, 90), (80, 20), tier=2)
	f["squads"]["squad_flawless_blades"] = S("Flawless Blades", "A elite de Fulgrim: três duelistas perfeitos com sabres.",
		[("flawless_blade", 3)], 2, (520, 240), (200, 90), tier=3, time=35)
	# Demônios de Slaanesh (no lugar dos Horrores de Tzeentch e dos Berserkers de Khorne).
	u["daemonette"] = U("Daemonette", actor("emperors_children", "daemonette"), portrait("ec_daemonette_t"), 240, H.A_LIGHT, 13.5, None,
		M("Garras de Slaanesh", 600, Hack=24, Pierce=6), regen=1,
		desc="Demônio de Slaanesh: rápida e graciosa, corta com as garras de caranguejo antes que o inimigo reaja.")
	u["seeker"] = U("Seeker de Slaanesh", actor("emperors_children", "seeker"), portrait("ec_seeker"), 380, H.A_LIGHT, 21.0, None,
		M("Garras e língua", 800, rng=5, Hack=30, Pierce=8), kind="cavalry", regen=1,
		desc="Daemonette montada na Seeker, a besta mais rápida do Caos: caça os atiradores e os que fogem.")
	f["squads"]["squad_daemonettes"] = S("Daemonettes", "Demônios de Slaanesh: as garras mais rápidas do Caos. Cresce até oito.",
		[("daemonette", 8)], 4, (260, 80), (32, 10), tier=1)
	f["squads"]["squad_seekers"] = S("Seekers de Slaanesh", "Daemonettes montadas nas Seekers: cavalaria demoníaca veloz. Cresce até cinco.",
		[("seeker", 5)], 3, (340, 100), (85, 25), tier=2)


APPLY = dict(death_guard=_death_guard, world_eaters=_world_eaters, word_bearers=_word_bearers, thousand_sons=_thousand_sons,
	emperors_children=_emperors_children)
# Bestas e máquinas novas: anel de seleção do tamanho do modelo (gen_dow.BIG_FOOTPRINT).
FOOTPRINT = {"helbrute": (7.5, 6.5, 8.2), "screamer": (6.0, 8.0, 5.5), "seeker": (3.5, 7.0, 6.8), "invocatus": (5.0, 9.0, 9.0), "mutalith": (7.0, 9.0, 7.8), "plagueburst_crawler": (9.0, 11.0, 8.6), "bloat_drone": (6.0, 5.0, 9.0)}
# Vozes próprias (tools/audio/gen_voices.py) por cima das da Legião Negra.
VOICES = {"emperors_children": {"daemonette": "daemon", "seeker": "daemon"}, "thousand_sons": {"tzaangor": "daemon", "screamer": "daemon"}}
# Orgânicas (sem conserto de veículo): gen_dow.CREATURES.
ORGANIC = {"mutalith"}


# Esquadras dos deuses rivais que saem da Legião (Berserkers de Khorne,
# Horrores de Tzeentch); os Word Bearers, do Caos Indiviso, ficam com tudo.
RIVALS = {"death_guard": ["squad_berserkers", "squad_horrors"], "world_eaters": ["squad_horrors"],
	"thousand_sons": ["squad_berserkers"], "emperors_children": ["squad_berserkers", "squad_horrors"]}


def apply(lg, f):
	"""Unidades próprias da Legião lg em f (cópia da Legião Negra); a doutrina
	(legions.DOCTRINE) vem depois e vale também para elas."""
	for key in RIVALS.get(lg, []):
		for m, _ in f["squads"].pop(key)["members"]:
			f["units"].pop(m, None)
	if lg in APPLY:
		APPLY[lg](f)


def assets(write):
	for lg, actors in ACTOR_TEXT.items():
		for name, text in actors.items():
			write("art/actors/" + actor(lg, name), text)


def check():
	"""Malhas, texturas e retratos usados existem (rode depois do rig)."""
	mod = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
	missing = []
	for actors in ACTOR_TEXT.values():
		for text in actors.values():
			for tag in ("<mesh>", 'texture file="'):
				rel = text.split(tag, 1)[1].split("<" if tag == "<mesh>" else '"', 1)[0]
				sub = "meshes" if tag == "<mesh>" else "textures/skins"
				if not os.path.isfile(os.path.join(mod, "art", sub, rel)):
					missing.append(rel)
	return missing
