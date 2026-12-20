"""Mecânicas portadas do Mars Wars / Modern Wars para as facções do 40K.

Chamado por gen_dow.main() depois que todos os templates foram escritos:

- UNIT: componentes extras por unidade (Trample, AirEvasion,
  FuelTankExplosion, Camouflage, DroneLauncher, ExperienceTrainer), lidos
  pela família da facção (F.base: capítulos e Legiões herdam da facção-mãe).
- STRUCT: defesa aérea (AirDefense) nas torres, que derruba bombardeiros e
  projéteis do bombardeio orbital/artilharia inimigo.
- DRONES: unidades soltas pelo DroneLauncher (drones de combate Tau,
  escaravelhos canópticos dos Necrons).
- FACTION: regras globais (simulation/components/FactionMechanics.js),
  gravadas em simulation/data/factions/{civ}.json: WAAAGH! e saque dos
  Orks, Favor dos Deuses do Caos, Protocolos de Reanimação Necron.
"""
import json
import os

import abilities as AB
import factions as F

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

# ------------------------------------------------------------ componentes


def trample(walker):
	if walker:
		# Andador gigante: pisa em quem está debaixo das pernas, andando ou
		# lutando (como o tripod do Mars Wars).
		return """  <Trample>
    <Radius>2.5</Radius>
    <MinSpeedRatio>0</MinSpeedRatio>
    <Interval>500</Interval>
    <Cooldown>2000</Cooldown>
    <Damage>
      <Hack>20</Hack>
      <Crush>45</Crush>
    </Damage>
    <Classes datatype="tokens">Infantry</Classes>
    <RestrictedClasses datatype="tokens">Structure Vehicle Aircraft Hero</RestrictedClasses>
    <Knockback>4</Knockback>
  </Trample>
"""
	# Tanque rápido: só atropela em alta velocidade, quem está à frente.
	return """  <Trample>
    <Radius>5.0</Radius>
    <FrontOnly>true</FrontOnly>
    <MinSpeedRatio>0.75</MinSpeedRatio>
    <Interval>300</Interval>
    <Cooldown>1500</Cooldown>
    <Damage>
      <Hack>15</Hack>
      <Crush>35</Crush>
    </Damage>
    <Classes datatype="tokens">Infantry</Classes>
    <RestrictedClasses datatype="tokens">Structure Vehicle Aircraft</RestrictedClasses>
    <Knockback>5</Knockback>
  </Trample>
"""


FLARES = """  <AirEvasion>
    <Hits>1</Hits>
    <Flares>3</Flares>
    <FlareChance>0.5</FlareChance>
    <Recharge>20000</Recharge>
    <Cooldown>2500</Cooldown>
  </AirEvasion>
"""

FUEL_TANK = """  <FuelTankExplosion>
    <Damage>
      <Fire>30</Fire>
    </Damage>
    <Radius>5</Radius>
    <FriendlyFire>false</FriendlyFire>
    <ImpactActorName>props/units/weapons/flame_jet/tank_burst.xml</ImpactActorName>
    <ImpactSound>attack/weapon/fuel_tank_burst.xml</ImpactSound>
  </FuelTankExplosion>
"""

CAMO = """  <Camouflage>
    <MovingFactor>0.5</MovingFactor>
    <StillFactor>0.25</StillFactor>
    <StillDelay>1500</StillDelay>
    <Interval>500</Interval>
  </Camouflage>
"""

# Infiltração: invisível para quem não tem detector por perto; exposta por
# 3 s depois de atacar (simulation/components/Camouflage.js).
INFILTRATE = """  <Camouflage>
    <MovingFactor>0.5</MovingFactor>
    <StillFactor>0.25</StillFactor>
    <Infiltration/>
    <RevealTime>3000</RevealTime>
    <Interval>500</Interval>
  </Camouflage>
"""


def detector(rng):
	return "  <Detector>\n    <Range>%s</Range>\n  </Detector>\n" % rng


def veterancy(bonus):
	return "  <Veterancy>\n    <Bonus>%s</Bonus>\n  </Veterancy>\n" % bonus if bonus != 1 else "  <Veterancy/>\n"


def drones(template, count, active):
	return """  <DroneLauncher>
    <DroneTemplate>%s</DroneTemplate>
    <Count>%d</Count>
    <MaxActive>%d</MaxActive>
    <LaunchInterval>600</LaunchInterval>
    <Prone>false</Prone>
    <Supplement>true</Supplement>
  </DroneLauncher>
""" % (template, count, active)


def trainer(amount):
	return """  <ExperienceTrainer>
    <Range>35</Range>
    <Amount>%s</Amount>
    <Interval>2000</Interval>
  </ExperienceTrainer>
""" % amount


# Família da facção -> {arquivo em units/<civ>/: [blocos]}.
UNIT = {
	"imperial": {
		"knight": [trample(True)], "heavy_knight": [trample(True)],
		"vehicle_chimera": [trample(False)], "vehicle_leman_russ": [trample(False)],
		"aircraft_valkyrie": [FLARES],
		"krieg_flamer": [FUEL_TANK],
		"hero_commissar": [trainer(5)],
		"sentinel": [detector(50)], "krieg_rider": [detector(40)],
	},
	"marines": {
		"land_raider": [trample(False)],
		"tactical_flamer": [FUEL_TANK],
		"scout": [INFILTRATE], "servo_skull": [detector(45)],
		"hero_chaplain": [trainer(5)],
	},
	"orks": {
		"squigoth": [trample(True)], "wartrak": [trample(False)], "looted_wagon": [trample(False)],
		"aircraft_fighta_bommer": [FLARES],
		"burna": [FUEL_TANK],
		"hero_warboss": [trainer(5)],
	},
	"eldar": {
		"wraithlord": [trample(True)],
		"aircraft_nightwing": [FLARES],
		"scorpion": [INFILTRATE], "harlequin": [INFILTRATE], "swooping_hawk": [detector(40)],
		"hero_autarch": [trainer(5)],
	},
	"dark_eldar": {
		"incubus": [INFILTRATE], "scourge": [detector(40)],
	},
	"chaos": {
		"defiler": [trample(True)], "bloodthirster": [trample(True)], "chaos_rhino": [trample(False)],
		"aircraft_hell_talon": [FLARES],
		"horror": [FUEL_TANK], "possessed": [detector(40)],
	},
	"necron": {
		"tomb_spyder": [drones("units/necron/canoptek_scarab", 3, 6), detector(40)],
		"flayed": [INFILTRATE],
	},
	"tau": {
		"pathfinder": [CAMO, detector(50)], "kroot": [INFILTRATE],
		"combat_drone": [detector(40)], "attack_drone": [detector(40)],
		"crisis": [drones("units/tau/gun_drone", 1, 2)],
		"hero_commander": [drones("units/tau/gun_drone", 2, 2)],
		# Devilfish: os dois drones de ataque do casco; Harbinger: o porta-drones.
		"devilfish": [drones("units/tau/gun_drone", 1, 2)],
		"harbinger": [drones("units/tau/gun_drone", 2, 4)],
	},
}

AIR_DEFENSE = """  <AirDefense>
    <Range>90</Range>
    <Intercepts datatype="tokens">orbital_saturation strategic_bomber icbm nuke vehicle_airdrop parachute_bomb recon_drone recon_aircraft drone_strike</Intercepts>
    <InterceptorActor>props/units/weapons/ammo/sam_interceptor.xml</InterceptorActor>
    <InterceptorSpeed>140</InterceptorSpeed>
    <LaunchHeight>8</LaunchHeight>
    <InterceptActor>props/units/explosions/air_burst.xml</InterceptActor>
    <InterceptActorLifetime>4</InterceptActorLifetime>
    <Accuracy>0.45</Accuracy>
    <Reload>3000</Reload>
    <LaunchSound>attack/siege/ballist_attack.xml</LaunchSound>
    <InterceptSound>attack/destruction/explode_debris.xml</InterceptSound>
  </AirDefense>
"""

# Prédio com defesa aérea, por família (os Orks não têm torre: o estandarte).
# Detectores nos prédios: QG, torre (estandarte dos Orks) e posto de escuta.
STRUCT_DETECTOR = {"hq": 60, "turret": 45, "banner": 40, "listening_post": 50}
HERO_DETECTOR = 40

STRUCT = {fam: "turret" for fam in ("imperial", "marines", "eldar", "dark_eldar", "chaos", "necron", "tau")}
STRUCT["orks"] = "banner"

AIR_DEFENSE_NOTE = " Defesa antiaérea: pode abater bombardeiros e projéteis de bombardeio orbital inimigos num raio de 90 m."

# ------------------------------------------------------------ drones

DRONES = {
	# Último campo: actor próprio (o drone Tripo do usuário) ou None (o do construtor).
	"units/tau/gun_drone": ("units/tau/builder", "Drone de Combate", "Drone Tau MV1: acompanha o traje de batalha e atira com uma carabina de pulso. A bateria dura uns dois minutos.", 120, -1, 15.0,
		"units/drones/tau_gun_drone.xml"),
	"units/necron/canoptek_scarab": ("units/necron/builder", "Escaravelho Canóptico", "Enxame solto pela Aranha da Tumba: mastiga infantaria e veículos. Se desfaz em pouco mais de um minuto.", 90, -1.2, 14.0,
		None),
}


def drone_template(parent, name, desc, hp, regen, speed, actor):
	return """<?xml version="1.0" encoding="utf-8"?>
<!-- Gerado por tools/dow/gen_dow.py (tabelas em tools/dow/mechanics.py). -->
<!-- %s: solto pelo DroneLauncher; não é treinável nem constrói. -->
<Entity parent="%s">
  <Builder disable=""/>
  <ResourceGatherer disable=""/>
  <TrainingRestrictions disable=""/>
  <Repairable disable=""/>
  <Cost>
    <Population>0</Population>
    <Resources replace="">
      <requisition>0</requisition>
      <energy>0</energy>
    </Resources>
  </Cost>
  <Health>
    <Max>%d</Max>
    <RegenRate>%s</RegenRate>
  </Health>
  <Identity>
    <GenericName>%s</GenericName>
    <Tooltip>%s</Tooltip>
    <Classes datatype="tokens">-Worker -DowBuilder -ConquestCritical Drone</Classes>
  </Identity>
  <Loot>
    <xp>5</xp>
  </Loot>
  <UnitMotion>
    <WalkSpeed>%s</WalkSpeed>
  </UnitMotion>
%s</Entity>
""" % (name, parent, hp, regen, name, desc, speed,
		"  <VisualActor>\n    <Actor>%s</Actor>\n  </VisualActor>\n" % actor if actor else "")


# ------------------------------------------------------------ regras globais


def dmg_mods(kind, mult):
	return [{"value": "Attack/%s/Damage/%s" % (kind, t), "multiply": mult} for t in ("Hack", "Pierce", "Crush", "Fire")]


FACTION = {
	"orks": {
		"Name": "Orks",
		"Momentum": {
			"ValuePerPoint": 25, "Decay": 4, "DecayDelay": 12, "Max": 100, "LevelSize": 20,
			"Affects": ["Soldier", "Vehicle", "Hero"],
			"PerLevel": {"Armour": 0, "Damage": 0.06, "Speed": 0.04},
			"RiseMessage": "WAAAGH! nível %(level)s: os Orks batem mais forte e correm mais rápido!",
			"FallMessage": "O WAAAGH! esfria para o nível %(level)s. Bora pra briga!"
		},
		"Loot": {
			"Range": 60, "Share": 0.35, "Classes": ["Vehicle", "Structure", "Mechanical"],
			"FallbackPerPop": 40, "FallbackResources": ["requisition"],
			"Message": "Saqueado! %(amount)s de recursos arrancados dos destroços."
		}
	},
	"chaos": {
		"Name": "Caos",
		"Favor": {
			"ValuePerPoint": 30, "Threshold": 50, "Growth": 1.0,
			"Blessings": [
				{"God": "khorne", "Message": "Khorne está satisfeito! Sangue para o Deus do Sangue: +20% de dano corpo a corpo.",
					"Groups": [{"affects": ["Soldier", "Hero", "Vehicle"], "modifications": dmg_mods("Melee", 1.2)}]},
				{"God": "nurgle", "Message": "Nurgle abençoa seus filhos: +15% de vida e regeneração.",
					"Groups": [{"affects": ["Soldier", "Hero", "Vehicle"], "modifications": [
						{"value": "Health/Max", "multiply": 1.15}, {"value": "Health/RegenRate", "add": 0.5}]}]},
				{"God": "tzeentch", "Message": "Tzeentch tece o destino: +15% de dano à distância e +10% de visão.",
					"Groups": [{"affects": ["Soldier", "Hero", "Vehicle"], "modifications": dmg_mods("Ranged", 1.15) + [
						{"value": "Vision/Range", "multiply": 1.1}]}]},
				{"God": "slaanesh", "Message": "Slaanesh sorri: +12% de velocidade e ataques 10% mais rápidos.",
					"Groups": [{"affects": ["Soldier", "Hero", "Vehicle"], "modifications": [
						{"value": "UnitMotion/WalkSpeed", "multiply": 1.12},
						{"value": "Attack/Melee/RepeatTime", "multiply": 0.9},
						{"value": "Attack/Ranged/RepeatTime", "multiply": 0.9}]}]}
			]
		}
	},
	"necron": {
		"Name": "Necrons",
		"Reanimation": {
			"Chance": 0.22, "Delay": 9, "Health": 0.35,
			"Classes": ["Infantry"], "ExcludeClasses": ["Hero", "Worker", "Drone"],
			"Effect": "particle/green_orbital_laser_sparks.xml",
			"Message": "Protocolos de reanimação: os guerreiros necrons se levantam de novo."
		}
	},
}


# ------------------------------------------------------------ aplicação


def inject(text, blocks):
	"""Põe os blocos antes de <VisualActor> (uma vez só)."""
	new = "".join(b for b in blocks if b.split(">", 1)[0] + ">" not in text)
	if not new:
		return text
	i = text.rfind("  <VisualActor>")
	if i < 0:
		i = text.rfind("</Entity>")
	return text[:i] + new + text[i:]


def apply(write):
	count = 0
	for civ in F.ORDER:
		fam = F.base(civ)
		for name, blocks in UNIT.get(fam, {}).items():
			rel = "simulation/templates/units/%s/%s.xml" % (civ, name)
			path = os.path.join(MOD, rel)
			if not os.path.exists(path):
				print("mechanics: falta", rel)
				continue
			write(rel, inject(open(path, encoding="utf-8").read(), blocks))
			count += 1
		role = STRUCT.get(fam)
		rel = "simulation/templates/structures/%s/%s.xml" % (civ, role)
		path = os.path.join(MOD, rel)
		if role and os.path.exists(path):
			text = inject(open(path, encoding="utf-8").read(), [AIR_DEFENSE])
			if AIR_DEFENSE_NOTE not in text and "</Tooltip>" in text:
				text = text.replace("</Tooltip>", AIR_DEFENSE_NOTE + "</Tooltip>", 1)
			write(rel, text)
			count += 1
		elif role:
			print("mechanics: falta", rel)
	count += apply_extras(write)
	for rel, spec in DRONES.items():
		write("simulation/templates/%s.xml" % rel, drone_template(*spec))
	files = 0
	for civ in F.ORDER:
		data = faction_data(civ)
		if data:
			write("simulation/data/factions/%s.json" % civ, json.dumps(data, ensure_ascii=False, indent="\t") + "\n")
			files += 1
	print("mecânicas:", count, "templates,", len(DRONES), "drones,", files, "facções")


def apply_extras(write):
	"""Detectores, veterania, poderes de herói e melhorias de esquadrão."""
	AB.write_data(write)
	count = 0
	for civ in F.ORDER:
		fam = F.base(civ)
		units = os.path.join(MOD, "simulation/templates/units", civ)
		if not os.path.isdir(units):
			continue
		bonus = AB.VETERAN.get(fam, (1, 1))[1]
		for fname in sorted(os.listdir(units)):
			if not fname.endswith(".xml"):
				continue
			name = fname[:-4]
			blocks = []
			if name.startswith("squad_"):
				blocks.append(AB.squad_block(fam, name))
			elif not name.startswith("member_"):
				blocks.append(veterancy(bonus))
			if name.startswith("hero_"):
				blocks.append(detector(HERO_DETECTOR))
			ids = AB.UNIT_ABILITIES.get(fam, {}).get(name)
			if ids:
				blocks.append(AB.abilities_block(ids))
			blocks = [b for b in blocks if b]
			if not blocks:
				continue
			rel = "simulation/templates/units/%s/%s" % (civ, fname)
			path = os.path.join(MOD, rel)
			text = open(path, encoding="utf-8").read()
			new = inject(text, blocks)
			if new != text:
				write(rel, new)
				count += 1
		for role, rng in STRUCT_DETECTOR.items():
			rel = "simulation/templates/structures/%s/%s.xml" % (civ, role)
			path = os.path.join(MOD, rel)
			if os.path.exists(path):
				text = open(path, encoding="utf-8").read()
				new = inject(text, [detector(rng)])
				if new != text:
					write(rel, new)
					count += 1
	return count


def faction_data(civ):
	"""Regras globais da civ: as da família (capítulos e Legiões herdam), com o
	Favor das Legiões do Caos ajustado (tools/dow/legions.py): o deus patrono
	abençoa primeiro e mais cedo; favor_rate acelera o favor."""
	data = FACTION.get(F.base(civ))
	f = F.FACTIONS[civ]
	if not data or "Favor" not in data or not (f.get("god") or f.get("favor_rate", 1.0) != 1.0):
		return data
	data = json.loads(json.dumps(data))
	data["Name"] = f["name"]
	favor = data["Favor"]
	# ValuePerPoint = abates por ponto de favor: mais rápido é menor.
	favor["ValuePerPoint"] = int(round(favor["ValuePerPoint"] / f.get("favor_rate", 1.0)))
	if f.get("god"):
		patron = [b for b in favor["Blessings"] if b.get("God") == f["god"]]
		favor["Blessings"] = patron + [b for b in favor["Blessings"] if b.get("God") != f["god"]]
		favor["Threshold"] = int(favor["Threshold"] * 0.7)
	return data
