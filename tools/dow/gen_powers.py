"""Poderes especiais das facções e eventos de clima: arte e templates.

Os motores vêm do Mars Wars (simulation/components): OrbitalSaturation
(salva que cai do céu), OrbitalStrike (feixe em fases), StrategicBomber
(aeronave que solta um tapete de bombas) e Sandstorm (tempestade com raios,
também usada pelo WeatherManager). Aqui cada facção ganha a sua versão,
com cor, projétil, dano e ritmo próprios:

  art/particles/<tema>_*.xml, art/actors/particle/<tema>_*.xml
      partículas recoloridas (tempestades, feixe, brilho dos projéteis);
  art/actors/props/weather/<tema>_*.xml, art/textures/skins/props/lightning_<tema>.png
      nuvens e raios das tempestades (poeira, cinzas, disforme, eldritch, trevas);
  art/actors/props/units/explosions/orbital_laser_<tema>/*.xml
      o feixe orbital em verde (Necron) e azul (Eldar);
  art/actors/props/units/weapons/ammo/<tema>_shell.xml
      projéteis das salvas (lança azul, fogo infernal, gauss, estilhaços...);
  art/actors/props/units/weapons/ammo/scrap_meteor.xml, art/actors/props/special/orks_scrap_pile.xml
      a sucata Ork que cai (malhas de tools/dow/scrap_mesh.py) e o que sobra no chão;
  art/textures/ui/session/icons/special/<civ>_<poder>.png
      ícones dos botões (o ícone do tipo, tingido na cor da facção);
  simulation/templates/special/weather/{ash_storm,warp_storm,<tema>_*}.xml
      clima: tempestade de cinzas e tempestade disforme;
  simulation/templates/special/dow/powers/<civ>_<poder>.xml
      os ataques especiais, citados em tools/dow/factions.py (powers=...).

Uso (na pasta do mod), antes de tools/dow/gen_dow.py:
  python3 tools/dow/gen_powers.py
"""
import io
import os
import re
import zipfile

from PIL import Image, ImageEnhance

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
PUBLIC = (next(d for d in [(next(d for d in ["/snap/0ad/current"] + sorted(__import__("glob").glob("/snap/0ad/[0-9]*"), key=lambda p: int(p.rsplit("/", 1)[1]), reverse=True) if __import__("os").path.isfile(d + "/binaries/data/mods/public/public.zip")))] + sorted(__import__("glob").glob("/snap/0ad/[0-9]*"), key=lambda p: int(p.rsplit("/", 1)[1]), reverse=True) if __import__("os").path.isfile(d + "/binaries/data/mods/public/public.zip"))) + "/binaries/data/mods/public/public.zip"
HEADER = "<!-- Gerado por tools/dow/gen_powers.py: mude as tabelas lá e rode de novo. -->\n"


def path(*parts):
	return os.path.join(MOD, *parts)


def write(rel, text):
	p = path(rel)
	os.makedirs(os.path.dirname(p), exist_ok=True)
	open(p, "w", encoding="utf-8").write(text)


# ------------------------------------------------------------ partículas
def load_texture(rel):
	"""Textura do mod ou do jogo base (no public.zip às vezes só o .cached.dds)."""
	if os.path.isfile(path(rel)):
		return Image.open(path(rel)).convert("RGBA")
	with zipfile.ZipFile(PUBLIC) as z:
		for name in (rel, rel + ".cached.dds"):
			if name in z.namelist():
				return Image.open(io.BytesIO(z.read(name))).convert("RGBA")
	raise FileNotFoundError(rel)


def tinted_texture(rel, rgb, tag):
	"""Cópia da textura de partícula em cinza vezes a cor (normalizada pelo
	canal mais forte). Em partículas de soma (blend add) a cor que aparece
	vem da textura: só a cor da partícula satura no branco."""
	im = load_texture(rel)
	r, g, b, a = im.split()
	gray = Image.merge("RGB", (r, g, b)).convert("L")
	top = max(rgb) or 1.0
	ch = [gray.point(lambda v, k=(c / top) ** 2: int(v * k)) for c in rgb]
	name = "%s_%s.png" % (os.path.splitext(os.path.basename(rel))[0], tag)
	Image.merge("RGBA", ch + [a]).save(path("art/textures/particles", name))
	return name


COLOR = re.compile(r'\s*<(constant|uniform|copy) name="color\.([rgb])"[^>]*/>\n')


def channel_ranges(text):
	"""(min, max) de cada canal de cor do arquivo de partículas."""
	vals, copies = {}, {}
	for m in re.finditer(r'<(constant|uniform|copy) name="color\.([rgb])"([^>]*)/>', text):
		kind, ch, attrs = m.groups()
		if kind == "constant":
			v = float(re.search(r'value="([^"]+)"', attrs).group(1))
			vals[ch] = (v, v)
		elif kind == "uniform":
			vals[ch] = (float(re.search(r'min="([^"]+)"', attrs).group(1)), float(re.search(r'max="([^"]+)"', attrs).group(1)))
		else:
			copies[ch] = re.search(r'from="color\.([rgb])"', attrs).group(1)
	for ch, src in copies.items():
		vals[ch] = vals[src]
	return vals


def recolor(src, dst, rgb=None, hue=None, spread=0.08, texture=None, subs=()):
	"""Copia art/particles/<src>.xml para <dst>.xml com outra cor.
	rgb: cor fixa (com variação de `spread`); hue: mantém o brilho do canal
	mais forte do original (glows com valor > 1) e pinta com o matiz à 8ª potência
	(centenas de partículas se somam: canais fracos precisam ser quase zero, senão o feixe satura no branco);
	texture: troca a textura; subs: (regex, troca) extras."""
	text = open(path("art/particles", src + ".xml"), encoding="utf-8").read()
	if hue:
		vals = channel_ranges(text)
		los = [vals[c][0] for c in "rgb"]
		his = [vals[c][1] for c in "rgb"]
		# o miolo do feixe original chega a 10, e milhares de partículas somadas saturam no branco: limitado a 0,7 para a cor aparecer
		peak = min(max(his), 0.7)
		k = peak / max(his)
		new = {c: (max(los) * k * hue[i] ** 8, peak * hue[i] ** 8) for i, c in enumerate("rgb")}
	else:
		new = {c: (max(0.0, rgb[i] * (1 - spread)), rgb[i] * (1 + spread)) for i, c in enumerate("rgb")}
	text = COLOR.sub("\n", text)
	text = re.sub(r"\n\n+", "\n\n", text)
	# uniform com min == max (inclusive 0 e 0) não vale no jogo e o canal volta a 1: usa constant
	lines = "".join(('    <constant name="color.%s" value="%.4f"/>\n' % (c, new[c][1]) if round(new[c][0], 4) == round(new[c][1], 4) else
		'    <uniform name="color.%s" min="%.4f" max="%.4f"/>\n' % (c, new[c][0], new[c][1])) for c in "rgb")
	text = text.replace("</particles>", lines + "</particles>")
	if texture:
		text = re.sub(r"<texture>[^<]*</texture>", "<texture>art/textures/particles/%s</texture>" % texture, text)
	if '<blend mode="add"/>' in text or any('<blend mode="add"/>' in b for a, b in subs):
		rel = re.search(r"<texture>([^<]*)</texture>", text).group(1)
		if "fairy_glow" not in rel:
			color = [new[c][1] for c in "rgb"]
			text = text.replace(rel, "art/textures/particles/" + tinted_texture(rel, color, dst))
	for a, b in subs:
		text = re.sub(a, b, text)
	text = re.sub(r"<!--.*?-->\n?", "", text, flags=re.S)
	text = text.replace("<particles>", HEADER + "<particles>", 1) if "<?xml" not in text else text.replace("?>\n", "?>\n" + HEADER, 1)
	write("art/particles/%s.xml" % dst, text)


def particle_actor(name):
	write("art/actors/particle/%s.xml" % name, '<?xml version="1.0" encoding="utf-8"?>\n' + HEADER +
		'<actor version="1">\n  <group>\n    <variant name="Base">\n      <particles file="%s.xml"/>\n    </variant>\n  </group>\n'
		'  <material>basic_trans.xml</material>\n</actor>\n' % name)


def tint_image(src, dst, rgb, core=0.55):
	"""Textura emissiva tingida: o brilho do original vezes a cor, com o
	miolo mais claro puxando para o branco."""
	im = Image.open(path(src)).convert("RGBA")
	px = im.load()
	for y in range(im.size[1]):
		for x in range(im.size[0]):
			r, g, b, a = px[x, y]
			lum = (r + g + b) / 765.0
			white = lum ** 3 * core
			px[x, y] = tuple(int(255 * min(1.0, lum * rgb[i] * 1.2 + white)) for i in range(3)) + (a,)
	os.makedirs(os.path.dirname(path(dst)), exist_ok=True)
	im.save(path(dst))


# ------------------------------------------------------------ tempestades
# tema: parede, miolo, rajadas, cor do raio
STORMS = {
	"ash": dict(wall=(0.30, 0.28, 0.27), dark=(0.11, 0.10, 0.10), streaks=(0.45, 0.42, 0.40), bolt=(1.0, 0.62, 0.32), embers=True),
	"warp": dict(wall=(0.42, 0.10, 0.46), dark=(0.20, 0.03, 0.22), streaks=(0.78, 0.30, 0.72), bolt=(1.0, 0.30, 0.95)),
	"eldritch": dict(wall=(0.16, 0.40, 0.95), dark=(0.05, 0.14, 0.42), streaks=(0.45, 0.80, 1.0), bolt=(0.45, 0.85, 1.0)),
	"dark": dict(wall=(0.07, 0.05, 0.09), dark=(0.02, 0.015, 0.03), streaks=(0.22, 0.16, 0.28), bolt=(0.75, 0.40, 1.0)),
}


def gen_storm(theme, t):
	recolor("sandstorm_wall", theme + "_sandstorm_wall", rgb=t["wall"])
	for part in ("dark", "streaks"):
		recolor("sandstorm_" + part, "%s_sandstorm_%s" % (theme, part), rgb=t[part])
		particle_actor("%s_sandstorm_%s" % (theme, part))
	props = ['        <prop actor="particle/%s_sandstorm_dark.xml" attachpoint="root"/>\n' % theme,
		'        <prop actor="particle/%s_sandstorm_streaks.xml" attachpoint="root"/>\n' % theme]
	if t.get("embers"):
		# brasas: as rajadas com faíscas laranja pequenas
		recolor("sandstorm_streaks", "ash_embers", rgb=(1.0, 0.45, 0.12), texture="sparks.png",
			subs=[(r'<uniform name="size" min="[^"]+" max="[^"]+"/>', '<uniform name="size" min="0.5" max="1.1"/>'),
				(r'<constant name="size.growthRate" value="[^"]+"/>', '<constant name="size.growthRate" value="0.0"/>'),
				(r'<blend mode="over"/>', '<blend mode="add"/>'),
				(r'<uniform name="velocity.y" min="[^"]+" max="[^"]+"/>', '<uniform name="velocity.y" min="0.6" max="2.2"/>')])
		particle_actor("ash_embers")
		props.append('        <prop actor="particle/ash_embers.xml" attachpoint="root"/>\n')
	write("art/actors/props/weather/%s_cloud.xml" % theme, '<?xml version="1.0" encoding="utf-8"?>\n' + HEADER +
		'<actor version="1">\n  <group>\n    <variant name="Base">\n      <particles file="%s_sandstorm_wall.xml"/>\n      <props>\n%s      </props>\n'
		'    </variant>\n  </group>\n  <material>basic_trans.xml</material>\n</actor>\n' % (theme, "".join(props)))
	# raio: textura tingida, clarões e faíscas na cor do tema
	tint_image("art/textures/skins/props/lightning.png", "art/textures/skins/props/lightning_%s.png" % theme, t["bolt"])
	for part in ("ground", "sky"):
		recolor("lightning_flash_" + part, "%s_lightning_flash_%s" % (theme, part), rgb=t["bolt"], spread=0.0)
		particle_actor("%s_lightning_flash_%s" % (theme, part))
	recolor("lightning_impact_sparks", theme + "_lightning_impact_sparks", rgb=t["bolt"], spread=0.1)
	write("art/actors/props/weather/%s_lightning_impact.xml" % theme, '<?xml version="1.0" encoding="utf-8"?>\n' + HEADER +
		'<actor version="1">\n  <group>\n    <variant name="Base">\n      <particles file="%s_lightning_impact_sparks.xml"/>\n      <props>\n'
		'        <prop actor="particle/lightning_impact_smoke.xml" attachpoint="root"/>\n      </props>\n    </variant>\n  </group>\n'
		'  <material>basic_trans.xml</material>\n</actor>\n' % theme)
	for n in (1, 2, 3):
		write("art/actors/props/weather/%s_lightning_%d.xml" % (theme, n), '<?xml version="1.0" encoding="utf-8"?>\n' + HEADER +
			'<actor version="1">\n  <group>\n    <variant name="Base">\n      <mesh>props/lightning_%d.dae</mesh>\n      <props>\n'
			'        <prop actor="particle/%s_lightning_flash_ground.xml" attachpoint="root"/>\n'
			'        <prop actor="particle/%s_lightning_flash_sky.xml" attachpoint="root"/>\n      </props>\n      <textures>\n'
			'        <texture file="props/lightning_%s.png" name="baseTex"/>\n        <texture file="props/tracer_norm.png" name="normTex"/>\n'
			'        <texture file="props/tracer_spec.png" name="specTex"/>\n      </textures>\n    </variant>\n  </group>\n'
			'  <material>basic_glow_norm_spec.xml</material>\n</actor>\n' % (n, theme, theme, theme))
		write("simulation/templates/special/weather/%s_lightning_%d.xml" % (theme, n), '<?xml version="1.0" encoding="utf-8"?>\n' + HEADER +
			'<!-- Raio da tempestade (%s), vive uma fração de segundo. -->\n<Entity parent="special/weather/lightning_%d">\n'
			'  <VisualActor>\n    <Actor>props/weather/%s_lightning_%d.xml</Actor>\n  </VisualActor>\n</Entity>\n' % (theme, n, theme, n))
	write("simulation/templates/special/weather/%s_cloud.xml" % theme, '<?xml version="1.0" encoding="utf-8"?>\n' + HEADER +
		'<!-- Um trecho visual da tempestade (%s), movido pelo Sandstorm. -->\n<Entity parent="special/weather/sandstorm_cloud">\n'
		'  <VisualActor>\n    <Actor>props/weather/%s_cloud.xml</Actor>\n  </VisualActor>\n</Entity>\n' % (theme, theme))


def storm_xml(theme, parent, comment, **kw):
	"""Elementos de Sandstorm que mudam em relação ao pai."""
	out = ""
	for key in ("Radius", "Speed", "CloudCount", "CloudRing", "VisionMultiplier", "WalkSpeedMultiplier", "SpreadMultiplier", "MissionDuration", "FriendlyFire"):
		if key in kw:
			out += "    <%s>%s</%s>\n" % (key, str(kw[key]).lower() if isinstance(kw[key], bool) else kw[key], key)
	if theme:
		out += "    <CloudTemplate>special/weather/%s_cloud</CloudTemplate>\n" % theme
	light = ""
	if theme:
		light += ('      <Templates datatype="tokens">\n%s      </Templates>\n' % "".join(
			"        special/weather/%s_lightning_%d\n" % (theme, n) for n in (1, 2, 3)))
		light += "      <ImpactActor>props/weather/%s_lightning_impact.xml</ImpactActor>\n" % theme
	for key in ("MinInterval", "MaxInterval", "TargetChance"):
		if key in kw:
			light += "      <%s>%s</%s>\n" % (key, kw[key], key)
	if "damage" in kw:
		light += '      <Damage replace="">\n%s      </Damage>\n' % "".join("        <%s>%s</%s>\n" % (k, v, k) for k, v in kw["damage"].items())
	if "bolt_radius" in kw:
		light += "      <Radius>%s</Radius>\n" % kw["bolt_radius"]
	out += "    <Lightning>\n%s    </Lightning>\n" % light
	extra = ""
	if "civ" in kw:
		extra = ('  <Identity>\n    <Civ>%s</Civ>\n    <GenericName>%s</GenericName>\n    <Icon>special/sandstorm.png</Icon>\n'
			'    <Undeletable>true</Undeletable>\n  </Identity>\n  <Ownership/>\n') % (kw["civ"], kw["name"])
	return ('<?xml version="1.0" encoding="utf-8"?>\n' + HEADER + "<!-- %s -->\n<Entity parent=\"%s\">\n%s  <Sandstorm>\n%s  </Sandstorm>\n</Entity>\n"
		% (comment, parent, extra, out))


# ------------------------------------------------------------ feixe orbital
LASERS = {"green": (0.3, 1.0, 0.45), "blue": (0.3, 0.6, 1.0)}
LASER_PARTICLES = ["targeting", "red", "glow", "ground", "sparks", "fade", "vanish"]


def gen_laser(theme, hue):
	# o brilho somado do feixe satura no branco mesmo com a cor da partícula
	# só azul ou só verde: a cor vem também da textura, tingida no tema
	im = Image.open(path("art/textures/particles/fairy_glow_white.png")).convert("RGBA")
	r, g, b, a = im.split()
	ch = [c.point(lambda v, k=hue[i] ** 4: int(v * k)) for i, c in enumerate((r, g, b))]
	Image.merge("RGBA", ch + [a]).save(path("art/textures/particles/fairy_glow_%s.png" % theme))
	for part in LASER_PARTICLES:
		tex = {"ground": "tracer_glow.png", "sparks": None}.get(part, "fairy_glow_%s.png" % theme)
		recolor("orbital_laser_" + part, "%s_orbital_laser_%s" % (theme, part), hue=hue, texture=tex)
	for part in ("glow", "ground", "sparks"):
		particle_actor("%s_orbital_laser_%s" % (theme, part))
	base = "art/actors/props/units/explosions/orbital_laser_%s/" % theme

	def actor(name, particles, props=()):
		write(base + name + ".xml", '<?xml version="1.0" encoding="utf-8"?>\n' + HEADER +
			'<actor version="1">\n  <group>\n    <variant name="Base">\n      <particles file="%s.xml"/>\n%s    </variant>\n  </group>\n'
			'  <material>basic_trans.xml</material>\n</actor>\n' % (particles, ("      <props>\n%s      </props>\n" % "".join(
				'        <prop actor="particle/%s.xml" attachpoint="root"/>\n' % p for p in props)) if props else ""))
	actor("targeting", "%s_orbital_laser_targeting" % theme)
	actor("full", "%s_orbital_laser_red" % theme, ["%s_orbital_laser_glow" % theme, "%s_orbital_laser_ground" % theme,
		"%s_orbital_laser_sparks" % theme, "orbital_laser_smoke"])
	actor("fade", "%s_orbital_laser_fade" % theme, ["orbital_laser_smoke"])
	actor("vanish", "%s_orbital_laser_vanish" % theme)


# ------------------------------------------------------------ projéteis
SHELLS = {
	"lance": (0.55, 0.78, 1.0),      # Space Marines: lança da barca de batalha
	"hellfire": (1.0, 0.18, 0.12),   # Caos: fogo infernal da Frota Negra
	"gauss": (0.25, 1.0, 0.35),      # Necron
	"shard": (0.80, 0.30, 1.0),      # Eldar Negros: estilhaços envenenados
}


def gen_shell(theme, rgb):
	tint_image("art/textures/skins/props/tracer_heavy.png", "art/textures/skins/props/tracer_%s.png" % theme, rgb, core=0.8)
	recolor("tracer_glow_cannon", "%s_shell_glow" % theme, rgb=rgb, spread=0.0)
	particle_actor("%s_shell_glow" % theme)
	write("art/actors/props/units/weapons/ammo/%s_shell.xml" % theme, '<?xml version="1.0" encoding="utf-8"?>\n' + HEADER +
		'<!-- Projétil incandescente de salva especial (%s). -->\n<actor version="1">\n  <group>\n    <variant name="Base">\n'
		'      <mesh>props/tracer_heavy.dae</mesh>\n      <props>\n        <prop actor="particle/%s_shell_glow.xml" attachpoint="root"/>\n'
		'      </props>\n      <textures>\n        <texture file="props/tracer_%s.png" name="baseTex"/>\n'
		'        <texture file="props/tracer_norm.png" name="normTex"/>\n        <texture file="props/tracer_spec.png" name="specTex"/>\n'
		'      </textures>\n    </variant>\n  </group>\n  <material>basic_glow_norm_spec.xml</material>\n</actor>\n' % (theme, theme, theme))


def gen_scrap():
	variants = "".join('    <variant frequency="1" name="chunk_%d">\n      <mesh>props/orks/scrap_chunk_%d.dae</mesh>\n    </variant>\n' % (n, n)
		for n in (1, 2, 3))
	tex = '  <group>\n    <variant name="Base">\n      <textures>\n        <texture file="vehicle/orks/trukk.png" name="baseTex"/>\n      </textures>\n    </variant>\n  </group>\n'
	write("art/actors/props/units/weapons/ammo/scrap_meteor.xml", '<?xml version="1.0" encoding="utf-8"?>\n' + HEADER +
		'<!-- Sucata Ork em chamas caindo do céu (malhas: tools/dow/scrap_mesh.py). -->\n<actor version="1">\n  <castshadow/>\n'
		'  <group>\n%s  </group>\n%s  <group>\n    <variant name="Fire">\n      <props>\n'
		'        <prop actor="particle/drop_pod_reentry_trail.xml" attachpoint="root"/>\n'
		'        <prop actor="particle/drop_pod_reentry_smoke.xml" attachpoint="root"/>\n'
		'        <prop actor="particle/flame_large.xml" attachpoint="root"/>\n      </props>\n    </variant>\n  </group>\n'
		'  <material>default.xml</material>\n</actor>\n' % (variants, tex))
	write("art/actors/props/special/orks_scrap_pile.xml", '<?xml version="1.0" encoding="utf-8"?>\n' + HEADER +
		'<!-- O que sobra da sucata que caiu: o bloco meio enterrado, fumegando. -->\n<actor version="1">\n  <castshadow/>\n'
		'  <group>\n%s  </group>\n%s  <group>\n    <variant name="Burning">\n      <props>\n'
		'        <prop actor="particle/smoke_med.xml" attachpoint="root"/>\n        <prop actor="particle/flame_med.xml" attachpoint="root"/>\n'
		'        <prop actor="props/units/explosions/orbital_laser/scorch.xml" attachpoint="root"/>\n'
		'      </props>\n    </variant>\n  </group>\n  <material>default.xml</material>\n</actor>\n' % (variants, tex))


# ------------------------------------------------------------ ícones
CIV_TINT = {"imperial": (0.55, 0.62, 0.38), "marines": (0.25, 0.45, 0.95), "orks": (0.45, 0.75, 0.2), "eldar": (0.3, 0.8, 1.0),
	"dark_eldar": (0.65, 0.3, 0.85), "chaos": (0.95, 0.2, 0.15), "necron": (0.2, 1.0, 0.4), "tau": (0.95, 0.65, 0.25)}
BASE_ICON = {"orbital_saturation": "orbital.png", "orbital_laser": "orbital.png", "strategic_bomber": "strategic_bomber.png",
	"air_patrol": "strategic_bomber.png", "gunship": "strategic_bomber.png", "icbm": "icbm.png",
	"sandstorm": "sandstorm.png"}


# Poderes que usam o mesmo ícone-base de outro da facção: tinta própria (senão
# saem idênticos e tools/dedup_textures.py junta os dois).
KEY_TINT = {"manta": (0.95, 0.8, 0.45), "saturation": (0.95, 0.5, 0.15), "death_strike": (0.95, 0.85, 0.3), "death_strike_vortex": (0.5, 0.35, 1.0)}


def gen_icon(civ, key, mission):
	src = path("art/textures/ui/session/icons/special", BASE_ICON[mission])
	im = Image.open(src).convert("RGBA")
	gray = ImageEnhance.Color(im).enhance(0.0)
	import factions as F  # capítulos dos Space Marines: a cor dos Ultramarines
	tint = Image.new("RGBA", im.size, tuple(int(c * 255) for c in KEY_TINT.get(key, CIV_TINT[F.base(civ)])) + (255,))
	out = Image.blend(gray, tint, 0.45)
	out.putalpha(im.split()[3])
	out.save(path("art/textures/ui/session/icons/special", "%s_%s.png" % (civ, key)))
	return "special/%s_%s.png" % (civ, key)


# ------------------------------------------------------------ templates
def saturation(civ, key, comment, shells, radius, warning, duration, damage, shell_radius, actor, fall, fall_time, slant,
		impact="props/units/explosions/large_explosion.xml", sound="attack/destruction/explode_debris.xml",
		scorch=None, scorch_time=None, ff=True):
	dmg = "".join("        <%s>%s</%s>\n" % (k, v, k) for k, v in damage.items())
	out = ('<?xml version="1.0" encoding="utf-8"?>\n' + HEADER + "<!-- %s -->\n<Entity parent=\"special/orbital_saturation\">\n"
		"  <Identity>\n    <Civ>%s</Civ>\n  </Identity>\n  <OrbitalSaturation>\n    <ShellCount>%d</ShellCount>\n    <Radius>%s</Radius>\n"
		"    <WarningTime>%s</WarningTime>\n    <Duration>%s</Duration>\n    <Shell>\n      <Damage replace=\"\">\n%s      </Damage>\n"
		"      <Radius>%s</Radius>\n      <FriendlyFire>%s</FriendlyFire>\n      <ActorName>%s</ActorName>\n      <FallHeight>%s</FallHeight>\n"
		"      <FallTime>%s</FallTime>\n      <Slant>%s</Slant>\n      <ImpactActorName>%s</ImpactActorName>\n      <ImpactSound>%s</ImpactSound>\n") % (
		comment, civ, shells, radius, warning, duration, dmg, shell_radius, str(ff).lower(), actor, fall, fall_time, slant, impact, sound)
	if scorch:
		out += "      <ScorchActor>%s</ScorchActor>\n      <ScorchTime>%s</ScorchTime>\n" % (scorch, scorch_time)
	out += "    </Shell>\n  </OrbitalSaturation>\n</Entity>\n"
	write("simulation/templates/special/dow/powers/%s_%s.xml" % (civ, key), out)


def missile(civ, key, comment, damage, radius, speed, min_flight, apex, impact="props/units/explosions/icbm_explosion.xml",
		lifetime=6, destroy_gaia=False, effects=()):
	"""Míssil balístico (IcbmMissile): decola do prédio, sobe e cai no alvo;
	a contagem regressiva aparece para todos (o aviso de lançamento)."""
	dmg = "".join("        <%s>%s</%s>\n" % (k, v, k) for k, v in damage.items())
	fx = ""
	if effects:
		fx = "      <ImpactEffects>\n" + "".join("        <s%d>\n          <Actor>%s</Actor>\n          <Delay>%s</Delay>\n"
			"          <Lifetime>%s</Lifetime>\n        </s%d>\n" % (i, a, d, l, i) for i, (a, d, l) in enumerate(effects)) + "      </ImpactEffects>\n"
	write("simulation/templates/special/dow/powers/%s_%s.xml" % (civ, key), '<?xml version="1.0" encoding="utf-8"?>\n' + HEADER +
		"<!-- %s -->\n<Entity parent=\"special/icbm_missile\">\n  <Identity>\n    <Civ>%s</Civ>\n  </Identity>\n  <IcbmMissile>\n"
		"    <Speed>%s</Speed>\n    <MinFlightTime>%s</MinFlightTime>\n    <ApexHeight>%s</ApexHeight>\n    <Warhead replace=\"\">\n"
		"      <Damage>\n%s      </Damage>\n      <Radius>%s</Radius>\n      <FriendlyFire>true</FriendlyFire>\n"
		"      <ImpactActorName>%s</ImpactActorName>\n      <ImpactAnimationLifetime>%s</ImpactAnimationLifetime>\n%s%s"
		"    </Warhead>\n  </IcbmMissile>\n</Entity>\n" % (comment, civ, speed, min_flight, apex, dmg, radius, impact, lifetime, fx,
			"      <DestroyGaia>true</DestroyGaia>\n" if destroy_gaia else ""))


def laser(civ, key, comment, theme, damage, radius):
	base = "props/units/explosions/orbital_laser_%s/" % theme
	dmg = "".join("    <%s>%s</%s>\n" % (k, v, k) for k, v in damage.items())
	write("simulation/templates/special/dow/powers/%s_%s.xml" % (civ, key), '<?xml version="1.0" encoding="utf-8"?>\n' + HEADER +
		"<!-- %s -->\n<Entity parent=\"special/orbital_laser\">\n  <Identity>\n    <Civ>%s</Civ>\n  </Identity>\n  <OrbitalStrike>\n    <Phases>\n"
		"      <Targeting>\n        <Actor>%stargeting.xml</Actor>\n      </Targeting>\n      <FullPower>\n        <Actor>%sfull.xml</Actor>\n"
		"      </FullPower>\n      <Fading>\n        <Actor>%sfade.xml</Actor>\n      </Fading>\n      <Vanishing>\n        <Actor>%svanish.xml</Actor>\n"
		"      </Vanishing>\n    </Phases>\n    <Damage replace=\"\">\n%s    </Damage>\n    <Radius>%s</Radius>\n  </OrbitalStrike>\n</Entity>\n"
		% (comment, civ, base, base, base, base, dmg, radius))


def bomber(civ, key, comment, actor, speed, altitude, damage, radius, bomb, impact="props/units/explosions/large_explosion.xml"):
	dmg = "".join("        <%s>%s</%s>\n" % (k, v, k) for k, v in damage.items())
	write("simulation/templates/special/dow/powers/%s_%s.xml" % (civ, key), '<?xml version="1.0" encoding="utf-8"?>\n' + HEADER +
		"<!-- %s -->\n<Entity parent=\"special/strategic_bomber\">\n  <Identity>\n    <Civ>%s</Civ>\n  </Identity>\n  <StrategicBomber>\n"
		"    <Speed>%s</Speed>\n    <FlightAltitude>%s</FlightAltitude>\n    <Bomb>\n      <Damage replace=\"\">\n%s      </Damage>\n"
		"      <Radius>%s</Radius>\n      <ActorName>%s</ActorName>\n      <ImpactActorName>%s</ImpactActorName>\n    </Bomb>\n  </StrategicBomber>\n"
		"  <VisualActor>\n    <Actor>%s</Actor>\n  </VisualActor>\n</Entity>\n" % (comment, civ, speed, altitude, dmg, radius, bomb, impact, actor))


def patrol(civ, key, comment, actor, speed, altitude, orbit, duration, rng, interval, air, ground, splash, splash_range,
		projectile, impact="props/units/weapons/ammo/cannon_impact.xml", hits=2, flares=3, wingman=True,
		sound="attack/siege/ballist_attack.xml"):
	"""Caças em patrulha (missão air_patrol, simulation/components/ReconDrone.js,
	como no Modern Wars): decolam do prédio, orbitam o ponto por `duration` s
	atacando a cada `interval` ms o que estiver a até `rng` m (aeronaves
	primeiro, depois veículos e tropas) e voltam para pousar no prédio."""
	base = "special/dow/powers/%s_%s" % (civ, key)
	wing = ""
	if wingman:
		wing = "    <Wingman>%s_wingman</Wingman>\n" % base
		write("simulation/templates/%s_wingman.xml" % base, '<?xml version="1.0" encoding="utf-8"?>\n' + HEADER +
			"<!-- Ala de %s: só visual; quem o posiciona e remove é o ReconDrone do líder. -->\n<Entity parent=\"special/actor\">\n"
			"  <Ownership/>\n  <Position>\n    <Floating>true</Floating>\n    <TurnRate>1</TurnRate>\n  </Position>\n"
			"  <Visibility>\n    <RetainInFog>false</RetainInFog>\n  </Visibility>\n  <VisualActor>\n    <Actor>%s</Actor>\n  </VisualActor>\n</Entity>\n"
			% (key, actor))
	write("simulation/templates/%s.xml" % base, '<?xml version="1.0" encoding="utf-8"?>\n' + HEADER +
		"<!-- %s -->\n<Entity parent=\"special/actor\">\n  <Identity>\n    <Civ>%s</Civ>\n    <GenericName>Patrulha aérea</GenericName>\n"
		"    <Icon>units/global/mustang.png</Icon>\n    <Undeletable>true</Undeletable>\n  </Identity>\n  <Ownership/>\n"
		"  <Position>\n    <Floating>true</Floating>\n    <TurnRate>1</TurnRate>\n  </Position>\n  <ReconDrone>\n"
		"    <Speed>%s</Speed>\n    <FlightAltitude>%s</FlightAltitude>\n    <OrbitRadius>%s</OrbitRadius>\n    <Duration>%s</Duration>\n"
		"    <MissionType>air_patrol</MissionType>\n    <ReturnToBase/>\n%s    <Patrol>\n      <Range>%s</Range>\n      <Interval>%d</Interval>\n"
		"      <AirDamage>%s</AirDamage>\n      <GroundDamage>%s</GroundDamage>\n      <GroundSplashDamage>%s</GroundSplashDamage>\n"
		"      <GroundSplashRange>%s</GroundSplashRange>\n      <ProjectileActor>%s</ProjectileActor>\n      <ProjectileSpeed>200</ProjectileSpeed>\n"
		"      <ImpactActor>%s</ImpactActor>\n      <LaunchSound>%s</LaunchSound>\n      <ImpactSound>attack/impact/siegeprojectilehit.xml</ImpactSound>\n"
		"    </Patrol>\n  </ReconDrone>\n  <Visibility>\n    <RetainInFog>false</RetainInFog>\n  </Visibility>\n"
		"  <Vision>\n    <Range>%d</Range>\n  </Vision>\n  <VisualActor>\n    <Actor>%s</Actor>\n  </VisualActor>\n"
		"  <AirEvasion>\n    <Hits>%d</Hits>\n    <Flares>%d</Flares>\n    <FlareChance>0.50</FlareChance>\n  </AirEvasion>\n</Entity>\n"
		% (comment, civ, speed, altitude, orbit, duration, wing, rng, interval, air, ground, splash, splash_range, projectile, impact, sound,
			rng + 20, actor, hits, flares))


def storm(civ, key, comment, theme, name, **kw):
	write("simulation/templates/special/dow/powers/%s_%s.xml" % (civ, key),
		storm_xml(theme, "special/weather/sandstorm", comment, civ=civ, name=name, FriendlyFire=False, **kw))


def gen_templates():
	A = "props/units/weapons/ammo/"
	# Guarda Imperial
	saturation("imperial", "artillery", "Guarda Imperial: as coordenadas vão para as baterias Basilisk fora do mapa; os obuses chegam em arco.",
		26, 42, 5, 11, {"Crush": 140, "Fire": 20}, 8, A + "tracer_cannon.xml", 140, 2.4, 170)
	# Nível 3: as baterias de saturação (foguetes Manticore, Praetor e os
	# morteiros pesados Stormshard): muitos tiros fracos espalhados numa área
	# larga, por bastante tempo (supressão).
	saturation("imperial", "saturation", "Guarda Imperial: baterias Manticore e Praetor e morteiros Stormshard cobrem a área com foguetes e granadas por muito tempo.",
		70, 56, 6, 20, {"Crush": 60, "Pierce": 30, "Fire": 25}, 6, A + "sam_interceptor.xml", 160, 2.2, 150,
		impact="props/units/weapons/ammo/heavy_impact.xml")
	# Míssil Death Strike: decola do Comando Padrão Marte, voo longo (o tempo da
	# autorização e do lançamento) e uma ogiva enorme. Ogiva de plasma (raio
	# grande) ou de vórtice (abre um buraco na realidade: núcleo menor que
	# apaga tudo).
	missile("imperial", "death_strike", "Guarda Imperial: míssil Death Strike com ogiva de plasma.",
		{"Crush": 1800, "Fire": 1200}, 30, 30, 25, 260,
		effects=[("props/units/explosions/nuke/flash.xml", 0, 0.5), ("props/units/explosions/nuke/fireball.xml", 0, 3),
			("props/units/explosions/nuke/shockwave.xml", 0.2, 1.2), ("props/units/explosions/nuke/crater.xml", 0, 45),
			("props/units/explosions/nuke/base_dust.xml", 0.3, 8), ("particle/flame_large.xml", 0.8, 12)])
	missile("imperial", "death_strike_vortex", "Guarda Imperial: míssil Death Strike com ogiva de vórtice.",
		{"Crush": 30000, "Fire": 5000}, 16, 30, 30, 260, impact="props/units/explosions/orbital_laser_blue/full.xml", lifetime=6,
		effects=[("props/units/explosions/nuke/flash.xml", 0, 0.5), ("props/units/explosions/nuke/shockwave.xml", 0.1, 1.2),
			("props/units/explosions/orbital_laser/scorch.xml", 0, 60)])
	bomber("imperial", "valkyrie", "Guarda Imperial: uma Valkyrie passa rasante e dispara a salva de foguetes sobre a linha escolhida.",
		"vehicle/imperial/valkyrie.xml", 42, 26, {"Pierce": 70, "Crush": 70, "Fire": 20}, 7, A + "sam_interceptor.xml")
	# Space Marines
	saturation("marines", "lance_battery", "Space Marines: a barca de batalha do Capítulo dispara as baterias de lança sobre a área.",
		14, 34, 5, 8, {"Crush": 240, "Fire": 60}, 10, A + "lance_shell.xml", 300, 1.0, 25, ff=True)
	# Orks
	saturation("orks", "scrap_meteor", "Orks: os Meks derrubam do céu um enxame de sucata e destroços em chamas (WAAAGH!).",
		16, 46, 6, 12, {"Crush": 260, "Hack": 40, "Fire": 30}, 11, A + "scrap_meteor.xml", 320, 2.6, 130,
		scorch="props/special/orks_scrap_pile.xml", scorch_time=45)
	bomber("orks", "fighta_bommer", "Orks: um Fighta-Bommer (modelo do usuário) passa rasante e despeja bombas ao longo da linha.",
		"vehicle/orks/fighta_bommer.xml", 46, 24, {"Crush": 90, "Pierce": 30, "Fire": 20}, 7, "props/units/weapons/frag_grenade.xml")
	# Eldar
	laser("eldar", "lance", "Eldar: o Mundo-Nave em órbita dispara a lança de luz sobre o ponto escolhido.", "blue",
		{"Crush": 20, "Fire": 70, "Pierce": 30}, 11)
	storm("eldar", "eldritch_storm", "Eldar: os Videntes conjuram uma tempestade de raios psíquicos que vai à deriva e só fere inimigos.",
		"eldritch", "Tempestade Eldritch", Radius=55, Speed=2.5, CloudCount=5, CloudRing=36, MissionDuration=32,
		VisionMultiplier=0.6, WalkSpeedMultiplier=0.8, SpreadMultiplier=1.5, MinInterval=0.6, MaxInterval=1.6, TargetChance=0.7,
		damage={"Fire": 70, "Crush": 25}, bolt_radius=7)
	# Eldar Negros
	storm("dark_eldar", "darkness", "Eldar Negros: um véu de trevas de Commorragh: quase sem visão lá dentro, e raios violeta nos inimigos.",
		"dark", "Véu da Escuridão", Radius=60, Speed=2.0, CloudCount=6, CloudRing=40, MissionDuration=36,
		VisionMultiplier=0.3, WalkSpeedMultiplier=0.8, SpreadMultiplier=2.2, MinInterval=1.5, MaxInterval=3.5, TargetChance=0.6,
		damage={"Fire": 40, "Poison": 40}, bolt_radius=6)
	saturation("dark_eldar", "shards", "Eldar Negros: caças Razorwing despejam estilhaços envenenados sobre a área.",
		34, 50, 5, 10, {"Pierce": 90, "Poison": 35}, 6, A + "shard_shell.xml", 180, 0.9, 90,
		impact="props/units/weapons/ammo/heavy_impact.xml", ff=False)
	# Caos
	storm("chaos", "warp_storm", "Caos: a Disformidade transborda: uma tempestade disforme com raios profanos que só ferem inimigos.",
		"warp", "Tempestade Disforme", Radius=60, Speed=2.5, CloudCount=6, CloudRing=40, MissionDuration=34,
		VisionMultiplier=0.55, WalkSpeedMultiplier=0.75, SpreadMultiplier=1.6, MinInterval=0.6, MaxInterval=1.5, TargetChance=0.65,
		damage={"Fire": 85, "Crush": 30}, bolt_radius=7)
	saturation("chaos", "hellfire", "Caos: a Frota Negra em órbita despeja fogo infernal sobre a área.",
		30, 48, 6, 11, {"Crush": 170, "Fire": 90}, 9, A + "hellfire_shell.xml", 260, 1.2, 55)
	# Necrons
	laser("necron", "lance", "Necrons: uma nave tumular em órbita varre o alvo com o feixe de transposição.", "green",
		{"Crush": 25, "Fire": 65, "Pierce": 35}, 12)
	saturation("necron", "celestial", "Necrons: naves tumulares disparam uma salva de raios gauss sobre a área.",
		36, 60, 6, 12, {"Crush": 160, "Fire": 40, "Pierce": 30}, 9, A + "gauss_shell.xml", 260, 1.1, 40)
	# Tau
	saturation("tau", "seekers", "Tau: marcadores de luz guiam uma salva de mísseis buscadores; poucos tiros, quase sem erro e sem fogo amigo.",
		12, 26, 4, 6, {"Pierce": 130, "Crush": 90}, 8, A + "sam_interceptor.xml", 90, 1.6, 160, ff=False)


def gen_weather():
	write("simulation/templates/special/weather/ash_storm.xml",
		storm_xml("ash", "special/weather/sandstorm", "Tempestade de cinzas (WeatherManager): céu escuro e brasas; poucos raios, mas a visão cai muito.",
			Radius=95, Speed=4.0, VisionMultiplier=0.4, WalkSpeedMultiplier=0.8, SpreadMultiplier=1.8,
			MinInterval=4, MaxInterval=8, TargetChance=0.25, damage={"Crush": 20, "Fire": 40}))
	write("simulation/templates/special/weather/warp_storm.xml",
		storm_xml("warp", "special/weather/sandstorm", "Tempestade disforme (WeatherManager): a Disformidade vaza para o espaço real; raios profanos frequentes e fortes atingem todos.",
			Radius=80, Speed=3.5, VisionMultiplier=0.6, WalkSpeedMultiplier=0.85, SpreadMultiplier=1.4,
			MinInterval=1.0, MaxInterval=2.8, TargetChance=0.45, damage={"Crush": 30, "Fire": 90}))


def main():
	# brilho neutro (o fairy_glow_red do feixe, sem cor) para recolorir o feixe
	im = Image.open(path("art/textures/particles/fairy_glow_red.png")).convert("RGBA")
	gray = ImageEnhance.Color(im).enhance(0.0)
	gray = ImageEnhance.Brightness(gray).enhance(1.6)
	gray.putalpha(im.split()[3])
	gray.save(path("art/textures/particles/fairy_glow_white.png"))
	for theme, t in STORMS.items():
		gen_storm(theme, t)
	for theme, hue in LASERS.items():
		gen_laser(theme, hue)
	for theme, rgb in SHELLS.items():
		gen_shell(theme, rgb)
	gen_scrap()
	gen_templates()
	gen_weather()
	print("poderes e clima ok")


if __name__ == "__main__":
	main()


def icons_for(powers):
	"""Ícones dos poderes de uma facção (chamado por gen_dow.py):
	powers = {civ: [(chave, missão)]}."""
	return {(civ, key): gen_icon(civ, key, mission) for civ, items in powers.items() for key, mission in items}
