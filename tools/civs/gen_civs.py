#!/usr/bin/env python3
"""Gera as civs imperial (Guarda Imperial, Astra Militarum), necron
(Necrons) e tau (Império Tau) a partir dos modelos exportados por tools/models/export_models.py e
tools/models/rig_infantry.py (medidas em tools/models/export_report.json) e
das mecânicas trazidas do mars_wars (batalhões, Requisição e Energia,
veículos com torre, poderes especiais).

Grava (tudo regravado a cada execução; não edite à mão o que sai daqui, mude
as tabelas abaixo e rode de novo):
  art/actors/{vehicle,structures,units}/<civ>/*.xml
  art/meshes/structural/<civ>/base_*.dae, art/textures/skins/structural/<civ>/base.png
              (bases dos prédios, plinth)
  art/actors/props/units/weapons/imperial_lasgun.xml
  arte ainda sem civ (ART_* abaixo): art/actors/props/units/weapons/*.xml,
              art/actors/units/{marines,dark_eldar,chaos,imperial}/*.xml,
              art/actors/structures/{eldar,dark_eldar,chaos,imperial}/*.xml,
              art/actors/vehicle/{imperial,chaos}/*.xml
  art/actors/props/special/imperial_drop_pod.xml
  art/actors/props/units/weapons/ammo/{las,gauss}_bolt.xml (+ partículas e texturas)
  art/textures/ui/session/portraits/emblems/emblem_<civ>.png
  art/textures/ui/session/icons/bkg/background_circle_<civ>.png
  simulation/templates/units/<civ>/*.xml
  simulation/templates/structures/<civ>/*.xml
  simulation/templates/special/<civ>/*.xml
  simulation/templates/special/rallypoints/<civ>.xml
  simulation/templates/special/players/<civ>.xml
  simulation/data/civs/<civ>.json

Depois rode tools/mars_port/sync_assets.py, que traz do mars_wars a arte e o
áudio citados aqui (animações, partículas, sons, ícones).

Uso (na pasta do mod):  python3 tools/civs/gen_civs.py
"""
import json
import math
import os

from PIL import Image, ImageDraw, ImageFilter

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MARS = os.path.normpath(os.path.join(MOD, "..", "mars_wars"))
REPORT = json.load(open(os.path.join(MOD, "tools", "models", "export_report.json"), encoding="utf-8"))
HEADER = "<!-- Gerado por tools/civs/gen_civs.py: mude as tabelas lá e rode de novo. -->\n"
XML = '<?xml version="1.0" encoding="utf-8"?>\n'


def write(rel, text):
	path = os.path.join(MOD, rel)
	os.makedirs(os.path.dirname(path), exist_ok=True)
	open(path, "w", encoding="utf-8").write(text)


def source(rel):
	"""Arquivo do mod, ou o do mars_wars enquanto sync_assets.py não o trouxe."""
	here = os.path.join(MOD, rel)
	return here if os.path.isfile(here) else os.path.join(MARS, rel)


def box(model):
	r = REPORT[model]
	lo, hi = r["min"], r["max"]
	return hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]


def cost(req, en, pop=None, time=None):
	out = "  <Cost>\n"
	if pop is not None:
		out += "    <Population>%d</Population>\n" % pop
	if time is not None:
		out += "    <BuildTime>%d</BuildTime>\n" % time
	return out + '    <Resources replace="">\n      <requisition>%d</requisition>\n      <energy>%d</energy>\n    </Resources>\n  </Cost>\n' % (req, en)


def ranged(name, pierce, crush, rng, repeat, preferred, projectile, impact, minrange=0, prepare=300, speed=180, spread=2.0,
		splash=None, restricted=None, bonus=None, launch=None, extra=""):
	out = ("  <Attack>\n    <Ranged>\n      <AttackName>%s</AttackName>\n      <Damage>\n        <Pierce>%s</Pierce>\n        <Crush>%s</Crush>\n"
		"      </Damage>\n      <MaxRange>%s</MaxRange>\n      <MinRange>%s</MinRange>\n      <PrepareTime>%d</PrepareTime>\n"
		"      <RepeatTime>%d</RepeatTime>\n      <PreferredClasses datatype=\"tokens\" replace=\"\">%s</PreferredClasses>\n") % (
		name, pierce, crush, rng, minrange, prepare, repeat, preferred)
	if restricted:
		out += '      <RestrictedClasses datatype="tokens" replace="">%s</RestrictedClasses>\n' % restricted
	if bonus:
		out += "      <Bonuses>\n        <AntiAir>\n          <Classes>%s</Classes>\n          <Multiplier>%s</Multiplier>\n        </AntiAir>\n      </Bonuses>\n" % bonus
	out += ("      <Projectile>\n        <ActorName>%s</ActorName>\n        <ImpactActorName>%s</ImpactActorName>\n"
		"        <ImpactAnimationLifetime>1.0</ImpactAnimationLifetime>\n        <Speed>%s</Speed>\n        <Spread>%s</Spread>\n"
		"        <Gravity>9.81</Gravity>\n        <FriendlyFire>false</FriendlyFire>\n%s      </Projectile>\n") % (
		projectile, impact, speed, spread, '        <LaunchPoint y="%s"/>\n' % launch if launch else "")
	if splash:
		r, p, c = splash
		out += ("      <Splash>\n        <Shape>Circular</Shape>\n        <Range>%s</Range>\n        <FriendlyFire>false</FriendlyFire>\n"
			"        <Damage>\n          <Pierce>%s</Pierce>\n          <Crush>%s</Crush>\n        </Damage>\n"
			"        <Knockback>\n          <Distance>3</Distance>\n          <Chance>60</Chance>\n        </Knockback>\n      </Splash>\n") % (r, p, c)
	return out + extra + "    </Ranged>\n  </Attack>\n"


# Projéteis: o laser vermelho do lasgun e o raio verde gauss (feitos aqui a
# partir do traçante de fuzil do mars_wars), mais os do mars_wars.
LAS = dict(projectile="props/units/weapons/ammo/las_bolt.xml", impact="props/units/weapons/ammo/bullet_impact.xml", speed=220, spread=1.5)
LAS_HEAVY = dict(projectile="props/units/weapons/ammo/las_bolt.xml", impact="props/units/weapons/ammo/heavy_impact.xml", speed=260, spread=1.0)
GAUSS = dict(projectile="props/units/weapons/ammo/gauss_bolt.xml", impact="props/units/weapons/ammo/heavy_impact.xml", speed=200, spread=1.5)
CANNON = dict(projectile="props/units/weapons/ammo/tracer_cannon.xml", impact="props/units/weapons/ammo/cannon_impact.xml", speed=220, spread=1.0)
ROCKET = dict(projectile="props/units/weapons/ammo/sam_interceptor.xml", impact="props/units/weapons/ammo/cannon_impact.xml", speed=110, spread=1.0)
BOLTER = dict(projectile="props/units/weapons/ammo/tracer_heavy.xml", impact="props/units/weapons/ammo/heavy_impact.xml", speed=300, spread=2.0)


def sounds(attack="attack/weapon/machine_gun.xml", impact="attack/impact/arrow_impact.xml"):
	return ("  <Sound>\n    <SoundGroups>\n      <attack_ranged>%s</attack_ranged>\n      <attack_impact_ranged>%s</attack_impact_ranged>\n"
		"    </SoundGroups>\n  </Sound>\n") % (attack, impact)


LASER_SOUND = "attack/weapon/rifle_real.xml"


# ------------------------------------------------------------------ actors
VEHICLE_ACTOR = '''<?xml version="1.0" encoding="utf-8"?>
%s<!-- %s Malha e textura: tools/models/export_models.py. -->
<actor version="1">
	<castshadow/>
	<group>
		<variant frequency="1" name="Base">
			<mesh>%s/%s/%s.dae</mesh>
%s			<textures>
				<texture file="%s/%s/%s.png" name="baseTex"/>
			</textures>
		</variant>
	</group>
	<group>
		<variant frequency="1" name="Idle"/>
%s		<variant name="death">
			<props>
				<prop actor="particle/destruction_smoke_small.xml" attachpoint="root"/>
				<prop actor="particle/destruction_dust_small.xml" attachpoint="root"/>
				<prop actor="particle/flame_med.xml" attachpoint="root"/>
			</props>
		</variant>
	</group>
	<material>player_trans.xml</material>
</actor>
'''
DUST = '''		<variant name="Walk">
			<props>
				<prop actor="particle/dust_cav.xml" attachpoint="w_01"/>
				<prop actor="particle/dust_cav.xml" attachpoint="w_02"/>
			</props>
		</variant>
		<variant name="Run">
			<props>
				<prop actor="particle/dust_cav.xml" attachpoint="w_01"/>
				<prop actor="particle/dust_cav.xml" attachpoint="w_02"/>
			</props>
		</variant>
'''
FLASH = '''		<variant name="attack_ranged">
			<props>
				<prop actor="particle/muzzleflash_1.xml" attachpoint="projectile"/>
			</props>
		</variant>
'''


def vehicle_actor(civ, name, comment, texture=None, props="", dust=True, flash=False, cat="vehicle"):
	props_xml = ("\t\t\t<props>\n%s\t\t\t</props>\n" % props) if props else ""
	r = REPORT.get(name, {})
	# Malhas sem pontos de encaixe (modelos Tripo): poeira e clarão na raiz.
	pts = r.get("props", {}) if r else {"w_01": 0, "projectile": 0}
	dust_xml = DUST if "w_01" in pts else DUST.replace('attachpoint="w_01"', 'attachpoint="root"').replace(
		'\t\t\t\t<prop actor="particle/dust_cav.xml" attachpoint="w_02"/>\n', "")
	flash_xml = FLASH if "projectile" in pts else FLASH.replace('attachpoint="projectile"', 'attachpoint="root"')
	text = VEHICLE_ACTOR % (HEADER, comment, cat, civ, name, props_xml, cat, civ,
		texture or name, (dust_xml if dust else "") + (flash_xml if flash else ""))
	# Modelos Tripo com AO, normal e especular (tools/models/tripo_structures.py):
	# material completo. O AO é o da própria malha (usa o 2º UV dela); a
	# torre usa a textura do casco.
	if "ao" in r:
		base = '\t\t\t\t<texture file="%s/%s/%s.png" name="baseTex"/>\n' % (cat, civ, texture or name)
		extra = "".join('\t\t\t\t<texture file="%s" name="%s"/>\n' % (r[k], t) for k, t in (("norm", "normTex"), ("spec", "specTex"), ("ao", "aoTex")))
		text = text.replace(base, base + extra).replace("<material>player_trans.xml</material>", "<material>player_trans_ao_parallax_spec.xml</material>")
	write("art/actors/%s/%s/%s.xml" % (cat, civ, name), text)


STRUCTURE_ACTOR = '''<?xml version="1.0" encoding="utf-8"?>
%s<!-- %s
     Malha e textura: tools/models/export_models.py (%s). -->
<actor version="1">
	<castshadow/>
	<group>
		<variant frequency="1" name="Base">
			<mesh>structural/%s/%s.dae</mesh>
%s			<textures>
				<texture file="structural/%s/%s.png" name="baseTex"/>
			</textures>
		</variant>
	</group>
	<group>
		<variant frequency="1" name="alive"/>
		<variant name="death">
			<props>
				<prop actor="particle/destruction_smoke_med.xml" attachpoint="root"/>
				<prop actor="particle/destruction_dust_med.xml" attachpoint="root"/>
			</props>
		</variant>
	</group>
	<material>player_trans.xml</material>
</actor>
'''

INFANTRY_ACTOR = '''<?xml version="1.0" encoding="utf-8"?>
%s<!-- %s
     Malha com o esqueleto bípede do jogo: tools/models/rig_infantry.py.
     Animações de fuzil do mars_wars (biped/assault_rifle). -->
<actor version="1">
	<castshadow/>
	<group>
		<variant file="biped/assault_rifle/%s.xml">
			<mesh>skeletal/%s/%s.dae</mesh>
%s			<textures>
				<texture file="skeletal/%s/%s.png" name="baseTex"/>
			</textures>
		</variant>
	</group>
	<group>
		<variant frequency="1" name="Idle"/>
		<variant file="biped/assault_rifle/ready_1.xml" name="ready"/>
		<variant file="biped/assault_rifle/attack_melee_rifleman.xml"/>
		<variant file="biped/attack_capture.xml"/>
		<variant file="biped/build.xml"/>
		<variant file="biped/death_infantry.xml"/>
		<variant file="biped/jump_infantry.xml"/>
	</group>
	<material>player_trans.xml</material>
</actor>
'''


# Conjuntos de animação de corpo a corpo (STYLES): variantes geradas em
# art/variants/biped/<estilo>/{relax,ready}.xml a partir das animações do
# jogo base. "rifle" é o conjunto de fuzil do mars_wars (biped/assault_rifle).
STYLES = {
	# Klaive, espada-serra: espada de duas mãos.
	"sword_2h": {
		"relax": [("Idle", "biped/infantry/swordsman/idle_relax_2h.dae", 100), ("Idle", "biped/infantry/swordsman/idle_relax_2h.dae", 90),
			("Walk", "biped/infantry/spearman/walk_relax.dae", 30), ("Walk", "biped/infantry/spearman/walk_relax.dae", 29),
			("Run", "biped/infantry/swordsman/run_relax_2h.dae", 8), ("Run", "biped/infantry/swordsman/run_relax_2h.dae", 9)],
		"ready": [("Idle", "biped/infantry/swordsman/idle_ready_2h.dae", 100), ("Idle", "biped/infantry/swordsman/idle_ready_2h.dae", 90),
			# a corrida "ready" do jogo (run_ready_2h) leva a espada acima da cabeça, as
			# mãos longe do corpo: a baixa combina mais com espada-serra, choppa e lâmina
			("Walk", "biped/infantry/swordsman/walk_ready_2h.dae", 30), ("Run", "biped/infantry/swordsman/run_relax_2h.dae", 8),
			("Run", "biped/infantry/swordsman/run_relax_2h.dae", 9)],
		"attack": ["biped/infantry/swordsman/attack_melee_2h_01.dae", "biped/infantry/swordsman/attack_melee_2h_02.dae",
			"biped/infantry/swordsman/attack_melee_2h_03.dae"],
	},
	# Lâmina de uma mão, ágil (Banshee, Escorpião, Wych, Íncubo, Arconte):
	# guarda baixa do espadachim sem escudo (shieldarm), trote no lugar da
	# caminhada, golpes de espada de uma mão e estocadas rápidas de faca.
	"blade_1h": {
		"relax": [("Idle", "biped/infantry/swordsman/idle_ready_shieldarm_01.dae", 80), ("Idle", "biped/infantry/swordsman/idle_ready_shieldarm_02.dae", 80),
			("Idle", "biped/infantry/swordsman/idle_ready_shieldarm_03.dae", 80), ("Idle", "biped/infantry/swordsman/idle_ready_shieldarm_04.dae", 80),
			("Walk", "biped/infantry/swordsman/jog_relax_shieldarm.dae", 10), ("Walk", "biped/infantry/swordsman/jog_relax_shieldarm.dae", 11),
			("Run", "biped/infantry/swordsman/run_relax_shieldarm.dae", 8), ("Run", "biped/infantry/swordsman/run_relax_shieldarm.dae", 9)],
		"ready": [("Idle", "biped/infantry/swordsman/idle_ready_shieldarm_01.dae", 90), ("Idle", "biped/infantry/swordsman/idle_ready_shieldarm_02.dae", 90),
			("Idle", "biped/infantry/swordsman/idle_ready_shieldarm_04.dae", 90),
			("Walk", "biped/infantry/swordsman/jog_ready_shieldarm.dae", 10), ("Walk", "biped/infantry/swordsman/jog_ready_shieldarm.dae", 11),
			("Run", "biped/infantry/swordsman/run_ready_shieldarm.dae", 8), ("Run", "biped/infantry/swordsman/run_ready_shieldarm.dae", 9)],
		"attack": ["biped/infantry/swordsman/attack_melee_shieldarm_01.dae", "biped/infantry/swordsman/attack_melee_shieldarm_02.dae",
			"biped/infantry/swordsman/attack_melee_shieldarm_03.dae", "biped/infantry/knife/attack_melee_knife_a.dae",
			"biped/infantry/knife/attack_melee_knife_b.dae", "biped/infantry/knife/attack_melee_knife_c.dae"],
	},
	# Machado de uma mão, furioso (Berserker de Khorne): guarda baixa de
	# espadachim sem escudo, sempre em investida (trote e corrida de ataque),
	# machadadas e cortes de uma mão.
	"axe_1h": {
		"relax": [("Idle", "biped/infantry/swordsman/idle_ready_shieldarm_01.dae", 90), ("Idle", "biped/infantry/swordsman/idle_ready_shieldarm_03.dae", 90),
			("Idle", "biped/infantry/swordsman/idle_ready_shieldarm_04.dae", 90),
			("Walk", "biped/infantry/swordsman/jog_ready_shieldarm.dae", 10), ("Walk", "biped/infantry/swordsman/jog_ready_shieldarm.dae", 11),
			("Run", "biped/infantry/swordsman/run_ready_shieldarm.dae", 8), ("Run", "biped/infantry/swordsman/run_ready_shieldarm.dae", 9)],
		"ready": [("Idle", "biped/infantry/swordsman/idle_ready_shieldarm_01.dae", 100), ("Idle", "biped/infantry/swordsman/idle_ready_shieldarm_02.dae", 100),
			("Walk", "biped/infantry/swordsman/jog_ready_shieldarm.dae", 10), ("Walk", "biped/infantry/swordsman/jog_ready_shieldarm.dae", 11),
			("Run", "biped/infantry/swordsman/run_ready_shieldarm.dae", 8), ("Run", "biped/infantry/swordsman/run_ready_shieldarm.dae", 9)],
		"attack": ["biped/infantry/axe/attack_melee_shield_01.dae", "biped/infantry/axe/attack_melee_shieldarm_01.dae",
			"biped/infantry/swordsman/attack_melee_shieldarm_01.dae", "biped/infantry/swordsman/attack_melee_shieldarm_02.dae",
			"biped/infantry/swordsman/attack_melee_shieldarm_03.dae"],
	},
	# Berserker com pistola bolt na mão esquerda: o axe_1h, mas o trote e a
	# corrida com o braço esquerdo apontado para a frente (atira correndo:
	# simulation/components/ChargeFire.js; "#aimL": tools/animation/retarget_actors.py).
	"axe_pistol": {
		"relax": [("Idle", "biped/infantry/swordsman/idle_ready_shieldarm_01.dae", 90), ("Idle", "biped/infantry/swordsman/idle_ready_shieldarm_03.dae", 90),
			("Idle", "biped/infantry/swordsman/idle_ready_shieldarm_04.dae", 90),
			("Walk", "biped/infantry/swordsman/jog_ready_shieldarm.dae#aimL", 10), ("Walk", "biped/infantry/swordsman/jog_ready_shieldarm.dae#aimL", 11),
			("Run", "biped/infantry/swordsman/run_ready_shieldarm.dae#aimL", 8), ("Run", "biped/infantry/swordsman/run_ready_shieldarm.dae#aimL", 9)],
		"ready": [("Idle", "biped/infantry/swordsman/idle_ready_shieldarm_01.dae", 100), ("Idle", "biped/infantry/swordsman/idle_ready_shieldarm_02.dae", 100),
			("Walk", "biped/infantry/swordsman/jog_ready_shieldarm.dae#aimL", 10), ("Walk", "biped/infantry/swordsman/jog_ready_shieldarm.dae#aimL", 11),
			("Run", "biped/infantry/swordsman/run_ready_shieldarm.dae#aimL", 8), ("Run", "biped/infantry/swordsman/run_ready_shieldarm.dae#aimL", 9)],
		"attack": ["biped/infantry/axe/attack_melee_shield_01.dae", "biped/infantry/axe/attack_melee_shieldarm_01.dae",
			"biped/infantry/swordsman/attack_melee_shieldarm_01.dae", "biped/infantry/swordsman/attack_melee_shieldarm_02.dae",
			"biped/infantry/swordsman/attack_melee_shieldarm_03.dae"],
	},
	# Garras e mãos nuas (demônio, zumbi): andar agressivo de cidadão e golpes de faca.
	"brute": {
		"relax": [("Idle", "biped/citizen/idle_relax_m_a.dae", 80), ("Idle", "biped/citizen/idle_relax_m_d.dae", 80),
			("Idle", "biped/citizen/idle_relax_m_e.dae", 80),
			("Walk", "biped/citizen/walk_relax_m_aggresive.dae", 30), ("Walk", "biped/citizen/walk_relax_m_aggresive.dae", 31),
			("Run", "biped/citizen/run.dae", 5), ("Run", "biped/citizen/run.dae", 6)],
		"ready": [("Idle", "biped/citizen/idle_relax_m_d.dae", 100), ("Idle", "biped/citizen/idle_relax_m_e.dae", 100),
			("Walk", "biped/citizen/walk_relax_m_aggresive.dae", 30), ("Run", "biped/citizen/run.dae", 5)],
		"attack": ["biped/infantry/knife/attack_melee_knife_a.dae", "biped/infantry/knife/attack_melee_knife_b.dae",
			"biped/infantry/knife/attack_melee_knife_c.dae"],
	},
}


def style_variants():
	for style, sets in STYLES.items():
		for stance in ("relax", "ready"):
			rows = ""
			for i, (kind, anim, speed) in enumerate(sets[stance]):
				rows += '    <animation file="%s" name="%s" id="%s%d" speed="%s"/>\n' % (anim, kind, kind.lower(), i + 1, speed)
			for i, anim in enumerate(sets["attack"]):
				rows += '    <animation event="0.5" file="%s" name="attack_melee" id="attack%d" speed="100"/>\n' % (anim, i + 1)
			rows += '    <animation file="biped/infantry/promotion.dae" name="promotion" speed="80"/>\n'
			write("art/variants/biped/%s/%s.xml" % (style, stance), '<?xml version="1.0" encoding="UTF-8"?>\n' + HEADER +
				'<variant name="%s">\n  <animations>\n%s  </animations>\n</variant>\n' % (stance, rows))


# Conjuntos de animação próprios (tools/animation/gen_biped_anims.py), fora de
# STYLES: Exterminador com o bolter de assalto numa mão e o punho de força.
OWN_STYLES = ("terminator_storm",)


def infantry_actor(civ, name, model, comment, stance="crouched_1", weapon=None, anims=None, style="rifle"):
	"""anims: grupo de animações escaladas (tools/animation/scale_anims.py)
	para malhas maiores que o corpo do jogo; as variantes viram
	biped/<grupo>/... style: "rifle" ou um conjunto de STYLES."""
	props = ""
	if weapon:
		props = '\t\t\t<props>\n\t\t\t\t<prop actor="%s" attachpoint="weapon_R"/>\n\t\t\t</props>\n' % weapon
	text = INFANTRY_ACTOR % (HEADER, comment, stance, civ, model, props, civ, model)
	if style in OWN_STYLES:
		# conjuntos próprios de gen_biped_anims.py: retarget_actors.py ajusta à
		# malha, sem grupo escalado
		anims = None
		text = text.replace("Animações de fuzil do mars_wars (biped/assault_rifle).",
			"Animações próprias (biped/%s, tools/animation/gen_biped_anims.py)." % style)
	if style == "walker":
		# andador: conjunto próprio de tools/animation/gen_biped_anims.py (braços
		# retos como suportes de arma, passo pesado, queda para a frente); sem
		# grupo escalado: retarget_actors.py ajusta à malha
		anims = None
		text = text.replace('biped/death_infantry.xml', 'biped/walker/death.xml')
		text = text.replace('\t\t<variant file="biped/build.xml"/>\n', "").replace('\t\t<variant file="biped/jump_infantry.xml"/>\n', "")
		text = text.replace("Animações de fuzil do mars_wars (biped/assault_rifle).",
			"Animações de andador (biped/walker, tools/animation/gen_biped_anims.py).")
	if style != "rifle":
		text = text.replace('file="biped/assault_rifle/%s.xml"' % stance, 'file="biped/%s/relax.xml"' % style)
		text = text.replace('file="biped/assault_rifle/ready_1.xml"', 'file="biped/%s/ready.xml"' % style)
		text = text.replace('\t\t<variant file="biped/assault_rifle/attack_melee_rifleman.xml"/>\n', "")
		text = text.replace("Animações de fuzil do mars_wars (biped/assault_rifle).",
			"Animações de corpo a corpo do jogo base (biped/%s, STYLES em gen_civs.py)." % style)
	if anims:
		text = text.replace('file="biped/', 'file="biped/%s/' % anims)
		text = text.replace("tools/models/rig_infantry.py.\n", "tools/models/rig_infantry.py.\n"
			"     Animações na escala da malha: tools/animation/scale_anims.py, grupo %s.\n" % anims, 1)
	write("art/actors/units/%s/%s.xml" % (civ, name), text)


def prop_actors():
	write("art/actors/props/units/weapons/imperial_lasgun.xml", XML + HEADER + '''<!-- Lasgun padrão do Astra Militarum. Cano para -Y, origem na empunhadura
     (attachpoint weapon_R); pontos prop_shoot e prop_projectile na boca do cano.
     Malha e textura: tools/models/export_models.py (refs/40k-lasgun.zip). -->
<actor version="1">
	<castshadow/>
	<group>
		<variant frequency="1" name="Base">
			<mesh>props/imperial/lasgun.dae</mesh>
			<textures>
				<texture file="props/imperial/lasgun.png" name="baseTex"/>
			</textures>
		</variant>
	</group>
	<material>basic_trans.xml</material>
</actor>
''')
	for name, model, label in (("tau_pulse_rifle", "pulse_rifle", "Carabina de pulso Tau"), ("tau_rail_rifle", "rail_rifle", "Carabina de trilho Tau")):
		write("art/actors/props/units/weapons/%s.xml" % name, XML + HEADER + '''<!-- %s. Cano para -Y, origem na empunhadura
     (attachpoint weapon_R). Malha e textura: tools/models/export_models.py
     (refs/achv2c0eegao-projet-building-tau.zip, prop do Poser). -->
<actor version="1">
	<castshadow/>
	<group>
		<variant frequency="1" name="Base">
			<mesh>props/tau/%s.dae</mesh>
			<textures>
				<texture file="props/tau/%s.png" name="baseTex"/>
			</textures>
		</variant>
	</group>
	<material>basic_trans.xml</material>
</actor>
''' % (label, model, model))
	# Cápsula de desembarque: os efeitos de descida do mars_wars (as fases do
	# ReinforcementDelivery), todos presos à origem (base da cápsula).
	phases = {
		"reentry": ["drop_pod_reentry_plasma", "drop_pod_reentry_trail", "drop_pod_reentry_smoke"],
		"braking": ["drop_pod_retro_flame", "drop_pod_retro_core", "drop_pod_retro_dust"],
		"landed": ["drop_pod_landed_heat", "drop_pod_landed_smoke"],
	}
	groups = ""
	for i, (phase, particles) in enumerate(phases.items()):
		props = "".join('\t\t\t\t<prop actor="particle/%s.xml" attachpoint="root"/>\n' % p for p in particles)
		groups += '\t\t<variant frequency="%d" name="%s">\n\t\t\t<props>\n%s\t\t\t</props>\n\t\t</variant>\n' % (1 if i == 0 else 0, phase, props)
	write("art/actors/props/special/imperial_drop_pod.xml", XML + HEADER + '''<!-- Cápsula de desembarque do Astra Militarum (poder drop_pod do Comando de
     Infantaria). O ReinforcementDelivery troca a variante do grupo de fases:
     reentry (entrada na atmosfera), braking (retrofoguetes), landed (pousada).
     Malha e textura: tools/models/export_models.py (refs/warhammer-40k-drop-pod.zip). -->
<actor version="1">
	<castshadow/>
	<group>
		<variant name="Base">
			<mesh>props/imperial/drop_pod.dae</mesh>
			<textures>
				<texture file="props/imperial/drop_pod.png" name="baseTex"/>
			</textures>
		</variant>
	</group>
	<group>
%s	</group>
	<material>player_trans.xml</material>
</actor>
''' % groups)


# Arte sem civ ainda (Space Marines, Eldar, Eldar Sombrios): os actors, para
# ver no Atlas ou no showcase e para as civs que vierem.
ELDAR_ROLES = ("civil_centre", "fortress", "barracks", "field", "reactor", "storehouse", "stable", "range", "arsenal",
	"comms_centre", "forge", "sentry_tower", "defense_tower", "at_position", "outpost")

ART_ONLY_STRUCTURE = '''<?xml version="1.0" encoding="utf-8"?>
%s<!-- %s
     Malha e textura: tools/models/export_models.py (%s). -->
<actor version="1">
	<castshadow/>
	<group>
		<variant frequency="1" name="Base">
			<mesh>structural/%s/%s.dae</mesh>
			<textures>
				<texture file="structural/%s/%s.png" name="baseTex"/>
			</textures>
		</variant>
	</group>
	<group>
		<variant frequency="1" name="alive"/>
		<variant name="death">
			<props>
				<prop actor="particle/destruction_smoke_med.xml" attachpoint="root"/>
				<prop actor="particle/destruction_dust_med.xml" attachpoint="root"/>
			</props>
		</variant>
	</group>
	<material>player_trans.xml</material>
</actor>
'''


# Armas de mão: actor -> (malha props/<civ>/<modelo>, comentário).
ART_WEAPONS = {
	"marines_bolter": ("marines", "bolter", "Bolter dos Space Marines (refs/bolt-gun-bolter-v2.zip)."),
	"marines_heavy_flamer": ("marines", "heavy_flamer", "Lança-chamas pesado dos Space Marines (refs/novos/heavy-flammer-warhammer-40k.zip)."),
	"marines_bolt_pistol": ("marines", "bolt_pistol", "Pistola bolter (refs/yye9q4mtg8w0-runtime.zip, prop do Poser)."),
	"marines_chainsword": ("marines", "chainsword", "Espada-serra (refs/yye9q4mtg8w0-runtime.zip, prop do Poser)."),
	"imperial_kantrael_lasgun": ("imperial", "kantrael_lasgun", "Lasgun Kantrael (refs/warhammer40k-modular-kantrael-pattern-lasgun.zip)."),
	"imperial_lasgun_alsace": ("imperial", "lasgun_alsace", "Lasgun com baioneta (refs/lasgun-alsace.zip)."),
	"dark_eldar_splinter_rifle": ("dark_eldar", "splinter_rifle", "Rifle estilhaçador dos Eldar Sombrios (refs/58-runtime-warrior-de.rar)."),
	"dark_eldar_klaive": ("dark_eldar", "klaive", "Klaive, a espada do Íncubo (refs/58-runtime-warrior-de.rar)."),
}

# Personagens com o esqueleto bípede: actor -> (civ, malha, arma ou None,
# animações, comentário). Animações: "<grupo>/<estilo>", "<grupo>" ou
# "<estilo>"; grupo = animações escaladas (o "anim_scale" de cada um em
# tools/models/rig_infantry.py), estilo = conjunto de STYLES (sem estilo: fuzil).
ART_UNITS = {
	"salamander_marine": ("marines", "salamander_marine", "marines_bolter", "astartes",
		"Space Marine dos Salamanders (mochila de salto) com bolter (refs/novos/space-marine(1).zip)."),
	"salamander_marine_flamer": ("marines", "salamander_marine", "marines_heavy_flamer", "astartes",
		"Space Marine dos Salamanders com o lança-chamas pesado."),
	"marine_mk7": ("marines", "marine_mk7", "marines_bolter", "astartes",
		"Space Marine com armadura MK7 (refs/yye9q4mtg8w0-runtime.zip, figura do Poser) com bolter."),
	"marine_mk7_assault": ("marines", "marine_mk7", "marines_chainsword", "astartes/sword_2h",
		"Space Marine MK7 de assalto, com a espada-serra."),
	"cataphractii_terminator": ("marines", "cataphractii_terminator", "tripo_marines_storm_bolter", "terminator_storm",
		"Exterminador Cataphractii dos Red Hunters (refs/red-hunters-cataphractii-terminator.zip) com bolter de assalto."),
	"dreadnought": ("marines", "dreadnought", None, "walker",
		"Dreadnought (refs/dreadnouth.zip): caminhante; o sarcófago e as armas vão inteiros com o quadril."),
	"imperial_battle_mech": ("imperial", "imperial_battle_mech", None, "walker",
		"Mech de batalha bípede (refs/tripo_convert_84259097-*.zip)."),
	"imperial_heavy_mech": ("imperial", "imperial_heavy_mech", None, "walker",
		"Mech pesado com lançador de mísseis e canhão nos ombros (refs/tripo_convert_89d1087d-*.zip)."),
	"dark_eldar_warrior": ("dark_eldar", "dark_eldar_warrior", "dark_eldar_splinter_rifle", None,
		"Guerreiro dos Eldar Sombrios com rifle estilhaçador (refs/58-runtime-warrior-de.rar)."),
	"dark_eldar_incubus": ("dark_eldar", "dark_eldar_incubus", "dark_eldar_klaive", "blade_1h",
		"Íncubo dos Eldar Sombrios com a klaive (refs/58-runtime-warrior-de.rar)."),
	"dark_eldar_wych": ("dark_eldar", "dark_eldar_wych", "dark_eldar_klaive", "blade_1h",
		"Wych dos Eldar Sombrios (refs/79-runtime-wych-sucubus-dark-eldar.rar)."),
	"dark_eldar_yvraine": ("dark_eldar", "dark_eldar_yvraine", "dark_eldar_klaive", "blade_1h",
		"Yvraine (refs/92-runtime-yvraine-dark-eldar.rar)."),
	"chaos_daemon": ("chaos", "chaos_daemon", None, "terminator/brute",
		"Demônio do Caos (refs/tripo_convert_71fd91c1-*.zip); garras presas às mãos."),
	"chaos_zombie": ("chaos", "chaos_zombie", None, "brute",
		"Zumbi da peste (refs/zombie.zip)."),
}

# Prédios avulsos (sem kit de papéis): actor em structures/<civ>/<nome>.
ART_STRUCTURES = {
	"imperial": {
		"cathedral": ("imperial_cathedral", "Catedral gótica (refs/wh40k-athedral-draft.zip): maravilha."),
		"cathedral_colossal": ("imperial_cathedral_colossal", "Catedral colossal (refs/bsp-colossal-gothic-cathedral.zip): maravilha."),
		"barracks_long": ("imperial_barracks_long", "Quartel comprido (refs/barracks.zip)."),
	},
}
ART_KITS = (("eldar", "Eldar", ELDAR_ROLES), ("dark_eldar", "Eldar Sombrios", ELDAR_ROLES),
	("chaos", "Caos", ELDAR_ROLES + ("monument", "warp_gate")))

# Veículos sem esqueleto (deslizam): actor em vehicle/<civ>/<nome>.
ART_VEHICLES = {
	"imperial_field_gun": ("imperial", "Canhão de campanha sobre rodas (refs/turret.zip)."),
}


def weapon_actor(name, civ, model, comment):
	write("art/actors/props/units/weapons/%s.xml" % name, XML + HEADER + '''<!-- %s
     Cano (ou lâmina) para -Y, origem na empunhadura (attachpoint weapon_R).
     Malha e textura: tools/models/export_models.py (%s). -->
<actor version="1">
	<castshadow/>
	<group>
		<variant frequency="1" name="Base">
			<mesh>props/%s/%s.dae</mesh>
			<textures>
				<texture file="props/%s/%s.png" name="baseTex"/>
			</textures>
		</variant>
	</group>
	<material>basic_trans.xml</material>
</actor>
''' % (comment, model, civ, model, civ, model))


def art_only_actors():
	for name, (civ, model, comment) in ART_WEAPONS.items():
		if model in REPORT:
			weapon_actor(name, civ, model, comment)
	style_variants()
	for name, (civ, model, weapon, anims, comment) in ART_UNITS.items():
		if model not in REPORT:
			continue
		group, style = None, "rifle"
		for part in (anims or "").split("/"):
			if part in STYLES or part == "walker" or part in OWN_STYLES:
				style = part
			elif part:
				group = part
		infantry_actor(civ, name, model, comment, "relax_1",
			"props/units/weapons/%s.xml" % weapon if weapon else None, group, style)
	for civ, label, roles in ART_KITS:
		for role in roles:
			model = "%s_%s" % (civ, role)
			if model not in REPORT:
				continue
			write("art/actors/structures/%s/%s.xml" % (civ, role), ART_ONLY_STRUCTURE % (
				HEADER, "%s: prédio do kit do Dawn of War no papel %s (ainda sem civ)." % (label, role), model, civ, model, civ, model))
	for civ, table in ART_STRUCTURES.items():
		for role, (model, comment) in table.items():
			if model in REPORT:
				write("art/actors/structures/%s/%s.xml" % (civ, role), ART_ONLY_STRUCTURE % (
					HEADER, comment + " Ainda sem papel.", model, civ, model, civ, model))
	for name, (civ, comment) in ART_VEHICLES.items():
		if name in REPORT:
			vehicle_actor(civ, name, comment + " Ainda sem unidade.", flash="projectile" in REPORT[name].get("props", {}))
	if "escape_pod" in REPORT:
		write("art/actors/props/special/imperial_escape_pod.xml", XML + HEADER + '''<!-- Cápsula de fuga Lucisus (refs/lucisus-escape-pod-green-variant.zip).
     Malha e textura: tools/models/export_models.py (escape_pod). -->
<actor version="1">
	<castshadow/>
	<group>
		<variant name="Base">
			<mesh>props/imperial/escape_pod.dae</mesh>
			<textures>
				<texture file="props/imperial/escape_pod.png" name="baseTex"/>
			</textures>
		</variant>
	</group>
	<material>player_trans.xml</material>
</actor>
''')


def bolts():
	"""Disparos de laser: o traçante de fuzil do mars_wars recolorido
	(textura e brilho) em vermelho (lasgun) e verde (gauss)."""
	tracer = open(source("art/actors/props/units/weapons/ammo/tracer_rifle.xml"), encoding="utf-8").read()
	glow = open(source("art/particles/tracer_glow_rifle.xml"), encoding="utf-8").read()
	image = Image.open(source("art/textures/skins/props/tracer_rifle.png")).convert("RGBA")
	for name, rgb, label in (("las_bolt", (1.0, 0.18, 0.10), "vermelho do lasgun"), ("gauss_bolt", (0.25, 1.0, 0.35), "verde do gauss"),
			("pulse_bolt", (0.30, 0.75, 1.0), "azul do pulso Tau")):
		r, g, b, a = image.split()
		lum = Image.merge("RGB", (r, g, b)).convert("L")
		tinted = Image.merge("RGBA", tuple(lum.point(lambda v, k=k: min(255, int(v * k * 1.15))) for k in rgb) + (a,))
		os.makedirs(os.path.join(MOD, "art/textures/skins/props"), exist_ok=True)
		tinted.save(os.path.join(MOD, "art/textures/skins/props/%s.png" % name))
		text = tracer.replace("props/tracer_rifle.png", "props/%s.png" % name).replace("particle/tracer_glow_rifle.xml", "particle/%s_glow.xml" % name)
		text = text.replace("<actor", "<!-- Disparo %s (o traçante de fuzil do mars_wars recolorido). -->\n<actor" % label, 1)
		write("art/actors/props/units/weapons/ammo/%s.xml" % name, text.replace(XML, XML + HEADER, 1) if text.startswith(XML) else HEADER + text)
		part = glow
		for channel, value in zip("rgb", rgb):
			part = __import__("re").sub(r'(<constant name="color\.%s" value=")[^"]*(")' % channel, r"\g<1>%.2f\g<2>" % value, part)
		write("art/particles/%s_glow.xml" % name, part)
		write("art/actors/particle/%s_glow.xml" % name, XML + HEADER + '''<actor version="1">
  <group>
    <variant name="Base">
      <particles file="%s_glow.xml"/>
    </variant>
  </group>
  <material>basic_trans.xml</material>
</actor>
''' % name)


# ------------------------------------------------------------- civilizações
# Estrutura -> (modelo, pai, nome, dica, custo (req, energia, tempo), extra).
# "extra" é XML acrescentado ao template (treino, poderes, ataques...).
FOUNDATIONS = [2, 3, 4, 5, 6, 7, 8, 9]


def foundation(w, d):
	n = min(FOUNDATIONS, key=lambda k: abs(k * 5 - max(w, d)))
	return "structures/fndn_%dx%d.xml" % (n, n)


def trainer(units):
	return '  <Trainer>\n    <Entities datatype="tokens" replace="">\n%s    </Entities>\n  </Trainer>\n' % "".join(
		"      %s\n" % u for u in units)


def population(n):
	return "  <Population>\n    <Bonus>%d</Bonus>\n  </Population>\n" % n


def requires(tech):
	return '    <Requirements>\n      <Techs datatype="tokens" replace="">%s</Techs>\n    </Requirements>\n' % tech


def tower_attack(name, pierce, crush, rng, repeat, preferred, ammo, origin=3, arrows=None, prepare=None, minrange=None, sound=None):
	out = "  <Attack>\n    <Ranged>\n      <AttackName>%s</AttackName>\n      <Damage>\n        <Pierce>%s</Pierce>\n        <Crush>%s</Crush>\n      </Damage>\n" % (
		name, pierce, crush)
	out += "      <MaxRange>%s</MaxRange>\n" % rng
	if minrange is not None:
		out += "      <MinRange>%s</MinRange>\n" % minrange
	if prepare is not None:
		out += "      <PrepareTime>%d</PrepareTime>\n" % prepare
	out += "      <RepeatTime>%d</RepeatTime>\n" % repeat
	out += "      <Origin>\n        <X>0</X>\n        <Y>%s</Y>\n        <Z>0</Z>\n      </Origin>\n" % origin
	out += '      <PreferredClasses datatype="tokens" replace="">%s</PreferredClasses>\n' % preferred
	out += ("      <Projectile>\n        <ActorName>%s</ActorName>\n        <ImpactActorName>%s</ImpactActorName>\n"
		"        <ImpactAnimationLifetime>0.6</ImpactAnimationLifetime>\n        <Speed>%s</Speed>\n        <Spread>%s</Spread>\n"
		"        <Gravity>9.81</Gravity>\n      </Projectile>\n    </Ranged>\n  </Attack>\n") % (ammo["projectile"], ammo["impact"], ammo["speed"], ammo["spread"])
	if arrows:
		out += "  <BuildingAI>\n    <DefaultArrowCount>%d</DefaultArrowCount>\n    <MaxArrowCount>%d</MaxArrowCount>\n  </BuildingAI>\n" % arrows
	return out + sounds(sound or LASER_SOUND)


def power(kind, cooldown, template=None, name=None, tooltip=None, tech=None, battalions=None, extra=""):
	out = "    <%s>\n      <Cooldown>%d</Cooldown>\n" % (kind, cooldown)
	if template:
		out += "      <Template>%s</Template>\n" % template
	if battalions:
		out += '      <Battalion datatype="tokens">%s</Battalion>\n' % " ".join(battalions)
	if tech:
		out += "      <RequiredTechnology>%s</RequiredTechnology>\n" % tech
	if name:
		out += "      <Name>%s</Name>\n" % name
	if tooltip:
		out += "      <Tooltip>%s</Tooltip>\n" % tooltip
	return out + extra + "    </%s>\n" % kind


def powers(*items):
	return "  <AirSupportProvider>\n%s  </AirSupportProvider>\n" % "".join(items)


CIVIC_TECHS = '''  <Researcher>
    <Technologies datatype="tokens" replace="">
      phase_town_{civ}
      phase_city_{civ}
      worker_limit_01
      worker_limit_02
      worker_limit_03
      unlock_shared_los
      unlock_spies
      spy_counter
    </Technologies>
  </Researcher>
'''
FORGE_TECHS = '''  <Researcher>
    <Technologies datatype="tokens" replace="">
      soldier_attack_ranged_01
      soldier_attack_ranged_02
      soldier_attack_ranged_03
      soldier_attack_melee_01
      soldier_attack_melee_02
      soldier_attack_melee_03
      soldier_resistance_hack_01
      soldier_resistance_hack_02
      soldier_resistance_hack_03
      soldier_resistance_pierce_01
      soldier_resistance_pierce_02
      soldier_resistance_pierce_03
      archer_attack_spread
    </Technologies>
  </Researcher>
'''
MARKET_TECHS = '''  <Researcher>
    <Technologies datatype="tokens" replace="">
      trader_health
      trade_gain_01
      trade_gain_02
      trade_commercial_treaty
    </Technologies>
  </Researcher>
'''


# ------------------------------------------------------------------ bases
# Base dos prédios: um patamar que desce para dentro do chão. O motor não
# aplaina o terreno; em encosta o prédio parece assentado num corte do morro.
# A profundidade cobre o desnível permitido pela obra (mesma fórmula de
# MaxGroundDrop em simulation/components/ZZ_BuildSlope.js) mais uma folga.
PLINTH_LIP = 0.15      # altura da borda acima do chão plano
PLINTH_BATTER = 0.12   # quanto a parede abre para fora a cada unidade que desce


def max_ground_drop(size):
	return max(3.0, min(10.0, 2.0 + 0.2 * size))


def plinth_mesh(path, w, d, depth):
	"""Patamar octogonal (retângulo de cantos chanfrados) de w x d, do chão
	(z = PLINTH_LIP) até z = -depth, gravado como .dae (Z para cima)."""
	import math as m
	c = 0.18 * min(w, d)
	hw, hd = w / 2.0, d / 2.0
	ring = [(hw - c, -hd), (hw, -hd + c), (hw, hd - c), (hw - c, hd), (-hw + c, hd), (-hw, hd - c), (-hw, -hd + c), (-hw + c, -hd)]
	pos, nor, uv, tris = [], [], [], []

	def vert(p, n, t):
		pos.append(p)
		nor.append(n)
		uv.append(t)
		return len(pos) - 1

	tile = 8.0
	# Tampo: leque a partir do centro.
	centre = vert((0, 0, PLINTH_LIP), (0, 0, 1), (0.5, 0.5))
	top = [vert((x, y, PLINTH_LIP), (0, 0, 1), (x / tile, y / tile)) for x, y in ring]
	for i in range(len(ring)):
		tris.append((centre, top[i], top[(i + 1) % len(ring)]))
	# Paredes: abrem para fora ao descer.
	run = 0.0
	for i in range(len(ring)):
		(x0, y0), (x1, y1) = ring[i], ring[(i + 1) % len(ring)]
		ex, ey = y1 - y0, -(x1 - x0)
		length = m.hypot(ex, ey)
		nx, ny = ex / length, ey / length
		grow = depth * PLINTH_BATTER

		def out(x, y):
			r = m.hypot(x, y) or 1.0
			return x + x / r * grow * 1.4, y + y / r * grow * 1.4

		bx0, by0 = out(x0, y0)
		bx1, by1 = out(x1, y1)
		n = (nx, ny, PLINTH_BATTER)
		a0 = vert((x0, y0, PLINTH_LIP), n, (run / tile, 0))
		a1 = vert((x1, y1, PLINTH_LIP), n, ((run + length) / tile, 0))
		b1 = vert((bx1, by1, -depth), n, ((run + length) / tile, (depth + PLINTH_LIP) / tile))
		b0 = vert((bx0, by0, -depth), n, (run / tile, (depth + PLINTH_LIP) / tile))
		tris += [(a0, b0, b1), (a0, b1, a1)]
		run += length
	# Os triângulos acima estão em sentido anti-horário vistos de fora.
	fl = lambda a: " ".join("%.4f" % v for t in a for v in t)
	idx = " ".join("%d %d %d" % (i, i, i) for tri in tris for i in tri)
	write(path, '''<?xml version="1.0" encoding="utf-8"?>
<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">
  <asset><unit name="meter" meter="1"/><up_axis>Z_UP</up_axis></asset>
  <library_geometries>
    <geometry id="base-mesh" name="base">
      <mesh>
        <source id="base-pos"><float_array id="base-pos-a" count="%d">%s</float_array>
          <technique_common><accessor source="#base-pos-a" count="%d" stride="3"><param name="X" type="float"/><param name="Y" type="float"/><param name="Z" type="float"/></accessor></technique_common></source>
        <source id="base-nor"><float_array id="base-nor-a" count="%d">%s</float_array>
          <technique_common><accessor source="#base-nor-a" count="%d" stride="3"><param name="X" type="float"/><param name="Y" type="float"/><param name="Z" type="float"/></accessor></technique_common></source>
        <source id="base-uv"><float_array id="base-uv-a" count="%d">%s</float_array>
          <technique_common><accessor source="#base-uv-a" count="%d" stride="2"><param name="S" type="float"/><param name="T" type="float"/></accessor></technique_common></source>
        <vertices id="base-vtx"><input semantic="POSITION" source="#base-pos"/></vertices>
        <triangles count="%d">
          <input semantic="VERTEX" source="#base-vtx" offset="0"/>
          <input semantic="NORMAL" source="#base-nor" offset="1"/>
          <input semantic="TEXCOORD" source="#base-uv" offset="2" set="0"/>
          <p>%s</p>
        </triangles>
      </mesh>
    </geometry>
  </library_geometries>
  <library_visual_scenes>
    <visual_scene id="Scene" name="Scene">
      <node id="base" name="base" type="NODE"><instance_geometry url="#base-mesh"/></node>
    </visual_scene>
  </library_visual_scenes>
  <scene><instance_visual_scene url="#Scene"/></scene>
</COLLADA>
''' % (len(pos) * 3, fl(pos), len(pos), len(nor) * 3, fl([tuple(v / max(1e-6, m.sqrt(sum(c * c for c in n))) for v in n) for n in nor]),
		len(nor), len(uv) * 2, fl(uv), len(uv), len(tris), idx))


def plinth_texture(civ, style):
	"""Textura repetida das bases (256 x 256): concreto, pedra negra com veios
	verdes ou placas ocre, com um pouco de ruído."""
	import random
	rnd = random.Random(civ)
	size = 256
	base, dark, line = style
	img = Image.new("RGB", (size, size), base)
	px = img.load()
	for y in range(size):
		for x in range(size):
			k = 1.0 + (rnd.random() - 0.5) * 0.10
			px[x, y] = tuple(int(min(255, c * k)) for c in base)
	draw = ImageDraw.Draw(img)
	# Juntas de placas (a cada 64 px) e manchas.
	for i in range(0, size, 64):
		draw.line([(i, 0), (i, size)], fill=dark, width=2)
		draw.line([(0, i), (size, i)], fill=dark, width=2)
	for _ in range(14):
		x, y, r = rnd.randrange(size), rnd.randrange(size), rnd.randrange(10, 40)
		draw.ellipse((x - r, y - r, x + r, y + r), fill=tuple(int(c * 0.9) for c in base))
	if line:
		for i in range(32, size, 64):
			draw.line([(i, 0), (i, size)], fill=line, width=1)
	img = img.filter(ImageFilter.GaussianBlur(0.8))
	path = os.path.join(MOD, "art/textures/skins/structural/%s/base.png" % civ)
	os.makedirs(os.path.dirname(path), exist_ok=True)
	img.save(path)


PLINTH_ACTOR = '''<?xml version="1.0" encoding="utf-8"?>
%s<!-- Base de %s: patamar que desce para dentro do chão (gen_civs.py, plinth). -->
<actor version="1">
	<castshadow/>
	<group>
		<variant frequency="1" name="Base">
			<mesh>structural/%s/base_%s.dae</mesh>
			<textures>
				<texture file="structural/%s/base.png" name="baseTex"/>
			</textures>
		</variant>
	</group>
	<material>basic_trans.xml</material>
</actor>
'''


def plinth(civ, name, generic, w, d):
	depth = max_ground_drop(max(w, d)) + 2.0
	plinth_mesh("art/meshes/structural/%s/base_%s.dae" % (civ, name), w, d, depth)
	write("art/actors/structures/%s/base_%s.xml" % (civ, name), PLINTH_ACTOR % (HEADER, generic, civ, name, civ))
	return '\t\t\t<props>\n\t\t\t\t<prop actor="structures/%s/base_%s.xml" attachpoint="root"/>\n\t\t\t</props>\n' % (civ, name)


def structures(civ, table):
	for name, s in table.items():
		model = s["model"]
		w, d, h = box(model)
		extra = s.get("extra", "")
		req, en, time = s["cost"]
		out = XML + HEADER + "<!-- %s -->\n<Entity parent=\"%s\">\n" % (s["comment"], s["parent"])
		out += cost(req, en, None, time)
		out += ('  <Footprint replace="">\n    <Square width="%.1f" depth="%.1f"/>\n    <Height>%.1f</Height>\n  </Footprint>\n'
			'  <Obstruction>\n    <Static width="%.1f" depth="%.1f"/>\n  </Obstruction>\n') % (w + 1.0, d + 1.0, h, max(2.0, w - 1.0), max(2.0, d - 1.0))
		if s.get("hp"):
			out += "  <Health>\n    <Max>%d</Max>\n  </Health>\n" % s["hp"]
		out += "  <Identity>\n    <Civ>%s</Civ>\n    <GenericName>%s</GenericName>\n    <SpecificName>%s</SpecificName>\n" % (civ, s["generic"], s["specific"])
		out += "    <Tooltip>%s</Tooltip>\n    <Icon>structures/%s/%s.png</Icon>\n" % (s["tooltip"], civ, model)
		out += s.get("identity", "")
		if s.get("phase"):
			out += requires(s["phase"])
		out += "  </Identity>\n"
		out += extra
		out += "  <StatusBars>\n    <HeightOffset>%.1f</HeightOffset>\n  </StatusBars>\n" % (h + 3.0)
		out += "  <VisualActor>\n    <Actor>structures/%s/%s.xml</Actor>\n    <FoundationActor>%s</FoundationActor>\n  </VisualActor>\n</Entity>\n" % (
			civ, name, foundation(w, d))
		write("simulation/templates/structures/%s/%s.xml" % (civ, name), out)
		props = plinth(civ, name, s["generic"], w + 1.0, d + 1.0)
		write("art/actors/structures/%s/%s.xml" % (civ, name), STRUCTURE_ACTOR % (HEADER, s["generic"] + ": " + s["comment"], model, civ, model,
			props, civ, model))


def turret_point(civ, model, template):
	m = REPORT[model + "_turret"]["mount"]
	return '''  <TurretHolder>
    <TurretPoints>
      <Turret>
        <!-- X = lado, Y = altura, Z = frente: "mount" de tools/models/export_report.json
             (X = -x, Y = z, Z = -y). -->
        <X>%.2f</X>
        <Y>%.2f</Y>
        <Z>%.2f</Z>
        <Template>units/%s/%s_turret</Template>
        <Angle>180.00</Angle>
        <Ejectable>false</Ejectable>
      </Turret>
    </TurretPoints>
  </TurretHolder>
''' % (-m[0] + 0.0, m[2], -m[1] + 0.0, civ, template)


def garrison(n):
	return ('  <GarrisonHolder>\n    <Max>%d</Max>\n    <EjectHealth>0</EjectHealth>\n'
		'    <EjectClassesOnDestroy datatype="tokens">Infantry Support</EjectClassesOnDestroy>\n'
		'    <List datatype="tokens">Infantry Support</List>\n    <BuffHeal>0</BuffHeal>\n    <LoadingRange>10</LoadingRange>\n'
		"  </GarrisonHolder>\n") % n


def vehicle_footprint(model):
	w, d, h = box(model)
	return ('  <Footprint replace="">\n    <Square width="%.1f" depth="%.1f"/>\n    <Height>%.1f</Height>\n'
		"    <MaxSpawnDistance>10</MaxSpawnDistance>\n  </Footprint>\n" % (w, d, h))


def vehicles(civ, table):
	for name, v in table.items():
		model = v["model"]
		w, d, h = box(model)
		out = XML + HEADER + "<!-- %s -->\n<Entity parent=\"template_unit_vehicle_landvehicle\">\n" % v["comment"]
		out += v["attack"]() if v.get("attack") else '  <Attack disable=""/>\n'
		req, en, pop, time = v["cost"]
		out += cost(req, en, pop, time) + vehicle_footprint(model)
		if v.get("garrison"):
			out += garrison(v["garrison"])
		out += "  <Health>\n    <Max>%d</Max>\n" % v["hp"]
		if v.get("regen"):
			out += "    <RegenRate>%s</RegenRate>\n" % v["regen"]
		out += "  </Health>\n"
		out += "  <Identity>\n    <Civ>%s</Civ>\n    <GenericName>%s</GenericName>\n    <SpecificName>%s</SpecificName>\n" % (civ, v["generic"], v["specific"])
		out += "    <Tooltip>%s</Tooltip>\n    <Icon>units/%s/%s.png</Icon>\n" % (v["tooltip"], civ, model)
		if v.get("phase"):
			out += '    <Requirements>\n      <Techs datatype="tokens">%s</Techs>\n    </Requirements>\n' % v["phase"]
		out += "  </Identity>\n"
		if v.get("armor"):
			out += ("  <Resistance>\n    <Entity>\n      <Damage>\n        <Hack op=\"add\">%d</Hack>\n        <Pierce op=\"add\">%d</Pierce>\n"
				"        <Crush op=\"add\">%d</Crush>\n      </Damage>\n    </Entity>\n  </Resistance>\n") % v["armor"]
		if v.get("attack"):
			out += sounds(v.get("sound", LASER_SOUND))
		if v.get("turret"):
			out += turret_point(civ, model, name)
		out += "  <UnitMotion>\n    <WalkSpeed>%s</WalkSpeed>\n  </UnitMotion>\n" % v["speed"]
		out += "  <VehicleSound>\n    <MoveSound>actor/vehicle/engine_%s.xml</MoveSound>\n    <Interval>%d</Interval>\n  </VehicleSound>\n" % (
			"tracked" if v.get("tracks", True) else "wheeled", 1450)
		out += "  <VehicleSeparation>\n    <Radius>%.1f</Radius>\n  </VehicleSeparation>\n" % max(2.0, min(w, d) * 0.65)
		if v.get("tracks", True):
			offset = REPORT[model]["props"].get("w_01", [w * 0.4])[0]
			out += ("  <TrackMarks>\n    <Template>special/tracks/track_tracked</Template>\n    <Offset>%.2f</Offset>\n    <Spacing>2.6</Spacing>\n"
				"    <Lifetime>10</Lifetime>\n  </TrackMarks>\n") % abs(offset)
		else:
			out += '  <TrackMarks disable=""/>\n'
		out += "  <VisualActor>\n    <Actor>vehicle/%s/%s.xml</Actor>\n  </VisualActor>\n</Entity>\n" % (civ, model)
		write("simulation/templates/units/%s/%s.xml" % (civ, name), out)
		vehicle_actor(civ, model, v["comment"], dust=v.get("tracks", True), flash=bool(v.get("attack")))
		if v.get("turret"):
			write("simulation/templates/units/%s/%s_turret.xml" % (civ, name), XML + HEADER + '''<!-- Torre de units/%s/%s: é ela que atira; o casco só anda. -->
<Entity parent="template_unit_vehicle_turret">
%s%s  <Identity>
    <Civ>%s</Civ>
    <GenericName>Torre do %s</GenericName>
    <SpecificName>Torre do %s</SpecificName>
  </Identity>
%s  <VisualActor>
    <Actor>vehicle/%s/%s_turret.xml</Actor>
  </VisualActor>
</Entity>
''' % (civ, name, cost(0, 0), v["turret_attack"](), civ, v["specific"], v["specific"], sounds(v.get("turret_sound", LASER_SOUND)), civ, model))
			vehicle_actor(civ, model + "_turret", "Torre do " + v["specific"] + ".", texture=model, dust=False, flash=True)


def aircraft(civ, table):
	for name, a in table.items():
		model = a["model"]
		out = XML + HEADER + "<!-- %s -->\n<Entity parent=\"template_unit_aircraft\">\n" % a["comment"]
		out += a["attack"]()
		out += '  <BuildingAI disable=""/>\n'
		req, en, pop, time = a["cost"]
		out += cost(req, en, pop, time) + vehicle_footprint(model)
		if a.get("garrison"):
			out += garrison(a["garrison"])
		out += "  <Health>\n    <Max>%d</Max>\n  </Health>\n" % a["hp"]
		out += "  <Identity>\n    <Civ>%s</Civ>\n    <GenericName>%s</GenericName>\n    <SpecificName>%s</SpecificName>\n" % (civ, a["generic"], a["specific"])
		out += "    <Tooltip>%s</Tooltip>\n    <Icon>units/%s/%s.png</Icon>\n" % (a["tooltip"], civ, model)
		out += '    <Classes datatype="tokens">Helicopter</Classes>\n'
		if a.get("phase"):
			out += '    <Requirements>\n      <Techs datatype="tokens">%s</Techs>\n    </Requirements>\n' % a["phase"]
		out += "  </Identity>\n"
		out += sounds(LASER_SOUND, "attack/impact/siegeprojectilehit.xml")
		# Decolagem vertical (VTOL): voa como os helicópteros do mars_wars.
		out += '''  <UnitMotionFlying>
    <MaxSpeed>26.0</MaxSpeed>
    <StationaryDistance>50</StationaryDistance>
    <TakeoffSpeed>8.0</TakeoffSpeed>
    <LandingSpeed>7.0</LandingSpeed>
    <AccelRate>14.0</AccelRate>
    <SlowingRate>10.0</SlowingRate>
    <BrakingRate>24.0</BrakingRate>
    <TurnRate>5.0</TurnRate>
    <OvershootTime>0.35</OvershootTime>
    <FlyingHeight>20.0</FlyingHeight>
    <ClimbRate>8.0</ClimbRate>
  </UnitMotionFlying>
  <VehicleSound>
    <MoveSound>actor/warsounds/heli_template.xml</MoveSound>
    <Interval>1950</Interval>
  </VehicleSound>
  <VerticalFlight>
    <LandDelay>6</LandDelay>
  </VerticalFlight>
'''
		out += "  <VisualActor>\n    <Actor>vehicle/%s/%s.xml</Actor>\n  </VisualActor>\n</Entity>\n" % (civ, model)
		write("simulation/templates/units/%s/%s.xml" % (civ, name), out)
		vehicle_actor(civ, model, a["comment"], dust=False, flash=True)


def infantry(civ, table):
	for name, u in table.items():
		parents = u.get("parents", "ranged_combat|rifle_Infantry|template_unit_champion_infantry_archer")
		out = XML + HEADER + "<!-- %s -->\n<Entity parent=\"%s\">\n" % (u["comment"], parents)
		out += "  <Attack>\n    <Melee>\n      <AttackName>%s</AttackName>\n      <Damage>\n        <Hack>%s</Hack>\n        <Pierce>%s</Pierce>\n      </Damage>\n    </Melee>\n" % u["melee"]
		rname, pierce, crush, rng, repeat, ammo = u["ranged"]
		out += ("    <Ranged>\n      <AttackName>%s</AttackName>\n      <Damage>\n        <Pierce>%s</Pierce>\n        <Crush>%s</Crush>\n      </Damage>\n"
			"      <MaxRange>%s</MaxRange>\n      <PrepareTime>300</PrepareTime>\n      <RepeatTime>%d</RepeatTime>\n      <Projectile>\n"
			"        <ActorName>%s</ActorName>\n        <Speed>%s</Speed>\n        <Spread>%s</Spread>\n        <Gravity>9.81</Gravity>\n"
			"      </Projectile>\n    </Ranged>\n  </Attack>\n") % (rname, pierce, crush, rng, repeat, ammo["projectile"], ammo["speed"], ammo["spread"])
		req, en, time = u["cost"]
		out += cost(req, en, None, time)
		if u.get("hp") or u.get("regen"):
			out += "  <Health>\n"
			if u.get("hp"):
				out += "    <Max>%d</Max>\n" % u["hp"]
			if u.get("regen"):
				out += "    <RegenRate>%s</RegenRate>\n" % u["regen"]
			out += "  </Health>\n"
		out += "  <Identity>\n    <Civ>%s</Civ>\n    <GenericName>%s</GenericName>\n    <SpecificName>%s</SpecificName>\n" % (civ, u["generic"], u["specific"])
		out += "    <Icon>units/%s/%s.png</Icon>\n" % (civ, u["model"])
		if u.get("tooltip"):
			out += "    <Tooltip>%s</Tooltip>\n" % u["tooltip"]
		out += u.get("identity", '    <Requirements disable=""/>\n')
		out += "  </Identity>\n"
		if u.get("armor"):
			out += ("  <Resistance>\n    <Entity>\n      <Damage>\n        <Hack op=\"add\">%d</Hack>\n        <Pierce op=\"add\">%d</Pierce>\n"
				"        <Crush op=\"add\">%d</Crush>\n      </Damage>\n    </Entity>\n  </Resistance>\n") % u["armor"]
		out += "  <Sound>\n    <SoundGroups>\n      <attack_ranged>%s</attack_ranged>\n    </SoundGroups>\n  </Sound>\n" % LASER_SOUND
		if u.get("speed"):
			out += '  <UnitMotion>\n    <WalkSpeed op="mul">%s</WalkSpeed>\n  </UnitMotion>\n' % u["speed"]
		out += u.get("extra", "")
		out += "  <VisualActor>\n    <Actor>units/%s/%s.xml</Actor>\n  </VisualActor>\n</Entity>\n" % (civ, name)
		write("simulation/templates/units/%s/%s.xml" % (civ, name), out)
		infantry_actor(civ, name, u["model"], u["comment"], u.get("stance", "crouched_1"), u.get("weapon"))


def icon(civ, unit):
	"""Retrato do soldado de base de um batalhão (o da malha dele)."""
	table = {"imperial": IMPERIAL, "necron": NECRON, "tau": TAU}[civ]
	return "units/%s/%s.png" % (civ, table["infantry"][unit]["model"])


def battalions(civ, table):
	"""Batalhão: o líder (este template) cria os soldados em volta ao receber
	dono (BattalionLeader). Os soldados são repostos perto do quartel."""
	for name, b in table.items():
		members = b["members"]
		spec = " ".join("units/%s/%s:%d" % (civ, m, n) for m, n in members)
		roles = " ".join("units/%s/%s:%d:front" % (civ, m, n) for m, n in members)
		req, en = b["cost"]
		write("simulation/templates/units/%s/%s.xml" % (civ, name), XML + HEADER + '''<!-- %s -->
<Entity parent="battalion_profile_%s|units/%s/%s">
  <Cost>
    <Resources replace="">
      <requisition>%d</requisition>
      <energy>%d</energy>
    </Resources>
  </Cost>
  <BattalionLeader>
    <MemberTemplates>%s</MemberTemplates>
    <MemberRoles>%s</MemberRoles>
  </BattalionLeader>
  <Trainer>
    <Entities datatype="tokens">%s</Entities>
  </Trainer>
  <Identity>
    <GenericName>%s</GenericName>
    <SpecificName>%s</SpecificName>
    <Tooltip>%s</Tooltip>
    <Icon>%s</Icon>
    <SelectionGroupName/>
%s  </Identity>
</Entity>
''' % (b["comment"], b["profile"], civ, b["leader"], req, en, spec, roles, " ".join("units/%s/%s" % (civ, m) for m, _ in members),
			b["generic"], b["specific"], b["tooltip"], icon(civ, b["leader"]), requires(b["phase"]) if b.get("phase") else ""))
		for member, _ in members:
			parent = b["member_parents"].get(member, "")
			write("simulation/templates/units/%s/%s.xml" % (civ, member), XML + HEADER + '''<!-- Soldado de units/%s/%s (criado e reposto pelo líder). -->
<Entity parent="%sbattalion_member|units/%s/%s">
  <Cost>
    <Resources replace="">
      <requisition>%d</requisition>
      <energy>%d</energy>
    </Resources>
  </Cost>
  <Identity>
    <GenericName>%s</GenericName>
    <Icon>%s</Icon>
    <SelectionGroupName>units/%s/%s</SelectionGroupName>
  </Identity>
</Entity>
''' % (civ, name, parent, civ, b["leader"], req, en + 10, b["member_name"].get(member, "Soldado do " + b["generic"]),
				icon(civ, b["leader"]), civ, name))


def worker(civ, w):
	out = XML + HEADER + "<!-- %s -->\n<Entity parent=\"template_unit_support_civilian\">\n" % w["comment"]
	out += cost(w["cost"], 0)
	out += '  <Builder>\n    <Entities datatype="tokens" replace="">\n%s    </Entities>\n  </Builder>\n' % "".join(
		"      structures/%s/%s\n" % (civ, s) for s in w["builds"])
	out += '  <ResourceGatherer disable=""/>\n'
	if w.get("footprint"):
		out += vehicle_footprint(w["model"])
	out += "  <Health>\n    <Max>%d</Max>\n  </Health>\n" % w["hp"]
	out += "  <Identity>\n    <Civ>%s</Civ>\n    <GenericName>%s</GenericName>\n    <SpecificName>%s</SpecificName>\n" % (civ, w["generic"], w["specific"])
	out += "    <Tooltip>%s</Tooltip>\n    <Icon>units/%s/%s.png</Icon>\n" % (w["tooltip"], civ, w["model"])
	if w.get("classes"):
		out += '    <Classes datatype="tokens">%s</Classes>\n' % w["classes"]
	out += "  </Identity>\n"
	out += "  <TrainingRestrictions>\n    <Category>Worker</Category>\n  </TrainingRestrictions>\n"
	out += w.get("extra", "")
	out += "  <VisualActor>\n    <Actor>%s</Actor>\n  </VisualActor>\n</Entity>\n" % w["actor"]
	write("simulation/templates/units/%s/support_worker.xml" % civ, out)
	if w.get("infantry_actor"):
		model, comment, stance, weapon = w["infantry_actor"]
		infantry_actor(civ, "support_worker", model, comment, stance, weapon)


def player(civ, p):
	write("simulation/templates/special/players/%s.xml" % civ, XML + HEADER + '''<!-- População como no mars_wars: sem casas; o limite vem das estruturas.
     Trabalhadores: 5, ampliado por tecnologias do centro (worker_limit_01/02/03).
     Economia: Requisição (centro, pontos de controle, espólio) e Energia
     (geradores, categoria Field: 4 + 2 por centro); nada é coletado no mapa. -->
<Entity parent="template_player">
  <EntityLimits>
    <Limits>
      <Worker>5</Worker>
      <Field>4</Field>
    </Limits>
    <LimitChangers>
      <Field>
        <CivCentre>2</CivCentre>
      </Field>
    </LimitChangers>
  </EntityLimits>
  <Player>
    <BarterMultiplier>
      <Buy>
        <requisition>1.0</requisition>
        <energy>1.0</energy>
      </Buy>
      <Sell>
        <requisition>1.0</requisition>
        <energy>1.0</energy>
      </Sell>
    </BarterMultiplier>
  </Player>
  <Identity>
    <Civ>%s</Civ>
    <GenericName>%s</GenericName>
    <History>%s</History>
    <Icon>emblems/emblem_%s.png</Icon>
  </Identity>
</Entity>
''' % (civ, p["name"], p["history"], civ))


def civ_json(civ, c):
	data = {
		"Code": civ,
		"Culture": civ,
		"Music": [{"File": "Juno_Protect_You.ogg", "Type": "peace"}, {"File": "Elysian_Fields.ogg", "Type": "peace"}],
		"CivBonuses": c["bonuses"],
		"WallSets": ["structures/wallset_palisade"],
		"StartEntities": c["start"],
		"AINames": c["ai_names"],
		"SkirmishReplacements": {
			"skirmish/units/default_support_female_citizen": "units/%s/support_worker" % civ,
			"skirmish/units/default_support_civilian": "units/%s/support_worker" % civ,
			"skirmish/units/default_infantry_melee_b": c["skirmish_infantry"],
			"skirmish/units/default_infantry_ranged_b": c["skirmish_infantry"],
			"skirmish/units/default_cavalry": c["skirmish_vehicle"],
			"skirmish/units/default_siege_ram": c["skirmish_vehicle"],
			"skirmish/units/default_ship_arrow": "",
			"skirmish/units/default_ship_scout": "",
			"skirmish/structures/default_house_10": "",
			"skirmish/structures/default_house_5": "",
			"skirmish/structures/default_corral": "",
			"skirmish/structures/default_fortress": "",
			"skirmish/structures/default_market": "",
			"skirmish/structures/default_temple": "",
			"skirmish/structures/default_wall_gate": "",
			"skirmish/structures/default_wall_long": "",
			"skirmish/structures/default_wall_medium": "",
			"skirmish/structures/default_wall_short": "",
			"skirmish/structures/default_wall_tower": "",
			"skirmish/structures/default_wonder": "",
			"skirmish/structures/default_farmstead": "",
		},
		"SelectableInGameSetup": True,
	}
	write("simulation/data/civs/%s.json" % civ, json.dumps(data, indent="\t", ensure_ascii=False) + "\n")


def emblem(civ, portrait, ring, glow):
	"""Emblema da civ: o retrato de uma unidade num medalhão."""
	size = 256
	out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
	draw = ImageDraw.Draw(out)
	draw.ellipse((6, 6, size - 6, size - 6), fill=ring + (255,))
	draw.ellipse((20, 20, size - 20, size - 20), fill=(18, 18, 20, 255))
	halo = Image.new("RGBA", (size, size), (0, 0, 0, 0))
	ImageDraw.Draw(halo).ellipse((48, 48, size - 48, size - 48), fill=glow + (150,))
	out.alpha_composite(halo.filter(ImageFilter.GaussianBlur(26)))
	art = Image.open(os.path.join(MOD, "art/textures/ui/session/portraits", portrait)).convert("RGBA").resize((210, 210))
	mask = Image.new("L", (size, size), 0)
	ImageDraw.Draw(mask).ellipse((20, 20, size - 20, size - 20), fill=255)
	layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
	layer.alpha_composite(art, (23, 26))
	layer.putalpha(Image.composite(layer.getchannel("A"), Image.new("L", (size, size), 0), mask))
	out.alpha_composite(layer)
	path = os.path.join(MOD, "art/textures/ui/session/portraits/emblems/emblem_%s.png" % civ)
	os.makedirs(os.path.dirname(path), exist_ok=True)
	out.save(path)


def public_image(rel):
	"""Imagem do jogo base (public.zip: a convertida, .cached.dds, se não houver a original)."""
	import glob
	import io
	import zipfile
	with zipfile.ZipFile(sorted(glob.glob("/snap/0ad/*/binaries/data/mods/public/public.zip"))[-1]) as z:
		names = set(z.namelist())
		name = rel if rel in names else rel + ".cached.dds"
		return Image.open(io.BytesIO(z.read(name))).convert("RGBA")


def waypoint_flag(civ, tint):
	"""Bandeira do ponto de reunião (props/special/common/<civ>_waypoint_flag.xml,
	que o jogo procura pela civ): a romana do jogo base, recolorida com tint
	(multiplicadores de R, G, B sobre o tom de cinza) ou como está (None)."""
	image = public_image("art/textures/skins/props/banner_romans.png")
	if tint:
		r, g, b, a = image.split()
		lum = Image.merge("RGB", (r, g, b)).convert("L")
		image = Image.merge("RGBA", tuple(lum.point(lambda v, k=k: min(255, int(v * k))) for k in tint) + (a,))
	path = os.path.join(MOD, "art/textures/skins/props/banner_%s.png" % civ)
	os.makedirs(os.path.dirname(path), exist_ok=True)
	image.save(path)
	write("art/actors/props/special/common/%s_waypoint_flag.xml" % civ, XML + HEADER + '''<actor version="1">
  <castshadow/>
  <float/>
  <group>
    <variant file="others/waypoints/base.xml" frequency="1" name="Bandeira">
      <textures>
        <texture file="props/banner_%s.png" name="baseTex"/>
        <texture file="default_norm.png" name="normTex"/>
        <texture file="null_black.dds" name="specTex"/>
      </textures>
    </variant>
  </group>
  <material>basic_trans_norm_spec.xml</material>
</actor>
''' % civ)


def minimap_circle(civ, tint):
	"""Fundo do minimapa da civ (session/icons/bkg/background_circle_<civ>.png):
	o de Roma do jogo base (só existe convertido, em .dds) com outra cor."""
	import io
	import zipfile
	zips = sorted(__import__("glob").glob("/snap/0ad/*/binaries/data/mods/public/public.zip"))
	with zipfile.ZipFile(zips[-1]) as z:
		image = Image.open(io.BytesIO(z.read("art/textures/ui/session/icons/bkg/background_circle_rome.png.cached.dds"))).convert("RGBA")
	r, g, b, a = image.split()
	lum = Image.merge("RGB", (r, g, b)).convert("L")
	out = Image.merge("RGBA", tuple(lum.point(lambda v, k=k: min(255, int(v * k))) for k in tint) + (a,))
	path = os.path.join(MOD, "art/textures/ui/session/icons/bkg/background_circle_%s.png" % civ)
	os.makedirs(os.path.dirname(path), exist_ok=True)
	out.save(path)


def special(civ, name, parent, generic, actor, comment):
	write("simulation/templates/special/%s/%s.xml" % (civ, name), XML + HEADER + '''<!-- %s -->
<Entity parent="%s">
  <Identity>
    <Civ>%s</Civ>
    <GenericName>%s</GenericName>
  </Identity>
  <VisualActor>
    <Actor>%s</Actor>
  </VisualActor>
</Entity>
''' % (comment, parent, civ, generic, actor))


def battle_mode(civs):
	"""Modo batalha: a zona de desdobramento de cada civ e o catálogo de
	unidades compráveis (simulation/data/battle_mode/army_catalog.json)."""
	for civ in civs:
		write("simulation/templates/structures/%s/battle_deploy_point.xml" % civ, XML + HEADER + '''<!-- Zona de desdobramento do modo batalha (visual da zona do mars_wars). -->
<Entity parent="template_battle_deploy_point">
  <Cost>
    <Resources replace="">
      <requisition>0</requisition>
      <energy>0</energy>
    </Resources>
  </Cost>
  <Identity>
    <Civ>%s</Civ>
    <GenericName>Zona de Desdobramento</GenericName>
    <SpecificName>Zona de Desdobramento</SpecificName>
  </Identity>
  <VisualActor>
    <Actor>structures/battle/deploy_point_mcc.xml</Actor>
  </VisualActor>
</Entity>
''' % civ)
	path = os.path.join(MOD, "simulation/data/battle_mode/army_catalog.json")
	data = json.load(open(path, encoding="utf-8"))
	data.pop("pmc", None)
	data["Civs"] = {civ: c["battle"] for civ, c in civs.items()}
	write("simulation/data/battle_mode/army_catalog.json", json.dumps(data, indent="\t", ensure_ascii=False) + "\n")


exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "civ_imperial.py"), encoding="utf-8").read())
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "civ_necron.py"), encoding="utf-8").read())
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "civ_tau.py"), encoding="utf-8").read())


def main():
	prop_actors()
	art_only_actors()
	bolts()
	for civ, c in (("imperial", IMPERIAL), ("necron", NECRON), ("tau", TAU)):
		plinth_texture(civ, c["plinth"])
		structures(civ, c["structures"])
		vehicles(civ, c.get("vehicles", {}))
		aircraft(civ, c.get("aircraft", {}))
		infantry(civ, c["infantry"])
		battalions(civ, c["battalions"])
		worker(civ, c["worker"])
		for args in c.get("specials", []):
			special(civ, *args)
		for args in c.get("extra_actors", []):
			vehicle_actor(civ, *args)
		write("simulation/templates/special/rallypoints/%s.xml" % civ, XML + HEADER +
			'<Entity parent="special/rallypoint">\n  <Identity>\n    <Civ>%s</Civ>\n  </Identity>\n</Entity>\n' % civ)
		player(civ, c["player"])
		civ_json(civ, c["civ"])
		emblem(civ, *c["emblem"])
		minimap_circle(civ, c["minimap_tint"])
		waypoint_flag(civ, c.get("flag_tint"))
		print(civ, "ok")
	battle_mode({"imperial": IMPERIAL, "necron": NECRON, "tau": TAU})


main()
