"""Kits das Legiões do Caos (triverse.ai, 2026-12-22): GLB da raiz do mod com
várias peças empilhadas na vertical -> uma pasta por peça, no formato dos OBJ
do Tripo que tools/fps/rig/rig_infantry.py e rig_creature.py leem
(<trabalho>/dl_legion/<peça>/<peça>.obj e <peça>_basecolor.jpg; Y para cima,
frente em +Z, que o importador de OBJ põe em -Y).

  - descomprime a malha (KHR_draco_mesh_compression: precisa do DracoPy) e a
    textura webp (EXT_texture_webp);
  - separa os pedaços soltos e junta os que se sobrepõem na altura (até GAP
    de folga); as peças vão de baixo para cima, como em KITS;
  - as peças dividem o atlas do kit (UVs entrelaçados): cada uma leva a
    textura inteira, no máximo 1024 x 1024.

Uso (na pasta do mod; numpy, Pillow e DracoPy no PYTHONPATH):
  python3 tools/models/legion_kits.py <trabalho> [peça ...]   (só os kits dessas peças)
Depois, no Blender 2.80 do snap (tools/fps/rig/run_280.py adapta o rig_infantry.py):
  env -u PYTHONPATH blender -b --python tools/fps/rig/run_280.py -- <trabalho> dg_plague_marine_t ...
e tools/fps/rig/rig_creature.py para we_invocatus, ts_mutalith, dg_bloat_drone e dg_crawler.
"""
import io
import json
import os
import struct
import sys

import numpy as np
from PIL import Image

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
GAP = 0.03
TEX = 1024
# GLB da raiz: peças de baixo para cima (a peça avulsa é uma lista de um).
KITS = {
	"armored_demon_warrior.glb": ["dg_poxwalker", "dg_plague_marine"],
	"steampunk_drone_tank.glb": ["dg_crawler", "dg_bloat_drone"],
	"sci-fi_armored_soldier.glb": ["dg_blightlord"],
	"space_marine.glb": ["dg_deathshroud"],
	"chaos_space_marine.glb": ["we_invocatus", "we_jakhal", "we_eightbound", "we_berzerker"],
	"warhammer_character_models(1).glb": ["wb_dark_commune", "wb_cultist", "wb_gal_vorbak", "wb_possessed", "wb_dark_apostle"],
	"armor_set.glb": ["ts_sekhetar", "ts_mutalith", "ts_infernal_master"],
	"egyptian_armor.glb": ["ts_exalted_sorcerer", "ts_scarab_occult", "ts_rubric"],
	# Emperor's Children (2026-12-22, segundo lote)
	"filhosdoimperador.glb": ["ec_flawless_blade", "ec_infractor", "ec_tormentor", "ec_noise_marine"],
	# Demônios de Slaanesh dos Emperor's Children: Daemonette (bípede) e a
	# Seeker (a montaria com a Daemonette em cima; rig_creature.py).
	"demonete_female_demon.glb": ["ec_daemonette"],
	"seekers.glb": ["ec_seeker"],
	# Veículos dos Dark Eldar (mesmo formato; tools/fps/rig/rig_creature.py de_*)
	# Raider e Reaver: os modelos novos de 2026-12-23 (raider.glb e
	# jetbike_darkeldar.glb) no lugar de dark_eldar_raider.glb e jetbike.glb.
	"raider.glb": ["de_raider"],
	"space_fighter.glb": ["de_ravager", "de_raven"],
	"jetbike_darkeldar.glb": ["de_reaver"],
	# Necrons (2026-12-22): o Triarch Stalker (rig_creature.py) e os prédios
	# (pranchas "Dormant Monolith..." e "Forbidden Archive..."), que seguem
	# para tools/models/tripo_structures.py (uma pasta por prédio).
	"necron tripod.glb": ["nc_triarch_stalker"],
	"becron_structures.glb": ["summoning_core", "thermo_plasma", "plasma_generator", "obelisk", "dormant_monolith"],
	"necron_strutures01.glb": ["gauss_turret", "energy_core", "greater_summoning_core", "forbidden_archive"],
	# Adepta Sororitas (2026-12-22): prédios das pranchas adeptas_01..03.png
	# (church.glb, gothic_cathedral.glb, sci_fi_religious_buildings.glb), que
	# seguem para tools/models/tripo_structures.py. ecclesia_nave, saint_chapel
	# e relic_forge são variantes que sobram (cenário). As peças com "old_" foram
	# trocadas pelos prédios de um GLB cada (abaixo) e não são mais gravadas.
	"church.glb": ["old_living_saint_shrine", "old_manufactorum", "ecclesia_nave", "old_sacred_plasma_generator", "old_ecclesiarchal_chapel"],
	"gothic_cathedral.glb": ["old_pristine_sanctuary", "old_sororitas_convent", "old_thermo_plasma_shrine"],
	"sci_fi_religious_buildings.glb": ["sororitas_turret", "old_holy_reliquary", "saint_chapel", "relic_forge", "old_sororitas_listening_post"],
	# Prédios novos das Sororitas (2026-12-23, um por GLB, 50 mil triângulos e
	# textura 2048): malha baixa e bake por tools/models/lowpoly_bake.py.
	"sororitas_chapel.glb": ["ecclesiarchal_chapel"],
	"sororitas_convent.glb": ["sororitas_convent"],
	"manufacurum.glb": ["manufactorum"],
	"sororitas_plasma_reator.glb": ["sacred_plasma_generator"],
	"thermal_plasma_reator.glb": ["thermo_plasma_shrine"],
	"holy_relicary.glb": ["holy_reliquary"],
	"pristine_santuary.glb": ["pristine_sanctuary"],
	"shirine_saint_living.glb": ["living_saint_shrine"],
	"sororitas_listerning_post.glb": ["sororitas_listening_post"],
	# Lote de 2026-12-23 (uma peça por GLB; bípedes pelo rig_infantry.py,
	# veículos pelo rig_creature.py; o AO da malha inteira entra na cor por
	# tools/models/kit_ao.py antes do rig).
	# Adepta Sororitas: Repentia, Celestina, Canonisa, Missionária, monge
	# servidor (construtor), Serafim (asas e auréola), a Santa Viva, Penitent
	# Engine, Immolator e Exorcist.
	"female_warrior.glb": ["sor_repentia"],
	"sororita_celestian.glb": ["sor_celestian"],
	"sororitas_canoneles.glb": ["sor_canoness"],
	"sororitas_missionary.glb": ["sor_missionary"],
	"sororitas_servittor_monk.glb": ["sor_servitor"],
	"sororitas_ avegiing angel.glb": ["sor_seraphim"],
	"living_saint.glb": ["sor_living_saint"],
	"penitent_engenari.glb": ["sor_penitent"],
	"imolador.glb": ["sor_immolator"],
	"sororitas_exosit.glb": ["sor_exorcist"],
	# Dark Eldar: Bruxa, Mandrake e Hellion (na prancha de voo).
	"female_wych_darkeldar_02.glb": ["de_wych"],
	"mandrack.glb": ["de_mandrake"],
	"alien_warrior(1).glb": ["de_hellion"],
	# Guarda Imperial, Fuzileiros e T'au.
	"ratling.glb": ["ig_ratling"],
	"tech_marine.glb": ["sm_techmarine"],
	"tau_av104.glb": ["tau_riptide"],
	"tau_heavy_starship.glb": ["tau_tiger_shark"],
	# Folhas de armas (props por tools/fps/rig/tripo_weapons.py --sheet=...):
	# armas das Irmãs, escudo/alabarda/maça das Celestinas e as armas
	# steampunk (fuzil longo dos Ratlings).
	"sororita_weapons.glb": ["sheet_sororitas"],
	"sororitas_lanca.glb": ["sheet_celestian"],
	"steampunk_weapons.glb": ["sheet_steampunk"],
	# Adeptus Mechanicus (2026-12-23, pranchas mechanico_01..04.png): três
	# prédios por GLB, de baixo para cima (o de cima da prancha é o último);
	# malha baixa e bake por tools/models/lowpoly_bake.py (modo "repack").
	"mechanic_01.glb": ["cult_mechanicus_sanctum", "skitarii_war_foundry", "dominus_forge_temple"],
	"mechanic_02.glb": ["mechanicus_armoury", "cybernetica_control_nexus", "forge_manufactorum"],
	"mechanic_03.glb": ["thermic_plasma_reactor", "mars_plasma_generator", "archaeotech_archive"],
	"mechanic_04.glb": ["void_shield_generator", "cognis_defence_platform", "noosphere_relay"],
	# As três figuras de manto: Skitarii, Enginseer e o Dominus (de baixo para cima).
	"scifi_robed_figure.glb": ["am_skitarii", "am_enginseer", "am_dominus"],
	# Segundo lote dos Mecânicos (2026-12-23): veículos, robôs e guerreiros.
	"aetos_drone.glb": ["am_aetos"],
	"warriors_omnisaia.glb": ["am_omnissiah"],
	"palatir.glb": ["am_palatir"],
	"mechanicos_cataphct.glb": ["am_kataphron"],
	"mechanico_lemon_russ.glb": ["am_leman_russ"],
	"hell_stalker.glb": ["am_hell_stalker"],
	"cathedral_tank.glb": ["am_cathedral_tank"],
	# Guarda Imperial: Scion do Militarum Tempestus (2026-12-23), a infantaria
	# de elite que desce de paraquedas da Valkyrie.
	"tempestus_scioun.glb": ["ig_scion"],
	# Dark Angels (2026-12-24): Fuzileiro tático com o hábito do capítulo, a
	# base dos capítulos com malha própria (tools/dow/chapters.py CHAPTER_MESH).
	"dark_angels.glb": ["sm_dark_angel"],
	# Blood Angels (2026-12-24, o arquivo certo: blood_angels_corr.glb).
	"blood_angels_corr.glb": ["sm_blood_angel"],
	# Super unidades (2026-12-24): o Stompa dos Orks, o Baneblade da Guarda e
	# as naves Necron (a Doomsday Ark, esticada no comprimento pelo rig, e a
	# Annihilation Barge).
	"stompa.glb": ["ork_stompa"],
	"baneblade_01.glb": ["ig_baneblade"],
	"necron_ark_precisa esticar_horizontalmente.glb": ["nc_doomsday_ark"],
	"annulation_barge.glb": ["nc_annihilation_barge"],
	# Feras dos mapas (gaia/w40k/fauna): o Enslaver e o Psychneuein (psíquicos),
	# o Grox e o sapo-latidor.
	"Enslaver.glb": ["fauna_enslaver"],
	"insectoid_Psychneuein.glb": ["fauna_psychneuein"],
	"grox.glb": ["fauna_grox"],
	"barking_toad.glb": ["fauna_barking_toad"],
	# Lote de 2026-12-25: a moto dos Space Marines, a jetbike dos Eldar e o
	# Deff Dread dos Orks (rig_creature.py).
	"space_marine_bike.glb": ["sm_bike"],
	"jetbike eldar.glb": ["el_jetbike"],
	"ork_deffbread.glb": ["ork_deff_dread"],
	# Super unidades de 2026-12-25 (uma por vez, Nível 3; fichas na raiz):
	# Drazhar (Drukhari), os Grandes Demônios do Caos (Princesa de Slaanesh,
	# Príncipe de Nurgle, Lord of Change), a Paragon Warsuit (Sororitas), o
	# Ordinatus (Mechanicus), o Ta'unar Supremacy (T'au), o Seraptek Heavy
	# Construct (Necrons), o Hierophant Bio-Titan (Tirânidas) e as duas
	# folhas de armas (tools/fps/rig/tripo_weapons.py).
	"armored_knight.glb": ["de_drazhar"],
	"demon_queen.glb": ["ec_daemon_princess"],
	# Emperor's Children novos (2026-12-25): o Legionário e o Noise Marine no
	# lugar do Tormentor e do Noise Marine de filhosdoimperador.glb.
	"filhosdoemperador_legionario.glb": ["ec_legionary"], "filhosdoemperador_noisemarine.glb": ["ec_noise_marine2"],
	"plague_daemon.glb": ["dg_daemon_prince"],
	"winged_deity.glb": ["ts_lord_of_change"],
	"sci-fi_knight.glb": ["sor_paragon"],
	"imperial_knight.glb": ["am_ordinatus"],
	"mecha_robot.glb": ["tau_taunar"],
	"mechanical_drone.glb": ["nc_seraptek"],
	"mechanical_insectoid.glb": ["ty_hierophant"],
	# Mechanicus (2026-12-26): o Onager Dunecrawler e o Sydonian Dragoon.
	"mechanical_spider.glb": ["am_onager"],
	"mech_walker.glb": ["am_dragoon"],
	# T'au (2026-12-27, pranchas em refs/fichas/; os GLBs em refs/legions/):
	# XV8 Crisis e XV88 Broadside (com o canhão de trilho à parte), XV15
	# Stealth, Guarda-Costas Shas'Ui, Gue'vesa, o Etéreo, a Skyray e o Harbinger.
	"tau_xv8_crisis.glb": ["tau_xv8"], "tau_broadside.glb": ["tau_broadside"], "tau_stealth.glb": ["tau_stealth"],
	"ty_venom.glb": ["ty_venom"], "ty_zoanthrope.glb": ["ty_zoanthrope"],
	"ty_broodlord.glb": ["ty_broodlord"], "ty_genestealer.glb": ["ty_genestealer"],
	"tau_shasui.glb": ["tau_shasui"], "tau_guevesa.glb": ["tau_guevesa"], "tau_ethereal.glb": ["tau_ethereal"],
	"tau_skyray.glb": ["tau_skyray"], "tau_harbinger.glb": ["tau_harbinger"], "tau_railgun.glb": ["tau_railgun"],
	# Aeronaves T'au (2026-12-28): o Orca (desembarque) e o Manta.
	"tau_orca.glb": ["tau_orca"], "tau_manta.glb": ["tau_manta"],
	"ty_gargoyle.glb": ["ty_gargoyle"],
	"fantasy_weapons.glb": ["sheet_fantasy"],
	"weapon_collection.glb": ["sheet_super"],
	# Thousand Sons (2026-12-30; vieram como alien_creature.glb,
	# mythical_beast_humanoid.glb e space_marine.glb, nome já usado acima).
	"ts_screamer.glb": ["ts_screamer"], "ts_tzaangor.glb": ["ts_tzaangor"], "ts_rubric2.glb": ["ts_rubric2"],
	# Inquisitora da Guarda Imperial e a folha de armas dela (2026-12-30).
	"inquisitor.glb": ["inquisitor"], "sci_fi_weapons_set.glb": ["sheet_inquisitor"],
	# Imortal Necron e o blaster gauss dele (2026-12-31).
	"immortal.glb": ["nc_immortal"], "Blasters Gauss.glb": ["sheet_immortal"],
	# Helbrute do Caos (2027-01-02), no lugar do Dreadnought recolorido.
	"helbrutes.glb": ["ch_helbrute"],
	# Ponto de controle novo, com o mastro das bandeiras (2026-12-30).
	"sci_fi_vehicle.glb": ["control_point2"],
}

# Textura maior que TEX (os prédios: o atlas 4096 do kit dividido por 4 ou 5 peças).
TEX_OF = {"helbrutes.glb": 2048, "immortal.glb": 2048, "Blasters Gauss.glb": 2048, "inquisitor.glb": 2048, "sci_fi_vehicle.glb": 2048, "ts_screamer.glb": 2048, "ts_tzaangor.glb": 2048, "ts_rubric2.glb": 2048, "ty_gargoyle.glb": 2048, "tau_orca.glb": 2048, "tau_manta.glb": 2048, "ty_venom.glb": 2048, "ty_zoanthrope.glb": 2048, "ty_broodlord.glb": 2048, "ty_genestealer.glb": 2048,
	"becron_structures.glb": 2048, "necron_strutures01.glb": 2048, "seekers.glb": 2048,
	# Sororitas: o atlas inteiro (4096), fonte do bake de tools/models/lowpoly_bake.py.
	"church.glb": 4096, "gothic_cathedral.glb": 4096, "sci_fi_religious_buildings.glb": 4096,
	# Veículos e figuras grandes do lote de 2026-12-23; as folhas de armas.
	"living_saint.glb": 2048, "sororitas_canoneles.glb": 2048, "sororitas_missionary.glb": 2048, "tech_marine.glb": 2048,
	"penitent_engenari.glb": 2048, "imolador.glb": 2048, "sororitas_exosit.glb": 2048,
	"raider.glb": 2048, "tau_av104.glb": 2048, "tau_heavy_starship.glb": 2048,
	"sororita_weapons.glb": 2048, "sororitas_lanca.glb": 2048, "steampunk_weapons.glb": 2048,
	# Prédios novos das Sororitas: a textura inteira, fonte do bake.
	"sororitas_chapel.glb": 2048, "sororitas_convent.glb": 2048, "manufacurum.glb": 2048,
	"sororitas_plasma_reator.glb": 2048, "thermal_plasma_reator.glb": 2048, "holy_relicary.glb": 2048,
	"pristine_santuary.glb": 2048, "shirine_saint_living.glb": 2048, "sororitas_listerning_post.glb": 2048,
	# Adeptus Mechanicus: o atlas inteiro (4096) dos prédios, fonte do bake;
	# as figuras dividem um atlas 4096, cada uma fica com ele em 2048.
	"mechanic_01.glb": 4096, "mechanic_02.glb": 4096, "mechanic_03.glb": 4096, "mechanic_04.glb": 4096,
	"scifi_robed_figure.glb": 2048,
	"aetos_drone.glb": 2048, "warriors_omnisaia.glb": 2048, "palatir.glb": 2048, "mechanicos_cataphct.glb": 2048,
	"mechanico_lemon_russ.glb": 2048, "hell_stalker.glb": 2048, "cathedral_tank.glb": 2048,
	"stompa.glb": 2048, "baneblade_01.glb": 2048, "necron_ark_precisa esticar_horizontalmente.glb": 2048, "annulation_barge.glb": 2048,
	"Enslaver.glb": 2048, "insectoid_Psychneuein.glb": 2048, "grox.glb": 2048, "barking_toad.glb": 2048,
	"space_marine_bike.glb": 2048, "jetbike eldar.glb": 2048, "ork_deffbread.glb": 2048,
	"filhosdoemperador_legionario.glb": 2048, "filhosdoemperador_noisemarine.glb": 2048, "armored_knight.glb": 2048, "demon_queen.glb": 2048, "plague_daemon.glb": 2048, "winged_deity.glb": 2048,
	"sci-fi_knight.glb": 2048, "imperial_knight.glb": 2048, "mecha_robot.glb": 2048, "mechanical_drone.glb": 2048,
	"mechanical_insectoid.glb": 2048, "fantasy_weapons.glb": 2048, "weapon_collection.glb": 2048,
	"mechanical_spider.glb": 2048, "mech_walker.glb": 2048,
	**{"tau_%s.glb" % k: 2048 for k in ("xv8_crisis", "broadside", "stealth", "shasui", "guevesa", "ethereal", "skyray", "harbinger", "railgun")}}

COMPONENT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def read_glb(path):
	"""(posições, UVs do glTF, triângulos, textura PIL) da primeira malha do GLB."""
	data = open(path, "rb").read()
	size = struct.unpack("<I", data[12:16])[0]
	doc = json.loads(data[20:20 + size])
	at = 20 + size
	buf = data[at + 8:at + 8 + struct.unpack("<I", data[at:at + 4])[0]]

	def view(index):
		bv = doc["bufferViews"][index]
		return buf[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]]

	def accessor(index):
		a = doc["accessors"][index]
		bv = doc["bufferViews"][a["bufferView"]]
		n, dt = WIDTH[a["type"]], COMPONENT[a["componentType"]]
		return np.frombuffer(buf, dt, a["count"] * n, bv.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(a["count"], n)

	prim = doc["meshes"][0]["primitives"][0]
	draco = prim.get("extensions", {}).get("KHR_draco_mesh_compression")
	if draco:
		import DracoPy
		mesh = DracoPy.decode(view(draco["bufferView"]))
		pos, uv, tris = np.asarray(mesh.points, float), np.asarray(mesh.tex_coord, float), np.asarray(mesh.faces).reshape(-1, 3)
	else:
		pos = accessor(prim["attributes"]["POSITION"]).astype(float)
		uv = accessor(prim["attributes"]["TEXCOORD_0"]).astype(float)
		tris = accessor(prim["indices"]).reshape(-1, 3)
	node = doc["nodes"][0]
	if "matrix" in node:
		m = np.array(node["matrix"]).reshape(4, 4).T
		pos = (np.c_[pos, np.ones(len(pos))] @ m.T)[:, :3]
	tex = doc["textures"][doc["materials"][prim["material"]]["pbrMetallicRoughness"]["baseColorTexture"]["index"]]
	src = tex["source"] if "source" in tex else tex["extensions"]["EXT_texture_webp"]["source"]
	img = Image.open(io.BytesIO(view(doc["images"][src]["bufferView"]))).convert("RGB")
	return pos, uv, np.asarray(tris, int), img


def components(n, tris):
	"""Rótulo do pedaço conexo de cada vértice (união-busca pelos triângulos)."""
	parent = np.arange(n)

	def find(a):
		while parent[a] != a:
			parent[a] = parent[parent[a]]
			a = parent[a]
		return a
	for a, b, c in tris:
		ra = find(a)
		parent[find(b)] = ra
		parent[find(c)] = ra
	return np.array([find(i) for i in range(n)])


def split(pos, uv, tris, img, out, names, gap=GAP, tex=TEX):
	"""Peças de baixo para cima: pedaços soltos juntados por faixa de altura (Y)."""
	if len(names) == 1:
		label, bands = np.zeros(len(pos), int), [[0, 0, [0]]]
	else:
		# o glTF repete os vértices nas costuras: solda por posição
		_, weld = np.unique(np.round(pos / 1e-5).astype(np.int64), axis=0, return_inverse=True)
		weld = weld.ravel()
		label = components(weld.max() + 1, weld[tris])[weld]
		pieces = sorted([pos[label == l, 1].min(), pos[label == l, 1].max(), [l]] for l in np.unique(label))
		bands = []
		for b in pieces:
			if bands and b[0] < bands[-1][1] - gap:
				bands[-1][1] = max(bands[-1][1], b[1])
				bands[-1][2] += b[2]
			else:
				bands.append(b)
		if len(bands) != len(names):
			# lascas (faixas pequenas) entram na faixa grande mais perto
			count = lambda b: sum(int((label == l).sum()) for l in b[2])
			big = [b for b in bands if count(b) > 500]
			for b in bands:
				if b not in big:
					c = (b[0] + b[1]) / 2
					min(big, key=lambda g: 0 if g[0] <= c <= g[1] else min(abs(c - g[0]), abs(c - g[1])))[2].extend(b[2])
			bands = big
	if len(bands) != len(names):
		sys.exit("%d faixas para %d peças: %s" % (len(bands), len(names), names))
	side = min(tex, max(img.size))
	tex = img.resize((side, side), Image.LANCZOS)
	for name, band in zip(names, bands):
		if name.startswith("old_"):
			continue
		face = np.isin(label, band[2])[tris[:, 0]]
		t = tris[face]
		used = np.unique(t)
		remap = -np.ones(len(pos), int)
		remap[used] = np.arange(len(used))
		folder = os.path.join(out, name)
		os.makedirs(folder, exist_ok=True)
		tex.save(os.path.join(folder, name + "_basecolor.jpg"), quality=95)
		with open(os.path.join(folder, name + ".mtl"), "w") as f:
			f.write("newmtl m\nmap_Kd %s_basecolor.jpg\n" % name)
		with open(os.path.join(folder, name + ".obj"), "w") as f:
			f.write("mtllib %s.mtl\nusemtl m\n" % name)
			f.writelines("v %.6f %.6f %.6f\n" % tuple(v) for v in pos[used])
			# UV do OBJ: v de baixo para cima (o glTF conta de cima)
			f.writelines("vt %.6f %.6f\n" % (u, 1 - v) for u, v in uv[used])
			f.writelines("f %d/%d %d/%d %d/%d\n" % (a, a, b, b, c, c) for a, b, c in remap[t] + 1)
		print("  %-20s %6d triângulos, altura %.3f a %.3f" % (name, len(t), pos[used, 1].min(), pos[used, 1].max()))


def main():
	out = os.path.join(sys.argv[1], "dl_legion")
	only = set(sys.argv[2:])
	for glb, names in KITS.items():
		if only and not only & set(names):
			continue
		# Na raiz do mod (onde o usuário deixou), em refs/legions/ (pacotes de
		# origem, fora do Git) ou nas pastas de LEGION_KITS_DIRS (separadas por ":").
		dirs = [MOD, os.path.join(MOD, "refs", "legions")] + [d for d in os.environ.get("LEGION_KITS_DIRS", "").split(":") if d]
		path = next((p for p in (os.path.join(d, glb) for d in dirs) if os.path.isfile(p)), None)
		if not path:
			print(glb, "(não está na raiz nem em refs/legions/: as peças já separadas ficam)")
			continue
		print(glb)
		split(*read_glb(path), out, names, tex=TEX_OF.get(glb, TEX))


if __name__ == "__main__":
	main()
