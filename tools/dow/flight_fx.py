"""Voo curto das unidades DoW (simulation/components/JetPack.js, vindo do
jetpack da Coalizão do mars_wars); chamado por gen_dow.py.

Cada unidade com "jet" (factions.J) ganha:
  - no template, o componente JetPack com os números do preset (PRESETS);
  - um actor de voo, art/actors/units/dow_jet/<civ>_<unidade>.xml: o actor
    da unidade com mais dois grupos de variantes, que o JetPack escolhe:
      "ground" / "flying": no ar, as animações de voo (biped/jet/<estilo>.xml,
        tools/animation/gen_biped_anims.py) e os efeitos (jato dos bocais,
        brilho das asas ou faíscas da Disformidade; poeira no chão embaixo);
      "jet_steady" / "jet_takeoff" / "jet_landing": rajada de poeira (e
        labareda nos bocais) ao decolar e ao pousar.
As partículas nascem na raiz da unidade (que gira com ela e sobe junto no
voo), em caixas na altura e atrás das costas (nozzle de factions.J); os
tamanhos são para a câmera do RTS (coisas menores que ~1 m somem).
Grava art/particles/dow_fx/jet_*.xml e art/actors/particle/dow_fx/jet_*.xml.
"""
import os
import re

import struct_fx

MOD = struct_fx.MOD
HEADER = "<!-- Gerado por tools/dow/flight_fx.py (gen_dow.py): mude lá e rode de novo. -->\n"
PT = "art/textures/particles/"

# FlightHeight, ClimbRate, Fuel, Refuel, MinTakeOff, SpeedMultiplier,
# VisionMultiplier, ArmourPenalty, BlockMultiplier, LandDelay, GroundMelee, efeito
PRESETS = {
	# Mochila de salto (Fuzileiros de Assalto): voa para chegar e desce para
	# lutar corpo a corpo.
	"pack": dict(height=5, climb=8, fuel=25, refuel=2.5, takeoff=0.3, speed=1.45, vision=1.2, armour=2, block=0.5,
		land=500, ground_melee=True, fx="flame", k=1.0),
	# Mochila de salto (Serafins): atira voando.
	"pistols": dict(height=5, climb=8, fuel=25, refuel=2.5, takeoff=0.3, speed=1.4, vision=1.2, armour=2, block=0.5,
		land=1500, ground_melee=False, fx="flame", k=0.85),
	# Asas (Vespid, Gavião Planador): voo longo e leve.
	"wings": dict(height=4.5, climb=5, fuel=60, refuel=3, takeoff=0.25, speed=1.3, vision=1.3, armour=2, block=0.5,
		land=1500, ground_melee=False, fx="wings", k=1.0),
	# Gerador da Disformidade (Aranha): saltos curtos e rápidos.
	"warp": dict(height=3, climb=10, fuel=10, refuel=2, takeoff=0.5, speed=1.7, vision=1.1, armour=1, block=0.6,
		land=300, ground_melee=False, fx="warp", k=1.0),
	# Propulsores do Traje Crisis: pesado, sobe devagar.
	"suit": dict(height=4, climb=4, fuel=20, refuel=2, takeoff=0.4, speed=1.35, vision=1.25, armour=1, block=0.7,
		land=1500, ground_melee=False, fx="flame", k=1.8),
}


def template_xml(jet):
	p = PRESETS[jet["preset"]]
	out = "  <JetPack>\n"
	for tag, key in (("FlightHeight", "height"), ("ClimbRate", "climb"), ("Fuel", "fuel"), ("Refuel", "refuel"),
			("MinTakeOff", "takeoff"), ("SpeedMultiplier", "speed"), ("VisionMultiplier", "vision"),
			("ArmourPenalty", "armour"), ("BlockMultiplier", "block"), ("LandDelay", "land")):
		out += "    <%s>%s</%s>\n" % (tag, p[key], tag)
	if p["ground_melee"]:
		out += "    <GroundMelee/>\n"
	return out + "  </JetPack>\n"


def P(name, *a, **kw):
	return struct_fx.particles("jet_" + name, *a, header=HEADER, **kw).replace("\t\t\t\t", "\t\t\t\t\t")


def effects(uid, jet):
	"""Linhas <prop> do voo, da decolagem e do pouso."""
	p = PRESETS[jet["preset"]]
	y, z, w = jet["nozzle"]
	k, h = p["k"], p["height"]
	fly, takeoff, landing = [], [], []
	ground = ((-0.5, 0.5), (-h + 0.05, -h + 0.25), (-0.5, 0.5))
	dust = ((0.48, 0.52), (0.44, 0.47), (0.38, 0.41))
	ring = P(uid + "_burst_dust", PT + "dust_256a.png", 70, (0.9, 1.5), ((-0.4, 0.4), (0.0, 0.3), (-0.4, 0.4)),
		((-6, 6), (0.3, 1.6), (-6, 6)), (1.3 * k, 1.9 * k), dust, growth=1.8, start_full=True, blend="over")
	if p["fx"] == "flame":
		nz = ((-w, w), (y - 0.1, y + 0.1), (z + 0.15, z + 0.4))  # um pouco atrás das costas: a armadura não esconde
		fly.append(P(uid + "_thrust", PT + "flame.png", 80, (0.1, 0.2), nz, ((-0.4, 0.4), (-11, -7), (-0.4, 0.4)),
			(0.85 * k, 1.25 * k), ((0.75, 0.9), (0.78, 0.88), 1.0), growth=1.6, spin=2.0))
		fly.append(P(uid + "_flame", PT + "flame_radiant.png", 60, (0.15, 0.28), nz, ((-0.6, 0.6), (-6.5, -4), (-0.6, 0.6)),
			(1.0 * k, 1.5 * k), (1.0, (0.5, 0.68), (0.18, 0.3)), growth=2.2, spin=3.0))
		fly.append(P(uid + "_glow", PT + "tracer_glow.png", 35, (0.06, 0.12), nz, ((0, 0), (-0.6, 0), (0, 0)),
			(2.2 * k, 3.0 * k), ((0.75, 0.9), (0.82, 0.95), 1.0), growth=-1.5))
		fly.append(P(uid + "_smoke", PT + "dust_256a.png", 10, (0.8, 1.3), nz, ((-0.5, 0.5), (-2.2, -1.0), (-0.5, 0.5)),
			(0.7 * k, 1.0 * k), ((0.42, 0.46), (0.42, 0.46), (0.43, 0.47)), growth=1.5, blend="over"))
		takeoff.append(P(uid + "_burst_flame", PT + "flame.png", 140, (0.1, 0.2), nz, ((-1.2, 1.2), (-14, -9), (-1.2, 1.2)),
			(0.8 * k, 1.2 * k), (1.0, (0.6, 0.78), (0.35, 0.55)), growth=2.5, spin=2.0))
	elif p["fx"] == "wings":
		# Asas batendo rápido: um borrão claro e trêmulo atrás dos ombros.
		fly.append(P(uid + "_wings", PT + "tracer_glow.png", 30, (0.05, 0.1),
			((-w, w), (y - 0.5, y + 0.7), (z - 0.25, z + 0.25)), ((0, 0), (0, 0), (0, 0)),
			(1.4, 2.0), ((0.28, 0.34), (0.3, 0.36), (0.34, 0.4)), growth=-2.0, spin=0.5))
	elif p["fx"] == "warp":
		# Gerador da Disformidade: faíscas azuis em volta do corpo e clarão no salto.
		fly.append(P(uid + "_warp", struct_fx.GLOW, 30, (0.2, 0.4), ((-0.7, 0.7), (0.5, y + 1.2), (-0.6, 0.6)),
			((-0.5, 0.5), (-0.5, 0.5), (-0.5, 0.5)), (1.0, 1.6), ((0.45, 0.6), (0.65, 0.8), 1.0), growth=-1.5))
		flash = P(uid + "_warp_flash", struct_fx.WHITE, 60, (0.15, 0.3), ((-0.6, 0.6), (0.3, y + 1.0), (-0.6, 0.6)),
			((-1, 1), (-1, 1), (-1, 1)), (2.0, 3.0), (0.7, 0.85, 1.0), growth=-3.0, start_full=True)
		takeoff.append(flash)
		landing.append(flash)
	if p["fx"] != "warp":
		fly.append(P(uid + "_downwash", PT + "dust_256a.png", 14, (0.8, 1.4), ground, ((-3.5, 3.5), (0.2, 1.0), (-3.5, 3.5)),
			(1.6, 2.4), dust, growth=1.6, blend="over"))
		takeoff.append(ring)
		landing.append(ring)
	return fly, takeoff, landing


def flight_actor(civ, key, u):
	"""Grava o actor de voo e devolve o caminho dele (para o template)."""
	jet = u["jet"]
	src = os.path.join(MOD, "art", "actors", u["model"])
	text = open(src, encoding="utf-8").read()
	# Volta às animações do jogo: retarget_actors.py (fim do gen_dow) ajusta
	# esta cópia à malha, como fez com o original.
	text = re.sub(r"biped/rt/[^/\"]+/", "biped/", text)
	uid = "%s_%s" % (civ, key)
	fly, takeoff, landing = effects(uid, jet)

	def props(lines):
		return "\t\t\t\t<props>\n%s\t\t\t\t</props>\n" % "".join(lines) if lines else ""
	# Máquina com esqueleto próprio (rig_creature): no ar fica na pose parada.
	idle = re.search(r'file="(creature/[^"]+/idle\.dae)"', text)
	air = '"biped/jet/%s.xml"' % jet["style"]
	anims = ""
	if idle:
		air = None
		still, glide = idle.group(1), jet.get("glide")
		# Walk e Run são multiplicados pela velocidade da unidade (uns 20 m/s no
		# ar): 100 aqui tocava a pose parada 20 vezes mais rápido.
		moves = [(still, n, s) for n, s in (("Idle", 100), ("Walk", 5), ("Run", 3))]
		if glide:
			moves[1:] = [(still.replace("idle.dae", "walk.dae"), n, s) for n, s in zip(("Walk", "Run"), glide)]
		anims = "\t\t\t<animations>\n%s\t\t\t</animations>\n" % "".join(
			'\t\t\t\t<animation file="%s" name="%s" speed="%s"/>\n' % row for row in moves)
	flying = ' file=%s' % air if air else ""
	groups = ('\t<!-- Voo (JetPack.js: seleções "flying"/"ground" e "jet_takeoff"/"jet_landing"/"jet_steady"). -->\n'
		'\t<group>\n\t\t<variant frequency="1" name="ground"/>\n'
		'\t\t<variant frequency="0" name="flying"%s>\n%s\t\t</variant>\n\t</group>\n'
		'\t<group>\n\t\t<variant frequency="1" name="jet_steady"/>\n'
		'\t\t<variant frequency="0" name="jet_takeoff">\n%s\t\t</variant>\n'
		'\t\t<variant frequency="0" name="jet_landing">\n%s\t\t</variant>\n\t</group>\n') % (
		flying, anims + props(fly), props(takeoff), props(landing))
	text = re.sub(r"(\s*<material>)", "\n" + groups.rstrip("\n") + r"\1", text, count=1)
	text = text.replace("<actor", HEADER + "<actor", 1)
	rel = "units/dow_jet/%s.xml" % uid
	struct_fx.write("art/actors/" + rel, text)
	return rel
