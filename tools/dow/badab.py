"""Badab: a facção do Tirano (civ "badab"), separada dos capítulos.

Aparece sozinha no seletor (grupo Caos: os renegados). Por baixo usa as
tabelas dos Space Marines (parent "marines": prédios, torres, mecânicas da
família, tecnologias), com:
  - os Astral Claws de Lufgt Huron em aço e dourado (texturas azuis dos
    fuzileiros e veículos recoloridas, como os capítulos);
  - a Guarda Secessionista de Badab (Guarda de Cádia e Ogryns da Guarda
    Imperial com uniforme próprio: placas de aço e farda azul-noite);
  - A Queda (Nível 3): os Astral Claws viram Red Corsairs. Não troca as
    entidades (os esquadrões guardam os membros no líder): um modificador
    de jogador troca o actor de cada tipo de Astartes (VisualActor/Actor) e
    dá o dano dos renegados (simulation/components/FactionMechanics.js, "Fall");
  - o Favor do Caos Indiviso, que só começa depois da Queda e enche com os
    abates e com os rituais: cada Fortaleza, Relé Orbital e Artefato Sagrado
    de Badab faz um ritual contínuo (vórtice do Caos sobre o prédio) que soma
    pontos de favor; cada limiar dá, para sempre, a bênção do próximo deus.

Lido por tools/dow/factions.py (derive), tools/dow/gen_dow.py (assets) e
tools/dow/mechanics.py (faction_data).
"""
import copy
import os
import re

import numpy as np
from PIL import Image, ImageFilter

import chapters as CH
import legions as LG

MOD = CH.MOD
CIV = "badab"
NAME = "Badab"
LEADER = "Lufgt Huron, o Tirano de Badab"
COLOR = (132, 140, 156)      # aço dos Astral Claws
RING = (226, 182, 40)        # dourado do emblema
CORSAIR = (128, 18, 22)      # vermelho dos Red Corsairs
PHASE = "phase_city"         # A Queda: Nível 3

HISTORY = ("Os Astral Claws de Lufgt Huron, o Tirano de Badab: guardiões da Fenda de Maelstrom que se recusaram a pagar "
	"o dízimo genético e romperam com Terra, à frente da Guarda Secessionista do setor. Derrotados na Guerra de Badab, "
	"fogem para o Maelstrom e renascem como os Red Corsairs, piratas a serviço do Caos Indiviso.")
BONUSES = [
	("A Legião do Tirano", "A Capela-Quartel treina a Guarda Secessionista de Badab: pelotões baratos de até dez guardas, com lança-granadas, e os Ogryns no Nível 2."),
	("Dízimo Retido", "Sem pagar o dízimo a Terra, as esquadras táticas e de assalto custam 15% menos."),
	("A Queda: Red Corsairs", "No Nível 3 os Astral Claws viram Red Corsairs (+15% de dano) e Huron vira Huron Blackheart. "
		"Começa o Favor do Caos Indiviso: abates e os rituais da Fortaleza, do Relé Orbital e do Artefato Sagrado dão pontos, e cada limiar traz a bênção de um deus."),
]

# ------------------------------------------------------------------ arte
SKINS = "art/textures/skins"
# Guarda Secessionista: placas e tecido.
GUARD_COLORS = ((150, 158, 174), (40, 46, 68))
GUARD_RECOLOR = ["skeletal/imperial/imperial_cadian_m.png", "skeletal/imperial/imperial_cadian_f.png",
	"skeletal/imperial/imperial_ogryn.png"]
GUARD_MODELS = ["units/w40k/imperial/cadian.xml", "units/w40k/imperial/ogryn.xml"]
BADAB_GUARD = ("cadian", "cadian_gl", "ogryn")

# Red Corsairs: unidade -> actor de origem (recolorido em vermelho).
FALL = {
	"tactical": "units/w40k/chaos/chaos_marine.xml",
	"tactical_missile": "units/w40k/chaos/havoc.xml",
	"tactical_flamer": "units/w40k/marines/flamer.xml",
	"assault": "units/w40k/marines/assault.xml",
	"techmarine": "units/tripo/marines/techmarine.xml",
	"terminator": "units/w40k/chaos/chaos_terminator.xml",
	"captain": "units/w40k/chaos/lord.xml",
	"dreadnought": "units/w40k/chaos/helbrute.xml",
	"predator": "vehicle/chaos/chaos_predator.xml",
	"land_speeder": "vehicle/marines/land_speeder.xml",
	"land_raider": "vehicle/marines/land_raider.xml",
}
# Texturas dos Red Corsairs: as azuis dos Space Marines (chapters.recolor) e as
# pretas do Caos (legions.recolor) viram vermelho.
CORSAIR_BLUE = ["skeletal/marines/marines_marine_t.png", "vehicle/marines/land_speeder.png", "vehicle/marines/land_raider.png"]
CORSAIR_DARK = ["skeletal/chaos/chaos_marine_t.png", "skeletal/chaos/chaos_terminator_t.png", "skeletal/chaos/chaos_lord_t.png",
	"vehicle/chaos/chaos_predator.png"]
# Prédios que fazem os rituais do Caos depois da Queda (classes dos templates).
RITUAL_CLASSES = ["DowHq", "DowArsenal", "DowFortress"]


def fall_class(key):
	return "BadabFall_" + key


def astral_model(model):
	"""Actor dos Astral Claws (ou da Guarda Secessionista) no lugar do original."""
	if model not in CH.RECOLOR_MODELS and model not in GUARD_MODELS:
		return model
	kind = "vehicle" if model.startswith("vehicle/") else "units"
	return "%s/badab/%s" % (kind, os.path.basename(model))


def corsair_model(model):
	kind = "vehicle" if model.startswith("vehicle/") else "units"
	return "%s/badab/corsairs/%s" % (kind, os.path.basename(model))


def _smooth(x, a, b):
	return np.clip((x - a) / (b - a), 0, 1)


def _blur(m, r):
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


recolor_art = CH.recolor_art


# ------------------------------------------------------------ facção
def _cost(c, k):
	return tuple(int(round(v * k / 5.0)) * 5 for v in c)


def _squad(name, desc, members, start, cost, reinforce, tier=1, profile="assault"):
	"""O mesmo dicionário de factions.S (sem importar factions, que importa este módulo)."""
	return dict(name=name, desc=desc, members=members, start=start, cost=cost, reinforce=reinforce, at="barracks", tier=tier,
		time=25, profile=profile, leader=members[0][0], hq_only=False, spacing=None)


def derive(FACTIONS, VOICES, ORDER):
	"""FACTIONS["badab"] a partir dos Space Marines e da Guarda Imperial; entra no ORDER depois do Caos."""
	f = copy.deepcopy(FACTIONS["marines"])
	f.pop("chapter", None)
	f.update(name=NAME, group="Caos", emblem=os.path.join(MOD, CH.EMBLEMS, CIV + ".png"), history=HISTORY,
		bonuses=list(BONUSES), ai=["Astral Claws", "Red Corsairs", "Tirano de Badab"], parent="marines",
		primarch=LEADER, color=COLOR, standalone=True, art_parent="marines")
	for key, u in f["units"].items():
		u["model"] = astral_model(u["model"])
		if key in FALL:
			u["classes"] = ((u.get("classes") or "") + " " + fall_class(key)).strip()
	for key in ("squad_tactical", "squad_assault"):
		s = f["squads"][key]
		s["cost"] = _cost(s["cost"], 0.85)
	f["units"]["captain"].update(name=LEADER,
		desc="Herói: o Tirano de Badab, Mestre dos Astral Claws. Inspira os esquadrões por perto. No Nível 3 vira Huron Blackheart, senhor dos Red Corsairs.")
	f["squads"]["squad_tactical"]["desc"] += " No Nível 3 viram Red Corsairs."
	# A Legião do Tirano: a Guarda Imperial que seguiu Huron.
	imperial = FACTIONS["imperial"]
	names = dict(cadian="Guarda Secessionista", cadian_gl="Secessionista com Lança-granadas", ogryn="Ogryn do Tirano")
	for key in BADAB_GUARD:
		u = copy.deepcopy(imperial["units"][key])
		u["name"] = names[key]
		u["model"] = astral_model(u["model"])
		f["units"][key] = u
	f["units"]["cadian"]["desc"] = "Guarda do Setor de Badab que jurou lealdade ao Tirano: fuzil laser e baioneta."
	f["squads"]["squad_secessionists"] = _squad("Guarda Secessionista de Badab",
		"A Legião do Tirano: guardas dos mundos de Badab que seguiram Huron. Baratos, crescem até dez; o lança-granadas é a arma especial.",
		[("cadian", 8), ("cadian_gl", 2)], 5, (170, 0), (20, 0))
	f["squads"]["squad_tyrant_ogryns"] = _squad("Ogryns do Tirano", "Ab-humanos enormes a serviço de Badab: armas ripper e coronhadas que derrubam.",
		[("ogryn", 4)], 2, (300, 80), (110, 25), tier=2, profile="defense")
	f["names"] = dict(f["names"], hq="Fortaleza do Tirano", fortress="Santuário do Maelstrom")
	FACTIONS[CIV] = f
	VOICES[CIV] = dict(VOICES["marines"])
	VOICES[CIV].update({k: VOICES["imperial"].get(k, VOICES["imperial"]["_"]) for k in BADAB_GUARD})
	ORDER.insert(ORDER.index("chaos") + 1 + sum(1 for c in ORDER if c.startswith("chaos_")), CIV)


# --------------------------------------------------------- mecânicas
def _dmg(kind, mult):
	return [{"value": "Attack/%s/Damage/%s" % (kind, t), "multiply": mult} for t in ("Hack", "Pierce", "Crush", "Fire")]


def faction_data(chaos_favor):
	"""simulation/data/factions/badab.json: a Queda, o Favor do Caos Indiviso
	(as bênçãos do Caos, só depois da Queda) e os rituais."""
	groups = [{"affects": [fall_class(k)], "modifications": [{"value": "VisualActor/Actor", "replace": corsair_model(m)}]}
		for k, m in FALL.items()]
	groups.append({"affects": [fall_class(k) for k in FALL],
		"modifications": _dmg("Melee", 1.15) + _dmg("Ranged", 1.15)})
	favor = copy.deepcopy(chaos_favor)
	favor.update(RequiresTech=PHASE, ValuePerPoint=30, Threshold=45, Growth=0.8)
	for b in favor["Blessings"]:
		b["Message"] = "Caos Indiviso: " + b["Message"]
	return {
		"Name": NAME,
		"Fall": {
			"Tech": PHASE,
			"Groups": groups,
			"Message": "A Queda de Badab! Os Astral Claws renegam o Imperador e renascem como Red Corsairs; Huron agora é Huron Blackheart. Os rituais do Caos Indiviso começam."
		},
		"Favor": favor,
		"Rituals": {
			"Classes": RITUAL_CLASSES,
			"PointsPerBuilding": 0.5,
			"Effect": "special/dow/summon_fx_chaos"
		}
	}


# ------------------------------------------------------------- arquivos
def _texture(src_rel, dst_rel, fn):
	dst = os.path.join(MOD, SKINS, dst_rel)
	src = os.path.join(MOD, SKINS, src_rel)
	if not os.path.isfile(dst) or os.path.getmtime(dst) < os.path.getmtime(src) or os.path.getmtime(dst) < os.path.getmtime(__file__):
		os.makedirs(os.path.dirname(dst), exist_ok=True)
		fn(Image.open(src)).save(dst, optimize=True)


def _actor(write, model, out, swaps, note, props=None):
	text = open(os.path.join(MOD, "art/actors", model), encoding="utf-8").read()
	for m in props or ():
		text = text.replace('actor="%s"' % m, 'actor="%s"' % props[m])
	for src, dst in swaps.items():
		text = text.replace('file="%s"' % src, 'file="%s"' % dst)
	text = re.sub(r"(<actor version)", "<!-- Badab: %s (tools/dow/badab.py). -->\n\\1" % note, text, 1)
	write("art/actors/" + out, text)


def assets(write):
	"""Texturas, actors (Astral Claws, Guarda Secessionista, Red Corsairs) e o emblema."""
	astral = {rel: "badab/" + os.path.basename(rel) for rel in CH.RECOLOR + GUARD_RECOLOR}
	for rel in CH.RECOLOR:
		_texture(rel, astral[rel], lambda im: CH.recolor(im, COLOR).convert("RGB"))
	for rel in GUARD_RECOLOR:
		_texture(rel, astral[rel], lambda im: recolor_guard(im, *GUARD_COLORS))
	for model in CH.RECOLOR_MODELS + GUARD_MODELS:
		_actor(write, model, astral_model(model), astral, "Astral Claws e Guarda Secessionista",
			{m: astral_model(m) for m in CH.RECOLOR_MODELS})
	corsair = {rel: "badab/corsairs/" + os.path.basename(rel) for rel in CORSAIR_BLUE + CORSAIR_DARK}
	for rel in CORSAIR_BLUE:
		_texture(rel, corsair[rel], lambda im: CH.recolor(im, CORSAIR).convert("RGB"))
	for rel in CORSAIR_DARK:
		_texture(rel, corsair[rel], lambda im: LG.recolor(im, CORSAIR).convert("RGB"))
	corsair[LG.HB.BLACK] = "badab/corsairs/%s.png" % LG.HB.NAME
	LG.HB.paint(corsair[LG.HB.BLACK], CORSAIR)
	for model in sorted(set(FALL.values())):
		_actor(write, model, corsair_model(model), corsair, "Red Corsairs, depois da Queda (Nível 3)")
	CH._emblem(CIV, dict(color=COLOR, ring=RING))
