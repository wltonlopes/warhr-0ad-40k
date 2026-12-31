"""Vórtice de invocação e de ritual do Caos, dos Dark Eldar e do Imperium (chamado por gen_dow.py).

As imagens do usuário (refs/fx/<família>_vortex.png: um cone em espiral visto
de lado, fundo transparente) são texturas paradas; o movimento é todo do
emissor de partículas do jogo, em três camadas:
  - cone: a própria imagem em pé, poucas cópias sobrepostas com intensidade e
    tamanho ao acaso, que crescem e esmaecem: pulsação de intensidade;
  - redemoinho: a mesma imagem "desenrolada" num disco em espiral (aqui, por
    transformação polar; no Imperium, a engrenagem recortada da imagem), girando sempre no mesmo sentido (velocity.angle):
    rotação contínua (a partícula do 0 A.D. é um quadrado virado para a
    câmera: o cone girado tombaria, o disco não);
  - faíscas: pontos de luz que sobem girando e se abrem (partículas
    ascendentes).

Usos:
  - invocação/construção: o efeito na planta enquanto a estrutura se forma
    (special/dow/summon_fx_<família>, criado por
    simulation/components/ZZ_DowSummon.js); no Caos e nos Dark Eldar a planta
    se invoca sozinha, no Imperium (Guarda Imperial e Space Marines) o ritual
    holográfico só aparece enquanto há construtores trabalhando;
  - reparo (Imperium): um ritual menor sobre o veículo enquanto um construtor
    o conserta (special/dow/repair_fx_<família>);
  - ritual/ativação: o vórtice contínuo e mais contido sobre os prédios
    rituais ou tecnológicos (RITUAL_ROLES), do tamanho de cada malha.

Grava as texturas em art/textures/particles/dow_fx/, as partículas em
art/particles/dow_fx/ e os actors em art/actors/particle/dow_fx/ (via
struct_fx.particles).
"""
import math
import os

import struct_fx

MOD = struct_fx.MOD
HEADER = "<!-- Gerado por tools/dow/ritual_fx.py (gen_dow.py): mude lá e rode de novo. -->\n"
TEX = "art/textures/particles/dow_fx/%s_%s.png"

# família: (imagem do usuário, faíscas [(textura, cor)], cor do brilho da base)
# (Imperium: engrenagens de cobre holográficas, anéis vermelhos e descargas
# azuis; faíscas cor de cobre e elétricas.)
FAMILIES = {
	"chaos": ("refs/fx/chaos_vortex.png",
		[("art/textures/particles/fairy_glow_red.png", ((0.9, 1.2), (0.12, 0.25), (0.12, 0.22))),
		("art/textures/particles/fairy_glow_red.png", ((0.8, 1.0), (0.1, 0.2), (0.5, 0.75)))],
		((0.8, 1.0), (0.08, 0.15), (0.1, 0.2))),
	"dark_eldar": ("refs/fx/dark_eldar_vortex.png",
		[("art/textures/particles/fairy_glow_green.png", ((0.3, 0.5), (0.9, 1.2), (0.55, 0.8))),
		("art/textures/particles/fairy_glow_white.png", ((0.45, 0.65), (0.15, 0.3), (0.75, 1.0)))],
		((0.15, 0.3), (0.7, 0.95), (0.5, 0.7))),
	"imperium": ("refs/fx/imperium_vortex.png",
		[("art/textures/particles/fairy_glow_red.png", ((1.0, 1.2), (0.45, 0.6), (0.15, 0.25))),
		("art/textures/particles/fairy_glow_blue.png", ((0.4, 0.6), (0.75, 0.95), (1.0, 1.2)))],
		((0.8, 1.0), (0.35, 0.5), (0.2, 0.3))),
}
# Civs de cada família além do próprio nome (e dos "<civ>_<subfacção>").
FAMILY_CIVS = {"imperium": ("imperial", "marines")}
# Altura da base do cone na imagem, em fração do tamanho a partir do centro
# (o cone do Caos/Dark Eldar vai quase até a borda; o anel de baixo do
# Imperium fica a ~0,33).
CONE_BASE = {"imperium": (0.31, 0.35)}
# Camada que gira: no Imperium, a engrenagem lateral da imagem (centro x, y e
# raio, em fração da imagem) em vez do disco polar.
GEAR = {"imperium": (0.22, 0.455, 0.07)}
# Imagens com fumaça cinza: as cópias somadas (mistura aditiva) viravam um
# borrão branco; a fumaça neutra sai do alfa. E o desenho fino (anéis,
# engrenagens) some no chão claro com mistura aditiva: no Imperium o cone e a
# engrenagem usam mistura normal ("over", desenhados como na imagem) e menos
# cópias; faíscas e brilho continuam aditivos.
DESMOKE = {"imperium"}
CONE_BLEND = {"imperium": "over"}
CONE_GAIN = {"imperium": 1.1}
# Prédios rituais (vórtice contínuo): o Círculo Sacrificial e o Fosso dos
# Demônios do Caos; a Torre do Arconte e a fortaleza dos Dark Eldar; no
# Imperium, a estrutura tecnológica de nível (Comando Padrão Marte, Relé
# Orbital) em ativação contínua.
RITUAL_ROLES = {"chaos": {"arsenal", "fortress"}, "dark_eldar": {"arsenal", "fortress"}, "imperium": {"arsenal"}}
# Altura do vórtice da invocação/construção (as plantas vão de ~10 a ~36 m de lado).
SUMMON_HEIGHT = {"chaos": 18.0, "dark_eldar": 18.0, "imperium": 15.0}
# Reparo de veículos: (altura, raio, intensidade, elevação). Erguido acima do
# casco: no centro do veículo o próprio modelo escondia o efeito.
REPAIR = {"imperium": (8.0, 2.4, 0.9, 3.5)}


def family(civ):
	for fam in FAMILIES:
		for name in (fam,) + FAMILY_CIVS.get(fam, ()):
			if civ == name or civ.startswith(name + "_"):
				return fam
	return None


def desmoke(img):
	"""Tira do alfa os pixels pouco saturados (fumaça cinza/branca)."""
	import numpy as np
	from PIL import Image
	a = np.asarray(img).astype(np.float32) / 255.0
	mx, mn = a[..., :3].max(2), a[..., :3].min(2)
	a[..., 3] *= np.clip(((mx - mn) / np.maximum(mx, 1e-3) - 0.12) / 0.25, 0, 1)
	# As linhas finas (anéis, engrenagens) têm alfa baixo: reforço.
	a[..., 3] = np.clip(a[..., 3] * 1.8, 0, 1) ** 0.7
	return Image.fromarray((a * 255).clip(0, 255).astype("uint8"), "RGBA")


def textures(fam):
	"""Cone (512) e redemoinho polar. Sem pré-multiplicar pelo alfa: a
	mistura aditiva do jogo já multiplica a cor pelo alfa (pré-multiplicado,
	o vórtice saía apagado sobre o terreno)."""
	import numpy as np
	from PIL import Image
	src = Image.open(os.path.join(MOD, FAMILIES[fam][0])).convert("RGBA").resize((512, 512), Image.LANCZOS)
	if fam in DESMOKE:
		src = desmoke(src)
	a = np.asarray(src).astype(np.float32) / 255.0
	cone = a[..., :3] * a[..., 3:4]  # para amostrar o redemoinho (fundo preto)
	out = {}
	path = os.path.join(MOD, TEX % (fam, "cone"))
	os.makedirs(os.path.dirname(path), exist_ok=True)
	src.save(path)
	out["cone"] = TEX % (fam, "cone")
	if fam in GEAR:
		out["swirl"] = gear_texture(fam)
		return out
	# Redemoinho: raio do disco = altura no cone (ponta no centro, base na
	# borda); ângulo = posição na largura do cone naquela altura (com uma
	# torção que vira as faixas em espiral).
	n = 512
	yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
	dx, dy = (xx - n / 2) / (n / 2), (yy - n / 2) / (n / 2)
	r = np.sqrt(dx * dx + dy * dy)
	th = (np.arctan2(dy, dx) + 2.2 * r) % (2 * math.pi)
	v = 0.06 + 0.88 * np.clip(r, 0, 1)                  # linha da imagem (0 = topo)
	half = 0.04 + 0.42 * v                              # meia largura do cone nessa linha
	u = 0.5 + (th / math.pi - 1.0) * half
	sx = np.clip((u * (n - 1)).astype(int), 0, n - 1)
	sy = np.clip((v * (n - 1)).astype(int), 0, n - 1)
	swirl = cone[sy, sx] * np.clip(1.15 - r, 0, 1)[..., None] ** 1.5
	swirl = swirl / max(1e-6, swirl.max()) * 0.95
	alpha = np.clip(swirl.max(axis=2) * 1.6, 0, 1)
	swirl = swirl / np.maximum(alpha, 1e-3)[..., None] * (alpha > 0)[..., None]
	path = os.path.join(MOD, TEX % (fam, "swirl"))
	Image.fromarray((np.dstack([swirl, alpha]) * 255).clip(0, 255).astype("uint8"), "RGBA").save(path)
	out["swirl"] = TEX % (fam, "swirl")
	return out


def gear_texture(fam):
	"""Recorte circular da engrenagem (borda suave), sem pré-multiplicar."""
	import numpy as np
	from PIL import Image
	src = Image.open(os.path.join(MOD, FAMILIES[fam][0])).convert("RGBA")
	if fam in DESMOKE:
		src = desmoke(src)
	n = src.size[0]
	cx, cy, r = GEAR[fam]
	box = tuple(int(v * n) for v in (cx - r, cy - r, cx + r, cy + r))
	crop = np.asarray(src.crop(box).resize((256, 256), Image.LANCZOS)).astype(np.float32) / 255.0
	yy, xx = np.mgrid[0:256, 0:256].astype(np.float32)
	d = np.sqrt((xx - 127.5) ** 2 + (yy - 127.5) ** 2) / 128.0
	crop[..., 3] *= np.clip((1.0 - d) / 0.08, 0, 1)
	path = os.path.join(MOD, TEX % (fam, "swirl"))
	Image.fromarray((crop * 255).clip(0, 255).astype("uint8"), "RGBA").save(path)
	return TEX % (fam, "swirl")


def layers(name, fam, tex, height, radius, strength, lift=0.0):
	"""As três camadas (e um brilho na base) para um vórtice de `height` m;
	strength (0..1) baixa a densidade e a intensidade do ritual contínuo."""
	spark_tex, glow = FAMILIES[fam][1], FAMILIES[fam][2]
	base = CONE_BASE.get(fam, (0.45, 0.49))
	gain = CONE_GAIN.get(fam, 1.0)
	blend = CONE_BLEND.get(fam, "add")
	copies = 0.6 if blend == "over" else 1.0
	k = strength
	size = height * 1.05
	props = ""
	# Cone em pé, base no chão (a base do cone fica a ~0,47 do centro da
	# imagem): sem giro, intensidade e tamanho ao acaso, crescendo devagar.
	props += struct_fx.particles(name + "_cone", tex["cone"], (2.6 * k + 0.6) * copies, (1.3, 2.0),
		((-0.3, 0.3), (size * base[0] + lift, size * base[1] + lift), (-0.3, 0.3)), ((0, 0), (0.2, 0.6), (0, 0)),
		(size * 0.92, size * 1.0), (((0.3 * k + 0.5) * gain, (0.2 * k + 0.8) * gain),) * 3, spin=0.0, growth=size * 0.04,
		blend=blend, header=HEADER)
	tune(name + "_cone", upright=True)
	# Redemoinho girando (rotação contínua, um sentido só): o "angle" ao
	# acaso desencontra as cópias; velocity.angle sempre positivo. A
	# engrenagem do Imperium gira mais devagar, no meio do cone.
	if fam in GEAR:
		props += spin_layer(name + "_swirl", tex["swirl"], 1.2 * k + 0.5, (2.6, 3.4),
			((-0.3, 0.3), (height * 0.45 + lift, height * 0.52 + lift), (-0.3, 0.3)), (radius * 1.3, radius * 1.5),
			((0.3 * k + 0.55, 0.3 * k + 0.75),) * 3 if blend == "add" else ((1.0, 1.15),) * 3, (0.5, 0.8), blend)
	else:
		props += spin_layer(name + "_swirl", tex["swirl"], 1.8 * k + 0.6, (2.2, 3.2),
			((-0.4, 0.4), (height * 0.42, height * 0.5), (-0.4, 0.4)), (radius * 1.7, radius * 2.0),
			((0.3 * k + 0.45, 0.3 * k + 0.7),) * 3, (0.9, 1.4))
	# Faíscas ascendentes: duas cores, nascem num disco e sobem girando.
	for i, (t, color) in enumerate(spark_tex):
		props += struct_fx.particles("%s_sparks%d" % (name, i), t, (36 if i == 0 else 18) * k + 6, (2.0, 3.4),
			((-radius, radius), (0.2 + lift, height * 0.3 + lift), (-radius, radius)), ((-1.2, 1.2), (2.5, 5.5), (-1.2, 1.2)),
			(0.35, 0.8), color, force=1.2, spin=3.0, header=HEADER)
	# Brilho baixo na base (o pé do vórtice).
	props += struct_fx.particles(name + "_glow", "art/textures/particles/fairy_glow_white.png", 6 * k + 2, (0.8, 1.4),
		((-radius * 0.7, radius * 0.7), (0.2 + lift, 1.2 + lift), (-radius * 0.7, radius * 0.7)), ((0, 0), (0.1, 0.5), (0, 0)),
		(radius * 0.9, radius * 1.3), glow, spin=0.4, header=HEADER)
	return props


def spin_layer(name, texture, rate, life, box, size, color, spin, blend="add"):
	"""Como struct_fx.particles, mas com giro num sentido só (min/max positivos)."""
	line = struct_fx.particles(name, texture, rate, life, box, ((0, 0), (0, 0.2), (0, 0)), size, color, spin=1.0, blend=blend, header=HEADER)
	tune(name, spin=spin)
	return line


def tune(name, upright=False, spin=None):
	"""Ajustes no XML de struct_fx.particles: intensidade ao acaso igual nos
	três canais (verde e azul copiam o vermelho: muda o brilho, não a cor),
	ângulo inicial zero (o cone em pé) e giro num sentido só."""
	path = os.path.join(MOD, "art/particles/dow_fx/%s.xml" % name)
	text = open(path, encoding="utf-8").read()
	lines = [l for l in text.split("\n") if 'name="color.g"' not in l and 'name="color.b"' not in l]
	text = "\n".join(lines).replace("</particles>", '    <copy name="color.g" from="color.r"/>\n    <copy name="color.b" from="color.r"/>\n</particles>')
	if upright:
		text = text.replace('<uniform name="angle" min="-3.14" max="3.14"/>', '<constant name="angle" value="0.0"/>')
	if spin:
		text = text.replace('<uniform name="velocity.angle" min="-1.00" max="1.00"/>',
			'<uniform name="velocity.angle" min="%.2f" max="%.2f"/>' % spin)
	open(path, "w", encoding="utf-8").write(text)


def fx_entity(write, kind, fam, tex, height, radius, strength, what, lift=0.0):
	"""Actor art/actors/props/special/dow/<kind>_<família>.xml e template
	special/dow/<kind>_fx_<família> (special/actor)."""
	name = "%s_%s" % (kind, fam)
	props = layers(name, fam, tex, height, radius, strength, lift)
	# As partículas do cone ficam no próprio actor; anchor_fx.py (no fim do
	# gen_dow.py) põe a malha de âncora, sem a qual as outras camadas não aparecem.
	cone = '\t\t\t\t<prop actor="particle/dow_fx/%s_cone.xml" attachpoint="root"/>\n' % name
	props = props.replace(cone, "")
	write("art/actors/props/special/dow/%s.xml" % name, '<?xml version="1.0" encoding="utf-8"?>\n' + HEADER +
		"<!-- %s (%s): vórtice girando, pulsando e soltando faíscas para cima. -->\n"
		'<actor version="1">\n  <group>\n    <variant name="Base">\n      <particles file="dow_fx/%s_cone.xml"/>\n'
		'      <props>\n%s      </props>\n    </variant>\n  </group>\n'
		"  <material>basic_trans.xml</material>\n</actor>\n" % (what, fam, name, props.replace("\t\t\t\t", "        ")))
	write("simulation/templates/special/dow/%s_fx_%s.xml" % (kind, fam), '<?xml version="1.0" encoding="utf-8"?>\n' + HEADER +
		"<!-- %s (%s): criado e removido por ZZ_DowSummon.js. -->\n"
		'<Entity parent="special/actor">\n  <VisualActor>\n    <Actor>props/special/dow/%s.xml</Actor>\n  </VisualActor>\n</Entity>\n'
		% (what, fam, name))


def summon_fx(write):
	"""Efeitos de cada família: invocação/construção (summon_fx_<família>) e
	reparo de veículos (repair_fx_<família>, só onde há REPAIR)."""
	for fam in FAMILIES:
		tex = textures(fam)
		fx_entity(write, "summon", fam, tex, SUMMON_HEIGHT[fam], 5.0, 1.0, "Invocação/construção de estrutura")
		if fam in REPAIR:
			height, radius, k, lift = REPAIR[fam]
			fx_entity(write, "repair", fam, tex, height, radius, k, "Reparo de veículo", lift)


def props_for(civ, role, key, r):
	"""Vórtice de ritual contínuo sobre os prédios rituais (ou "")."""
	fam = family(civ)
	if not fam or role not in RITUAL_ROLES[fam]:
		return ""
	w = min(r["max"][0] - r["min"][0], r["max"][1] - r["min"][1])
	h = r["max"][2] - r["min"][2]
	height = max(8.0, min(16.0, max(h * 1.1, w * 0.55)))
	tex = {"cone": TEX % (fam, "cone"), "swirl": TEX % (fam, "swirl")}
	return layers("ritual_%s_%s" % (fam, key), fam, tex, height, max(2.0, w * 0.18), 0.7)
