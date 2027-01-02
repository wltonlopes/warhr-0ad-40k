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
	"vehicle/marines/land_speeder.png", "vehicle/marines/land_raider.png", "skeletal/marines/sm_bike.png",
	"props/marines/sm_astraeus.png"]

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


def recolor_red(img, color, hue=(26, 10), sat=(0.12, 0.12)):
	"""Troca o vermelho da armadura dos Blood Angels pela cor do capítulo em
	HSV: matiz da cor nova; saturação e brilho relativos às medianas do
	vermelho, para guardar sujeira, desgaste e sombreado. O ouro dos frisos
	(matiz amarelo) e o preto ficam; brilhos que estourariam desbotam para o
	branco em vez de virar uma chapa lisa. hue: (graus até onde vai o vermelho,
	transição); sat: (saturação mínima, transição): mais estreitos deixam de
	fora o cobre e a ferrugem (o Helbrute, tools/dow/legions.py)."""
	rgba = img.convert("RGBA")
	alpha = rgba.getchannel("A")
	hsv = np.asarray(rgba.convert("RGB").convert("HSV")).astype(np.float32) / 255.0
	h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
	dh = np.minimum(h, 1 - h) * 360  # distância ao vermelho, em graus
	m = np.clip((hue[0] - dh) / hue[1], 0, 1) * np.clip((s - sat[0]) / sat[1], 0, 1) * np.clip((v - 0.04) / 0.06, 0, 1)
	sel = m > 0.5
	ms, mv = float(np.median(s[sel])), float(np.median(v[sel]))
	tc = Image.new("RGB", (1, 1), tuple(color)).convert("HSV").getpixel((0, 0))
	th, ts, tv = (x / 255.0 for x in tc)
	if tv < 0.2:  # preto: cinza-azulado escuro com o sombreado do vermelho
		nv = np.clip(0.13 + (v - mv) * 0.45, 0.02, 0.6)
		ns = np.full_like(s, ts * 0.5)
	else:
		# O vermelho vai de 0,4x a 2x a mediana: os brilhos acima dela são
		# comprimidos e a cor-alvo limitada a 0,6 de brilho, senão as cores
		# claras (amarelo, cinza) viram creme ou branco sob a luz do jogo.
		x = v / max(mv, 1e-3)
		x = np.where(x > 1, 1 + 0.4 * (x - 1), x)
		nv = min(tv, 0.6) * x
		over = np.maximum(nv - 1, 0)
		nv = np.minimum(nv, 1)
		ns = np.clip(ts * s / max(ms, 1e-3), 0, 1) / (1 + 2.5 * over)
	out = np.stack([np.full_like(h, th), ns, nv], -1)
	new = np.asarray(Image.fromarray((out * 255).astype(np.uint8), "HSV").convert("RGB")).astype(np.float32)
	old = np.asarray(rgba.convert("RGB")).astype(np.float32)
	res = old * (1 - m[..., None]) + new * m[..., None]
	img2 = Image.fromarray(np.clip(res, 0, 255).astype(np.uint8), "RGB")
	img2.putalpha(alpha)
	return img2


def recolor(img, color, mask=blue_mask):
	"""Troca o azul pela cor do capítulo mantendo o sombreado (brilho relativo
	à mediana do azul da textura)."""
	rgba = img.convert("RGBA")
	arr = np.asarray(rgba).astype(np.float32) / 255.0
	a = arr[..., :3]
	m = mask(a)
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


# ------------------------------------------------------------ facções
# Actors dos Ultramarines com a textura azul (o lança-mísseis usa o tático;
# o Tecnomarine tem actor próprio, com a construção pela animação de promoção).
RECOLOR_MODELS = ["units/w40k/marines/tactical.xml", "units/tripo/marines/techmarine.xml", "units/w40k/marines/flamer.xml", "units/w40k/marines/assault.xml",
	"units/w40k/marines/dreadnought.xml", "vehicle/marines/land_speeder.xml", "vehicle/marines/land_raider.xml", "units/marines/bike.xml",
	"units/marines/bike_rider.xml", "units/marines/astraeus.xml",
	"units/marines/astraeus_turret.xml"]


# Capítulos com malha própria (modelos do usuário, tools/fps/rig/rig_infantry.py):
# nos actors listados a malha e a textura do Ultramarine viram as do capítulo
# (cores originais, sem recolorir) e as variantes voltam à forma biped/...,
# que tools/animation/retarget_actors.py ajusta à malha nova (todas as
# correções: tronco de frente, mãos na arma, pés no chão, braço fora do peito).
# Os capítulos sem modelo próprio usam a malha do Blood Angel com o vermelho
# recolorido na cor do capítulo (recolor_red; ouro e preto ficam); quando chegar
# o modelo de um deles, ele entra aqui com a malha dele.
BASE_MESH = "skeletal/marines/marines_marine_t"
CHAPTER_BASE = "skeletal/marines/sm_blood_angel_t"
_MESH_MODELS = ["units/w40k/marines/tactical.xml", "units/w40k/marines/flamer.xml", "units/marines/bike_rider.xml"]
CHAPTER_MESH = {
	"dark_angels": ("skeletal/marines/sm_dark_angel_t", _MESH_MODELS),
	"blood_angels": (CHAPTER_BASE, _MESH_MODELS),
}
for _ch in ("salamanders", "space_wolves", "imperial_fists", "black_templars"):
	CHAPTER_MESH[_ch] = (CHAPTER_BASE, _MESH_MODELS, recolor_red)


def mesh_texture(ch):
	"""(textura do actor, função que recolore ou None) da malha do capítulo."""
	spec = CHAPTER_MESH[ch]
	if len(spec) > 2:
		return chapter_texture(ch, spec[0] + ".png"), spec[2]
	return spec[0] + ".png", None


def own_mesh(ch, model, text):
	"""Texto do actor com a malha própria do capítulo (ou None)."""
	mesh, models = CHAPTER_MESH.get(ch, (None, ()))[:2]
	if model not in models:
		return None
	base = os.path.basename(BASE_MESH)
	text = text.replace('"%s.png"' % BASE_MESH, '"%s"' % mesh_texture(ch)[0]).replace(">%s.dae<" % BASE_MESH, ">%s.dae<" % mesh)
	return text.replace("biped/rt/%s/" % base, "biped/")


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


DOCTRINE = dict(salamanders=_salamanders, blood_angels=_blood_angels, dark_angels=_dark_angels, space_wolves=_space_wolves,
	imperial_fists=_imperial_fists, black_templars=_black_templars)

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
		DOCTRINE[ch](f)
		FACTIONS[civ] = f
		VOICES[civ] = dict(VOICES["marines"])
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
		if ch in CHAPTER_MESH:
			tex, mask = mesh_texture(ch)
			if mask is not None:
				dst = os.path.join(MOD, "art/textures/skins", tex)
				src = os.path.join(MOD, "art/textures/skins", CHAPTER_MESH[ch][0] + ".png")
				if not os.path.isfile(dst) or os.path.getmtime(dst) < os.path.getmtime(src) or os.path.getmtime(dst) < os.path.getmtime(__file__):
					os.makedirs(os.path.dirname(dst), exist_ok=True)
					mask(Image.open(src), c["color"]).convert("RGB").save(dst, optimize=True)
		for model in RECOLOR_MODELS:
			text = open(os.path.join(MOD, "art/actors", model), encoding="utf-8").read()
			# props que também têm a versão do capítulo (o piloto da moto)
			for m in RECOLOR_MODELS:
				text = text.replace('actor="%s"' % m, 'actor="%s"' % chapter_model(ch, m))
			own = own_mesh(ch, model, text)
			if own is not None:
				note = "malha do Blood Angel nas cores do capítulo" if mesh_texture(ch)[1] is not None else "malha própria do capítulo"
				text = re.sub(r"(<actor version)", "<!-- %s: %s (tools/dow/chapters.py CHAPTER_MESH). -->\n\\1" % (c["name"], note), own, 1)
				write("art/actors/" + chapter_model(ch, model), text)
				continue
			for rel in RECOLOR:
				text = text.replace('file="%s"' % rel, 'file="%s"' % chapter_texture(ch, rel))
			text = re.sub(r"(<actor version)", "<!-- %s: cores do capítulo (tools/dow/chapters.py). -->\n\\1" % c["name"], text, 1)
			write("art/actors/" + chapter_model(ch, model), text)
		if not c["emblem"]:
			_emblem(ch, c)
