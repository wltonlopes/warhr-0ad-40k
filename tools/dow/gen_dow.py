#!/usr/bin/env python3
"""Gera as oito facções do warhr (tabelas em tools/dow/factions.py):

  simulation/templates/units/<civ>/*.xml        soldados, esquadrões, reforços,
                                                veículos, heróis e o construtor
  simulation/templates/structures/<civ>/*.xml   estruturas por função e o posto de escuta
  simulation/templates/special/players/<civ>.xml, special/rallypoints/<civ>.xml
  simulation/templates/special/dow/*.xml        ponto estratégico, efeitos, saídas da Teia
  simulation/data/civs/<civ>.json               (e as civs do jogo base, ocultas)
  simulation/data/technologies/phase_*_generic.json  (Níveis 2 e 3)
  art/actors/structures/dow/<civ>/*.xml         prédios (kits recoloridos para Orks e Astartes)
  art/textures/ui/session/portraits/w40k/...    retratos pintados (40k_wars) e emblemas

Os arquivos gerados levam a marca "Gerado por tools/dow/gen_dow.py" e são
apagados e refeitos a cada execução. Os veículos com torre e a aeronave da
Guarda continuam vindo das funções de tools/civs/gen_civs.py.

Uso (na pasta do mod), depois de tools/dow/sync_art.py:
  python3 tools/dow/gen_dow.py
"""
import glob
import io
import json
import re
import os
import sys
import zipfile
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.normpath(os.path.join(HERE, "..", ".."))
MODS = os.path.dirname(MOD)
W40K = os.path.join(MODS, "40k_wars")
sys.path.insert(0, HERE)
import factions as F  # noqa: E402
import struct_fx  # noqa: E402
import chain_sound  # noqa: E402
import monolith_fx  # noqa: E402
import techs as tech_table  # noqa: E402  (techs() abaixo são as fases)
import ritual_fx  # noqa: E402
import anchor_fx  # noqa: E402
import creep  # noqa: E402
import laser_fx  # noqa: E402
import flight_fx  # noqa: E402
import tau_units  # noqa: E402
import tyranid_dow  # noqa: E402
import gen_powers  # noqa: E402
import mechanics  # noqa: E402

MARK = "Gerado por tools/dow/gen_dow.py"
HEADER = "<!-- %s: mude as tabelas em tools/dow/factions.py e rode de novo. -->\n" % MARK
XML = '<?xml version="1.0" encoding="utf-8"?>\n'
REPORT = json.load(open(os.path.join(MOD, "tools", "models", "export_report.json"), encoding="utf-8"))
PUBLIC_ZIP = sorted(glob.glob("/snap/0ad/*/binaries/data/mods/public/public.zip"))[-1]

written = []


def write(rel, text):
	path = os.path.join(MOD, rel)
	os.makedirs(os.path.dirname(path), exist_ok=True)
	open(path, "w", encoding="utf-8").write(text)
	written.append(rel)


def legacy():
	"""Funções e tabelas de tools/civs/gen_civs.py (veículos com torre, aeronave,
	bases dos prédios, minimapa, bandeira) sem rodar o main() de lá."""
	path = os.path.join(MOD, "tools", "civs", "gen_civs.py")
	src = open(path, encoding="utf-8").read()
	src = src.rsplit("\nmain()", 1)[0]
	ns = {"__file__": path, "__name__": "gen_civs_lib"}
	exec(compile(src, path, "exec"), ns)
	return ns


G = legacy()


# --------------------------------------------------------------- limpeza
def clean():
	"""Apaga o que este gerador (ou o antigo gen_civs.py) gravou antes nas pastas das civs."""
	removed = 0
	for civ in F.ORDER:
		for sub in ("units", "structures", "special"):
			for path in glob.glob(os.path.join(MOD, "simulation/templates", sub, civ, "*.xml")):
				text = open(path, encoding="utf-8").read(400)
				if MARK in text or "Gerado por tools/civs/gen_civs.py" in text:
					os.remove(path)
					removed += 1
	for path in glob.glob(os.path.join(MOD, "simulation/templates/special/dow/*.xml")) + \
			glob.glob(os.path.join(MOD, "art/actors/structures/dow/*/*.xml")):
		if MARK in open(path, encoding="utf-8").read(400):
			os.remove(path)
			removed += 1
	print("apagados:", removed)


# Famílias ágeis (Eldar): +10% de velocidade, corrida mais rápida, classe Agile.
AGILE_FAMILIES = ("eldar",)
AGILE_SPEED = 1.1

# ---------------------------------------------------------------- ataques
def dmg_xml(d, ind):
	return "".join("%s<%s>%s</%s>\n" % (ind, k, v, k) for k, v in d.items() if v)


def bonus_xml(vs, ind):
	if not vs:
		return ""
	classes, mult = vs
	return ("%s<Bonuses>\n%s  <Specialist>\n%s    <Classes>%s</Classes>\n%s    <Multiplier>%s</Multiplier>\n%s  </Specialist>\n%s</Bonuses>\n"
		% (ind, ind, ind, classes, ind, mult, ind, ind))


def knockback_xml(distance, chance, ind):
	return "%s<Knockback>\n%s  <Distance>%s</Distance>\n%s  <Chance>%d</Chance>\n%s</Knockback>\n" % (ind, ind, distance, ind, chance, ind)


def splash_xml(splash):
	"""Área de dano. Explosões com dano Crush arremessam a infantaria
	(Resistance.ApplyKnockback: veículos e unidades enormes não voam)."""
	if not splash:
		return ""
	rad, d = splash
	out = ("      <Splash>\n        <Shape>Circular</Shape>\n        <Range>%s</Range>\n        <FriendlyFire>false</FriendlyFire>\n"
		"        <Damage>\n%s        </Damage>\n") % (rad, dmg_xml(d, "          "))
	crush = d.get("Crush", 0)
	if crush >= 10:
		out += knockback_xml(round(min(7.0, 1.5 + rad * 0.8), 1), 70 if crush >= 30 else 45, "        ")
	return out + "      </Splash>\n"


def ranged_xml(r):
	proj, impact, speed, spread = F.PROJ[r["ammo"]]
	out = "    <Ranged>\n      <AttackName>%s</AttackName>\n      <Damage>\n%s      </Damage>\n" % (escape(r["name"]), dmg_xml(r["dmg"], "        "))
	out += "      <MaxRange>%s</MaxRange>\n      <MinRange>%s</MinRange>\n      <PrepareTime>%d</PrepareTime>\n      <RepeatTime>%d</RepeatTime>\n" % (
		r["range"], r["minr"], r["prep"], r["repeat"])
	out += bonus_xml(r["vs"], "      ")
	out += ("      <Projectile>\n        <ActorName>%s</ActorName>\n        <ImpactActorName>%s</ImpactActorName>\n"
		"        <ImpactAnimationLifetime>0.6</ImpactAnimationLifetime>\n        <Speed>%s</Speed>\n        <Spread>%s</Spread>\n"
		"        <Gravity>%s</Gravity>\n        <FriendlyFire>false</FriendlyFire>\n        <LaunchPoint y=\"2.2\"/>\n      </Projectile>\n") % (
		proj, impact, speed, spread, 4 if r["ammo"] in ("flame", "dragon") else 9.81)
	out += splash_xml(r["splash"])
	out += '      <PreferredClasses datatype="tokens">%s</PreferredClasses>\n' % (
		"Vehicle Structure" if r["vs"] and "Vehicle" in r["vs"][0] else r["pref"])
	return out + "    </Ranged>\n"


def melee_xml(m):
	out = "    <Melee>\n      <AttackName>%s</AttackName>\n      <Damage>\n%s      </Damage>\n" % (escape(m["name"]), dmg_xml(m["dmg"], "        "))
	out += "      <MaxRange>%s</MaxRange>\n      <PrepareTime>500</PrepareTime>\n      <RepeatTime>%d</RepeatTime>\n" % (m["range"], m["repeat"])
	out += bonus_xml(m["vs"], "      ")
	out += splash_xml(m["splash"])
	# Golpe esmagador sem área (punho de combate, coronhada de Ogryn): derruba o alvo.
	if not m["splash"] and m["dmg"].get("Crush", 0) >= 25:
		out += knockback_xml(3.5, 35, "      ")
	return out + "    </Melee>\n"


CAPTURE = ('    <Capture>\n      <AttackName>Capturar</AttackName>\n      <Capture>2.5</Capture>\n      <MaxRange>6</MaxRange>\n'
	'      <RepeatTime>1000</RepeatTime>\n      <RestrictedClasses datatype="tokens">Unit Structure+!StrategicPoint</RestrictedClasses>\n    </Capture>\n')


def portrait(rel):
	"""Copia um retrato pintado do 40k_wars (128 x 128) para session/portraits/w40k/.
	"units/<civ>/<malha>.png": retrato do próprio modelo (tools/models/render_icons.py), usado como está."""
	if rel.startswith("units/"):
		if not os.path.isfile(os.path.join(MOD, "art/textures/ui/session/portraits", rel)):
			sys.exit("retrato não encontrado: %s (rode tools/models/render_icons.py)" % rel)
		return rel
	src = os.path.join(W40K, "art/textures/ui/wh40k/portraits", rel)
	dst = os.path.join(MOD, "art/textures/ui/session/portraits", F.P40, rel)
	if os.path.isfile(src) and not os.path.isfile(dst):
		os.makedirs(os.path.dirname(dst), exist_ok=True)
		Image.open(src).convert("RGBA").resize((128, 128), Image.LANCZOS).save(dst)
	return F.P40 + rel


# ------------------------------------------------------------- unidades
VOICE_GROUPS = [("select", "select"), ("order_walk", "walk"), ("order_garrison", "walk"), ("order_attack", "attack"),
	("order_attack_move", "attack")]


def voice(civ, key):
	"""Voz da unidade (factions.VOICES; arquivos de tools/audio/gen_voices.py)."""
	table = F.VOICES[civ]
	return table.get(key, table["_"])


def voice_sounds(name, builder=False):
	"""Linhas <SoundGroups> da voz `name`: seleção e ordens (e obra, para o construtor)."""
	groups = VOICE_GROUPS + ([("order_build", "build"), ("order_repair", "build")] if builder else [])
	out = ""
	for tag, group in groups:
		for ph in ("male", "female") if "{phenotype}" in name else (None,):
			path = "audio/voice/w40k/%s/%s.xml" % (name.replace("{phenotype}", ph) if ph else name, group)
			if not os.path.isfile(os.path.join(MOD, path)):
				sys.exit("voz sem o grupo %s (rode tools/audio/gen_voices.py)" % path)
		out += "      <%s>voice/w40k/%s/%s.xml</%s>\n" % (tag, name, group, tag)
	return out


def add_voice(path, name):
	"""Põe a voz num template já gravado (veículos e aeronaves de gen_civs.py)."""
	full = os.path.join(MOD, "simulation/templates", path + ".xml")
	text = open(full, encoding="utf-8").read()
	if "<SoundGroups>\n" in text:
		text = text.replace("<SoundGroups>\n", "<SoundGroups>\n" + voice_sounds(name), 1)
	else:
		# O último </Entity> (a Resistance também tem um <Entity> dentro).
		head, tail = text.rsplit("</Entity>", 1)
		text = head + "  <Sound>\n    <SoundGroups>\n%s    </SoundGroups>\n  </Sound>\n</Entity>" % voice_sounds(name) + tail
	write("simulation/templates/" + path + ".xml", text)


def is_drone(u):
	"""Crânio servidor e drone de combate (factions.DRONE): voam com a infantaria."""
	return "Drone" in (u.get("classes") or "").split()


# Rastro no solo (simulation/components/TrackMarks.js, do modern_wars/mars_wars):
# os veículos de lagarta deixam duas faixas que esmaecem e somem em ~10 s.
# Os antigravitacionais (Land Speeder, Falcon, Barca, Necrons), os andadores
# e as aeronaves não deixam marca. Chave da unidade -> tipo do rastro.
TRACKED = {"land_raider": "tracked", "predator": "tracked", "chaos_rhino": "tracked", "chaos_predator": "tracked",
	"wartrak": "tracked", "looted_wagon": "tracked", "astraeus": "tracked"}


def side_weapons(u):
	"""Armas secundárias fixas (simulation/components/SideWeapons.js): a lista
	u["side_weapons"] de dicts com as etiquetas do componente mais "name"."""
	if not u.get("side_weapons"):
		return ""
	out = "  <SideWeapons>\n"
	for w in u["side_weapons"]:
		out += "    <%s>\n" % w["name"]
		for tag, value in w.items():
			if tag == "Damage":
				value = "".join("<%s>%s</%s>" % (k, v, k) for k, v in value.items())
			if tag != "name":
				out += "      <%s>%s</%s>\n" % (tag, value, tag)
		out += "    </%s>\n" % w["name"]
	return out + "  </SideWeapons>\n"


def track_marks(key, u):
	kind = TRACKED.get(key)
	if not kind or u["kind"] != "vehicle":
		return ""
	# Faixas sob as lagartas: perto das laterais do casco (largura do modelo
	# no relatório; o Predator antigo do 30000k_fps não está nele).
	r = REPORT.get(os.path.basename(u["model"])[:-4])
	offset = (r["max"][0] - r["min"][0]) * 0.36 if r else BIG_FOOTPRINT[key][0] * 0.36 if key in BIG_FOOTPRINT else 2.4
	return ("  <TrackMarks>\n    <Template>special/tracks/track_%s</Template>\n    <Offset>%.2f</Offset>\n"
		"    <Spacing>2.6</Spacing>\n    <Lifetime>10</Lifetime>\n  </TrackMarks>\n") % (kind, offset)


# Andadores que são criaturas (não se consertam).
CREATURES = {"squigoth", "void_dragon", "daemon_prince", "bloodthirster", "avatar", "warp_beast", "horror", "possessed", "carnifex"}


# Footprint (largura, profundidade, altura) das bestas Kroot e do Sentinela no dobro do tamanho.
BIG_FOOTPRINT = {"krootox": (6.0, 8.5, 7.6), "knarloc": (4.5, 11.0, 6.0), "sentinel": (6.0, 7.0, 15.0),
	# Tirânidas no dobro do tamanho (chave "civ:unidade": "warrior" existe em outras civs)
	"tyranids:termagant": (3.0, 4.5, 3.6), "tyranids:hormagaunt": (3.8, 4.5, 3.8), "tyranids:genestealer": (4.2, 3.8, 4.4),
	"tyranids:warrior": (5.5, 5.0, 7.2), "tyranids:ravener": (5.0, 4.5, 6.4), "tyranids:prime": (6.5, 6.0, 8.8),
	"tyranids:ripper": (2.2, 2.6, 1.1), "tyranids:spore_mine": (1.8, 1.8, 3.5), "tyranids:lictor": (4.8, 4.2, 7.8),
	"tyranids:carnifex": (8.0, 7.5, 8.6), "tyranids:swarmlord": (7.0, 6.5, 10.5)}
# Bestas e máquinas das Legiões do Caos (tools/dow/legion_units.py).
BIG_FOOTPRINT.update(F.LEGION_UNITS.FOOTPRINT)
BIG_FOOTPRINT.update(F.DRUKHARI_VEHICLES.FOOTPRINT)
BIG_FOOTPRINT.update(F.NECRON_TOMB.FOOTPRINT)
BIG_FOOTPRINT.update(F.SORORITAS.FOOTPRINT)
BIG_FOOTPRINT.update(F.MECHANICUS.FOOTPRINT)
BIG_FOOTPRINT.update(F.KIT_UNITS.FOOTPRINT)
BIG_FOOTPRINT.update(tau_units.FOOTPRINT)
BIG_FOOTPRINT.update(tyranid_dow.FOOTPRINT)
CREATURES |= F.LEGION_UNITS.ORGANIC | F.DRUKHARI_VEHICLES.ORGANIC


def unit_template(civ, key, u, f, role="soldier"):
	"""role: soldier (base dos esquadrões), hero, vehicle, builder."""
	kind = u["kind"]
	if role == "builder":
		parent = "template_unit_support_civilian"
	elif role == "hero":
		parent = "template_unit_hero_infantry_archer" if u["ranged"] else "template_unit_hero_infantry_swordsman"
	elif kind == "cavalry":
		parent = "template_unit_champion_cavalry_archer" if u["ranged"] else "template_unit_champion_cavalry_swordsman"
	else:
		parent = "template_unit_champion_infantry_archer" if u["ranged"] and not u.get("charge") else "template_unit_champion_infantry_swordsman"
	attack = (ranged_xml(u["ranged"]) if u["ranged"] else "") + (melee_xml(u["melee"]) if u["melee"] else "")
	if u.get("launch"):  # altura da arma principal
		attack = attack.replace('<LaunchPoint y="2.2"/>', '<LaunchPoint y="%s"/>' % u["launch"])
	if role in ("soldier", "hero") and kind in ("infantry", "cavalry") and not is_drone(u):
		attack += CAPTURE
	classes = u["classes"].split() if u.get("classes") else []
	if kind in ("walker", "vehicle", "hover"):
		# As classes próprias da unidade (BadabFall_..., tools/dow/badab.py) ficam.
		classes = ["-Human", "-Organic", "Vehicle", "Mechanical", "Walker" if kind == "walker" else "Tank"] + classes
	if civ in ("necron",):
		classes.append("Necron")
	agile = F.base(civ) in AGILE_FAMILIES
	if agile:
		# Eldar: ágeis e imunes a atordoamento, knockback, lentidão, pisoteio
		# e minas (Resistance_Hyrule.js, ProximityMine.js, Trample.js...).
		classes.append("Agile")
	if u.get("heal"):
		classes.append("Healer")
	h, p, c = u["armor"]
	snd = F.SND[u["ranged"]["snd"]] if u["ranged"] else None
	out = XML + HEADER + "<!-- %s%s -->\n<Entity parent=\"%s\">\n" % (escape(u["name"]), (": " + escape(u["desc"])) if u["desc"] else "", parent)
	out += '  <Attack replace="">\n%s  </Attack>\n' % attack if attack else '  <Attack disable=""/>\n'
	out += '  <Auras disable=""/>\n  <Promotion disable=""/>\n'
	out += "  <Health>\n    <Max>%d</Max>\n%s  </Health>\n" % (u["hp"], "    <RegenRate>%s</RegenRate>\n" % u["regen"] if u["regen"] else "")
	out += "  <Identity>\n    <Civ>%s</Civ>\n    <GenericName>%s</GenericName>\n    <SpecificName>%s</SpecificName>\n" % (
		civ, escape(u["name"]), escape(f["name"]))
	speech = voice(civ, key)
	if "{phenotype}" in speech:
		out += '    <Phenotype datatype="tokens">male female</Phenotype>\n'
	if u["desc"]:
		out += "    <Tooltip>%s</Tooltip>\n" % escape(u["desc"])
	out += "    <Icon>%s</Icon>\n" % portrait(u["portrait"])
	if classes:
		out += '    <Classes datatype="tokens">%s</Classes>\n' % " ".join(classes)
		if kind != "infantry":
			out += '    <VisibleClasses datatype="tokens">-Infantry Vehicle</VisibleClasses>\n'
	out += '    <Requirements disable=""/>\n' if role != "builder" else ""
	out += "  </Identity>\n"
	out += ('  <Resistance>\n    <Entity>\n      <Damage replace="">\n        <Hack>%d</Hack>\n        <Pierce>%d</Pierce>\n        <Crush>%d</Crush>\n'
		"        <Fire>%d</Fire>\n        <Poison>%d</Poison>\n      </Damage>\n    </Entity>\n  </Resistance>\n") % (h, p, c, c, 10 if kind not in ("infantry", "cavalry") or civ == "necron" else 0)
	out += "  <Sound>\n    <SoundGroups>\n%s" % voice_sounds(speech, role == "builder")
	if snd:
		out += "      <attack_ranged>%s</attack_ranged>\n      <attack_impact_ranged>attack/impact/arrow_impact.xml</attack_impact_ranged>\n" % snd
	if u["melee"] and chain_sound.is_chain(u["melee"]["name"], u["model"]):
		out += "      <attack_melee>%s</attack_melee>\n" % chain_sound.GROUP
	out += "    </SoundGroups>\n  </Sound>\n"
	agility = ""
	if agile:
		# Arrancam e viram na hora e abrem caminho na multidão (Weight alto).
		agility = "    <Acceleration>80</Acceleration>\n    <InstantTurnAngle>2.6</InstantTurnAngle>\n    <Weight>30</Weight>\n"
	out += "  <UnitMotion>\n    <WalkSpeed>%s</WalkSpeed>\n    <RunMultiplier>%s</RunMultiplier>\n%s%s  </UnitMotion>\n" % (
		round(u["speed"] * AGILE_SPEED, 2) if agile else u["speed"], 1.85 if agile else 1.6,
		"    <PassabilityClass>large</PassabilityClass>\n" if kind not in ("infantry", "cavalry") else "", agility)
	if u.get("charge"):
		# Atira correndo até o corpo a corpo (simulation/components/ChargeFire.js).
		out += "  <ChargeFire>\n    <RepeatTime>%d</RepeatTime>\n    <MinRange>%s</MinRange>\n  </ChargeFire>\n" % u["charge"]
	out += "  <Vision>\n    <Range>%d</Range>\n  </Vision>\n" % (u["vision"] + (20 if kind != "infantry" else 0))
	big = BIG_FOOTPRINT.get("%s:%s" % (civ, key)) or BIG_FOOTPRINT.get(key)
	if big:  # bestas grandes: anel de seleção do tamanho do modelo
		out += '  <Footprint replace="">\n    <Square width="%.1f" depth="%.1f"/>\n    <Height>%.1f</Height>\n  </Footprint>\n' % big
	if role == "builder":
		out += '  <ResourceGatherer disable=""/>\n'
	if u.get("heal"):
		out += ("  <Heal>\n    <Range>%s</Range>\n    <Health>%s</Health>\n    <Interval>%d</Interval>\n"
			'    <UnhealableClasses datatype="tokens">Mechanical</UnhealableClasses>\n'
			'    <HealableClasses datatype="tokens">Organic</HealableClasses>\n  </Heal>\n') % u["heal"]
	if kind in ("walker", "vehicle", "hover") and key not in CREATURES:
		# Veículos podem ser consertados pelos construtores (o Imperium ganha o
		# ritual holográfico de reparo: ZZ_DowSummon.js, ritual_fx.py).
		out += "  <Repairable>\n    <RepairTimeRatio>4.0</RepairTimeRatio>\n  </Repairable>\n"
	out += track_marks(key, u)
	out += side_weapons(u)
	out += u.get("beam", "")  # <LaserBeam> (heat_ray.py)
	model = u["model"]
	if u.get("jet"):
		# Voo curto (simulation/components/JetPack.js; tools/dow/flight_fx.py).
		out += flight_fx.template_xml(u["jet"])
		model = flight_fx.flight_actor(civ, key, u)
	out += "  <VisualActor>\n    <Actor>%s</Actor>\n  </VisualActor>\n</Entity>\n" % model
	return out


def cost_xml(req, en, pop=None, time=None):
	out = "  <Cost>\n"
	if pop is not None:
		out += "    <Population>%d</Population>\n" % pop
	if time is not None:
		out += "    <BuildTime>%d</BuildTime>\n" % time
	return out + '    <Resources replace="">\n      <requisition>%d</requisition>\n      <energy>%d</energy>\n    </Resources>\n  </Cost>\n' % (req, en)


def tier_req(tier):
	tech = {2: "phase_town", 3: "phase_city"}.get(tier)
	return '    <Requirements>\n      <Techs datatype="tokens" replace="">%s</Techs>\n    </Requirements>\n' % tech if tech else '    <Requirements disable=""/>\n'


PROFILES = {"assault": (3, 3.5), "defense": (4, 3.0), "skirmisher": (4, 5.0)}


def gen_units(civ, f):
	base = "units/%s/" % civ
	trains = {"hq": [], "barracks": [], "stable": [], "fortress": []}
	units = f["units"]
	# Soldados (base dos esquadrões; não treináveis sozinhos).
	in_squads = {m for s in f["squads"].values() for m, _ in s["members"]}
	for key in in_squads:
		write("simulation/templates/" + base + key + ".xml", unit_template(civ, key, units[key], f))
	for name, s in f["squads"].items():
		leader = s["leader"]
		cols, spacing = PROFILES[s["profile"]]
		if any(units[m]["kind"] == "cavalry" for m, _ in s["members"]):
			spacing = max(float(spacing), 7.0)  # cavalos precisam de mais espaço
		if s.get("spacing"):
			spacing = max(float(spacing), s["spacing"])  # bestas grandes (Krootox, Knarloc)
		maxsize = sum(n for _, n in s["members"])
		members = " ".join("%smember_%s:%d" % (base, m, n - (1 if m == leader else 0)) for m, n in s["members"] if n - (1 if m == leader else 0) > 0)
		# Armas especiais (reforço pelo dobro): os outros tipos, menos o do líder e
		# os drones que acompanham a esquadra (crânio servidor, drone de combate).
		special = {m for m, _ in s["members"] if m != leader and not is_drone(units[m])}
		req, en = s["cost"]
		tip = "%s Começa com %d, cresce até %d: selecione o esquadrão e compre reforços (em qualquer lugar)." % (s["desc"], s["start"], maxsize)
		write("simulation/templates/%s%s.xml" % (base, name), XML + HEADER + '''<!-- Esquadrão: %s -->
<Entity parent="dow_squad|%s%s">
%s  <BattalionLeader>
    <Role>%s</Role>
    <Columns>%d</Columns>
    <Spacing>%s</Spacing>
    <MemberTemplates>%s</MemberTemplates>
    <InitialMembers>%d</InitialMembers>
    <ReinforceAnywhere/>
  </BattalionLeader>
  <Trainer>
    <Entities datatype="tokens" replace="">%s</Entities>
  </Trainer>
  <Identity>
    <GenericName>%s</GenericName>
    <SpecificName>%s</SpecificName>
    <Tooltip>%s</Tooltip>
    <Icon>%s</Icon>
    <SelectionGroupName/>
%s  </Identity>
</Entity>
''' % (escape(s["name"]), base, leader, cost_xml(req, en, maxsize + 1, s["time"]), s["profile"], cols, spacing, members, max(0, s["start"] - 1),
			" ".join("%smember_%s" % (base, m) for m, _ in s["members"]), escape(s["name"]), escape(f["name"]), escape(tip),
			portrait(units[leader]["portrait"]), tier_req(s["tier"])))
		for m, _ in s["members"]:
			rq, re_ = s["reinforce"]
			mult = 2 if m in special else 1
			write("simulation/templates/%smember_%s.xml" % (base, m), XML + HEADER + '''<!-- Reforço de esquadrão: %s (comprado com o esquadrão selecionado). -->
<Entity parent="dow_member|%s%s">
%s  <Identity>
    <GenericName>%s</GenericName>
    <Tooltip>%s</Tooltip>
    <SelectionGroupName>%s%s</SelectionGroupName>
  </Identity>
</Entity>
''' % (escape(units[m]["name"]), base, m, cost_xml(rq * mult, re_ * mult, 0, 8 if mult == 1 else 14), escape(units[m]["name"]),
				"Reforço: o %s passa a acompanhar o esquadrão selecionado (não vem com ele)." % escape(units[m]["name"].lower()) if is_drone(units[m]) and s["members"][0][0] != m
				else "Reforço: mais um soldado para o esquadrão selecionado." + (" Arma especial." if m in special else ""), base, name))
		# hq e barracks como antes; outro prédio (cavalaria no Comando
		# Mecanizado) treina o esquadrão ele mesmo
		# at="airdrop": nenhum prédio treina (só chega de paraquedas, pelo
		# poder "Chamar Reforços": os Scions da Guarda)
		if s["at"] == "airdrop":
			continue
		trains.setdefault(s["at"] if s["at"] not in ("hq",) else "hq", []).append(base + name)
		if s["at"] == "hq" and not s.get("hq_only"):
			trains["barracks"].append(base + name)
	# Veículos e andadores.
	for name, v in list(f["vehicles"].items()) + list(f["relic"].items()):
		u = units[v["unit"]]
		text = unit_template(civ, name, u, f, "vehicle")
		text = vehicle_turrets(civ, base, name, u, text)
		req, en = v["cost"]
		extra = cost_xml(req, en, v["pop"], v["time"])
		ident = tier_req(v["tier"])
		if name in f["relic"]:
			extra += "  <TrainingRestrictions>\n    <Category>Relic</Category>\n  </TrainingRestrictions>\n"
		elif is_drone(u):
			# Crânio servidor / drone de combate avulso: no máximo DRONE_LIMIT
			# (os que acompanham as esquadras não contam).
			extra += "  <TrainingRestrictions>\n    <Category>Drone</Category>\n  </TrainingRestrictions>\n"
		if v.get("garrison"):
			# Transporte (Rhino): leva a infantaria (gen_civs.garrison).
			extra += G["garrison"](v["garrison"])
		text = text.replace("  <Auras disable=\"\"/>\n", extra + "  <Auras disable=\"\"/>\n", 1)
		text = text.replace('    <Requirements disable=""/>\n', ident, 1)
		write("simulation/templates/%s%s.xml" % (base, name), text)
		trains.setdefault(v["at"], []).append(base + name)
	# Heróis.
	for name, h in f["heroes"].items():
		u = units[name]
		text = unit_template(civ, name, u, f, "hero")
		req, en = h["cost"]
		text = text.replace("  <Auras disable=\"\"/>\n", cost_xml(req, en, 3, 40) + "  <Auras disable=\"\"/>\n", 1)
		text = text.replace('    <Requirements disable=""/>\n', tier_req(h["tier"]), 1)
		write("simulation/templates/%shero_%s.xml" % (base, name), text)
		trains.setdefault(h.get("at", "hq"), []).append(base + "hero_" + name)
	# Construtor.
	b = units[f["builder"]]
	builds = "".join("      structures/%s/%s\n" % (civ, r) for r in roles_of(f) + f.get("extra_builds", []))
	n = f.get("builder_squad", 1)
	if n > 1:
		# Esquadrão de construtores (Orks: três Gretchins). Cada um constrói e
		# atira menos, e os n juntos rendem o mesmo que o construtor avulso:
		# o jogo soma n construtores como n^BuildTimeModifier (0,7), então a
		# taxa de cada um é 1 / n^0,7; o dano, 1/n.
		b = dict(b, hp=int(round(b["hp"] * f.get("builder_hp", 1.0))))
		for w in ("ranged", "melee"):
			if b.get(w):
				b[w] = dict(b[w], dmg={k: round(v / n, 2) for k, v in b[w]["dmg"].items()})
		rate = round(1.0 / n ** 0.7, 3)
		text = unit_template(civ, f["builder"], b, f, "builder")
		text = text.replace("  <Auras disable=\"\"/>\n",
			'  <Builder>\n    <Rate>%s</Rate>\n    <Entities datatype="tokens" replace="">\n%s    </Entities>\n  </Builder>\n' % (rate, builds) +
			"  <Auras disable=\"\"/>\n", 1)
		text = text.replace("  </Identity>\n", '    <Classes datatype="tokens">Worker DowBuilder</Classes>\n  </Identity>\n', 1)
		write("simulation/templates/%s%s.xml" % (base, f["builder"]), text)
		write("simulation/templates/%smember_%s.xml" % (base, f["builder"]), XML + HEADER + '''<!-- Reforço do esquadrão de construtores: %s. -->
<Entity parent="dow_member|%s%s">
%s  <Identity>
    <GenericName>%s</GenericName>
    <Tooltip>Reforço: mais um construtor para o esquadrão selecionado.</Tooltip>
    <SelectionGroupName>%sbuilder</SelectionGroupName>
  </Identity>
</Entity>
''' % (escape(b["name"]), base, f["builder"], cost_xml(20, 0, 0, 6), escape(b["name"]), base))
		tip = "%s Esquadrão de %d: constroem juntos no ritmo de um construtor; reforços comprados com o esquadrão selecionado." % (b["desc"], n)
		write("simulation/templates/%sbuilder.xml" % base, XML + HEADER + '''<!-- Esquadrão de construtores: %d x %s. -->
<Entity parent="dow_squad|%s%s">
%s  <BattalionLeader>
    <Role>skirmisher</Role>
    <Columns>3</Columns>
    <Spacing>2.5</Spacing>
    <MemberTemplates>%s</MemberTemplates>
    <InitialMembers>%d</InitialMembers>
    <ReinforceAnywhere/>
  </BattalionLeader>
  <Trainer>
    <Entities datatype="tokens" replace="">%smember_%s</Entities>
  </Trainer>
  <TrainingRestrictions>
    <Category>Worker</Category>
  </TrainingRestrictions>
  <Identity>
    <GenericName>%s</GenericName>
    <Tooltip>%s</Tooltip>
    <SelectionGroupName/>
  </Identity>
</Entity>
''' % (n, escape(b["name"]), base, f["builder"], cost_xml(60, 0, 1, 15), "%smember_%s:%d" % (base, f["builder"], n - 1), n - 1,
			base, f["builder"], escape(f.get("builder_squad_name", b["name"])), escape(tip)))
	else:
		text = unit_template(civ, f["builder"], b, f, "builder")
		text = text.replace("  <Auras disable=\"\"/>\n", cost_xml(60, 0, 1, 15) +
			'  <Builder>\n    <Rate>1.0</Rate>\n    <Entities datatype="tokens" replace="">\n%s    </Entities>\n  </Builder>\n' % builds +
			"  <TrainingRestrictions>\n    <Category>Worker</Category>\n  </TrainingRestrictions>\n  <Auras disable=\"\"/>\n", 1)
		text = text.replace("  </Identity>\n", '    <Classes datatype="tokens">Worker DowBuilder</Classes>\n  </Identity>\n', 1)
		write("simulation/templates/%sbuilder.xml" % base, text)
	trains["hq"].insert(0, base + "builder")
	# Veículos com torre e aeronave da Guarda (gen_civs.py).
	if f.get("turret_vehicles"):
		# vehicle_names: nome, descrição e retrato próprios de uma civ derivada
		# (as Sororitas usaram até ganharem o Immolator e o Exorcist próprios).
		over = f.get("vehicle_names", {})
		# "turret_attack" ali recebe G (as funções do gen_civs): lambda G: G["ranged"](...).
		table = {k: dict(G["IMPERIAL"]["vehicles"][k], **{x: ((lambda y=y: y(G)) if x == "turret_attack" else y)
			for x, y in over.get(k, {}).items() if x != "icon"}) for k in f["turret_vehicles"]}
		G["vehicles"](civ, table)
		G["aircraft"](civ, {k: G["IMPERIAL"]["aircraft"][k] for k in f.get("aircraft", [])})
		if F.base(civ) != civ:
			# Facção derivada (Vraks, tools/dow/vraks.py): malha, textura e
			# retrato são os da família.
			folder = os.path.join(MOD, "art/actors/vehicle", civ)
			for fname in sorted(os.listdir(folder)):
				text = open(os.path.join(folder, fname), encoding="utf-8").read()
				fixed = re.sub(r'(<mesh>|file=")vehicle/%s/' % civ, r"\1vehicle/%s/" % F.base(civ), text)
				if fixed != text:
					write("art/actors/vehicle/%s/%s" % (civ, fname), fixed)
		for k in f["turret_vehicles"] + f.get("aircraft", []):
			rel = "simulation/templates/units/%s/%s.xml" % (civ, k)
			text = open(os.path.join(MOD, rel), encoding="utf-8").read()
			icon = portrait(over[k]["icon"]) if "icon" in over.get(k, {}) else None
			fixed = re.sub(r"<Icon>units/%s/" % civ, "<Icon>units/%s/" % F.base(civ), text) if F.base(civ) != civ else text
			if icon:
				fixed = re.sub(r"<Icon>[^<]*</Icon>", "<Icon>%s</Icon>" % icon, fixed, 1)
			if fixed != text:
				write(rel, fixed)
		for k in f["turret_vehicles"] + f.get("aircraft", []):
			add_voice(base + k, F.VOICES[civ].get("vehicles", F.VOICES[civ]["_"]))
			trains.setdefault(f.get("vehicle_at", {}).get(k, "stable"), []).append(base + k)
	air_strikes(civ, f)
	return trains


# ------------------------------------------------------------ torres dos veículos
# Veículos com a torre de cima separada do casco (tools/models/tripo_structures.py
# GUNS: "<modelo>_turret" no relatório, com o "mount"): a torre é uma entidade
# de torreta (TurretHolder, como os blindados da Guarda em gen_civs.py), que
# gira e atira sozinha no que entra no alcance e volta para a frente sem alvo
# (TurretRest); o casco fica só com o corpo a corpo, se tiver.
# Tripulação atiradora (CREW): soldados em pé sobre a criatura, cada um uma
# torreta com a sua parte do tiro (o dano por segundo somado é o mesmo).
CREW = {
	# Squigoth: três Garotos Shoota na plataforma das costas (malha de 12 m,
	# piso da plataforma a ~6,4 m; X = lado, Y = altura, Z = frente).
	"squigoth": dict(actor="units/orks/ork_boy_shoota.xml", name="Garoto Shoota do Squigoth",
		points=[(0.0, 6.4, 0.4), (1.6, 6.4, -3.0), (-1.6, 6.4, -3.0)]),
}

TURRET_TEMPLATE = XML + HEADER + """<!-- %s: torreta de %s (gira e atira sozinha; o casco só anda). -->
<Entity parent="template_unit_vehicle_turret">
  <Attack replace="">
%s  </Attack>
  <Cost>
    <Population>0</Population>
    <Resources replace="">
      <requisition>0</requisition>
      <energy>0</energy>
    </Resources>
  </Cost>
  <Identity>
    <Civ>%s</Civ>
    <GenericName>%s</GenericName>
    <SpecificName>%s</SpecificName>
  </Identity>
  <Resistance disable=""/>
  <Sound>
    <SoundGroups>
      <attack_ranged>%s</attack_ranged>
      <attack_impact_ranged>attack/impact/arrow_impact.xml</attack_impact_ranged>
    </SoundGroups>
  </Sound>
  <Vision>
    <Range>%d</Range>
  </Vision>
  <VisualActor>
    <Actor>%s</Actor>
  </VisualActor>
</Entity>
"""


def turret_points(points, template):
	out = "  <TurretHolder>\n    <TurretPoints>\n"
	for i, (x, y, z) in enumerate(points):
		out += ("      <T%d>\n        <X>%.2f</X>\n        <Y>%.2f</Y>\n        <Z>%.2f</Z>\n        <Template>%s</Template>\n"
			"        <Ejectable>false</Ejectable>\n      </T%d>\n") % (i, x, y, z, template, i)
	return out + "    </TurretPoints>\n  </TurretHolder>\n"


def turret_actor(u, key):
	"""Actor da torre ao lado do actor do casco (u["model"]); nas Legiões e
	Capítulos (actor do casco com outra textura), a mesma troca na torre."""
	r = REPORT[key]
	civdir = r["mesh"].split("/")[1]
	hull = os.path.basename(REPORT[key[:-len("_turret")]]["texture"])[:-4]
	G["vehicle_actor"](civdir, key, "Torre do %s (gira sobre o casco)." % u["name"], texture=hull, dust=False, flash=True)
	actor = u["model"][:-4] + "_turret.xml"
	base_actor = "vehicle/%s/%s.xml" % (civdir, key)
	if actor != base_actor:
		hull_text = open(os.path.join(MOD, "art/actors", u["model"]), encoding="utf-8").read()
		tex = re.search(r'file="([^"]+)" name="baseTex"', hull_text).group(1)
		text = open(os.path.join(MOD, "art/actors", base_actor), encoding="utf-8").read()
		text = re.sub(r'file="[^"]+" name="baseTex"', 'file="%s" name="baseTex"' % tex, text)
		write("art/actors/" + actor, text)
	return actor


def tank_turret(civ, base, name, u, text):
	"""Tanque com torre de verdade (u["tank_turret"]; TankTurret.js e
	TurretCommand.js): o casco guarda o ataque, para receber as ordens e parar
	no alcance, e a torre mira e atira no alvo dele, ou no que ela achar."""
	t, r = u["tank_turret"], dict(u["ranged"])
	r["range"] += 8  # o eixo da torre fica atrás do centro do casco
	attack = ranged_xml(r).replace('<PreferredClasses datatype="tokens">', '<PreferredClasses datatype="tokens" replace="">')
	title, snd = "Torre do %s" % u["name"], F.SND[r["snd"]]
	turn = "  <Position>\n    <TurnRate>%s</TurnRate>\n  </Position>\n" % t["turn"]
	turret = TURRET_TEMPLATE % (escape(title), escape(u["name"]), attack, civ, escape(title), escape(title), snd, r["range"] + 10,
		u["model"][:-4] + "_turret.xml")
	turret = turret.replace("  <Vision>\n", turn + ("  <TankTurret>\n    <Muzzles>%s</Muzzles>\n    <Tolerance>%s</Tolerance>\n    <Sound>%s</Sound>\n"
		'  </TankTurret>\n  <TurretRest disable=""/>\n  <Vision>\n') % (t["muzzles"], t["tolerance"], snd), 1)
	write("simulation/templates/%s%s_turret.xml" % (base, name), turret)
	head, tail = text.rsplit("  <VisualActor>", 1)
	return head + turn + "  <TurretCommand/>\n" + turret_points([t["point"]], "%s%s_turret" % (base, name)) + "  <VisualActor>" + tail


def vehicle_turrets(civ, base, name, u, text):
	if u.get("tank_turret"):
		return tank_turret(civ, base, name, u, text)
	hull = os.path.basename(u["model"])[:-4]
	if u["model"].startswith("vehicle/") and hull in REPORT and not os.path.isfile(os.path.join(MOD, "art/actors", u["model"])):
		# Modelo Tripo sem actor escrito à mão (Hammerhead): o actor padrão dos veículos.
		G["vehicle_actor"](REPORT[hull]["mesh"].split("/")[1], hull, "%s (modelo Tripo do usuário): %s" % (u["name"], u["desc"]), flash=False)
	key = hull + "_turret"
	crew = CREW.get(name)
	if not u["ranged"] or not (crew or key in REPORT):
		return text
	r = dict(u["ranged"])
	if crew:
		points, actor, tname = crew["points"], crew["actor"], crew["name"]
		r["repeat"] = r["repeat"] * len(points)
		launch = 1.4
	else:
		m = REPORT[key]["mount"]
		points = [(-m[0] + 0.0, m[2], -m[1] + 0.0)]
		actor = turret_actor(u, key)
		tname = "Torre do %s" % u["name"]
		launch = round(0.5 * (REPORT[key]["max"][2] - REPORT[key]["min"][2]), 1)
	attack = re.sub(r'<LaunchPoint y="[0-9.]+"/>', '<LaunchPoint y="%.1f"/>' % launch, ranged_xml(r))
	attack = attack.replace('<PreferredClasses datatype="tokens">', '<PreferredClasses datatype="tokens" replace="">')
	snd = F.SND[r["snd"]]
	write("simulation/templates/%s%s_turret.xml" % (base, name), TURRET_TEMPLATE % (
		escape(tname), escape(u["name"]), attack, civ, escape(tname), escape(tname), snd, max(int(r["range"]) + 10, 60), actor))
	# Casco: sem o tiro (a torre atira); o corpo a corpo fica.
	hull_attack = melee_xml(u["melee"]) if u["melee"] else ""
	text = re.sub(r'  <Attack replace="">\n.*?  </Attack>\n',
		lambda _: '  <Attack replace="">\n%s  </Attack>\n' % hull_attack if hull_attack else '  <Attack disable=""/>\n', text, count=1, flags=re.S)
	head, tail = text.rsplit("</Entity>", 1)
	return head + turret_points(points, "%s%s_turret" % (base, name)) + "</Entity>" + tail


# ------------------------------------------------------------ ataques aéreos
# Caças e bombardeiros (modelos Tripo do usuário) não são treinados: são
# botões de ataque especial (AirSupportProvider, missão strategic_bomber) no
# prédio que os treinava, como o Ataque dos Bommerz. O avião entra pela
# borda, passa sobre a linha escolhida e sai.
# Marauder: ator próprio; enquanto não há o modelo, usa a malha do Thunderbolt.
MARAUDER_MESH = "thunderbolt"


def air_strikes(civ, f):
	for st in f.get("air_strikes", []):
		model = os.path.basename(st["actor"])[:-4]
		src = MARAUDER_MESH if model == "marauder" else model
		r = REPORT[src]
		civdir = r["mesh"].split("/")[1]
		G["vehicle_actor"](civdir, src, "Avião do ataque aéreo (modelo Tripo do usuário).", dust=False, flash=True)
		if model == "marauder":
			text = open(os.path.join(MOD, "art/actors/vehicle/%s/%s.xml" % (civdir, src)), encoding="utf-8").read()
			text = text.replace("<!-- Avião do ataque aéreo", "<!-- Marauder (provisório: malha do Thunderbolt até chegar o modelo próprio; troque MARAUDER_MESH em tools/dow/gen_dow.py)", 1)
			write("art/actors/" + st["actor"], text)
		key = st["key"]
		mission = st.get("mission", "strategic_bomber")
		comment = "%s: %s" % (f["name"], st["tip"])
		if mission == "air_patrol":
			# Caças: patrulha que circula o ponto atacando e volta à base (Modern Wars).
			gen_powers.patrol(civ, key, comment, st["actor"], st["speed"], st["altitude"], st["orbit"], rng=st["rng"], **st["patrol"])
		else:
			gen_powers.bomber(civ, key, comment, st["actor"], st["speed"], st["altitude"], st["damage"], st["radius"], st["bomb"])
		slots = f["powers"].setdefault(st["at"], [])
		if any(item[7:8] == (key,) for item in slots):
			continue
		used = {item[0] for item in slots}
		slot = next(n for n in ("special_1", "special_2", "special_3") if n not in used)
		slots.append((slot, st["cooldown"], "special/dow/powers/%s_%s" % (civ, key), st["name"], st["tip"], None,
			mission, key, st.get("bombs", 0), st.get("length", 0), st.get("tech")))


# ------------------------------------------------------------ estruturas
def roles_of(f):
	"""Prédios da facção: todos os de F.ROLES, ou só os de f["roles"]."""
	return f.get("roles", F.ROLES)


def clean_foundation(w, d):
	"""Planta sem andaimes, tijolos e carrinhos (pedido do usuário): só a
	marca de terra no chão, do tamanho do fndn_NxN que o gen_civs escolheria;
	o prédio sobe do chão como antes (prévia "construction|" do Foundation)."""
	return G["foundation"](w, d).replace("structures/fndn_", "props/structures/decals/dirt_")


def kit_model(civ, f, role):
	# Modelo próprio da facção (tools/models/tripo_structures.py): usado como está.
	if role in f.get("structures", {}):
		return f["structures"][role]
	model = f.get("models", {}).get(role, F.ROLE_MODEL[role])
	name = "%s_%s" % (f["kit"], model)
	if name not in REPORT:
		model = F.ROLE_MODEL[role]
		name = "%s_%s" % (f["kit"], model)
	if name not in REPORT:
		name = "%s_%s" % (f["kit"], "barracks")
	return name


def tint_texture(src_rel, dst_rel, tint):
	src = os.path.join(MOD, "art/textures/skins", src_rel)
	dst = os.path.join(MOD, "art/textures/skins", dst_rel)
	img = Image.open(src).convert("RGBA")
	r, g, b, a = img.split()
	lum = Image.merge("RGB", (r, g, b)).convert("L")
	out = Image.merge("RGBA", tuple(lum.point(lambda v, k=k: min(255, int(v * k))) for k in tint) + (a,))
	rgb = Image.blend(Image.merge("RGB", (r, g, b)), out.convert("RGB"), 0.75)
	rgb.putalpha(a)
	os.makedirs(os.path.dirname(dst), exist_ok=True)
	rgb.save(dst)


def lighten_image(img, lighten):
	"""Clareia uma textura escura (Eldar): o que não tem cor (painéis pretos e
	cinzentos) vira o tom claro dado em lighten["base"], guardando o desenho
	(as linhas mais escuras continuam mais escuras); o que tem cor (os
	detalhes azuis) fica e ganha brilho."""
	import numpy as np
	a = np.asarray(img.convert("RGBA"), dtype=np.float32) / 255.0
	rgb, alpha = a[..., :3], a[..., 3:]
	lum = rgb @ np.array([0.3, 0.59, 0.11], dtype=np.float32)
	hi, lo = rgb.max(axis=2), rgb.min(axis=2)
	sat = (hi - lo) / (hi + 1e-4)
	base = np.array(lighten["base"], dtype=np.float32) / 255.0
	lift, gain = lighten.get("lift", 0.62), lighten.get("gain", 0.8)
	neutral = np.clip(base * (lift + gain * lum)[..., None], 0, 1)
	colour = np.clip(rgb * lighten.get("colour_gain", 1.3) + 0.06, 0, 1)
	w = (np.clip((sat - 0.25) / 0.35, 0, 1) * np.clip(lum * 4, 0, 1))[..., None]
	out = np.concatenate([neutral * (1 - w) + colour * w, alpha], axis=2)
	return Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGBA")


def faction_texture(civ, f, model, src):
	"""Textura do prédio com o ajuste de cor da facção (tint ou lighten)."""
	if f.get("tint"):
		new = "structural/%s/%s.png" % (civ, model)
		tint_texture(src, new, f["tint"])
		return new
	if f.get("lighten"):
		new = "structural/%s/%s_light.png" % (civ, model)
		img = lighten_image(Image.open(os.path.join(MOD, "art/textures/skins", src)), f["lighten"])
		os.makedirs(os.path.dirname(os.path.join(MOD, "art/textures/skins", new)), exist_ok=True)
		img.save(os.path.join(MOD, "art/textures/skins", new))
		return new
	return src


STRUCT_ACTOR = XML + "%s<!-- %s -->\n<actor version=\"1\">\n\t<castshadow/>\n\t<group>\n\t\t<variant frequency=\"1\" name=\"Base\">\n\t\t\t<mesh>%s</mesh>\n%s\t\t\t<textures>\n%s\t\t\t</textures>\n\t\t</variant>\n\t</group>\n\t<group>\n\t\t<variant frequency=\"1\" name=\"alive\"/>\n\t\t<variant name=\"death\">\n\t\t\t<props>\n\t\t\t\t<prop actor=\"particle/destruction_smoke_med.xml\" attachpoint=\"root\"/>\n\t\t\t\t<prop actor=\"particle/destruction_dust_med.xml\" attachpoint=\"root\"/>\n\t\t\t\t<prop actor=\"particle/exp_big.xml\" attachpoint=\"root\"/>\n\t\t\t</props>\n\t\t</variant>\n\t</group>\n\t<material>%s</material>\n</actor>\n"


def struct_textures(r, base):
	"""Texturas e material do actor do prédio: os do Tripo trazem AO, normal e
	especular (tools/models/tripo_structures.py) e usam o material completo."""
	tex = [(base, "baseTex")]
	if "ao" in r:
		tex += [(r["norm"], "normTex"), (r["spec"], "specTex"), (r["ao"], "aoTex")]
	lines = "".join("\t\t\t\t<texture file=\"%s\" name=\"%s\"/>\n" % t for t in tex)
	return lines, ("player_trans_ao_parallax_spec.xml" if "ao" in r else "player_trans.xml")


def write_struct_actor(civ, f, role, model, r, props, tex):
	mesh, extra = r["mesh"], ""
	# Prédio vivo (tools/models/tyranid_alive.py): a mesma malha com esqueleto
	# e uma animação "Idle" em ciclo.
	alive = "skeletal/%s/%s.dae" % (civ, model)
	if os.path.isfile(os.path.join(MOD, "art/meshes", alive)):
		mesh = alive
		extra = ("\t<group>\n\t\t<variant frequency=\"1\" name=\"Idle\">\n\t\t\t<animations>\n"
			"\t\t\t\t<animation file=\"creature/%s/idle.dae\" name=\"Idle\" speed=\"100\"/>\n"
			"\t\t\t</animations>\n\t\t</variant>\n\t</group>\n" % model)
	actor = STRUCT_ACTOR % (HEADER, escape(f["names"][role]), mesh, props, *struct_textures(r, tex))
	write("art/actors/structures/dow/%s/%s.xml" % (civ, role), actor.replace("\t<material>", extra + "\t<material>"))


def struct_actor(civ, f, role):
	model = kit_model(civ, f, role)
	r = REPORT[model]
	tex = r["texture"] if role in f.get("structures", {}) else faction_texture(civ, f, model, r["texture"])
	# Sem base (pedestal) embaixo: a malha já sai com o chão na base sólida
	# do prédio (export_models.solid_ground), encostada no terreno.
	# Partículas do prédio (aura e campo de força Eldar, portal, raios do reator Ork).
	fx = struct_fx.props_for(civ, role, model, r) + ritual_fx.props_for(civ, role, model, r)
	props = "\t\t\t<props>\n%s\t\t\t</props>\n" % fx if fx else ""
	write_struct_actor(civ, f, role, model, r, props, tex)
	return "structures/dow/%s/%s.xml" % (civ, role), model


def box(model):
	lo, hi = REPORT[model]["min"], REPORT[model]["max"]
	return hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]


def struct_icon(civ, f, model):
	if model in f.get("structures", {}).values():
		# Retrato de tools/models/render_icons.py. Os capítulos dos Space
		# Marines (chapters.py) usam os retratos padrão da facção de origem.
		# Facção derivada com prédios próprios (Sororitas): o retrato da própria civ.
		for owner in (civ, f.get("parent", civ)):
			rel = "structures/%s/%s.png" % (owner, model)
			if os.path.isfile(os.path.join(MOD, "art/textures/ui/session/portraits", rel)):
				return rel
		return "emblems/emblem_%s.png" % civ
	kit = f["kit"]
	rel = "structures/%s/%s.png" % (kit, model)
	if os.path.isfile(os.path.join(MOD, "art/textures/ui/session/portraits", rel)):
		if f.get("lighten"):
			# Ícone com o mesmo clareamento da textura do prédio.
			light = "structures/%s/%s_light.png" % (kit, model)
			lighten_image(Image.open(os.path.join(MOD, "art/textures/ui/session/portraits", rel)), f["lighten"]).save(
				os.path.join(MOD, "art/textures/ui/session/portraits", light))
			return light
		return rel
	return "emblems/emblem_%s.png" % civ


def arrows(f, lo, hi):
	"""Flechas (tiros) das torres; os Imperial Fists (chapters.py) têm mais."""
	k = f.get("turret_arrows", 1.0)
	return int(round(lo * k)), int(round(hi * k))


def tower_attack(name, rng, repeat, ammo, snd, arrows, vs=None, minr=0, splash=None, **dmg):
	r = F.R(name, rng, repeat, ammo=ammo, snd=snd, vs=vs, minr=minr, splash=splash, pref="Human" if not vs else "Vehicle", **dmg)
	text = ranged_xml(r).replace('<LaunchPoint y="2.2"/>', '<LaunchPoint y="4"/>')
	text = text.replace("      <MaxRange>", "      <Origin>\n        <X>0</X>\n        <Y>4</Y>\n        <Z>0</Z>\n      </Origin>\n      <MaxRange>", 1)
	return ('  <Attack>\n%s  </Attack>\n  <BuildingAI>\n    <DefaultArrowCount>%d</DefaultArrowCount>\n    <MaxArrowCount>%d</MaxArrowCount>\n    <GarrisonArrowMultiplier>1</GarrisonArrowMultiplier>\n    <GarrisonArrowClasses>Infantry</GarrisonArrowClasses>\n  </BuildingAI>\n'
		"  <Sound>\n    <SoundGroups>\n      <attack_ranged>%s</attack_ranged>\n    </SoundGroups>\n  </Sound>\n") % (text, arrows[0], arrows[1], F.SND[snd])


GUN_ACTOR = XML + "%s<!-- %s: a arma, que gira sobre a base. -->\n<actor version=\"1\">\n\t<castshadow/>\n\t<group>\n\t\t<variant frequency=\"1\" name=\"Base\">\n\t\t\t<mesh>%s</mesh>\n\t\t\t<textures>\n%s\t\t\t</textures>\n\t\t</variant>\n\t</group>\n\t<group>\n\t\t<variant frequency=\"1\" name=\"alive\"/>\n\t\t<variant name=\"death\">\n\t\t\t<props>\n\t\t\t\t<prop actor=\"particle/destruction_smoke_small.xml\" attachpoint=\"root\"/>\n\t\t\t</props>\n\t\t</variant>\n\t</group>\n\t<material>%s</material>\n</actor>\n"


def turret_gun(civ, f, model):
	"""Torre com a arma separada da base (tools/models/tripo_structures.py
	GUNS): a base não atira; a arma é uma entidade de torreta (TurretHolder,
	padrão das torres dos veículos) que gira na direção do alvo e volta para a
	frente sem alvo (TurretRest). Não pode ser alvo (sem Resistance): quem
	ataca, ataca a base, e ela morre junto."""
	g = REPORT[model + "_gun"]
	m = g["mount"]
	am, sn, _, _ = TURRETS[F.base(civ)]
	# Mesmo dano por segundo das duas flechas da torre antiga, num tiro só
	# (as flechas extras dos Imperial Fists viram cadência).
	repeat = int(round(300 / f.get("turret_arrows", 1.0)))
	r = F.R("Bólter pesado", 70, repeat, ammo=am, snd=sn, pref="Human", Pierce=12, Crush=2)
	text = re.sub(r'<LaunchPoint y="[0-9.]+"/>', '<LaunchPoint y="%.1f"/>' % (0.45 * (g["max"][2] - g["min"][2])), ranged_xml(r))
	text = text.replace('<PreferredClasses datatype="tokens">', '<PreferredClasses datatype="tokens" replace="">')
	actor = "structures/dow/%s/turret_gun.xml" % civ
	write("art/actors/" + actor, GUN_ACTOR % (HEADER, escape(f["names"]["turret"]), g["mesh"], *struct_textures(g, g["texture"])))
	write("simulation/templates/structures/%s/turret_gun.xml" % civ, XML + HEADER + """<!-- Arma da %s (gira sobre a base; a base é structures/%s/turret). -->
<Entity parent="template_unit_vehicle_turret">
  <Attack>
%s  </Attack>
  <Cost>
    <Population>0</Population>
    <Resources replace="">
      <requisition>0</requisition>
      <energy>0</energy>
    </Resources>
  </Cost>
  <Health>
    <Max>900</Max>
  </Health>
  <Identity>
    <Civ>%s</Civ>
    <GenericName>%s</GenericName>
    <SpecificName>%s</SpecificName>
    <Classes datatype="tokens" replace="">DowTurretGun</Classes>
    <VisibleClasses datatype="tokens" replace=""/>
  </Identity>
  <Position>
    <TurnRate>4.0</TurnRate>
  </Position>
  <Resistance disable=""/>
  <Sound>
    <SoundGroups>
      <attack_ranged>%s</attack_ranged>
    </SoundGroups>
  </Sound>
  <Vision>
    <Range>80</Range>
  </Vision>
  <VisualActor>
    <Actor>%s</Actor>
  </VisualActor>
</Entity>
""" % (escape(f["names"]["turret"]), civ, text, civ, escape(f["names"]["turret"]), escape(f["names"]["turret"]), F.SND[sn], actor))
	return """  <Attack disable=""/>
  <BuildingAI disable=""/>
  <GarrisonHolder disable=""/>
  <TurretHolder>
    <TurretPoints>
      <Gun>
        <!-- X = lado, Y = altura, Z = frente: "mount" do relatório (X = -x, Y = z, Z = -y). -->
        <X>%.2f</X>
        <Y>%.2f</Y>
        <Z>%.2f</Z>
        <Template>structures/%s/turret_gun</Template>
        <Angle>0</Angle>
        <Ejectable>false</Ejectable>
      </Gun>
    </TurretPoints>
  </TurretHolder>
  <Upgrade disable=""/>
""" % (-m[0] + 0.0, m[2], -m[1] + 0.0, civ)


TURRETS = {
	"imperial": ("bolt", "bolt", "las_heavy", "lasgun"), "marines": ("bolt", "bolt", "rocket", "cannon"), "orks": ("heavy", "bolt", "rocket", "cannon"),
	"eldar": ("rifle", "splinter", "pulse_heavy", "pulse"), "dark_eldar": ("rifle", "splinter", "pulse_heavy", "rail"),
	"chaos": ("bolt", "bolt", "rocket", "cannon"), "necron": ("gauss", "gauss", "gauss", "gauss"), "tau": ("pulse", "pulse", "pulse_heavy", "rail"),
	"tyranids": ("rifle", "splinter", "rifle", "splinter"),
}

PARENTS = dict(hq="structures/rome/civil_centre", barracks="structures/rome/barracks", generator="structures/rome/field",
	thermo="structures/rome/field", armory="structures/rome/forge", stable="structures/rome/stable", arsenal="structures/rome/arsenal",
	turret="structures/rome/sentry_tower", at_turret="structures/rome/tower_artillery", fortress="structures/rome/fortress",
	banner="structures/rome/sentry_tower", auxiliary="structures/rome/barracks", archive="structures/rome/arsenal")
COSTS = dict(hq=(1200, 400, 150), barracks=(250, 0, 45), generator=(80, 0, 30), thermo=(200, 100, 60), armory=(200, 0, 45),
	stable=(250, 100, 60), arsenal=(300, 150, 60), turret=(100, 30, 30), at_turret=(150, 80, 40), fortress=(500, 400, 120),
	banner=(220, 60, 40), auxiliary=(220, 0, 45), archive=(300, 150, 60))
HP = dict(hq=5000, barracks=2500, generator=900, thermo=1600, armory=2000, stable=2800, arsenal=2600, turret=900, at_turret=1000, fortress=6000, banner=1800, auxiliary=2200, archive=2400)
TIER = dict(stable=1, arsenal=2, thermo=2, at_turret=2, fortress=3, archive=2)
POP = dict(hq=40, barracks=20, stable=10, arsenal=20, fortress=30, banner=10, auxiliary=10)


# Prédios com poderes especiais e o nível que os libera.
POWER_TECH = {"barracks": None, "armory": "phase_town", "stable": "phase_town", "arsenal": "phase_city", "banner": "phase_city",
	"fortress": "phase_town"}
# Bombardeio: bombas por passagem e comprimento do tapete (m), se o poder não disser.
BOMBER_DEFAULT = (10, 60)


def powers_xml(civ, f, where):
	"""Poderes (AirSupportProvider) do prédio `where`. Cada poder:
	(tipo, recarga, template, nome, descrição, esquadrões[, missão[, ícone[, bombas, comprimento]]]).
	tipo special_N roda a `missão` com o próprio template (tools/dow/gen_powers.py);
	ícone: chave do ícone tingido special/<civ>_<chave>.png."""
	items = f["powers"].get(where, [])
	if not items:
		return ""
	out = "  <AirSupportProvider>\n"
	for item in items:
		kind, cd, template, name, tip, squads = item[:6]
		mission = item[6] if len(item) > 6 and item[6] else None
		icon = item[7] if len(item) > 7 else None
		out += "    <%s>\n      <Cooldown>%d</Cooldown>\n      <Template>%s</Template>\n" % (kind, cd, template)
		if mission:
			out += "      <Mission>%s</Mission>\n" % mission
		if (mission or kind) == "strategic_bomber":
			count, length = item[8:10] if len(item) > 9 else BOMBER_DEFAULT
			out += "      <BombCount>%d</BombCount>\n      <BombingLength>%d</BombingLength>\n" % (count, length)
		if squads:
			out += '      <Battalion datatype="tokens">%s</Battalion>\n' % " ".join("units/%s/%s" % (civ, s) for s in squads)
			if kind == "tunnel":
				out += "      <MinDistanceFromEnemyStructures>40</MinDistanceFromEnemyStructures>\n"
		tech = item[10] if len(item) > 10 and item[10] else POWER_TECH.get(where)
		if tech:
			out += "      <RequiredTechnology>%s</RequiredTechnology>\n" % tech
		if icon:
			out += "      <Icon>%s</Icon>\n" % gen_powers.gen_icon(civ, icon, mission or kind)
		out += "      <Name>%s</Name>\n      <Tooltip>%s</Tooltip>\n    </%s>\n" % (escape(name), escape(tip), kind)
	return out + "  </AirSupportProvider>\n"


def powers_note(f, role, tooltip=""):
	"""Frase do tooltip do prédio sobre os poderes novos (arsenal e caserna já falam deles)."""
	items = f["powers"].get(role, []) if role in ("armory", "stable") else []
	items = [item for item in items if item[3] not in tooltip]  # o tooltip já cita
	if not items:
		return ""
	lv3 = [item[3] for item in items if len(item) > 10 and item[10] == "phase_city"]
	lv2 = [item[3] for item in items if item[3] not in lv3]
	note = " Poder especial (Nível 2): %s." % ", ".join(lv2) if lv2 else ""
	return note + (" Nível 3: %s." % ", ".join(lv3) if lv3 else "")


def gen_structures(civ, f, trains):
	mode = f["mode"]
	# orbital (Space Marines): as estruturas descem em cápsulas de desembarque
	# (ZZ_DowSummon.js) e se montam sozinhas, como as invocadas.
	summoned = mode in ("summon", "orbital")
	auto = f.get("autobuild", 1.6 if summoned else 0.3)
	lost = [r for r, units in trains.items() if units and r not in roles_of(f)]
	if lost:
		sys.exit("%s: unidades treinadas em prédios que a facção não tem: %s" % (civ, lost))
	for role in roles_of(f):
		actor, model = struct_actor(civ, f, role)
		w, d, h = box(model)
		req, en, time = f.get("costs", {}).get(role, COSTS[role])
		if summoned:
			time = int(time * 0.8)
		name = f["names"][role]
		classes, visible, extra = [], [], ""
		tooltip = {
			"hq": "Quartel-General: treina o construtor, o esquadrão básico e o herói; pesquisa os Níveis 2 e 3. Gera 2 de Requisição por segundo.",
			"barracks": "Treina os esquadrões de infantaria.",
			"generator": "Gera 1 de Energia por segundo. Limite de 4, mais 2 por Quartel-General.",
			"thermo": "Gerador avançado: 3 de Energia por segundo. Limite de 2.",
			"armory": "Pesquisa melhorias de armas e armaduras. Exigido pelo Nível 2.",
			"stable": "Treina veículos e andadores.",
			"arsenal": "Estrutura de nível: exigida pelo Nível 3. Libera o poder especial da facção (Nível 3).",
			"turret": "Defesa contra infantaria.",
			"at_turret": "Defesa contra veículos.",
			"fortress": "Estrutura suprema (Nível 3): treina a unidade suprema da facção.",
			"auxiliary": "Quartel dos auxiliares: treina os esquadrões aliados da facção.",
			"archive": "Arquivo (Nível 2): pesquisa as tecnologias de fortificação e artilharia da facção.",
			"banner": "Estandarte: atira na infantaria que chega perto e dá +10 de população. É a estrutura de nível (exigida pelo Nível 3) e libera o poder especial da facção (Nível 3).",
		}[role]
		tooltip = f.get("tooltips", {}).get(role, tooltip)
		if role == "hq":
			classes += ["BattalionResupplyPoint", "DowHQ"]
			extra += ('  <ResourceTrickle>\n    <Rates>\n      <requisition>2.0</requisition>\n    </Rates>\n    <Interval>1000</Interval>\n  </ResourceTrickle>\n'
				'  <ResourceDropsite disable=""/>\n')
		elif role in ("barracks", "auxiliary"):
			# auxiliary: o segundo quartel (Tau: Centro de Moldagem Kroot).
			classes += ["BattalionResupplyPoint"]
		elif role in ("generator", "thermo"):
			extra += ('  <ResourceSupply disable=""/>\n'
				'  <ResourceTrickle>\n    <Rates>\n      <energy>%s</energy>\n    </Rates>\n    <Interval>1000</Interval>\n  </ResourceTrickle>\n') % (
				"%.1f" % f.get("energy", 1.0) if role == "generator" else "3.0")
		elif role == "armory":
			classes += ["DowArmory"]
		elif role == "arsenal":
			classes += ["DowTierBuilding"]
		elif role == "banner":
			classes += ["DowTierBuilding"]
			am, sn, _, _ = TURRETS[F.base(civ)]
			extra += tower_attack("Big shootas", 65, 700, am, sn, arrows(f, 2, 4), Pierce=10, Crush=2) + '  <GarrisonHolder>\n    <Max>3</Max>\n  </GarrisonHolder>\n  <Upgrade disable=""/>\n'
		elif role == "turret" and model + "_gun" in REPORT:
			extra += turret_gun(civ, f, model)
		elif role == "turret":
			am, sn, _, _ = TURRETS[F.base(civ)]
			extra += tower_attack("Arma pesada", 70, 600, am, sn, arrows(f, 2, 4), Pierce=12, Crush=2) + '  <GarrisonHolder>\n    <Max>2</Max>\n  </GarrisonHolder>\n  <Upgrade disable=""/>\n'
		elif role == "at_turret":
			_, _, am, sn = TURRETS[F.base(civ)]
			extra += tower_attack("Arma antitanque", 85, 3500, am, sn, arrows(f, 1, 2), vs=F.AT, minr=6, Pierce=50, Crush=30) + '  <GarrisonHolder>\n    <Max>2</Max>\n  </GarrisonHolder>\n'
		elif role == "fortress":
			am, sn, _, _ = TURRETS[F.base(civ)]
			extra += tower_attack("Defesas da fortaleza", 80, 900, am, sn, arrows(f, 4, 12), Pierce=16, Crush=4)
			extra += "  <GarrisonHolder>\n    <Max>10</Max>\n  </GarrisonHolder>\n"
		# Tecnologias do prédio (tools/dow/techs.py, dos atlas de refs/techs/):
		# os que não pesquisam nada levam a lista vazia, senão herdariam as do
		# jogo base (cerco no arsenal, forte na fortaleza).
		if role not in ("generator", "thermo", "turret", "at_turret"):
			extra += tech_table.researcher_xml(civ, role) or tech_table.EMPTY
		if role in trains:
			extra += '  <Trainer>\n    <Entities datatype="tokens" replace="">\n%s    </Entities>\n  </Trainer>\n' % "".join("      %s\n" % t for t in trains[role])
		elif role not in ("turret", "at_turret", "generator", "thermo", "banner"):
			extra += '  <Trainer disable=""/>\n'
		if role in POP:
			extra += "  <Population>\n    <Bonus>%d</Bonus>\n  </Population>\n" % POP[role]
		if role in POWER_TECH:
			extra += powers_xml(civ, f, role)
			tooltip += powers_note(f, role, tooltip)
		tier = f.get("tiers", {}).get(role, TIER.get(role, 1))
		out = XML + HEADER + "<!-- %s (%s) -->\n<Entity parent=\"%s\">\n" % (escape(name), role, PARENTS[role])
		out += cost_xml(req, en, None, time)
		out += ('  <Footprint replace="">\n    <Square width="%.1f" depth="%.1f"/>\n    <Height>%.1f</Height>\n  </Footprint>\n'
			'  <Obstruction>\n    <Static width="%.1f" depth="%.1f"/>\n  </Obstruction>\n') % (w + 1.0, d + 1.0, h, max(2.0, w - 1.0), max(2.0, d - 1.0))
		out += "  <Health>\n    <Max>%d</Max>\n  </Health>\n" % int(HP[role] * f.get("structure_hp", 1.0))
		# Planta que se constrói sozinha (AutoBuildable do jogo base): a taxa é
		# em "construtores"; as invocadas levam a classe DowSummoned (efeito).
		out += "  <AutoBuildable>\n    <Rate>%s</Rate>\n  </AutoBuildable>\n" % auto
		category = {"generator": "Field", "thermo": "Reactor"}.get(role)
		out += "  <BuildRestrictions>\n    <Territory>own neutral</Territory>\n%s  </BuildRestrictions>\n" % (
			"    <Category>%s</Category>\n" % category if category else "")
		if summoned:
			classes.append("DowSummoned")
		out += "  <TerritoryDecay disable=\"\"/>\n"
		out += "  <Identity>\n    <Civ>%s</Civ>\n    <GenericName>%s</GenericName>\n    <SpecificName>%s</SpecificName>\n" % (civ, escape(name), escape(f["name"]))
		out += "    <Tooltip>%s</Tooltip>\n    <Icon>%s</Icon>\n" % (escape(tooltip), struct_icon(civ, f, model))
		out += '    <Classes datatype="tokens">%s</Classes>\n' % " ".join(classes + ["Dow" + role.title().replace("_", "")])
		out += tier_req(tier) if tier > 1 else '    <Requirements disable=""/>\n'
		out += "  </Identity>\n"
		out += extra
		out += "  <StatusBars>\n    <HeightOffset>%.1f</HeightOffset>\n  </StatusBars>\n" % (h + 3.0)
		out += "  <VisualActor>\n    <Actor>%s</Actor>\n    <FoundationActor>%s</FoundationActor>\n  </VisualActor>\n</Entity>\n" % (
			actor, clean_foundation(w, d))
		write("simulation/templates/structures/%s/%s.xml" % (civ, role), out)
	# Posto de escuta: o ponto estratégico promovido (Upgrade do ponto).
	model = kit_model(civ, f, "listening_post")
	actor = "structures/dow/%s/listening_post.xml" % civ
	r = REPORT[model]
	fx = struct_fx.props_for(civ, "listening_post", model, r)
	fx = "\t\t\t<props>\n%s\t\t\t</props>\n" % fx if fx else ""
	write_struct_actor(civ, f, "listening_post", model, r, fx,
		r["texture"] if "listening_post" in f.get("structures", {}) else faction_texture(civ, f, model, r["texture"]))
	am, sn, _, _ = TURRETS[F.base(civ)]
	write("simulation/templates/structures/%s/listening_post.xml" % civ, XML + HEADER + '''<!-- %s: ponto estratégico fortificado. -->
<Entity parent="template_dow_listening_post">
%s  <Identity>
    <Civ>%s</Civ>
    <GenericName>%s</GenericName>
    <SpecificName>%s</SpecificName>
    <Icon>%s</Icon>
  </Identity>
  <VisualActor>
    <Actor>%s</Actor>
  </VisualActor>
</Entity>
''' % (escape(f["names"]["listening_post"]), tower_attack("Defesas do posto", 60, 900, am, sn, (1, 3), Pierce=10, Crush=2), civ,
		escape(f["names"]["listening_post"]), escape(f["name"]), struct_icon(civ, f, model), actor))


# ----------------------------------------------------------- civ e jogador
def emblem(civ, f):
	src = os.path.join(W40K, "art/textures/ui/wh40k/emblems", f["emblem"])
	dst = os.path.join(MOD, "art/textures/ui/session/portraits/emblems/emblem_%s.png" % civ)
	os.makedirs(os.path.dirname(dst), exist_ok=True)
	Image.open(src).convert("RGBA").resize((256, 256), Image.LANCZOS).save(dst)
	# Cópia grande para o seletor em grade (gui/dow_civs).
	big = os.path.join(MOD, "art/textures/ui/dow/emblems/%s.png" % civ)
	os.makedirs(os.path.dirname(big), exist_ok=True)
	Image.open(src).convert("RGBA").resize((256, 256), Image.LANCZOS).save(big)


MUSIC = {
	"Imperium": ["Crusade", "Gregorian_Chant", "Heroic_Age", "Five_Armies", "Clash_Defiant", "Death_of_Kings"],
	"Caos": ["Unholy_Knight", "Darkest_Child", "Gathering_Darkness", "Black_Vortex", "Volatile_Reaction", "Death_of_Kings"],
	"Xenos": ["Rites", "Crypto", "Mechanolith", "Lightless_Dawn", "Black_Vortex", "Dark_Times"],
}


# Peças de escaramuça do jogo base -> papel da estrutura nas facções DoW.
SKIRMISH_ROLES = {"field": "generator", "forge": "armory", "stable": "stable", "arsenal": "arsenal", "range": "",
	"sentry_tower": "turret", "defense_tower": "turret", "outpost": ""}


def civ_json(civ, f):
	tracks = MUSIC[f["group"]]
	music = [{"File": "w40k/%s.ogg" % t, "Type": "peace" if i < 2 else "battle"} for i, t in enumerate(tracks[:5])]
	music.append({"File": "w40k/Heroic_Age.ogg", "Type": "victory"})
	music.append({"File": "w40k/Death_of_Kings.ogg", "Type": "defeat"})
	start = [{"Template": "structures/%s/hq" % civ}, {"Template": "units/%s/builder" % civ}]
	# Esquadrão inicial: o treinado no QG ou, se o QG só faz o construtor (a
	# Guarda: pelotões no Comando de Infantaria), o primeiro da lista.
	first = next((n for n, s in f["squads"].items() if s["at"] == "hq"), next(iter(f["squads"])))
	start.append({"Template": "units/%s/%s" % (civ, first)})
	data = {
		"Code": civ, "Culture": "w40k", "Name": f["name"], "Region": f["group"],
		"Emblem": "session/portraits/emblems/emblem_%s.png" % civ, "History": f["history"],
		"Music": music,
		"CivBonuses": [{"Name": n, "History": "", "Description": d} for n, d in f["bonuses"]],
		"WallSets": [], "StartEntities": start, "AINames": f["ai"],
		"SkirmishReplacements": {
			"skirmish/structures/default_civil_centre": "structures/%s/hq" % civ,
			"skirmish/units/default_support_female_citizen": "units/%s/builder" % civ,
			"skirmish/units/default_support_civilian": "",
			"skirmish/units/default_infantry_melee_b": "units/%s/%s" % (civ, first),
			"skirmish/units/default_infantry_ranged_b": "",
			"skirmish/units/default_cavalry": "", "skirmish/units/default_siege_ram": "",
			"skirmish/units/default_ship_arrow": "", "skirmish/units/default_ship_scout": "",
			"skirmish/structures/default_house_10": "", "skirmish/structures/default_house_5": "",
			"skirmish/structures/default_corral": "", "skirmish/structures/default_fortress": "",
			"skirmish/structures/default_market": "", "skirmish/structures/default_temple": "",
			"skirmish/structures/default_wall_gate": "", "skirmish/structures/default_wall_long": "",
			"skirmish/structures/default_wall_medium": "", "skirmish/structures/default_wall_short": "",
			"skirmish/structures/default_wall_tower": "", "skirmish/structures/default_wonder": "",
			"skirmish/structures/default_farmstead": "", "skirmish/structures/default_storehouse": "",
			"skirmish/structures/default_dock": "", "skirmish/structures/default_barracks": "structures/%s/barracks" % civ,
			# Prédios de mapas feitos à mão (Atlas): viram o papel equivalente da
			# facção, ou somem quando ela não o tem.
			**{"skirmish/structures/default_" + k: ("structures/%s/%s" % (civ, role) if role in roles_of(f) else "")
				for k, role in SKIRMISH_ROLES.items()},
			"skirmish/units/special_starting_unit": "",
		},
		"SelectableInGameSetup": True,
	}
	write("simulation/data/civs/%s.json" % civ, json.dumps(data, indent="\t", ensure_ascii=False) + "\n")


# Crânios servidores / drones de combate avulsos por jogador (categoria Drone).
DRONE_LIMIT = 6
# Heróis vivos ao mesmo tempo (categoria Hero; o padrão do jogo é 1). A Guarda
# pode ter um de cada: o MatchLimit 1 de template_unit_hero impede o repetido.
HERO_LIMIT = {"imperial": 3}


def player(civ, f):
	write("simulation/templates/special/players/%s.xml" % civ, XML + HEADER + '''<!-- %s: sem casas; Requisição dos pontos estratégicos e do QG, Energia dos geradores. -->
<Entity parent="template_player">
  <EntityLimits>
    <Limits>
      <Worker>4</Worker>
      <Field>4</Field>
      <Reactor>2</Reactor>
      <Relic>1</Relic>
      <Drone>%d</Drone>
%s    </Limits>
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
''' % (escape(f["name"]), DRONE_LIMIT, "      <Hero>%d</Hero>\n" % HERO_LIMIT[civ] if civ in HERO_LIMIT else "", civ, escape(f["name"]), escape(f["history"]), civ))
	write("simulation/templates/special/rallypoints/%s.xml" % civ, XML + HEADER +
		'<Entity parent="special/rallypoint">\n  <Identity>\n    <Civ>%s</Civ>\n  </Identity>\n</Entity>\n' % civ)


def hide_base_civs():
	"""As civs do jogo base continuam existindo (mapas e scripts as citam), mas
	saem da escolha de civilização."""
	with zipfile.ZipFile(PUBLIC_ZIP) as z:
		for name in z.namelist():
			if name.startswith("simulation/data/civs/") and name.endswith(".json"):
				data = json.loads(z.read(name).decode("utf-8"))
				data["SelectableInGameSetup"] = False
				write(name, json.dumps(data, indent="\t", ensure_ascii=False) + "\n")


def techs():
	tier = {
		"phase_town_generic": ("Nível 2", "Requisição e Energia para o Nível 2: libera veículos, esquadrões de elite e as estruturas avançadas.",
			{"requisition": 400, "energy": 200}, "DowArmory", "Exige um Arsenal (estrutura de pesquisa).", "phase_village", "phase_town", 45,
			"Avança para o Nível 2."),
		"phase_city_generic": ("Nível 3", "O Nível 3 libera as tropas de elite, o poder especial e a unidade suprema.",
			{"requisition": 800, "energy": 600}, "DowTierBuilding", "Exige a estrutura de nível (Nível 2).", "phase_town_generic", "phase_city", 70,
			"Avança para o Nível 3."),
	}
	for name, (gen, desc, cost, cls, reqtip, sup, rep, time, tip) in tier.items():
		path = os.path.join(MOD, "simulation/data/technologies/%s.json" % name)
		data = json.load(open(path, encoding="utf-8"))
		data.update({"genericName": gen, "specificName": {}, "description": desc, "cost": cost,
			"requirements": {"entity": {"class": cls, "number": 1}}, "requirementsTooltip": reqtip, "researchTime": time, "tooltip": tip})
		write("simulation/data/technologies/%s.json" % name, json.dumps(data, indent="\t", ensure_ascii=False) + "\n")


def specials():
	"""Ponto estratégico (gaia), posto de escuta, efeito de invocação e as saídas
	de esquadrão dos poderes (Teia e fenda disforme)."""
	# Cápsula da Guarda e tumba Necron (tabelas antigas de gen_civs.py).
	for civ, table in (("imperial", G["IMPERIAL"]), ("necron", G["NECRON"]), ("tau", G["TAU"])):
		for args in table.get("specials", []):
			G["special"](civ, *args)
	for name, actor, label in (("webway_exit", "structures/eldar/outpost.xml", "Portal da Teia"),
			("warp_rift", "structures/chaos/warp_gate.xml", "Fenda Disforme"),
			("trygon_exit", "structures/dow/tyranids/fortress.xml", "Túnel do Trygon")):
		write("simulation/templates/special/dow/%s.xml" % name, XML + HEADER + '''<Entity parent="special/tunnel_exit">
  <Identity>
    <GenericName>%s</GenericName>
  </Identity>
  <VisualActor>
    <Actor>%s</Actor>
  </VisualActor>
</Entity>
''' % (label, actor))


def battle_catalog():
	path = os.path.join(MOD, "simulation/data/battle_mode/army_catalog.json")
	data = json.load(open(path, encoding="utf-8"))
	civs = {}
	for civ in F.ORDER:
		f = F.FACTIONS[civ]
		rows = [{"Template": "units/%s/%s" % (civ, n), "Category": "infantry", "Cost": 60 + s["cost"][0] // 3, "Max": 8}
			for n, s in f["squads"].items()]
		rows += [{"Template": "units/%s/%s" % (civ, n), "Category": "infantry" if f["units"][v["unit"]]["kind"] == "infantry" else "armor",
			"Cost": 120 + v["cost"][0] // 3, "Max": 4} for n, v in f["vehicles"].items()]
		civs[civ] = rows
	data["Civs"] = civs
	write("simulation/data/battle_mode/army_catalog.json", json.dumps(data, indent="\t", ensure_ascii=False) + "\n")


def grid_data():
	"""Dados do seletor em grade (gui/dow_civs): ordem, grupo, emblema, textos."""
	out = []
	for civ in F.ORDER:
		f = F.FACTIONS[civ]
		out.append({"civ": civ, "name": f["name"], "group": f["group"], "emblem": "dow/emblems/%s.png" % civ,
			"history": f["history"], "bonuses": [{"name": n, "desc": d} for n, d in f["bonuses"]],
			"builder": f["units"][f["builder"]]["name"], "mode": f["mode"],
			"squads": [s["name"] for s in f["squads"].values()]})
		if f.get("art_parent"):
			# Facção própria sobre as tabelas de outra (Badab, tools/dow/badab.py):
			# a tela de carregamento usa a arte dela.
			out[-1].update(artParent=f["art_parent"], leader=f.get("primarch"))
		if f.get("chapter"):
			# Capítulos dos Space Marines (tools/dow/chapters.py) e Legiões do Caos
			# (tools/dow/legions.py): só a civ de origem aparece na grade; a
			# ficha dela mostra a fileira de subfacções.
			sub = F.sub_module(civ)
			c = sub.CHAPTERS.get(f["chapter"])
			out[-1].update(parent=f.get("parent"), chapter=c["name"] if c else sub.BASE_NAME,
				primarch=f.get("primarch", sub.BASE_LEADER), family=sub.FAMILY, subLabel=sub.LABEL, leaderLabel=sub.LEADER_LABEL)
	write("gui/dow_civs/factions.json", json.dumps(out, indent="\t", ensure_ascii=False) + "\n")


def random_emblem():
	"""Medalhão com "?" para a facção aleatória (botão do seletor)."""
	size = 256
	img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
	draw = ImageDraw.Draw(img)
	draw.ellipse((8, 8, size - 8, size - 8), fill=(150, 112, 40, 255))
	draw.ellipse((24, 24, size - 24, size - 24), fill=(28, 14, 12, 255))
	from PIL import ImageFont
	try:
		font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 150)
	except OSError:
		font = ImageFont.load_default()
	draw.text((size / 2, size / 2), "?", fill=(235, 190, 90, 255), font=font, anchor="mm")
	path = os.path.join(MOD, "art/textures/ui/dow/emblems/random.png")
	os.makedirs(os.path.dirname(path), exist_ok=True)
	img.save(path)
	# Ícone do ponto estratégico neutro (structures/gaia/listening_post).
	img.resize((128, 128)).save(os.path.join(MOD, "art/textures/ui/session/portraits/emblems/emblem_random.png"))


def main():
	clean()
	random_emblem()
	specials()
	techs()
	hide_base_civs()
	# Ratlings, Riptide, super unidades, moto etc. (tools/dow/kit_units.py):
	# antes dos capítulos e de Badab, que recolorem a moto.
	F.KIT_UNITS.assets(write)
	# Capítulos dos Space Marines: texturas, actors e emblemas (tools/dow/chapters.py).
	F.CHAPTERS.assets(write)
	# Legiões do Caos: o mesmo (tools/dow/legions.py).
	F.LEGIONS.assets(write)
	F.DRUKHARI_VEHICLES.assets(write)
	F.NECRON_TOMB.assets(write)
	# Badab: Astral Claws, Guarda Secessionista e Red Corsairs (tools/dow/badab.py).
	F.BADAB.assets(write)
	# Vraks: a Milícia Renegada (tools/dow/vraks.py).
	F.VRAKS.assets(write)
	# Adepta Sororitas: os actors dos modelos do usuário (tools/dow/sororitas.py).
	F.SORORITAS.assets(write)
	# Adeptus Mechanicus: os actors das figuras do usuário (tools/dow/mechanicus.py).
	F.MECHANICUS.assets(write)
	# T'au: os modelos novos do usuário (tools/dow/tau_units.py).
	tau_units.assets(write)
	# Tirânidas: os modelos novos (tools/dow/tyranid_dow.py).
	tyranid_dow.assets(write)
	# Decalque de solo dos Tirânidas e dos Necrons (tools/dow/creep.py).
	creep.assets(write)
	ritual_fx.summon_fx(write)
	laser_fx.assets(write)
	for civ in F.ORDER:
		f = F.FACTIONS[civ]
		emblem(civ, f)
		trains = gen_units(civ, f)
		gen_structures(civ, f, trains)
		player(civ, f)
		civ_json(civ, f)
		tint = {"imperial": (1.25, 0.95, 0.75), "marines": (0.7, 0.9, 1.4), "orks": (0.8, 1.3, 0.6), "eldar": (0.9, 1.1, 1.4),
			"dark_eldar": (1.1, 0.7, 1.2), "chaos": (1.4, 0.7, 0.6), "necron": (0.7, 1.4, 0.8), "tau": (1.3, 1.1, 0.8)}.get(civ)
		if tint is None:
			# Capítulo: a cor da armadura, clareada.
			c = [max(v, 40) / 255.0 for v in f["color"]]
			tint = tuple(round(0.6 + 0.9 * v / max(c), 2) for v in c)
		G["waypoint_flag"](civ, tint)
		print(civ, "ok")
	# Fundos redondos do minimapa, a partir dos emblemas (tools/ui/minimap_backgrounds.py).
	sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ui"))
	import minimap_backgrounds
	minimap_backgrounds.main([])
	# Mecânicas do Mars Wars / Modern Wars (tools/dow/mechanics.py).
	mechanics.apply(write)
	battle_catalog()
	grid_data()
	print("arquivos gravados:", len(written))
	# Por último: as animações bípedes ajustadas a cada malha (os actors
	# acabaram de ser escritos com as variantes originais).
	import subprocess
	subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "animation", "retarget_actors.py")], check=True)
	# Efeitos sem malha: a âncora que faz o motor desenhar as peças deles.
	anchor_fx.main()
	# grid_data() grava gui/dow_civs/factions.json sem a arte do seletor (card,
	# hero, roster); sem o gen_ui depois, o seletor mostra "ui/undefined".
	subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "gen_ui.py")], check=True)
	# Texturas idênticas de peças do mesmo kit viram um arquivo só (tools/dedup_textures.py).
	subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dedup_textures.py"), "--apply"], check=True)


if __name__ == "__main__":
	main()
