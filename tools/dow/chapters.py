"""Capítulos dos Space Marines (subfacções selecionáveis).

No seletor de facções só aparece "Space Marines"; escolhida, a ficha mostra
a fileira de capítulos: os Ultramarines (a civ "marines", como sempre foi)
e os seis daqui. Cada capítulo é uma civ completa (marines_<capítulo>),
copiada de FACTIONS["marines"] com:
  - a armadura azul recolorida na cor do capítulo (texturas dos fuzileiros,
    do Dreadnought e dos veículos; actors copiados em
    art/actors/units/chapters/<capítulo>/ e vehicle/chapters/<capítulo>/);
  - o emblema (40k_wars quando existe; os outros são o medalhão Ultramarine
    recolorido, gerado aqui);
  - nome, história, bônus e ajustes de atributos da doutrina do capítulo.

Lido por tools/dow/factions.py (derive) e tools/dow/gen_dow.py (assets).
"""
import copy
import os
import re

import numpy as np
from PIL import Image

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
W40K = os.path.normpath(os.path.join(MOD, "..", "40k_wars"))

# Como o seletor e a tela de carregamento chamam a família e a subfacção
# (as Legiões do Caos, tools/dow/legions.py, seguem o mesmo esquema).
FAMILY = "Space Marines"
LABEL = "CAPÍTULO"
LEADER_LABEL = "Primarca"
BASE = "marines"
BASE_NAME = "Ultramarines"
BASE_LEADER = "Roboute Guilliman"

# Texturas com a armadura azul dos Ultramarines (as outras ficam como estão:
# exterminador de osso, capitão dourado, capelão negro, bibliotecário azul
# de todo capítulo, escoteiros, Irmãs).
RECOLOR = ["skeletal/marines/marines_marine_t.png", "skeletal/marines/marines_dreadnought_t.png",
	"vehicle/marines/land_speeder.png", "vehicle/marines/land_raider.png"]

# capítulo: nome, cor da armadura (RGB), anel do emblema, emblema do 40k_wars (ou None: gerado),
# primarca, história, dois bônus e os ajustes (mods).
CHAPTERS = {
	"salamanders": dict(name="Salamanders", color=(30, 92, 34), ring=(40, 150, 60), emblem="salamanders.png",
		primarch="Vulkan",
		history="Filhos de Vulkan, forjados no fogo de Nocturne: artesãos da guerra que protegem o povo do Imperium. Armas incendiárias e uma resistência lendária.",
		bonuses=[("Forjados no Fogo", "Lança-chamas mais fortes e duas vagas de lança-chamas por esquadra tática."),
			("Pele de Brasa", "Todos os Astartes têm 15% mais vida.")]),
	"blood_angels": dict(name="Blood Angels", color=(122, 14, 16), ring=(200, 30, 30), emblem="blood_angels.png",
		primarch="Sanguinius",
		history="Os nobres filhos de Sanguinius, amaldiçoados pela Sede Rubra: assalto aéreo e fúria no corpo a corpo, em vermelho e ouro.",
		bonuses=[("Assalto Aéreo", "Esquadras de assalto mais baratas, maiores e mais rápidas."),
			("Sede Rubra", "Espadas-serra e punhos de combate com 25% mais dano.")]),
	"dark_angels": dict(name="Dark Angels", color=(18, 62, 34), ring=(30, 100, 50), emblem=None,
		primarch="Lion El'Jonson",
		history="A Primeira Legião, filhos do Leão: guardam segredos de dez mil anos. Infantaria de elite, a Deathwing em armadura de exterminador e armas de plasma.",
		bonuses=[("A Deathwing", "Exterminadores no Nível 2, mais baratos e com mais vida."),
			("Armas de Plasma", "Os lança-mísseis viram canhões de plasma: mais dano contra tudo.")]),
	"space_wolves": dict(name="Space Wolves", color=(80, 98, 114), ring=(120, 150, 175), emblem=None,
		primarch="Leman Russ",
		history="Os Lobos de Fenris, filhos de Leman Russ: guerreiros selvagens que vivem para a caçada e o combate corpo a corpo.",
		bonuses=[("Garras de Fenris", "Corpo a corpo de todos os Astartes com 20% mais dano."),
			("A Caçada", "Infantaria 10% mais rápida.")]),
	"imperial_fists": dict(name="Imperial Fists", color=(196, 148, 14), ring=(230, 190, 40), emblem=None,
		primarch="Rogal Dorn",
		history="Os Punhos de Dorn, mestres das muralhas: guardiões de Terra que constroem fortificações inquebráveis e conduzem os cercos.",
		bonuses=[("Muralhas de Dorn", "Estruturas com 40% mais vida; torres com mais dano."),
			("Mestres do Cerco", "Lança-mísseis e canhões com mais dano contra estruturas.")]),
	"black_templars": dict(name="Black Templars", color=(26, 26, 28), ring=(200, 200, 200), emblem=None,
		primarch="Rogal Dorn",
		history="A Cruzada Eterna dos filhos de Dorn: zelotes em preto e branco que lutam de perto, em esquadras enormes, sem nunca recuar.",
		bonuses=[("Cruzada Eterna", "Esquadras táticas e de assalto crescem dois soldados a mais."),
			("Zelo", "Corpo a corpo com 20% mais dano.")]),
	# Badab: os Astral Claws do Tirano, Lufgt Huron, que se separaram do
	# Imperium na Guerra de Badab, com a Guarda Secessionista (Legião do Tirano).
	"astral_claws": dict(name="Badab: Astral Claws", color=(132, 140, 156), ring=(226, 182, 40), emblem=None,
		primarch="Lufgt Huron, o Tirano de Badab",
		history="Os Astral Claws de Lufgt Huron, o Tirano de Badab: guardiões da Fenda de Maelstrom que se recusaram a pagar o dízimo genético e romperam com Terra. Astartes rebeldes à frente da Guarda Secessionista do Setor de Badab.",
		bonuses=[("A Legião do Tirano", "A Capela-Quartel treina a Guarda Secessionista de Badab: pelotões baratos de até dez guardas, com lança-granadas, e os Ogryns no Nível 2."),
			("Dízimo Retido", "Sem pagar o dízimo a Terra, as esquadras táticas e de assalto custam 15% menos, e Huron, o Tirano, inspira os esquadrões como Capitão.")]),
}
ORDER = list(CHAPTERS)


def civ_of(chapter):
	return "marines_" + chapter


# --------------------------------------------------------------- recolor
def blue_mask(a):
	"""Peso (0 a 1) da armadura azul: matiz azul, saturado o bastante."""
	r, g, b = a[..., 0], a[..., 1], a[..., 2]
	mx, mn = a.max(2), a.min(2)
	sat = (mx - mn) / (mx + 1e-6)
	blueness = np.clip((b - np.maximum(r, g * 0.95) - 0.01) / 0.06, 0, 1)
	return blueness * np.clip((sat - 0.06) / 0.12, 0, 1)


def recolor(img, color):
	"""Troca o azul pela cor do capítulo mantendo o sombreado (brilho relativo
	à mediana do azul da textura)."""
	rgba = img.convert("RGBA")
	arr = np.asarray(rgba).astype(np.float32) / 255.0
	a = arr[..., :3]
	m = blue_mask(a)
	val = a.max(2)
	ref = float(np.median(val[m > 0.5])) if (m > 0.5).any() else 0.5
	target = np.array(color, dtype=np.float32) / 255.0
	k = np.clip(val / max(ref, 1e-3), 0, 1.7)
	new = np.clip(target[None, None, :] * k[..., None], 0, 1)
	# Cores escuras (preto): o brilho do azul vira cinza, sem estourar.
	if target.max() < 0.2:
		new = np.clip(target + (val[..., None] - ref) * 0.5, 0, 1)
	out = a * (1 - m[..., None]) + new * m[..., None]
	arr[..., :3] = out
	return Image.fromarray((arr * 255).astype(np.uint8), "RGBA")


recolor_art = recolor  # arte do seletor: a mesma troca do azul


def _smooth(x, a, b):
	return np.clip((x - a) / (b - a), 0, 1)


def _blur(m, r):
	from PIL import ImageFilter
	im = Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(r))
	return np.asarray(im).astype(np.float32) / 255.0


def recolor_guard(img, plate, cloth):
	"""Uniforme da Guarda de Cádia nas cores de uma força secessionista: as
	placas verde-oliva (matiz ~45-60°) viram plate e o tecido cáqui (~30-45°)
	vira cloth, com o sombreado da luminância; a pele (avermelhada e saturada,
	matiz abaixo de ~28°) fica como está. Máscaras desfocadas para o ruído de
	matiz da textura não virar granulado."""
	rgba = img.convert("RGBA")
	arr = np.asarray(rgba).astype(np.float32) / 255.0
	hsv = np.asarray(rgba.convert("RGB").convert("HSV")).astype(np.float32) / 255.0
	h, s, v = hsv[..., 0] * 360, hsv[..., 1], hsv[..., 2]
	a = arr[..., :3]
	lum = a @ np.array([0.299, 0.587, 0.114], np.float32)
	skin = _blur((1 - _smooth(h, 25, 31)) * _smooth(s, 0.24, 0.34) * _smooth(v, 0.22, 0.34), 1.5)
	w = _blur(_smooth(s, 0.06, 0.14) * (1 - _smooth(h, 75, 95)) * _smooth(h, 8, 16), 1.5) * (1 - skin)
	t = _blur(_smooth(h, 40, 50), 3.0)  # 0 = cáqui (tecido), 1 = oliva (placas)
	out = a.copy()
	for m, col, top in ((w * (1 - t), cloth, 1.6), (w * t, plate, 1.25)):
		ref = float(np.percentile(lum[m > 0.5], 65)) if (m > 0.5).any() else 0.4
		k = np.clip(lum / max(ref, 1e-3), 0, top)
		new = np.clip(np.array(col, np.float32)[None, None] / 255.0 * k[..., None], 0, 1)
		out = out * (1 - m[..., None]) + new * m[..., None]
	arr[..., :3] = out
	return Image.fromarray((arr * 255).astype(np.uint8), "RGBA")


# ------------------------------------------------------------ facções
# Actors dos Ultramarines com a textura azul (o lança-mísseis usa o tático;
# o Tecnomarine tem actor próprio, com a construção pela animação de promoção).
RECOLOR_MODELS = ["units/w40k/marines/tactical.xml", "units/tripo/marines/techmarine.xml", "units/w40k/marines/flamer.xml", "units/w40k/marines/assault.xml",
	"units/w40k/marines/dreadnought.xml", "vehicle/marines/land_speeder.xml", "vehicle/marines/land_raider.xml"]


def chapter_model(ch, model):
	if model not in RECOLOR_MODELS:
		return model
	kind = "vehicle" if model.startswith("vehicle/") else "units"
	return "%s/chapters/%s/%s" % (kind, ch, os.path.basename(model))


def chapter_texture(ch, tex):
	return "chapters/%s/%s" % (ch, os.path.basename(tex))


def _scale(d, k):
	return {a: int(round(v * k)) for a, v in d.items()}


def _melee(f, k):
	for u in f["units"].values():
		if u.get("melee"):
			u["melee"]["dmg"] = _scale(u["melee"]["dmg"], k)
			if u["melee"].get("splash"):
				r, d = u["melee"]["splash"]
				u["melee"]["splash"] = (r, _scale(d, k))


def _infantry(f):
	return [u for u in f["units"].values() if u["kind"] == "infantry"]


def _salamanders(f):
	u = f["units"]["tactical_flamer"]
	u["ranged"]["dmg"] = _scale(u["ranged"]["dmg"], 1.4)
	r, d = u["ranged"]["splash"]
	u["ranged"]["splash"] = (r + 1, _scale(d, 1.4))
	f["squads"]["squad_tactical"]["members"] = [("tactical", 5), ("tactical_flamer", 2), ("tactical_missile", 1), ("servo_skull", 1)]
	for u in f["units"].values():
		if u["kind"] != "vehicle":
			u["hp"] = int(u["hp"] * 1.15)


def _blood_angels(f):
	s = f["squads"]["squad_assault"]
	s.update(members=[("assault", 8)], start=5, cost=(300, 40), reinforce=(60, 8))
	f["units"]["assault"]["speed"] += 1.5
	_melee(f, 1.25)


def _dark_angels(f):
	s = f["squads"]["squad_terminator"]
	s.update(tier=2, cost=(480, 240), name="Deathwing", desc="A Primeira Companhia dos Dark Angels em armadura de exterminador: chega no Nível 2.")
	f["units"]["terminator"]["hp"] = int(f["units"]["terminator"]["hp"] * 1.15)
	u = f["units"]["tactical_missile"]
	u["name"] = "Fuzileiro com Canhão de Plasma"
	u["ranged"].update(name="Canhão de plasma", ammo="pulse_heavy", snd="rail", dmg={"Pierce": 40, "Fire": 30},
		splash=(3, {"Fire": 15}), vs=("Vehicle Structure", 2.0), repeat=2600, minr=0)
	f["squads"]["squad_tactical"]["desc"] = "Fuzileiros com bolter. Cresce até oito; lança-chamas e canhão de plasma são as armas especiais."


def _space_wolves(f):
	_melee(f, 1.2)
	for u in _infantry(f):
		u["speed"] = round(u["speed"] * 1.1, 1)


def _imperial_fists(f):
	f["structure_hp"] = 1.4
	f["turret_arrows"] = 1.5
	u = f["units"]["tactical_missile"]
	u["ranged"]["vs"] = ("Vehicle Structure", 4.0)


def _black_templars(f):
	f["squads"]["squad_tactical"]["members"] = [("tactical", 8), ("tactical_flamer", 1), ("tactical_missile", 1), ("servo_skull", 1)]
	f["squads"]["squad_assault"]["members"] = [("assault", 8)]
	_melee(f, 1.2)


# Guarda Secessionista de Badab: os soldados da Guarda Imperial que seguiram o
# Tirano (mesmos modelos, atributos e vozes da Guarda; ver derive).
BADAB_GUARD = ("cadian", "cadian_gl", "ogryn")
# Uniforme próprio da Guarda Secessionista (recolor_guard): placas em aço
# azulado e tecido azul-noite. Texturas em skins/chapters/astral_claws/ e
# actors em units/chapters/astral_claws/ (gravados por assets).
GUARD_COLORS = dict(astral_claws=((150, 158, 174), (40, 46, 68)))
GUARD_RECOLOR = ["skeletal/imperial/imperial_cadian_m.png", "skeletal/imperial/imperial_cadian_f.png",
	"skeletal/imperial/imperial_ogryn.png"]
GUARD_MODELS = ["units/w40k/imperial/cadian.xml", "units/w40k/imperial/ogryn.xml"]


def _squad(name, desc, members, start, cost, reinforce, tier=1, profile="assault"):
	"""O mesmo dicionário de factions.S (aqui sem importar factions, que importa este módulo)."""
	return dict(name=name, desc=desc, members=members, start=start, cost=cost, reinforce=reinforce, at="barracks", tier=tier,
		time=25, profile=profile, leader=members[0][0], hq_only=False, spacing=None)


def _astral_claws(f, imperial=None):
	for key in ("squad_tactical", "squad_assault"):
		s = f["squads"][key]
		s["cost"] = tuple(int(round(c * 0.85 / 5.0)) * 5 for c in s["cost"])
	f["units"]["captain"].update(name="Lufgt Huron, o Tirano de Badab",
		desc="Herói: o Tirano de Badab, Mestre dos Astral Claws. Inspira os esquadrões por perto, Astartes e Guarda Secessionista.")
	if imperial is None:
		return
	names = dict(cadian="Guarda Secessionista", cadian_gl="Secessionista com Lança-granadas", ogryn="Ogryn do Tirano")
	for key in BADAB_GUARD:
		u = copy.deepcopy(imperial["units"][key])
		u["name"] = names[key]
		if u["model"] in GUARD_MODELS:
			u["model"] = "units/chapters/astral_claws/%s" % os.path.basename(u["model"])
		f["units"][key] = u
	f["units"]["cadian"]["desc"] = "Guarda do Setor de Badab que jurou lealdade ao Tirano: fuzil laser e baioneta."
	f["squads"]["squad_secessionists"] = _squad("Guarda Secessionista de Badab",
		"A Legião do Tirano: guardas dos mundos de Badab que seguiram Huron. Baratos, crescem até dez; o lança-granadas é a arma especial.",
		[("cadian", 8), ("cadian_gl", 2)], 5, (170, 0), (20, 0), profile="assault")
	f["squads"]["squad_tyrant_ogryns"] = _squad("Ogryns do Tirano", "Ab-humanos enormes a serviço de Badab: armas ripper e coronhadas que derrubam.",
		[("ogryn", 4)], 2, (300, 80), (110, 25), tier=2, profile="defense")


DOCTRINE = dict(salamanders=_salamanders, blood_angels=_blood_angels, dark_angels=_dark_angels, space_wolves=_space_wolves,
	imperial_fists=_imperial_fists, black_templars=_black_templars, astral_claws=_astral_claws)

EMBLEMS = "art/textures/ui/dow/chapter_emblems"


def derive(FACTIONS, VOICES, ORDER):
	"""FACTIONS["marines_<capítulo>"] a partir dos Ultramarines; entram no ORDER logo depois deles."""
	base = FACTIONS["marines"]
	base.setdefault("chapter", "ultramarines")
	at = ORDER.index("marines") + 1
	for i, (ch, c) in enumerate(CHAPTERS.items()):
		f = copy.deepcopy(base)
		civ = civ_of(ch)
		emblem = c["emblem"] or os.path.join(MOD, EMBLEMS, ch + ".png")
		f.update(name=c["name"], emblem=emblem, history=c["history"],
			bonuses=[(n, d) for n, d in c["bonuses"]], ai=[c["name"]], parent="marines", chapter=ch,
			primarch=c["primarch"], color=c["color"])
		for u in f["units"].values():
			u["model"] = chapter_model(ch, u["model"])
		if ch == "astral_claws":
			_astral_claws(f, FACTIONS.get("imperial"))
		else:
			DOCTRINE[ch](f)
		FACTIONS[civ] = f
		VOICES[civ] = dict(VOICES["marines"])
		if ch == "astral_claws":
			VOICES[civ].update({k: VOICES["imperial"].get(k, VOICES["imperial"]["_"]) for k in BADAB_GUARD})
		ORDER.insert(at + i, civ)


def base_civ(FACTIONS, civ):
	return FACTIONS[civ].get("parent", civ)


# ------------------------------------------------------------- arquivos
def _emblem(ch, c):
	"""Medalhão do capítulo sem emblema no 40k_wars: o Ultramarine recolorido
	(armadura e anel)."""
	img = Image.open(os.path.join(W40K, "art/textures/ui/wh40k/emblems/ultramarines.png")).convert("RGBA")
	out = recolor(img, c["color"])
	arr = np.asarray(out).astype(np.float32)
	h, w = arr.shape[:2]
	yy, xx = np.mgrid[0:h, 0:w]
	r = np.hypot(xx - w / 2 + 0.5, yy - h / 2 + 0.5) / (w / 2)
	ring = np.clip((r - 0.9) / 0.02, 0, 1) * (arr[..., 3] > 0)
	src = np.asarray(img).astype(np.float32)[..., :3] / 255.0
	shade = src.max(2) / max(float(np.percentile(src.max(2)[ring > 0.5], 70)), 1e-3)
	col = np.clip(np.array(c["ring"], dtype=np.float32)[None, None, :] * shade[..., None], 0, 255)
	arr[..., :3] = arr[..., :3] * (1 - ring[..., None]) + col * ring[..., None]
	path = os.path.join(MOD, EMBLEMS, ch + ".png")
	os.makedirs(os.path.dirname(path), exist_ok=True)
	Image.fromarray(arr.astype(np.uint8), "RGBA").save(path)


def assets(write):
	"""Texturas recoloridas, actors dos capítulos e os emblemas gerados.
	write(rel, texto): o gravador do gen_dow (para os actors)."""
	for ch, c in CHAPTERS.items():
		for rel in RECOLOR:
			dst = os.path.join(MOD, "art/textures/skins", chapter_texture(ch, rel))
			src = os.path.join(MOD, "art/textures/skins", rel)
			if not os.path.isfile(dst) or os.path.getmtime(dst) < os.path.getmtime(src) or os.path.getmtime(dst) < os.path.getmtime(__file__):
				os.makedirs(os.path.dirname(dst), exist_ok=True)
				recolor(Image.open(src), c["color"]).convert("RGB").save(dst, optimize=True)
		for model in RECOLOR_MODELS:
			text = open(os.path.join(MOD, "art/actors", model), encoding="utf-8").read()
			for rel in RECOLOR:
				text = text.replace('file="%s"' % rel, 'file="%s"' % chapter_texture(ch, rel))
			text = re.sub(r"(<actor version)", "<!-- %s: cores do capítulo (tools/dow/chapters.py). -->\n\\1" % c["name"], text, 1)
			write("art/actors/" + chapter_model(ch, model), text)
		if ch in GUARD_COLORS:
			_guard_assets(ch, c, write)
		if not c["emblem"]:
			_emblem(ch, c)


def _guard_assets(ch, c, write):
	"""Texturas e actors da Guarda Secessionista do capítulo (GUARD_COLORS)."""
	plate, cloth = GUARD_COLORS[ch]
	for rel in GUARD_RECOLOR:
		dst = os.path.join(MOD, "art/textures/skins", chapter_texture(ch, rel))
		src = os.path.join(MOD, "art/textures/skins", rel)
		if not os.path.isfile(dst) or os.path.getmtime(dst) < os.path.getmtime(src) or os.path.getmtime(dst) < os.path.getmtime(__file__):
			os.makedirs(os.path.dirname(dst), exist_ok=True)
			recolor_guard(Image.open(src), plate, cloth).save(dst, optimize=True)
	for model in GUARD_MODELS:
		text = open(os.path.join(MOD, "art/actors", model), encoding="utf-8").read()
		for rel in GUARD_RECOLOR:
			text = text.replace('file="%s"' % rel, 'file="%s"' % chapter_texture(ch, rel))
		text = re.sub(r"(<actor version)", "<!-- %s: Guarda Secessionista (tools/dow/chapters.py, recolor_guard). -->\n\\1" % c["name"], text, 1)
		write("art/actors/units/chapters/%s/%s" % (ch, os.path.basename(model)), text)
