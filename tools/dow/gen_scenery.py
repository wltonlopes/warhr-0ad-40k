"""Cenário: actors, templates e aura das peças de tools/dow/scenery.py.

Lê as medidas que tools/dow/scenery_mesh.py gravou em
refs/cenario_cache/report.json e grava:
  art/actors/props/scenery/<nome>.xml
  simulation/templates/gaia/w40k/scenery/<nome>.xml
  simulation/data/auras/scenery_reliquary.json

Os pontos interativos (template_scenery_point.xml) são de Gaia, capturáveis
pela infantaria e indestrutíveis; a classe ScenePoint faz a IA mandar a
infantaria ociosa capturá-los (ZZ_AIStrategistDirector.js). MAP_DECOR diz o
que cada mapa w40k espalha (gen_maps.py junta ao tema do mapa).

Uso (na pasta do mod):  python3 tools/dow/gen_scenery.py   (gen_maps.py chama)
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scenery import SCENERY  # noqa: E402

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MARK = "Gerado por tools/dow/gen_scenery.py (tabelas em tools/dow/scenery.py)"
REPORT = os.path.join(MOD, "refs", "cenario_cache", "report.json")
T = "gaia/w40k/scenery/"


def write(rel, text):
	path = os.path.join(MOD, rel)
	os.makedirs(os.path.dirname(path), exist_ok=True)
	with open(path, "w", encoding="utf-8") as f:
		f.write(text)


# fumaça e fogo presos ao modelo (no centro: o actor não desloca props)
PROPS = {
	"ork_fort": ["particle/smoke_med.xml", "particle/flame_firepit_1.xml"],
	"titan_wreck_a": ["particle/smoke_med.xml"],
	"titan_wreck_b": ["particle/smoke_med.xml"],
	"gun_platform": ["particle/smoke_med.xml"],
	"sump_12": ["particle/smoke_med.xml"],
}

ROLE_TEXT = {
	"bunker": "Capture com a infantaria. O dono guarnece até %(garrison)d soldados de infantaria, que atiram de dentro (alcance %(range)d) e defendem a posição.",
	"relay": "Capture com a infantaria: revela uma área grande ao redor e rende 1 de Energia por segundo.",
	"depot": "Capture com a infantaria: rende 1,2 de Requisição por segundo.",
	"shrine": "Capture com a infantaria: as tropas do dono a até 50 metros ganham +2 de armadura e +10%% de velocidade de ataque.",
	"salvage": "Capture com a infantaria: a sucata rende 0,6 de Requisição e 0,6 de Energia por segundo.",
}


def actor(spec, box):
	name = spec["name"]
	props = ""
	for prop in PROPS.get(name, []):
		props += '\n\t\t\t\t<prop actor="%s" attachpoint="root"/>' % prop
	if props:
		props = "\n\t\t\t<props>%s\n\t\t\t</props>" % props
	# refeitas por scenery_refine.py: ganham relevo e brilho
	fine = os.path.exists(os.path.join(MOD, "art/textures/skins/props/scenery", name + "_norm.png"))
	maps = "".join('\n\t\t\t\t<texture file="props/scenery/%s_%s.png" name="%sTex"/>' % (name, k, k) for k in ("norm", "spec")) if fine else ""
	write("art/actors/props/scenery/%s.xml" % name, """<?xml version="1.0" encoding="utf-8"?>
<!-- %s -->
<!-- %s: modelo de impressão 3D (refs/cenario/, %s), reduzido e pintado por bake. -->
<actor version="1">
	<castshadow/>
	<group>
		<variant frequency="1" name="Base">
			<mesh>props/scenery/%s.dae</mesh>%s
			<textures>
				<texture file="props/scenery/%s.png" name="baseTex"/>%s
			</textures>
		</variant>
	</group>
	<material>%s</material>
</actor>
""" % (MARK, spec["title"], spec["src"], name, props, name, maps, "no_trans_norm_spec.xml" if fine else "default.xml"))


def decor_template(spec, box):
	w, d, h = box
	write("simulation/templates/%s%s.xml" % (T, spec["name"]), """<?xml version="1.0" encoding="utf-8"?>
<!-- %s -->
<Entity parent="template_gaia">
  <Footprint>
    <Square width="%.1f" depth="%.1f"/>
    <Height>%.1f</Height>
  </Footprint>
  <Identity>
    <GenericName>%s</GenericName>
    <Icon>gaia/geology_stone.png</Icon>
  </Identity>
  <Minimap>
    <Color r="110" g="104" b="96"/>
  </Minimap>
  <Obstruction>
    <Static width="%.1f" depth="%.1f"/>
  </Obstruction>
  <VisualActor>
    <Actor>props/scenery/%s.xml</Actor>
  </VisualActor>
</Entity>
""" % (MARK, w, d, h, spec["title"], max(1.5, w * 0.9), max(1.5, d * 0.9), spec["name"]))


def point_template(spec, box):
	w, d, h = box
	role = spec["role"]
	extra = ""
	garrison, attack_range = max(4, min(12, int(w * d / 60))), 55
	if role == "bunker":
		extra = """  <Attack>
    <Ranged>
      <AttackName>Fogo da guarnição</AttackName>
      <Damage>
        <Pierce>9</Pierce>
        <Crush>2</Crush>
      </Damage>
      <Origin>
        <X>0</X>
        <Y>%(y).1f</Y>
        <Z>0</Z>
      </Origin>
      <MaxRange>%(range)d</MaxRange>
      <MinRange>0</MinRange>
      <PrepareTime>300</PrepareTime>
      <RepeatTime>1000</RepeatTime>
      <Projectile>
        <ActorName>props/units/weapons/ammo/tracer_heavy.xml</ActorName>
        <ImpactActorName>props/units/weapons/ammo/bullet_impact.xml</ImpactActorName>
        <ImpactAnimationLifetime>0.6</ImpactAnimationLifetime>
        <Speed>260</Speed>
        <Spread>1.8</Spread>
        <Gravity>9.81</Gravity>
        <FriendlyFire>false</FriendlyFire>
        <LaunchPoint y="%(y).1f"/>
      </Projectile>
      <PreferredClasses datatype="tokens">Human</PreferredClasses>
    </Ranged>
  </Attack>
  <BuildingAI>
    <DefaultArrowCount>0</DefaultArrowCount>
    <MaxArrowCount>%(garrison)d</MaxArrowCount>
    <GarrisonArrowMultiplier>1</GarrisonArrowMultiplier>
    <GarrisonArrowClasses>Infantry</GarrisonArrowClasses>
  </BuildingAI>
  <GarrisonHolder>
    <Max>%(garrison)d</Max>
    <EjectHealth>0</EjectHealth>
    <EjectClassesOnDestroy datatype="tokens">Unit</EjectClassesOnDestroy>
    <List datatype="tokens">Infantry</List>
    <BuffHeal>1</BuffHeal>
    <LoadingRange>4</LoadingRange>
  </GarrisonHolder>
  <Sound>
    <SoundGroups>
      <attack_ranged>attack/weapon/machine_gun.xml</attack_ranged>
    </SoundGroups>
  </Sound>
""" % dict(y=h * 0.6, range=attack_range, garrison=garrison)
	elif role == "relay":
		extra = """  <ResourceTrickle>
    <Rates>
      <energy>1.0</energy>
    </Rates>
    <Interval>1000</Interval>
  </ResourceTrickle>
"""
	elif role == "depot":
		extra = """  <ResourceTrickle>
    <Rates>
      <requisition>1.2</requisition>
    </Rates>
    <Interval>1000</Interval>
  </ResourceTrickle>
"""
	elif role == "salvage":
		extra = """  <ResourceTrickle>
    <Rates>
      <requisition>0.6</requisition>
      <energy>0.6</energy>
    </Rates>
    <Interval>1000</Interval>
  </ResourceTrickle>
"""
	elif role == "shrine":
		extra = """  <Auras datatype="tokens" replace="">scenery_reliquary</Auras>
"""
	vision = {"relay": 110, "bunker": 60}.get(role, 40)
	tip = ROLE_TEXT[role] % dict(garrison=garrison, range=attack_range)
	write("simulation/templates/%s%s.xml" % (T, spec["name"]), """<?xml version="1.0" encoding="utf-8"?>
<!-- %s -->
<Entity parent="template_scenery_point">
%s  <Footprint replace="">
    <Square width="%.1f" depth="%.1f"/>
    <Height>%.1f</Height>
  </Footprint>
  <Identity>
    <GenericName>%s</GenericName>
    <SpecificName>%s</SpecificName>
    <Tooltip>%s</Tooltip>
  </Identity>
  <Obstruction>
    <Static width="%.1f" depth="%.1f"/>
  </Obstruction>
  <StatusBars>
    <HeightOffset>%.1f</HeightOffset>
  </StatusBars>
  <Vision>
    <Range>%d</Range>
  </Vision>
  <VisualActor>
    <Actor>props/scenery/%s.xml</Actor>
  </VisualActor>
</Entity>
""" % (MARK, extra, w, d, h, spec["title"], spec["title"], tip, max(1.5, w * 0.9), max(1.5, d * 0.9), h + 3, vision, spec["name"]))


def aura():
	write("simulation/data/auras/scenery_reliquary.json", json.dumps({
		"type": "range",
		"radius": 50,
		"affects": ["Unit"],
		"affectedPlayers": ["Player"],
		"modifications": [
			{"value": "Resistance/Entity/Damage/Hack", "add": 2},
			{"value": "Resistance/Entity/Damage/Pierce", "add": 2},
			{"value": "Resistance/Entity/Damage/Crush", "add": 2},
			{"value": "Attack/Ranged/RepeatTime", "multiply": 0.9},
			{"value": "Attack/Melee/RepeatTime", "multiply": 0.9},
		],
		"auraName": "Bênção do relicário",
		"auraDescription": "Tropas a até 50 metros: +2 de armadura e +10% de velocidade de ataque.",
		"overlayIcon": "art/textures/ui/session/auras/attack_bonus.png",
	}, ensure_ascii=False, indent="\t") + "\n")


# O que cada mapa w40k espalha (o gerador world.js cuida das distâncias).
D = lambda n, lo, hi, **kw: dict(t=T + n, count=[lo, hi], **kw)
POINTS = dict(avoidPlayer=18, gap=16)
MAP_DECOR = {
	"hive_ruins": [D("relay", 1, 2, **POINTS), D("chapel_tower", 1, 2, **POINTS), D("reliquary", 0, 1, avoidPlayer=22, gap=20),
		D("supply_stack", 1, 2, **POINTS), D("supply_stack_pipes", 0, 1, **POINTS), D("gothic_ruin_corner", 2, 4, **POINTS),
		D("palace_ruin", 0, 1, avoidPlayer=22, gap=16), D("ruined_block_a", 2, 5, where="hive", gap=4), D("ruined_block_b", 2, 5, where="hive", gap=4),
		D("medieval_ruin", 2, 4, where="hive", gap=3)]
		+ [D("gothic_wall_" + p, 2, 6, where="hive", gap=2) for p in ("01", "02", "03", "04", "06", "09", "13", "16", "17")]
		+ [D("scatter_" + p, 2, 6, where="hive", gap=2) for p in ("00", "01", "02", "03", "04", "05", "06", "07")]
		+ [D("hive_block_" + p, 1, 3, where="hive", gap=3) for p in ("00", "01", "02", "03", "04")]
		+ [D("barricade", 4, 10, where="hive", gap=2)],
	"forge_world": [D("relay", 1, 2, **POINTS), D("supply_stack_pipes", 1, 3, **POINTS), D("supply_stack", 1, 2, **POINTS),
		D("titan_wreck_a", 1, 1, avoidPlayer=22, gap=20), D("titan_wreck_b", 0, 1, avoidPlayer=16, gap=12), D("gun_platform", 1, 2, **POINTS)]
		+ [D("sump_" + p, 2, 5, gap=3) for p in ("01", "02", "03", "08", "11", "12")]
		+ [D("hive_block_" + p, 1, 3, gap=3) for p in ("00", "01", "03", "04")]
		+ [D("scatter_" + p, 2, 5, gap=2) for p in ("01", "04", "05", "07")],
	"ash_plains": [D("titan_wreck_a", 1, 1, avoidPlayer=22, gap=20), D("titan_wreck_b", 1, 2, avoidPlayer=16, gap=12), D("titan_wreck_c", 1, 2, avoidPlayer=16, gap=12),
		D("ork_fort", 1, 2, **POINTS), D("gun_platform", 1, 2, **POINTS), D("relay", 1, 1, **POINTS), D("barricade", 4, 12, gap=3),
		D("medieval_ruin", 1, 3, gap=4)] + [D("ship_" + p, 1, 2, gap=6) for p in ("wreck_wall_a", "wreck_gunport_a")],
	"ice_world": [D("relay", 1, 2, **POINTS), D("chapel_tower", 1, 1, **POINTS), D("supply_stack", 1, 2, **POINTS), D("barricade", 3, 8, gap=3)]
		+ [D("ship_" + p, 1, 2, gap=6) for p in ("wreck_wall_a", "wreck_wall_b", "wreck_gunport_a", "wreck_gunport_b")],
	"death_world": [D("relay", 1, 1, **POINTS), D("ork_fort", 1, 1, **POINTS), D("medieval_ruin", 1, 3, gap=4),
		D("ship_wreck_wall_b", 1, 2, gap=6), D("gothic_wall_16", 1, 3, gap=3)],
	"tomb_world": [D("reliquary", 0, 1, avoidPlayer=22, gap=20), D("relay", 1, 1, **POINTS), D("gun_platform", 1, 1, **POINTS)]
		+ [D("ship_" + p, 1, 2, gap=6) for p in ("wreck_wall_a", "wreck_gunport_b")],
	"warp_rift": [D("reliquary", 1, 1, avoidPlayer=22, gap=20), D("chapel_tower", 1, 2, **POINTS), D("ork_fort", 0, 1, **POINTS),
		D("titan_wreck_c", 1, 2, avoidPlayer=16, gap=12), D("palace_ruin", 0, 1, avoidPlayer=22, gap=16)]
		+ [D("gothic_wall_" + p, 1, 3, gap=3) for p in ("01", "03", "13", "16", "17")]
		+ [D("ship_" + p, 1, 2, gap=6) for p in ("wreck_wall_a", "wreck_wall_b")],
}


def available():
	return json.load(open(REPORT)) if os.path.exists(REPORT) else {}


def map_decor(map_id):
	"""Peças do mapa que já têm modelo (scenery_mesh.py rodou)."""
	have = available()
	return [d for d in MAP_DECOR.get(map_id, []) if d["t"][len(T):] in have]


def main():
	report = available()
	done = 0
	for spec in SCENERY:
		r = report.get(spec["name"])
		if not r:
			continue
		box = tuple(r["max"][i] - r["min"][i] for i in range(3))
		actor(spec, box)
		(decor_template if spec["role"] == "decor" else point_template)(spec, box)
		done += 1
	aura()
	print("cenário: %d de %d modelos" % (done, len(SCENERY)))


if __name__ == "__main__":
	main()
