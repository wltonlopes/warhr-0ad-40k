"""Vraks: a facção do Arqui-Diácono Xaphan (civ "vraks").

Aparece sozinha no seletor (grupo Caos). Por baixo usa as tabelas da Guarda
Imperial (parent "imperial": prédios, contêineres STC, Valkyrie, tecnologias),
com:
  - a Milícia Renegada de Vraks: Guarda de Cádia, Kasrkin e Ogryns com farda
    cáqui suja e placas vermelho-ferrugem (como nos retratos da campanha,
    art/textures/ui/wh40k/portraits/vraks); sem os Krieg, que vieram sitiar Vraks;
  - os Discípulos de Xaphan: cultistas baratos que saem do QG;
  - a Cidadela de Vraks (doutrina, desde o começo): estruturas com +20% de
    vida e os blindados do mundo-arsenal 15% mais baratos;
  - A Profanação (Nível 3): a milícia vira traidora (modelo da Milícia
    Caótica, +15% de dano; o mesmo "Fall" de Badab em FactionMechanics.js),
    chegam os Red Corsairs de Huron, os Berserkers e Zhufor de Khorne, e
    An'ggrath, o Desatado, rasga a Disformidade sobre a cidadela;
  - o Favor de Khorne: só depois da Profanação; abates enchem, Khorne abençoa
    primeiro e mais cedo, depois os outros deuses.

Lido por tools/dow/factions.py (derive), tools/dow/gen_dow.py (assets) e
tools/dow/mechanics.py (faction_data).
"""
import colorsys
import copy
import os
import re

import numpy as np
from PIL import Image

import badab as BADAB
import chapters as CH

MOD = CH.MOD
CIV = "vraks"
NAME = "Vraks"
LEADER = "Arqui-Diácono Xaphan"
COLOR = (122, 36, 28)         # vermelho-ferrugem das placas
PHASE = "phase_city"          # A Profanação: Nível 3
PORTRAITS = "vraks/"
# Bandeira do seletor: Xaphan prega à multidão (cinemática da campanha).
BANNER = ("art/textures/ui/campaigns/wh40k/cinematic/vraks/01.png", (760, 0, 1960, 627))          # retratos pintados (40k_wars/art/textures/ui/wh40k/portraits/vraks)

HISTORY = ("O mundo-arsenal de Vraks Prime: a cidadela, as fortificações e os depósitos de armas de um setor inteiro. "
	"O Arqui-Diácono Xaphan prega a heresia, a Milícia e os Discípulos se levantam contra Terra e a Guarda é chamada "
	"para um cerco de dezessete anos. Quando as defesas cedem, os Red Corsairs e os servos de Khorne chegam, e os "
	"sacrifícios de Xaphan abrem a Disformidade sobre Vraks.")
BONUSES = [
	("A Cidadela de Vraks", "Bastiões e depósitos de um mundo-arsenal: as estruturas têm +20% de vida e os blindados custam 15% menos."),
	("Os Discípulos de Xaphan", "O QG prega a heresia: bandos de cultistas baratos ao lado da Milícia Renegada, que cresce até dez."),
	("A Profanação", "No Nível 3 a Milícia vira traidora (+15% de dano), chegam os Red Corsairs, os Berserkers e Zhufor de Khorne, "
		"e An'ggrath, o Desatado, pode ser invocado. Começa o Favor de Khorne: os abates trazem as bênçãos, Khorne primeiro."),
]

# ------------------------------------------------------------------ arte
SKINS = "art/textures/skins"
# Milícia Renegada: placas vermelho-ferrugem, farda cáqui-lama.
MILITIA_COLORS = ((118, 36, 28), (76, 66, 48))
RECOLOR = ["skeletal/imperial/imperial_cadian_m.png", "skeletal/imperial/imperial_cadian_f.png",
	"skeletal/imperial/imperial_kasrkin_t.png", "skeletal/imperial/imperial_ogryn.png"]
MODELS = ["units/w40k/imperial/cadian.xml", "units/w40k/imperial/kasrkin.xml", "units/w40k/imperial/ogryn.xml"]
# A Profanação: unidade -> actor de origem (a Milícia Caótica, nas cores de Vraks).
FALL = {
	"cadian": "units/w40k/chaos/militia.xml",
	"cadian_gl": "units/w40k/chaos/militia.xml",
}
# Arqui-Diácono Xaphan: modelo próprio. A malha do Comissário com a túnica
# carmim e a estola de pergaminho (xaphan_texture), a mitra com o halo de
# espinhos e o cajado-relicário (tools/models/vraks_xaphan.py), e as
# animações de psíquico (as do Feiticeiro do Caos).
XAPHAN = "units/vraks/xaphan.xml"
XAPHAN_SRC = "skeletal/imperial/imperial_commissar.png"
XAPHAN_TEX = "vraks/xaphan.png"
XAPHAN_ACTOR = """<?xml version="1.0" encoding="utf-8"?>
<!-- Vraks: o Arqui-Diácono Xaphan (tools/dow/vraks.py). Malha e animações do
     Comissário, túnica carmim (textura de xaphan_texture), mitra com o halo de
     espinhos e cajado-relicário (tools/models/vraks_xaphan.py). -->
<actor version="1">
	<castshadow/>
	<group>
		<variant file="biped/rt/imperial_commissar/psyker/relax.xml">
			<mesh>skeletal/imperial/imperial_commissar.dae</mesh>
			<props>
				<prop actor="props/units/vraks/vraks_xaphan_mitre.xml" attachpoint="helmet"/>
				<prop actor="props/units/vraks/vraks_xaphan_staff.xml" attachpoint="weapon_R"/>
			</props>
			<textures>
				<texture file="%s" name="baseTex"/>
			</textures>
		</variant>
	</group>
	<group>
		<variant frequency="1" name="Idle"/>
		<variant file="biped/rt/imperial_commissar/psyker/ready.xml" name="ready"/>
		<variant file="biped/rt/imperial_commissar/attack_capture.xml"/>
		<variant file="biped/rt/imperial_commissar/build.xml"/>
		<variant file="biped/rt/imperial_commissar/death_infantry.xml"/>
		<variant file="biped/rt/imperial_commissar/jump_infantry.xml"/>
	</group>
	<material>player_trans.xml</material>
</actor>
""" % XAPHAN_TEX
# Sem os Krieg (vieram sitiar Vraks) nem o Cavaleiro Imperial (no lugar dele, An'ggrath).
DROP_UNITS = ("krieg", "krieg_flamer", "krieg_rider", "knight", "inquisitor")
DROP_SQUADS = ("squad_krieg", "squad_krieg_riders")


def fall_class(key):
	return "VraksFall_" + key


def vraks_model(model):
	"""Actor da Milícia Renegada no lugar do original da Guarda."""
	if model not in MODELS:
		return model
	return "units/vraks/" + os.path.basename(model)


def fallen_model(model):
	"""O actor dos traidores: a Milícia Caótica como está (farda vinho e placas sujas)."""
	return model


# ------------------------------------------------------------ facção
def _cost(c, k):
	return tuple(int(round(v * k / 5.0)) * 5 for v in c)


def derive(FACTIONS, VOICES, ORDER):
	"""FACTIONS["vraks"] a partir da Guarda Imperial e do Caos; entra no ORDER depois de Badab."""
	f = copy.deepcopy(FACTIONS["imperial"])
	chaos = FACTIONS["chaos"]
	f.update(name=NAME, group="Caos", emblem=os.path.join(MOD, "art/textures/ui/wh40k/emblems/vraks.png"), history=HISTORY,
		bonuses=list(BONUSES), ai=["Milícia de Vraks", "Discípulos de Xaphan", "Renegados de Vraks"], parent="imperial",
		primarch=LEADER, color=COLOR, standalone=True, art_parent="imperial", banner=BANNER)
	for key in DROP_UNITS:
		f["units"].pop(key, None)
	for key in DROP_SQUADS:
		f["squads"].pop(key, None)
	f.pop("relic", None)
	u = f["units"]
	for key, unit in u.items():
		unit["model"] = vraks_model(unit["model"])
		if key in FALL:
			unit["classes"] = ((unit.get("classes") or "") + " " + fall_class(key)).strip()
	P = PORTRAITS
	u["engineer"].update(name="Tecnossacerdote Renegado", portrait=P + "r1c3.png",
		desc="Servo do Mechanicus Sombrio: ergue as obras de Vraks a partir dos contêineres dos depósitos e repara os veículos.")
	u["cadian"].update(name="Miliciano de Vraks", portrait=P + "r0c0.png",
		desc="Soldado da Milícia de Vraks que seguiu Xaphan: fuzil laser e baioneta. No Nível 3 vira traidor.")
	u["cadian_gl"].update(name="Miliciano com Lança-granadas", portrait=P + "r0c2.png")
	u["kasrkin"].update(name="Guarda da Cidadela", portrait=P + "r1c2.png",
		desc="A guarnição de elite da cidadela de Vraks: carapaça completa e fuzil infernal.")
	u["ogryn"].update(name="Ogryn Renegado")
	u["commissar"].update(name="Pregador de Xaphan", portrait=P + "r1c0.png",
		desc="Herói: prega a heresia do Arqui-Diácono e mantém os pelotões em pé à sua volta.")
	u["lord_general"].update(name=LEADER, portrait=P + "r2c0.png", model=XAPHAN,
		desc="Herói de comando: o profeta da heresia de Vraks inspira os pelotões em volta. Com o Operador Vox (pesquisa Sistemas Vox) chama uma Valkyrie que solta um esquadrão de paraquedas onde ele mandar.")
	# Os Discípulos de Xaphan e os renegados que chegam no Nível 3.
	for key in ("cultist", "chaos_marine", "havoc", "berserker", "lord", "bloodthirster"):
		u[key] = copy.deepcopy(chaos["units"][key])
	u["cultist"].update(name="Discípulo de Xaphan", portrait=P + "r2c1.png",
		desc="Fanático da heresia do Arqui-Diácono: fuzil laser roubado e faca de sacrifício.")
	u["chaos_marine"].update(name="Red Corsair", portrait=P + "r2c3.png", model=BADAB.corsair_model("units/w40k/chaos/chaos_marine.xml"))
	u["havoc"].update(name="Red Corsair com Lança-mísseis", model=BADAB.corsair_model("units/w40k/chaos/havoc.xml"))
	u["berserker"]["name"] = "Berserker de Zhufor"
	u["lord"].update(name="Zhufor, o Carniceiro",
		desc="Herói: o Senhor dos Berserkers de Khorne que veio colher crânios em Vraks. Corre atirando com a pistola bolt e chega no machado demoníaco.")
	u["bloodthirster"].update(name="An'ggrath, o Desatado",
		desc="O Devorador de Sangue que os sacrifícios de Xaphan chamaram: a unidade suprema de Vraks.")
	sq = f["squads"]
	sq["squad_guardsmen"].update(name="Milícia Renegada de Vraks",
		desc="Milicianos de Vraks com fuzil laser. Cresce até dez; o lança-granadas é a arma especial. No Nível 3 viram traidores (+15% de dano).")
	sq["squad_kasrkin"].update(name="Guarda da Cidadela", desc="A guarnição de elite de Vraks: carapaça completa e fuzis infernais. Cresce até oito.")
	sq["squad_ogryn"].update(name="Ogryns Renegados", desc="Ab-humanos enormes que seguiram a heresia: armas ripper e coronhadas que derrubam.")
	sq["squad_disciples"] = dict(copy.deepcopy(chaos["squads"]["squad_cultists"]), name="Discípulos de Xaphan",
		desc="Fanáticos baratos com fuzis laser roubados, armados nas capelas do Arqui-Diácono. Cresce até dez.")
	sq["squad_corsairs"] = dict(copy.deepcopy(chaos["squads"]["squad_marines"]), name="Red Corsairs de Huron", tier=3,
		desc="Nível 3: os renegados de Huron Blackheart desembarcam para reforçar Vraks; o Havoc leva o lança-mísseis.")
	sq["squad_zhufor"] = dict(copy.deepcopy(chaos["squads"]["squad_berserkers"]), name="Berserkers de Zhufor", tier=3,
		desc="Nível 3: os Berserkers de Khorne de Zhufor. Sangue para o Deus do Sangue!")
	f["heroes"].pop("inquisitor", None)
	f["heroes"]["lord"] = dict(cost=(300, 60), at="barracks", tier=3)
	f["relic"] = dict(bloodthirster=dict(chaos["relic"]["bloodthirster"], at="arsenal"))
	f["names"] = dict(f["names"], hq="Catedral de Xaphan", barracks="Quartel da Milícia", arsenal="Arsenal da Cidadela")
	f["tooltips"] = dict(f["tooltips"],
		hq="Catedral de Xaphan: o centro da heresia. Treina o Tecnossacerdote Renegado e os Discípulos de Xaphan e pesquisa os Níveis 2 e 3. Gera 2 de Requisição por segundo.",
		barracks="Quartel da Milícia: treina a Milícia Renegada, os Discípulos, os Ogryns, o Pregador de Xaphan e, no Nível 3, os Red Corsairs, os Berserkers e Zhufor.",
		stable="Comando Mecanizado: os blindados leves dos depósitos de Vraks: Sentinela, Chimera e Valkyrie. Poder (Nível 2): Ataque de Precisão da Valkyrie.",
		arsenal="Arsenal da Cidadela (Nível 2): os depósitos do mundo-arsenal; treina o Leman Russ e a Armadura Pesada. Exigido pelo Nível 3; nele os sacrifícios invocam An'ggrath, o Desatado. Libera o Bombardeio Orbital, a Patrulha de Thunderbolts e o Bombardeio do Marauder.")
	FACTIONS[CIV] = f
	voices = dict(VOICES["imperial"])
	for key in ("cultist", "chaos_marine", "havoc", "berserker", "lord", "bloodthirster"):
		voices[key] = VOICES["chaos"].get(key, VOICES["chaos"]["_"])
	VOICES[CIV] = voices
	ORDER.insert(ORDER.index(BADAB.CIV) + 1, CIV)


# --------------------------------------------------------- mecânicas
def _dmg(kind, mult):
	return [{"value": "Attack/%s/Damage/%s" % (kind, t), "multiply": mult} for t in ("Hack", "Pierce", "Crush", "Fire")]


def faction_data(chaos_favor):
	"""simulation/data/factions/vraks.json: a Cidadela (doutrina), a Profanação
	e o Favor de Khorne (só depois da Profanação; Khorne primeiro)."""
	groups = [{"affects": [fall_class(k)], "modifications": [{"value": "VisualActor/Actor", "replace": fallen_model(m)}]}
		for k, m in FALL.items()]
	groups.append({"affects": [fall_class(k) for k in FALL], "modifications": _dmg("Melee", 1.15) + _dmg("Ranged", 1.15)})
	favor = copy.deepcopy(chaos_favor)
	blessings = favor["Blessings"]
	favor["Blessings"] = [b for b in blessings if b.get("God") == "khorne"] + [b for b in blessings if b.get("God") != "khorne"]
	favor.update(RequiresTech=PHASE, ValuePerPoint=25, Threshold=35, Growth=1.0)
	return {
		"Name": NAME,
		"Doctrine": [
			{"affects": ["Structure"], "modifications": [{"value": "Health/Max", "multiply": 1.2}]},
			{"affects": ["Vehicle"], "modifications": [
				{"value": "Cost/Resources/requisition", "multiply": 0.85}, {"value": "Cost/Resources/energy", "multiply": 0.85}]},
		],
		"Fall": {
			"Tech": PHASE,
			"Groups": groups,
			"Message": "A Profanação de Vraks! A Milícia renega o Imperador, os Red Corsairs e os servos de Khorne chegam à cidadela. Sangue para o Deus do Sangue!"
		},
		"Favor": favor,
	}


# ------------------------------------------------------------- arquivos
def _texture(src_rel, dst_rel, fn):
	dst = os.path.join(MOD, SKINS, dst_rel)
	src = os.path.join(MOD, SKINS, src_rel)
	if not os.path.isfile(dst) or os.path.getmtime(dst) < os.path.getmtime(src) or os.path.getmtime(dst) < os.path.getmtime(__file__):
		os.makedirs(os.path.dirname(dst), exist_ok=True)
		fn(Image.open(src)).save(dst, optimize=True)


def _actor(write, model, out, swaps, note):
	text = open(os.path.join(MOD, "art/actors", model), encoding="utf-8").read()
	for src, dst in swaps.items():
		text = text.replace('file="%s"' % src, 'file="%s"' % dst)
	text = re.sub(r"(<actor version)", "<!-- Vraks: %s (tools/dow/vraks.py). -->\n\\1" % note, text, 1)
	write("art/actors/" + out, text)


def xaphan_texture(img):
	"""Túnica do Arqui-Diácono a partir do Comissário: o sobretudo preto
	(escuro e pouco saturado) vira carmim e o forro vermelho vira a estola de
	pergaminho; ouro, pele e metal ficam."""
	a = np.asarray(img.convert("RGB"), np.float32) / 255
	mx, mn = a.max(2), a.min(2)
	sat = (mx - mn) / np.maximum(mx, 1e-4)
	lum = a @ np.array((0.299, 0.587, 0.114), np.float32)
	hue = np.vectorize(lambda r, g, b: colorsys.rgb_to_hsv(r, g, b)[0])(a[..., 0], a[..., 1], a[..., 2])
	red = np.clip((sat - 0.35) / 0.15, 0, 1) * ((hue < 0.03) | (hue > 0.95)) * np.clip((0.5 - lum) / 0.1, 0, 1)
	coat = np.clip((0.32 - sat) / 0.12, 0, 1) * np.clip((0.42 - lum) / 0.12, 0, 1)
	red, coat = BADAB._blur(red, 1.5), BADAB._blur(coat, 1.5)
	crimson = np.array((0.46, 0.07, 0.06), np.float32) * (0.3 + 2.2 * lum[..., None])
	parchment = np.clip(np.array((0.86, 0.70, 0.46), np.float32) * (0.55 + 1.3 * lum[..., None]), 0, 1)
	a = a * (1 - coat[..., None]) + crimson * coat[..., None]
	a = a * (1 - red[..., None]) + parchment * red[..., None]
	return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))


def assets(write):
	"""Texturas e actors da Milícia Renegada."""
	swaps = {rel: "vraks/" + os.path.basename(rel) for rel in RECOLOR}
	for rel in RECOLOR:
		_texture(rel, swaps[rel], lambda im: BADAB.recolor_guard(im, *MILITIA_COLORS))
	for model in MODELS:
		_actor(write, model, vraks_model(model), swaps, "Milícia Renegada de Vraks")
	_texture(XAPHAN_SRC, XAPHAN_TEX, xaphan_texture)
	write("art/actors/" + XAPHAN, XAPHAN_ACTOR)
