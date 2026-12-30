"""Retratos (ícones) das unidades e construções exportadas: reimporta cada
.dae de art/meshes (com a textura e a torre no lugar, como em
preview_models.py) e grava uma imagem 256 x 256 com fundo transparente em
art/textures/ui/session/portraits/<units|structures>/<civ>/<nome>.png.

Os soldados saem do peito para cima, como os retratos do jogo; o resto,
inteiro, visto de 3/4 pela frente.

Uso (na pasta do mod):
  blender -b --python tools/models/render_icons.py [-- modelo ...]
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
REPORT = json.load(open(os.path.join(MOD, "tools", "models", "export_report.json"), encoding="utf-8"))
# Personagens rigados por tools/fps/rig/rig_infantry.py (modelos Tripo).
RIG_REPORT = os.path.join(MOD, "tools", "fps", "rig", "rig_report.json")
if os.path.isfile(RIG_REPORT):
	for _k, _v in json.load(open(RIG_REPORT, encoding="utf-8")).items():
		REPORT.setdefault(_k, _v)
# Criaturas de tools/fps/rig/rig_creature.py (esqueleto próprio): retrato do
# corpo inteiro, como os veículos, sem a pose de bípede.
CREATURES = {"ork_squigoth": "orks", "chaos_defiler": "chaos", "imperial_sentinel_walker": "imperial", "tau_krootox": "tau", "tau_knarloc": "tau",
	"tyranid_worker": "tyranids", "tyranid_prime": "tyranids", "tyranid_termagant": "tyranids", "tyranid_hormagaunt": "tyranids",
	"tyranid_warrior": "tyranids", "tyranid_ravener": "tyranids",
	"tyranid_lictor": "tyranids", "tyranid_carnifex": "tyranids", "tyranid_swarmlord": "tyranids", "tyranid_ripper": "tyranids",
	"tyranid_spore_mine": "tyranids",
	# Legiões do Caos (lote 2026-12-22)
	"we_invocatus": "chaos", "ts_mutalith": "chaos", "dg_bloat_drone": "chaos", "dg_crawler": "chaos",
	"de_raider": "dark_eldar", "de_ravager": "dark_eldar", "de_raven": "dark_eldar",
	"de_reaver": "dark_eldar", "de_talos": "dark_eldar", "ec_seeker": "chaos",
	"nc_triarch_stalker": "necron",
	# Lote de 2026-12-23
	"sor_immolator": "sororitas", "sor_exorcist": "sororitas", "de_hellion": "dark_eldar", "tau_riptide": "tau", "tau_tiger_shark": "tau",
	"am_leman_russ": "mechanicus", "am_hell_stalker": "mechanicus", "am_cathedral_tank": "mechanicus", "am_omnissiah": "mechanicus",
	"am_aetos": "mechanicus",
	# Super unidades e feras dos mapas (2026-12-24)
	"ork_stompa": "orks", "ig_baneblade": "imperial", "nc_doomsday_ark": "necron", "nc_annihilation_barge": "necron",
	"fauna_enslaver": "gaia", "fauna_psychneuein": "gaia", "fauna_grox": "gaia", "fauna_barking_toad": "gaia",
	# Lote de 2026-12-25
	"sm_bike": "marines", "el_jetbike": "eldar", "ork_deff_dread": "orks",
	# Super unidades de 2026-12-25
	"sor_paragon": "sororitas", "tau_taunar": "tau", "nc_seraptek": "necron", "ty_hierophant": "tyranids", "am_ordinatus": "mechanicus",
	# Mechanicus (2026-12-26)
	"am_onager": "mechanicus", "am_dragoon": "mechanicus",
	# Thousand Sons (2026-12-30)
	"ts_screamer": "chaos"}
for _k, _civ in CREATURES.items():
	REPORT.setdefault(_k, {"mesh": "skeletal/%s/%s.dae" % (_civ, _k), "texture": "skeletal/%s/%s.png" % (_civ, _k), "whole": True})
# Warp Beast dos Dark Eldar: o Bio-Dragão do mars_wars (modelo Tripo do
# usuário, malha e esqueleto do mars_wars copiados para o warhr).
REPORT.setdefault("dark_eldar_warp_beast", {"mesh": "skeletal/swarm_bio_dragon.dae", "texture": "skeletal/swarm/bio_dragon.png",
	"whole": True, "civ": "dark_eldar"})
# Demônios alados (as asas tapam o busto) e o Exterminador do Caos: retrato do corpo inteiro.
# Os robôs dos Mecânicos (Palatir, Kataphron) também: braços abertos e a coroa alta.
for _k in ("chaos_daemon_prince_t", "chaos_bloodthirster_t", "chaos_terminator_t", "am_palatir_t", "am_kataphron_t", "de_drazhar_t") + tuple(k for k in REPORT if k[:3] in ("dg_", "we_", "wb_", "ts_", "ec_")):
	if _k in REPORT:
		REPORT[_k] = dict(REPORT[_k], whole=True)
# Lote de 2026-12-23 (esqueletos ajustados e reescalados): busto na pose de
# repouso (a pose absoluta da animação deformaria o corpo).
for _k in [k for k in REPORT if k.endswith("_t") and k[:4] in ("sor_", "de_w", "de_m", "ig_r", "sm_t")]:
	REPORT[_k] = dict(REPORT[_k], rest=True)
# Altura do corpo do jogo (guarda): o busto dos maiores sai proporcionalmente mais aberto.
HUMAN = 4.64
MOUNTS = {"leman_russ": ["leman_russ_turret"], "chimera": ["chimera_turret"]}
# Torres com a arma separada (tripo_structures.GUNS): a arma volta para o retrato.
for _k in [k for k in REPORT if k.endswith("_gun") and "mount" in REPORT[k]]:
	MOUNTS[_k[:-4]] = [_k]
# Veículos Tripo com a torre separada (tripo_structures.GUNS, "<modelo>_turret").
for _k in [k for k in REPORT if k.endswith("_turret") and "mount" in REPORT[k] and "ao" in REPORT[k]]:
	MOUNTS[_k[:-7]] = [_k]
# Retratos recortados das fichas conceituais do usuário (2026-12-25): não renderizar por cima.
SKIP = {"lasgun", "sor_paragon", "tau_taunar", "ec_daemon_princess_t", "de_drazhar_t", "dg_daemon_prince_t", "ts_lord_of_change_t",
	"nc_seraptek", "ty_hierophant", "ec_legionary_t", "ec_noise_marine2_t",
	"am_onager", "am_dragoon", "imperial_inquisitor"}


def load(part, offset=(0, 0, 0)):
	entry = REPORT[part]
	before = set(bpy.context.scene.objects)
	bpy.ops.wm.collada_import(filepath=os.path.join(MOD, "art", "meshes", entry["mesh"]))
	new = [o for o in bpy.context.scene.objects if o not in before]
	image = bpy.data.images.load(os.path.join(MOD, "art", "textures", "skins", entry["texture"]), check_existing=True)
	mat = bpy.data.materials.new(part)
	mat.use_nodes = True
	tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
	tex.image = image
	shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
	mat.node_tree.links.new(tex.outputs[0], shader.inputs["Base Color"])
	shader.inputs["Roughness"].default_value = 0.7
	for o in new:
		if o.type == "MESH":
			o.data.materials.clear()
			o.data.materials.append(mat)
		if not o.parent:
			o.location = Vector(offset)
		if o.type == "EMPTY":
			o.hide_render = True


# Pose dos retratos dos soldados: parado, arma pronta (animação do jogo).
POSE = os.path.join(MOD, "art", "animation", "biped", "assault_rifle", "ready", "idle_1.dae")
if not os.path.isfile(POSE):
	POSE = os.path.join(MOD, "..", "mars_wars", "art", "animation", "biped", "assault_rifle", "ready", "idle_1.dae")


def pose_like_game(frame=0):
	"""Põe o esqueleto da malha na pose absoluta da animação POSE, osso a
	osso pelo nome, como o jogo faz (a pose de repouso da malha não importa)."""
	arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
	before = set(bpy.context.scene.objects)
	bpy.ops.wm.collada_import(filepath=POSE)
	new = [o for o in bpy.context.scene.objects if o not in before]
	anim = next(o for o in new if o.type == "ARMATURE")
	bpy.context.scene.frame_set(frame)
	bpy.context.view_layer.update()
	to_mesh = arm.matrix_world.inverted() @ anim.matrix_world
	order = sorted(arm.pose.bones, key=lambda b: len(b.parent_recursive))
	for pb in order:
		src = anim.pose.bones.get(pb.name)
		if src:
			pb.matrix = to_mesh @ src.matrix
			bpy.context.view_layer.update()
	for o in new:
		bpy.data.objects.remove(o, do_unlink=True)


def render(name, path, bust):
	scene = bpy.context.scene
	bpy.context.view_layer.update()
	lo, hi = Vector((1e18,) * 3), Vector((-1e18,) * 3)
	for o in scene.objects:
		if o.type != "MESH":
			continue
		dg = bpy.context.evaluated_depsgraph_get()
		m = o.evaluated_get(dg).to_mesh()
		for v in m.vertices:
			w = o.matrix_world @ v.co
			for i in range(3):
				lo[i] = min(lo[i], w[i])
				hi[i] = max(hi[i], w[i])
		o.evaluated_get(dg).to_mesh_clear()
	centre, radius = (lo + hi) / 2, (hi - lo).length / 2
	if bust:
		# Do peito para cima, centrado no osso da cabeça (a arma não conta).
		arm = next(o for o in scene.objects if o.type == "ARMATURE")
		head = arm.matrix_world @ arm.pose.bones["head"].head
		k = max(1.0, (hi.z - lo.z) / HUMAN)
		centre, radius = head - Vector((0, 0, 0.35 * k)), 1.05 * k
	if bpy.app.version >= (4, 2, 0):
		scene.render.engine = "BLENDER_EEVEE_NEXT"
	else:
		# Blender 2.80 (snap): o EEVEE precisa de tela; o Cycles roda sem ela.
		scene.render.engine = "CYCLES"
		scene.cycles.samples = 48
	scene.render.film_transparent = True
	scene.render.resolution_x = scene.render.resolution_y = 256
	scene.render.image_settings.color_mode = "RGBA"
	world = bpy.data.worlds.new("w")
	world.use_nodes = True
	world.node_tree.nodes["Background"].inputs[1].default_value = 1.2
	scene.world = world
	for angle, energy in ((-40, 4.0), (60, 1.5)):
		light = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
		light.data.energy = energy
		light.rotation_euler = (math.radians(50), 0, math.radians(angle))
		scene.collection.objects.link(light)
	cam = bpy.data.cameras.new("c")
	cam.type = "ORTHO"
	cam.ortho_scale = radius * 1.9
	cam.clip_start, cam.clip_end = radius * 0.01, radius * 40 + 100
	obj = bpy.data.objects.new("c", cam)
	scene.collection.objects.link(obj)
	scene.camera = obj
	direction = Vector((-0.9, -1, 0.15) if bust else (0.55, -1, 0.55)).normalized()
	obj.location = centre + direction * radius * 8
	obj.rotation_euler = (centre - obj.location).to_track_quat("-Z", "Y").to_euler()
	os.makedirs(os.path.dirname(path), exist_ok=True)
	scene.render.filepath = path
	bpy.ops.render.render(write_still=True)


def main():
	turrets = {t for parts in MOUNTS.values() for t in parts}
	for name, entry in sorted(REPORT.items()):
		if name in turrets or name in SKIP or (ONLY and name not in ONLY):
			continue
		cat, civ = entry["mesh"].split("/")[:2]
		civ = entry.get("civ", civ)
		kind = "structures" if cat == "structural" else "units"
		bpy.ops.wm.read_factory_settings(use_empty=True)
		load(name)
		for turret in MOUNTS.get(name, []):
			load(turret, REPORT[turret]["mount"])
		bust = cat == "skeletal" and not entry.get("whole")
		if bust and not entry.get("rest"):
			pose_like_game()
		path = os.path.join(MOD, "art", "textures", "ui", "session", "portraits", kind, civ, name + ".png")
		render(name, path, bust)
		print("@@", name, "->", os.path.relpath(path, MOD), flush=True)


main()
