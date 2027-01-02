"""Legiões dos Space Marines do Caos (subfacções selecionáveis).

Mesmo esquema dos capítulos (tools/dow/chapters.py): no seletor só aparece
"Caos"; escolhido, a ficha mostra a fileira de Legiões. A civ "chaos" é a
Legião Negra (armadura preta e dourada, como sempre foi) e as cinco daqui
são civs completas (chaos_<legião>), copiadas de FACTIONS["chaos"] com:
  - a armadura preta recolorida na cor da Legião (texturas dos fuzileiros,
    Berserkers, Possuídos, Obliteradores, Profanador e veículos; actors
    copiados em art/actors/units/legions/<legião>/ e vehicle/legions/<legião>/);
  - o emblema (40k_wars quando existe; o dos Word Bearers é o do Caos
    recolorido, gerado aqui);
  - nome, história, líder, bônus e ajustes da doutrina da Legião;
  - o deus patrono no Favor dos Deuses (tools/dow/mechanics.py, campo "god").

Lido por tools/dow/factions.py (derive), tools/dow/gen_dow.py (assets),
tools/dow/gen_ui.py (recolor_art) e tools/dow/mechanics.py (favor).
"""
import colorsys
import copy
import os
import re

import numpy as np
from PIL import Image

import helbrute as HB
import legion_units as UNITS

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
W40K = os.path.normpath(os.path.join(MOD, "..", "40k_wars"))

# Como o seletor e a tela de carregamento chamam a família e a subfacção.
FAMILY = "Caos"
LABEL = "LEGIÃO"
LEADER_LABEL = "Líder"
BASE = "chaos"
BASE_NAME = "Black Legion"
BASE_LEADER = "Abaddon, o Destruidor"

# Texturas com a armadura preta da Legião Negra (o Senhor, o Feiticeiro, os
# cultistas e os demônios ficam como estão; o Helbrute tem a chapa vermelha
# pintada por tools/dow/helbrute.py).
RECOLOR = ["skeletal/chaos/chaos_marine_t.png", "skeletal/chaos/chaos_berzerker_t.png", "skeletal/chaos/chaos_possessed_t.png",
	"skeletal/chaos/chaos_obliterator_t.png", "skeletal/chaos/chaos_defiler.png", "vehicle/chaos/chaos_rhino.png",
	"vehicle/chaos/chaos_predator.png"]

# legião: nome, cor da armadura (RGB), anel do emblema, emblema do 40k_wars (ou
# None: gerado), deus patrono (Favor dos Deuses), líder, história e dois bônus.
CHAPTERS = {
	"death_guard": dict(name="Death Guard", color=(120, 128, 78), ring=(150, 180, 60), emblem="death_guard.png", god="nurgle",
		primarch="Mortarion / Typhus",
		history="A Guarda da Morte, filhos de Mortarion e servos de Nurgle: guerra de atrito, corpos inchados de pestilência que não caem e armas biológicas.",
		bonuses=[("Resistência de Nurgle", "Fuzileiros, Possuídos e Obliteradores com 25% mais vida e regeneração, mas 10% mais lentos."),
			("Bolters de Praga", "Os bolters disparam projéteis empestados (dano de veneno). Nurgle abençoa primeiro, e mais cedo.")]),
	"world_eaters": dict(name="World Eaters", color=(150, 24, 24), ring=(220, 110, 30), emblem="world_eaters.png", god="khorne",
		primarch="Angron / Khârn",
		history="Os Devoradores de Mundos de Angron, consagrados a Khorne: Berserkers com os Pregos do Açougueiro no crânio, fúria imparável no corpo a corpo.",
		bonuses=[("Pregos do Açougueiro", "Berserkers no Nível 1, mais baratos e em esquadras de até oito."),
			("Sangue para o Deus do Sangue", "Corpo a corpo com 25% mais dano. Khorne abençoa primeiro, e mais cedo.")]),
	"thousand_sons": dict(name="Thousand Sons", color=(26, 74, 160), ring=(60, 170, 200), emblem="thousand_sons.png", god="tzeentch",
		primarch="Magnus, o Vermelho / Ahriman",
		history="Os Mil Filhos de Magnus, servos de Tzeentch: feiticeiros devastadores à frente de autômatos arcanos, os Rubric Marines, presos na própria armadura.",
		bonuses=[("Rubric Marines", "Os Fuzileiros do Caos disparam bolters inferno (dano de fogo), mas andam 10% mais devagar."),
			("Cabala de Feiticeiros", "Feiticeiro no Nível 1 e mais barato; Horrores mais baratos. Tzeentch abençoa primeiro, e mais cedo.")]),
	"emperors_children": dict(name="Emperor's Children", color=(140, 40, 130), ring=(200, 70, 200), emblem="emperors_children.png",
		god="slaanesh", primarch="Fulgrim / Lúcio, o Eterno",
		history="Os Filhos do Imperador de Fulgrim, escravos de Slaanesh: velocidade, armas sônicas e a busca obsessiva por sensações extremas.",
		bonuses=[("Excesso", "Infantaria 15% mais rápida."),
			("Armas Sônicas", "Os Havocs trocam o lança-mísseis pelo Blastmaster: ondas sônicas em área. Slaanesh abençoa primeiro, e mais cedo.")]),
	"word_bearers": dict(name="Word Bearers", color=(112, 22, 28), ring=(200, 160, 60), emblem=None, god=None, favor_rate=1.5,
		primarch="Lorgar / Erebus / Kor Phaeron",
		history="Os Portadores da Palavra de Lorgar, fanáticos do Caos Indiviso: invocam demônios, oferecem os corpos à possessão e espalham a corrupção dos cultos.",
		bonuses=[("Possessão", "Possuídos no Nível 1 e mais baratos; Devorador de Sangue mais barato."),
			("A Palavra de Lorgar", "Cultistas mais baratos, em bandos de até doze; o Favor dos Deuses cresce 50% mais rápido.")]),
}
ORDER = list(CHAPTERS)


def civ_of(legion):
	return "chaos_" + legion


# --------------------------------------------------------------- recolor
def dark_mask(a):
	"""Peso (0 a 1) da armadura preta: pouca saturação, escura, sem o fundo."""
	mx, mn = a.max(2), a.min(2)
	sat = (mx - mn) / (mx + 1e-6)
	return np.clip((0.42 - sat) / 0.15, 0, 1) * np.clip((0.62 - mx) / 0.15, 0, 1) * np.clip((mx - 0.03) / 0.04, 0, 1)


def recolor(img, color):
	"""Pinta a armadura preta na cor da Legião mantendo o sombreado (brilho
	relativo à mediana da armadura); o dourado e o vermelho ficam."""
	rgba = img.convert("RGBA")
	arr = np.asarray(rgba).astype(np.float32) / 255.0
	a = arr[..., :3]
	m = dark_mask(a)
	val = a.max(2)
	ref = float(np.median(val[m > 0.5])) if (m > 0.5).any() else 0.2
	target = np.array(color, dtype=np.float32) / 255.0 * 0.9
	k = np.clip(val / max(ref, 1e-3), 0, 1.8)
	new = np.clip(target[None, None, :] * k[..., None], 0, 1)
	arr[..., :3] = a * (1 - m[..., None]) + new * m[..., None]
	return Image.fromarray((arr * 255).astype(np.uint8), "RGBA")


def recolor_art(img, color):
	"""Arte do seletor (bandeira do Caos, vermelha): gira o matiz do vermelho
	para o da Legião, com a saturação dela."""
	arr = np.asarray(img.convert("RGB")).astype(np.float32) / 255.0
	mx, mn = arr.max(2), arr.min(2)
	sat = (mx - mn) / (mx + 1e-6)
	r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
	red = np.clip((r - np.maximum(g, b)) / (mx + 1e-6) * 2, 0, 1) * np.clip((sat - 0.15) / 0.2, 0, 1)
	th, ts, tv = colorsys.rgb_to_hsv(*(c / 255.0 for c in color))
	trgb = np.array(colorsys.hsv_to_rgb(th, ts, 1.0), dtype=np.float32)
	lum = arr @ np.array([0.3, 0.59, 0.11], dtype=np.float32)
	# Mesmo brilho, cor da Legião (escurece para as Legiões de cor escura).
	new = np.clip(trgb[None, None, :] * (lum / max(float(trgb @ np.array([0.3, 0.59, 0.11])), 0.2))[..., None] * min(1.0, tv * 1.6), 0, 1)
	out = arr * (1 - red[..., None]) + new * red[..., None]
	return Image.fromarray((out * 255).astype(np.uint8), "RGB")


# ------------------------------------------------------------ facções
# Actors da Legião Negra com a armadura preta.
RECOLOR_MODELS = ["units/w40k/chaos/chaos_marine.xml", "units/w40k/chaos/havoc.xml", "units/w40k/chaos/berserker.xml",
	"units/w40k/chaos/possessed.xml", "units/w40k/chaos/obliterator.xml", "units/w40k/chaos/defiler.xml",
	"vehicle/chaos/chaos_rhino.xml", "vehicle/chaos/chaos_predator.xml", HB.MODEL]


def chapter_model(lg, model):
	if model not in RECOLOR_MODELS:
		return model
	kind = "vehicle" if model.startswith("vehicle/") else "units"
	return "%s/legions/%s/%s" % (kind, lg, os.path.basename(model))


def legion_texture(lg, tex):
	return "legions/%s/%s" % (lg, os.path.basename(tex))


def _scale(d, k):
	return {a: int(round(v * k)) for a, v in d.items()}


def _cost(c, k):
	return tuple(int(round(v * k / 5.0)) * 5 for v in c)


def _melee(f, k):
	for u in f["units"].values():
		if u.get("melee"):
			u["melee"]["dmg"] = _scale(u["melee"]["dmg"], k)
			if u["melee"].get("splash"):
				r, d = u["melee"]["splash"]
				u["melee"]["splash"] = (r, _scale(d, k))


def _death_guard(f):
	for key in ("chaos_marine", "havoc", "possessed", "obliterator"):
		u = f["units"][key]
		u["hp"] = int(u["hp"] * 1.25)
		u["regen"] = max(u["regen"], 1.5)
		u["speed"] = round(u["speed"] * 0.9, 1)
	u = f["units"]["chaos_marine"]
	u["ranged"]["name"] = "Bolter de praga"
	u["ranged"]["dmg"] = dict(u["ranged"]["dmg"], Poison=10)
	f["squads"]["squad_marines"]["desc"] = ("Os filhos de Mortarion: inchados de pestilência, lentos e quase impossíveis de derrubar. "
		"Um leva o lança-pragas pesado.")


def _world_eaters(f):
	s = f["squads"]["squad_berserkers"]
	s.update(tier=1, members=[("berserker", 8)], cost=_cost(s["cost"], 0.8), reinforce=_cost(s["reinforce"], 0.8))
	_melee(f, 1.25)


def _thousand_sons(f):
	u = f["units"]["chaos_marine"]
	u["name"] = "Rubric Marine"
	u["ranged"]["name"] = "Bolter inferno"
	u["ranged"]["dmg"] = dict(u["ranged"]["dmg"], Fire=14)
	u["speed"] = round(u["speed"] * 0.9, 1)
	f["heroes"]["sorcerer"].update(tier=1, cost=_cost(f["heroes"]["sorcerer"]["cost"], 0.75))
	s = f["squads"]["squad_horrors"]
	s.update(cost=_cost(s["cost"], 0.75), reinforce=_cost(s["reinforce"], 0.75))
	f["squads"]["squad_marines"].update(name="Rubric Marines",
		desc="Autômatos arcanos: só pó dentro da armadura selada, disparando bolters inferno. O Havoc leva o lança-mísseis.")


def _emperors_children(f):
	for u in f["units"].values():
		if u["kind"] == "infantry":
			u["speed"] = round(u["speed"] * 1.15, 1)
	u = f["units"]["havoc"]
	u["name"] = "Noise Marine"
	u["ranged"].update(name="Blastmaster", ammo="pulse_heavy", snd="rail", splash=(6, {"Crush": 20}), vs=("Structure", 1.5),
		dmg={"Crush": 55, "Pierce": 20})
	f["squads"]["squad_marines"]["desc"] = "Traidores de dez mil anos; o Noise Marine leva o Blastmaster sônico."


def _word_bearers(f):
	s = f["squads"]["squad_possessed"]
	s.update(tier=1, cost=_cost(s["cost"], 0.8), reinforce=_cost(s["reinforce"], 0.8))
	s = f["squads"]["squad_cultists"]
	s.update(members=[("cultist", 12)], cost=_cost(s["cost"], 0.8), reinforce=_cost(s["reinforce"], 0.8),
		desc="Fanáticos da Palavra de Lorgar com fuzis laser roubados. Cresce até doze.")
	r = f["relic"]["bloodthirster"]
	r["cost"] = _cost(r["cost"], 0.8)


DOCTRINE = dict(death_guard=_death_guard, world_eaters=_world_eaters, thousand_sons=_thousand_sons,
	emperors_children=_emperors_children, word_bearers=_word_bearers)

EMBLEMS = "art/textures/ui/dow/legion_emblems"
# Esquadras que ficam só na Legião Negra (a civ "chaos").
BASE_ONLY_SQUADS = ["squad_terminators"]


def derive(FACTIONS, VOICES, ORDER):
	"""FACTIONS["chaos_<legião>"] a partir da Legião Negra; entram no ORDER logo depois dela."""
	base = FACTIONS[BASE]
	base.setdefault("chapter", "black_legion")
	base.setdefault("primarch", BASE_LEADER)
	at = ORDER.index(BASE) + 1
	for i, (lg, c) in enumerate(CHAPTERS.items()):
		f = copy.deepcopy(base)
		civ = civ_of(lg)
		emblem = c["emblem"] or os.path.join(MOD, EMBLEMS, lg + ".png")
		f.update(name=c["name"], emblem=emblem, history=c["history"],
			bonuses=[(n, d) for n, d in c["bonuses"]], ai=[c["name"]], parent=BASE, chapter=lg,
			primarch=c["primarch"], color=c["color"], god=c["god"], favor_rate=c.get("favor_rate", 1.0))
		# Os Exterminadores do Caos são só da Legião Negra (pedido do usuário).
		for key in BASE_ONLY_SQUADS:
			for m, _ in f["squads"].pop(key)["members"]:
				f["units"].pop(m, None)
		for u in f["units"].values():
			u["model"] = chapter_model(lg, u["model"])
		# Unidades próprias (modelos do lote de 2026-12-22, tools/dow/legion_units.py).
		UNITS.apply(lg, f)
		DOCTRINE[lg](f)
		FACTIONS[civ] = f
		VOICES[civ] = dict(VOICES[BASE], **UNITS.VOICES.get(lg, {}))
		ORDER.insert(at + i, civ)


# ------------------------------------------------------------- arquivos
def _emblem(lg, c):
	"""Medalhão da Legião sem emblema no 40k_wars: o do Caos na cor dela, com
	o anel do emblema."""
	img = Image.open(os.path.join(W40K, "art/textures/ui/wh40k/emblems/chaos.png")).convert("RGBA")
	alpha = img.getchannel("A")
	arr = np.asarray(recolor_art(img, c["color"])).astype(np.float32)
	h, w = arr.shape[:2]
	yy, xx = np.mgrid[0:h, 0:w]
	r = np.hypot(xx - w / 2 + 0.5, yy - h / 2 + 0.5) / (w / 2)
	ring = np.clip((r - 0.9) / 0.02, 0, 1) * (np.asarray(alpha) > 0)
	src = np.asarray(img).astype(np.float32)[..., :3] / 255.0
	shade = src.max(2) / max(float(np.percentile(src.max(2)[ring > 0.5], 70)), 1e-3)
	col = np.clip(np.array(c["ring"], dtype=np.float32)[None, None, :] * shade[..., None], 0, 255)
	arr = arr * (1 - ring[..., None]) + col * ring[..., None]
	out = Image.fromarray(arr.astype(np.uint8), "RGB").convert("RGBA")
	out.putalpha(alpha)
	path = os.path.join(MOD, EMBLEMS, lg + ".png")
	os.makedirs(os.path.dirname(path), exist_ok=True)
	out.save(path)


def assets(write):
	"""Texturas recoloridas, actors das Legiões e os emblemas gerados.
	write(rel, texto): o gravador do gen_dow (para os actors)."""
	HB.assets(write)
	for lg, c in CHAPTERS.items():
		for rel in RECOLOR:
			dst = os.path.join(MOD, "art/textures/skins", legion_texture(lg, rel))
			src = os.path.join(MOD, "art/textures/skins", rel)
			if not os.path.isfile(dst) or os.path.getmtime(dst) < os.path.getmtime(src) or os.path.getmtime(dst) < os.path.getmtime(__file__):
				os.makedirs(os.path.dirname(dst), exist_ok=True)
				recolor(Image.open(src), c["color"]).convert("RGB").save(dst, optimize=True)
		for model in RECOLOR_MODELS:
			text = open(os.path.join(MOD, "art/actors", model), encoding="utf-8").read()
			for rel in RECOLOR:
				text = text.replace('file="%s"' % rel, 'file="%s"' % legion_texture(lg, rel))
			text = text.replace('file="%s"' % HB.BLACK, 'file="%s"' % HB.texture(lg))
			text = re.sub(r"(<actor version)", "<!-- %s: cores da Legião (tools/dow/legions.py). -->\n\\1" % c["name"], text, 1)
			write("art/actors/" + chapter_model(lg, model), text)
		if not c["emblem"]:
			_emblem(lg, c)
	UNITS.assets(write)
