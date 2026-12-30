"""Kits do Tripo3D (vários objetos num OBJ só, empilhados na vertical com um
vão entre eles): separa as peças e grava cada uma como modelo do jogo.

Para cada kit de KITS (uma subpasta da pasta de trabalho com o tripo_convert_*.obj
e o *_basecolor.jpg do zip):
  - separa a malha em pedaços soltos e junta os que se sobrepõem na altura
    (cada faixa de altura é uma peça; o kit tem de dar exatamente as peças
    listadas, de baixo para cima);
  - põe cada peça na escala do jogo: ("h", m) altura em metros, ("l", m) o
    maior lado da planta; centra a planta na origem, chão em z = 0 (frente em -Y);
  - grava art/meshes/props/hive/<peça>.dae, todas com a mesma textura do kit
    (art/textures/skins/props/hive/<kit>.png);
  - registra a peça em tools/models/export_report.json (tools/dow/gen_hive.py
    usa as medidas para a planta, a obstrução e o actor).

Os zips originais ficam em refs/props/hive/.

Uso (na pasta do mod):
  blender -b --python tools/models/tripo_kits.py -- <pasta de trabalho> [kit ...] [--piece=<peça> ...]
  O Blender cai ao assar o AO de várias peças no mesmo processo: rode uma peça
  por vez (--piece=), como no laço de tools/models/hive_finish.sh.
"""
import glob
import json
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
# Acabamento das estruturas Tripo (o mesmo dos prédios das facções): limpeza,
# smooth por ângulo, AO assado num segundo UV, Weighted Normal e os mapas de
# relevo e especular do kit (tools/models/tripo_structures.py).
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tripo_structures as TS  # noqa: E402
REPORT = os.path.join(MOD, "tools", "models", "export_report.json")
CAT = "props/hive"
# Kits que não são do cenário da Hive City: pasta própria em art/meshes e skins.
KIT_CAT = {"servitor_drone": "props/units/drones", "dark_eldar_01": "structural/dark_eldar",
	"dark_eldar_02": "structural/dark_eldar", "imperium_pods": "props/special/pods",
	"tau_01": "structural/tau", "tau_02": "structural/tau", "tau_03": "structural/tau"}

# kit (subpasta): peças de baixo para cima, (nome, ("h"|"l", metros)).
# Escala: guarda imperial ~4,6 m no jogo, porta ~6 m, tanque ~10 m.
KITS = {
	# gothic ruins 3d model.zip
	"gothic_ruins": [
		("hive_rubble", ("l", 11.0)),        # monte de entulho com janela gótica
		("hive_sandbags", ("l", 9.0)),       # barricada de sacos de areia com placa imperial
		("hive_gate", ("l", 34.0)),          # portal com arco e estátuas (atravessa a avenida); depois rode open_gate.py
		("hive_wall", ("l", 18.0)),          # trecho de muralha com contrafortes
		("hive_townhouse", ("h", 26.0)),     # sobrado gótico com estandarte
		("hive_chapel_ruin", ("l", 30.0)),   # capela em ruínas
	],
	# grimdark industrial props 3d model.zip
	"industrial_props": [
		("hive_barrier", ("l", 4.5)),        # barreira listrada baixa
		("hive_cogitator", ("h", 4.2)),      # terminal cogitador com antena
		("hive_barrel", ("h", 1.8)),         # barril de promethium
		("hive_crate", ("l", 2.8)),          # caixa de munição
		("hive_lantern", ("h", 3.0)),        # lanterna de parede (placa atrás, em +Y)
		("hive_streetlamp", ("h", 9.5)),     # poste de luz
	],
	# hivecity_prop.zip
	"hivecity_props": [
		("hive_flatcar", ("l", 10.0)),       # vagonete (comprimento no eixo Y)
		("hive_boxcar", ("h", 7.5)),         # vagão de carga de teto curvo (sem rodas)
		("hive_pipe_bridge", ("l", 26.0)),   # ponte de canos (passa-se por baixo)
		("hive_statue", ("h", 17.0)),        # estátua encapuzada da praça
		("hive_kiosk", ("l", 7.5)),          # guarita gótica
		("hive_pump", ("h", 3.4)),           # estação de bombas com válvulas (45% do tamanho original, a pedido)
	],
	# hive_city estructures.zip (2026-12-17)
	"hive_structures": [
		("hive_hab_bastion", ("h", 38.0)),   # bastião administrativo (centro da colmeia), com portão e estandarte
		("hive_manufactorum", ("l", 40.0)),  # manufatório com escadaria
		("hive_tower_block", ("h", 26.0)),   # bloco-torre industrial
		("hive_warehouse", ("l", 38.0)),     # armazém comprido
		("hive_bastion_deck", ("l", 30.0)),  # plataforma fortificada com pináculos
		("hive_cathedral", ("h", 40.0)),     # catedral gótica com vitrais acesos
	],
	# hivecity_street decorações.zip (2026-12-17)
	"hive_street": [
		("hive_planter", ("l", 9.0)),        # canteiro gótico com plantas secas
		("hive_shrine", ("l", 9.0)),         # santuário com fonte
		("hive_gatepost", ("l", 14.0)),      # portão de dois pilares com barra
		("hive_lamppost", ("h", 9.0)),       # poste de duas lanternas
		("hive_obelisk", ("h", 10.0)),        # obelisco com a águia
		("hive_marine_statue", ("h", 14.0)),  # estátua do Astartes com escudo
	],
	# servitor_and_drone_weapon.zip: unidades que flutuam (terceiro campo:
	# altura do voo, em metros; o chão do modelo continua em z = 0).
	"servitor_drone": [
		("servo_skull", ("h", 2.2), 3.2),     # crânio servidor (Space Marines), cabos pendurados
		("tau_gun_drone", ("l", 2.6), 3.0),   # drone de combate Tau com as carabinas de pulso
	],
	# Prédios dos Dark Eldar (darkeldar_01.zip e darkeldar_02.zip, 2026-12-18):
	# a peça vira a estrutura "<nome>" do relatório (factions.py, structures=).
	# Terceiro campo negativo = afunda a base no chão, como os prédios das outras facções.
	"dark_eldar_01": [
		("dark_eldar_slave_chamber", ("l", 28.0), -0.3),     # Câmara dos Escravos (posto de escuta; dobrada a pedido)
		("dark_eldar_thermo_plasma", ("l", 19.0), -0.3),     # Gerador Termoplasma (termogerador)
		("dark_eldar_plasma_generator", ("l", 17.0), -0.3),  # Gerador de Plasma
		("dark_eldar_tower_of_loathing", ("h", 19.0), -0.2), # Torre do Ódio (torre)
		("dark_eldar_kabal_fortress", ("l", 36.0), -0.4),    # Fortaleza da Cabala (QG)
	],
	"dark_eldar_02": [
		("dark_eldar_soul_cage", ("l", 10.0), -0.2),         # Gaiola de Almas (torre antitanque)
		("dark_eldar_wych_arena", ("l", 30.0), -0.4),        # Arena do Culto das Bruxas (estrutura de nível)
		("dark_eldar_dark_foundry", ("l", 30.0), -0.4),      # Forja Sombria (veículos e feras)
		("dark_eldar_haemonculus_lab", ("l", 17.0), -0.3),   # Laboratório do Hemónculo (armaria)
		("dark_eldar_hall_of_blood", ("l", 30.0), -0.4),     # Salão de Sangue (caserna)
	],
	# Prédios do Império Tau (tau01/02/03.zip, 2026-12-18), de baixo para cima.
	"tau_01": [
		("tau_thermo_plasma", ("l", 18.0), -0.3),       # Gerador Termoplasma
		("tau_plasma_generator", ("l", 15.0), -0.3),    # Gerador de Plasma
		("tau_listening_post", ("l", 12.0), -0.2),      # Posto de Escuta
		("tau_cadre_hq", ("l", 36.0), -0.4),            # Quartel-General do Quadro
	],
	"tau_02": [
		("tau_coalition_center", ("l", 32.0), -0.4),    # Centro de Coalizão (fortaleza)
		("tau_montka_post", ("l", 26.0), -0.3),         # Posto de Comando Mont'ka (estrutura de nível)
		("tau_kauyon_post", ("l", 20.0), -0.3),         # Posto de Comando Kauyon (defesa)
	],
	"tau_03": [
		("tau_vehicle_beacon", ("l", 28.0), -0.2),      # Farol de Veículos
		("tau_kroot_center", ("l", 26.0), -0.3),        # Centro de Moldagem Kroot
		("tau_path_enlightenment", ("l", 15.0), -0.3),  # Caminho da Iluminação (armaria)
		("tau_fire_barracks", ("l", 30.0), -0.4),       # Caserna Tau (tau_barracks é o prédio antigo do modo FPS)
	],
	# Cápsulas do Imperium (prancha "contêiner STC e pods", 2026-12-18).
	"imperium_pods": [
		("drop_pod_builder", ("l", 11.0)),    # cápsula de construção dos Space Marines (casco baixo, braços recolhidos)
		("drop_pod_troops", ("h", 10.0)),     # cápsula de tropas dos Ultramarines (aletas e rampas fechadas)
		("stc_container", ("l", 10.0)),       # contêiner STC da Guarda (núcleo de dados das construções)
	],
}


# Cortes forçados (altura no OBJ, 0 a 1): peças finas que atravessam o vão entre
# duas peças (corrimão, cano) iriam juntá-las; cada pedaço vai para o lado do seu centro.
CUTS = {"hive_structures": [0.374], "dark_eldar_02": [0.2, 0.826]}
# Cortes por face (altura no OBJ): faces compridas que o Tripo deixou ligando
# duas peças pelo vão (tau_02: a peça do meio descia até o chão do kit). As
# faces que cruzam o corte são apagadas e o pedaço se divide em dois.
FACE_CUTS = {"tau_02": [0.3]}


# Kits com textura própria por peça: o Tripo empacota o UV do kit inteiro numa
# textura só (no darkeldar_02 as ilhas ocupam 9% dela, em tiras finas: o prédio
# fica borrado). Cada peça ganha um UV novo (projeção inteligente) e uma textura
# assada nele: a cor original, com o detalhe que falta somado por cima (bordas
# gastas claras pelo nó Bevel, sujeira e manchas de ruído, juntas de placas).
REBAKE = {"dark_eldar_01", "dark_eldar_02", "imperium_pods", "tau_01", "tau_02", "tau_03"}
# Intensidade do detalhe por kit: (bordas, sujeira, juntas, contraste, brilho).
REBAKE_LOOK = {
	"dark_eldar_01": (0.55, 0.22, 0.30, 1.12, 1.10),
	"dark_eldar_02": (0.55, 0.22, 0.30, 1.12, 1.15),
	"imperium_pods": (0.45, 0.18, 0.0, 1.08, 1.05),
	"tau_01": (0.40, 0.15, 0.10, 1.06, 1.0),
	"tau_02": (0.40, 0.15, 0.10, 1.06, 1.0),
	"tau_03": (0.40, 0.15, 0.10, 1.06, 1.0),
}


def detail_material(src_img, look):
	"""Material de emissão: cor do Tripo (UV antigo) com o detalhe procedural."""
	edge_k, dirt_k, seam_k, contrast, bright = look
	mat = bpy.data.materials.new("rebake")
	mat.use_nodes = True
	nt = mat.node_tree
	nt.nodes.clear()
	N = nt.nodes.new
	L = nt.links.new
	uv = N("ShaderNodeUVMap")
	uv.uv_map = "UVMap"
	tex = N("ShaderNodeTexImage")
	tex.image = src_img
	tex.interpolation = "Cubic"
	L(uv.outputs[0], tex.inputs[0])
	# contraste em torno do cinza médio e brilho
	bc = N("ShaderNodeBrightContrast")
	bc.inputs["Bright"].default_value = 0.0
	bc.inputs["Contrast"].default_value = contrast - 1.0
	L(tex.outputs[0], bc.inputs[0])
	col = bc.outputs[0]
	coord = N("ShaderNodeTexCoord")
	# Bordas: diferença entre a normal arredondada (Bevel) e a da face.
	bev = N("ShaderNodeBevel")
	bev.samples = 16
	bev.inputs["Radius"].default_value = 0.09
	geo = N("ShaderNodeNewGeometry")
	dot = N("ShaderNodeVectorMath")
	dot.operation = "DOT_PRODUCT"
	L(bev.outputs[0], dot.inputs[0])
	L(geo.outputs["Normal"], dot.inputs[1])
	edge = N("ShaderNodeMapRange")
	edge.inputs["From Min"].default_value = 0.995
	edge.inputs["From Max"].default_value = 0.90
	L(dot.outputs["Value"], edge.inputs["Value"])
	# riscos: a borda gasta aparece aos pedaços
	wear = N("ShaderNodeTexNoise")
	wear.inputs["Scale"].default_value = 2.5
	wear.inputs["Detail"].default_value = 10.0
	L(coord.outputs["Object"], wear.inputs["Vector"])
	wear_r = N("ShaderNodeMapRange")
	wear_r.inputs["From Min"].default_value = 0.35
	wear_r.inputs["From Max"].default_value = 0.6
	L(wear.outputs["Fac"], wear_r.inputs["Value"])
	ew = N("ShaderNodeMath")
	ew.operation = "MULTIPLY"
	L(edge.outputs[0], ew.inputs[0])
	L(wear_r.outputs[0], ew.inputs[1])
	ewk = N("ShaderNodeMath")
	ewk.operation = "MULTIPLY"
	ewk.inputs[1].default_value = edge_k
	ewk.use_clamp = True
	L(ew.outputs[0], ewk.inputs[0])
	light = N("ShaderNodeMix")
	light.data_type = "RGBA"
	light.blend_type = "SCREEN"
	light.inputs["B"].default_value = (0.55, 0.53, 0.55, 1)
	L(ewk.outputs[0], light.inputs["Factor"])
	L(col, light.inputs["A"])
	col = light.outputs["Result"]
	# Sujeira: manchas largas e pontos finos (multiplica).
	dirt = N("ShaderNodeTexNoise")
	dirt.inputs["Scale"].default_value = 0.35
	dirt.inputs["Detail"].default_value = 6.0
	dirt.inputs["Roughness"].default_value = 0.6
	L(coord.outputs["Object"], dirt.inputs["Vector"])
	speck = N("ShaderNodeTexNoise")
	speck.inputs["Scale"].default_value = 9.0
	speck.inputs["Detail"].default_value = 4.0
	L(coord.outputs["Object"], speck.inputs["Vector"])
	dm = N("ShaderNodeMath")
	dm.operation = "MULTIPLY_ADD"
	dm.inputs[1].default_value = 0.65
	dm.inputs[2].default_value = 0.0
	L(dirt.outputs["Fac"], dm.inputs[0])
	dm2 = N("ShaderNodeMath")
	dm2.operation = "MULTIPLY_ADD"
	dm2.inputs[1].default_value = 0.35
	L(speck.outputs["Fac"], dm2.inputs[0])
	L(dm.outputs[0], dm2.inputs[2])
	dirt_f = N("ShaderNodeMapRange")
	dirt_f.inputs["From Min"].default_value = 0.3
	dirt_f.inputs["From Max"].default_value = 0.7
	dirt_f.inputs["To Min"].default_value = 1.0 - dirt_k
	dirt_f.inputs["To Max"].default_value = 1.0 + dirt_k * 0.4
	L(dm2.outputs[0], dirt_f.inputs["Value"])
	mul = N("ShaderNodeVectorMath")
	mul.operation = "SCALE"
	L(col, mul.inputs[0])
	L(dirt_f.outputs[0], mul.inputs["Scale"])
	col = mul.outputs[0]
	# Juntas de placas: borda das células de Voronoi (placas de ~3 m).
	if seam_k > 0:
		vor = N("ShaderNodeTexVoronoi")
		vor.feature = "DISTANCE_TO_EDGE"
		vor.inputs["Scale"].default_value = 0.33
		L(coord.outputs["Object"], vor.inputs["Vector"])
		seam = N("ShaderNodeMapRange")
		seam.inputs["From Min"].default_value = 0.0
		seam.inputs["From Max"].default_value = 0.025
		seam.inputs["To Min"].default_value = 1.0 - seam_k
		seam.inputs["To Max"].default_value = 1.0
		L(vor.outputs["Distance"], seam.inputs["Value"])
		mul2 = N("ShaderNodeVectorMath")
		mul2.operation = "SCALE"
		L(col, mul2.inputs[0])
		L(seam.outputs[0], mul2.inputs["Scale"])
		col = mul2.outputs[0]
	gain = N("ShaderNodeVectorMath")
	gain.operation = "SCALE"
	gain.inputs["Scale"].default_value = bright
	L(col, gain.inputs[0])
	emit = N("ShaderNodeEmission")
	L(gain.outputs[0], emit.inputs[0])
	out = N("ShaderNodeOutputMaterial")
	L(emit.outputs[0], out.inputs[0])
	return mat


def rebake(piece, src_img, kit, tex_abs, size):
	"""UV novo e textura própria da peça (cor + detalhe), gravada em tex_abs."""
	mesh = piece.data
	old_uv = mesh.uv_layers[0]
	old_uv.name = "UVMap"
	new_uv = mesh.uv_layers.new(name="tex")
	mesh.uv_layers.active = new_uv
	bpy.ops.object.mode_set(mode="EDIT")
	bpy.ops.mesh.select_all(action="SELECT")
	bpy.ops.uv.smart_project(angle_limit=math.radians(55), island_margin=0.003, area_weight=0.0, scale_to_bounds=True)
	bpy.ops.object.mode_set(mode="OBJECT")
	mat = detail_material(src_img, REBAKE_LOOK[kit])
	old_mats = list(mesh.materials)
	mesh.materials.clear()
	mesh.materials.append(mat)
	img = bpy.data.images.new(piece.name + "_tex", size, size, alpha=False)
	node = mat.node_tree.nodes.new("ShaderNodeTexImage")
	node.image = img
	mat.node_tree.nodes.active = node
	scene = bpy.context.scene
	scene.render.engine = "CYCLES"
	scene.cycles.device = "CPU"
	scene.cycles.samples = 16
	bpy.ops.object.bake(type="EMIT", uv_layer="tex", margin=16, use_clear=True)
	scene.render.image_settings.file_format = "PNG"
	scene.render.image_settings.color_mode = "RGB"
	scene.view_settings.view_transform = "Standard"
	os.makedirs(os.path.dirname(tex_abs), exist_ok=True)
	img.save_render(tex_abs, scene=scene)
	# Fica só o UV novo, e o material de volta ao normal, com a textura nova.
	mesh.uv_layers.remove(mesh.uv_layers["UVMap"])
	mesh.uv_layers["tex"].name = "UVMap"
	mesh.uv_layers.active = mesh.uv_layers[0]
	mesh.uv_layers[0].active_render = True
	mesh.materials.clear()
	m = old_mats[0] if old_mats else bpy.data.materials.new("m")
	m.use_nodes = True
	saved = bpy.data.images.load(tex_abs, check_existing=False)
	for n in m.node_tree.nodes:
		if n.type == "TEX_IMAGE":
			n.image = saved
	mesh.materials.append(m)
	bpy.data.materials.remove(mat)
	return saved


def islands(obj, cuts=(), face_cuts=()):
	"""Faixas de altura [(zmin, zmax, [faces])] dos pedaços soltos, juntando as que se sobrepõem."""
	bm = bmesh.new()
	bm.from_mesh(obj.data)
	bm.faces.ensure_lookup_table()
	seen, parts = set(), []
	for f in bm.faces:
		if f.index in seen:
			continue
		stack, faces = [f], []
		seen.add(f.index)
		while stack:
			g = stack.pop()
			faces.append(g.index)
			for e in g.edges:
				for h in e.link_faces:
					if h.index not in seen:
						seen.add(h.index)
						stack.append(h)
		pieces = [faces]
		for c in face_cuts:
			nxt = []
			for fs in pieces:
				lo_f = [i for i in fs if max(v.co.z for v in bm.faces[i].verts) < c]
				hi_f = [i for i in fs if min(v.co.z for v in bm.faces[i].verts) > c]
				nxt += [x for x in (lo_f, hi_f) if x]  # as que cruzam o corte somem
			pieces = nxt
		for fs in pieces:
			zs = [v.co.z for i in fs for v in bm.faces[i].verts]
			parts.append([min(zs), max(zs), fs])
	bm.free()
	parts.sort(key=lambda p: p[0])
	bands = []
	side = lambda lo, hi: sum(1 for c in cuts if (lo + hi) / 2 > c)
	for key in sorted({side(lo, hi) for lo, hi, _ in parts}):
		group = []
		for lo, hi, faces in parts:
			if side(lo, hi) != key:
				continue
			if group and lo <= group[-1][1] + 1e-4:
				group[-1][1] = max(group[-1][1], hi)
				group[-1][2] += faces
			else:
				group.append([lo, hi, list(faces)])
		bands += group
	bands.sort(key=lambda b: b[0])
	return bands


def save_texture(src, kit):
	rel = "%s/%s.png" % (KIT_CAT.get(kit, CAT), kit)
	out = os.path.join(MOD, "art/textures/skins", rel)
	os.makedirs(os.path.dirname(out), exist_ok=True)
	img = bpy.data.images.load(src, check_existing=True)
	scene = bpy.context.scene
	scene.render.image_settings.file_format = "PNG"
	scene.render.image_settings.color_mode = "RGB"
	scene.view_settings.view_transform = "Standard"
	img.save_render(out, scene=scene)
	img.filepath = out  # o .dae aponta para a cópia do mod
	return rel, out


def build(kit, folder, only=()):
	spec = KITS[kit]
	obj_path = glob.glob(os.path.join(folder, "*.obj"))[0]
	tex_path = glob.glob(os.path.join(folder, "*basecolor*"))[0]
	bpy.ops.wm.read_factory_settings(use_empty=True)
	bpy.ops.wm.obj_import(filepath=obj_path)
	objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
	if len(objs) != 1:
		sys.exit("%s: esperava uma malha, achei %d" % (kit, len(objs)))
	src = objs[0]
	bpy.context.view_layer.objects.active = src
	src.select_set(True)
	bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
	bands = islands(src, CUTS.get(kit, ()), FACE_CUTS.get(kit, ()))
	if len(bands) != len(spec):
		sys.exit("%s: achei %d peças na altura, a tabela tem %d: %s" % (
			kit, len(bands), len(spec), [(round(a, 3), round(b, 3)) for a, b, _ in bands]))
	skins = os.path.join(MOD, "art/textures/skins")
	if kit in REBAKE:
		src_img = bpy.data.images.load(tex_path, check_existing=True)
	else:
		tex_rel, tex_abs = save_texture(tex_path, kit)
		stem = tex_rel[:-4]
		kit_maps = {"norm": stem + "_norm.png", "spec": stem + "_spec.png"}
		if not os.path.isfile(os.path.join(skins, kit_maps["spec"])) or not only:
			TS.surface_maps(tex_abs, os.path.join(skins, kit_maps["norm"]), os.path.join(skins, kit_maps["spec"]))
	out = {}
	cat = KIT_CAT.get(kit, CAT)
	for entry, (_, _, faces) in zip(spec, bands):
		name, (mode, size) = entry[:2]
		lift = entry[2] if len(entry) > 2 else 0.0
		if only and name not in only:
			continue
		# cópia só com as faces da peça
		piece = src.copy()
		piece.data = src.data.copy()
		piece.name = name
		bpy.context.scene.collection.objects.link(piece)
		bm = bmesh.new()
		bm.from_mesh(piece.data)
		bm.faces.ensure_lookup_table()
		keep = set(faces)
		bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep], context="FACES")
		bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
		bm.to_mesh(piece.data)
		bm.free()
		pts = [v.co for v in piece.data.vertices]
		lo = Vector([min(p[k] for p in pts) for k in range(3)])
		hi = Vector([max(p[k] for p in pts) for k in range(3)])
		k = size / (hi.z - lo.z) if mode == "h" else size / max(hi.x - lo.x, hi.y - lo.y)
		shift = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
		for v in piece.data.vertices:
			v.co = (v.co - shift) * k + Vector((0, 0, lift))
		piece.data.update()
		for o in bpy.context.scene.objects:
			o.select_set(o == piece)
		bpy.context.view_layer.objects.active = piece
		# Acabamento: limpeza e smooth, AO (tamanho pelo porte da peça), Weighted Normal.
		TS.shade_hard_surface(piece)
		dims = [b - a for a, b in zip(lo * k, hi * k)]
		TS.AO_SIZE = 2048 if max(dims) >= 20 else 1024 if max(dims) >= 6 else 512
		if kit in REBAKE:
			tex_rel = "%s/%s.png" % (cat, name)
			tex_abs = os.path.join(skins, tex_rel)
			size = 2048 if max(dims) >= 14 else 1024
			rebake(piece, src_img, kit, tex_abs, size)
			stem = tex_rel[:-4]
			kit_maps = {"norm": stem + "_norm.png", "spec": stem + "_spec.png"}
			TS.MAPS_SIZE = size
			TS.surface_maps(tex_abs, os.path.join(skins, kit_maps["norm"]), os.path.join(skins, kit_maps["spec"]))
		maps = dict(kit_maps, ao="%s/ao/%s.png" % (cat, name))
		TS.bake_ao(piece, max(dims), os.path.join(skins, maps["ao"]), ground=lift <= 0)
		TS.weighted_normals(piece)
		mesh_rel = "%s/%s.dae" % (cat, name)
		mesh_abs = os.path.join(MOD, "art/meshes", mesh_rel)
		os.makedirs(os.path.dirname(mesh_abs), exist_ok=True)
		bpy.ops.wm.collada_export(filepath=mesh_abs, selected=True, apply_modifiers=True, triangulate=True,
			use_texture_copies=False)
		text = open(mesh_abs, encoding="utf-8", errors="surrogateescape").read()
		text = text.replace(tex_abs, os.path.relpath(tex_abs, os.path.dirname(mesh_abs)))
		open(mesh_abs, "w", encoding="utf-8", errors="surrogateescape").write(text)
		if text.count("<triangles") != 1:
			sys.exit("%s: o jogo só aceita um bloco <triangles>" % mesh_abs)
		if 'set="1"' not in text:
			sys.exit("%s: o segundo UV (AO) não foi exportado" % mesh_abs)
		pts = [v.co for v in piece.data.vertices]
		lo = [round(min(p[i] for p in pts), 3) for i in range(3)]
		hi = [round(max(p[i] for p in pts), 3) for i in range(3)]
		tris = sum(len(p.vertices) - 2 for p in piece.data.polygons)
		print("  %s: %s x %s x %s, %d tris" % (name, *(round(b - a, 1) for a, b in zip(lo, hi)), tris), flush=True)
		out[name] = {"mesh": mesh_rel, "texture": tex_rel, "min": lo, "max": hi, "tris": tris, "tris_original": tris, "kit": kit, **maps}
		bpy.data.objects.remove(piece, do_unlink=True)
	return out


def main():
	args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
	if not args:
		sys.exit(__doc__)
	pieces = [a.split("=", 1)[1] for a in args[1:] if a.startswith("--piece=")]
	work, only = os.path.abspath(args[0]), [a for a in args[1:] if not a.startswith("--")] or list(KITS)
	for kit in only:
		print("==", kit, flush=True)
		got = build(kit, os.path.join(work, kit), pieces)
		# relê na hora de gravar: várias execuções (uma peça por Blender) somam no relatório
		report = json.load(open(REPORT, encoding="utf-8"))
		report.update(got)
		with open(REPORT, "w", encoding="utf-8") as f:
			json.dump(report, f, indent="\t", sort_keys=True)
	report = json.load(open(REPORT, encoding="utf-8"))
	with open(REPORT, "w", encoding="utf-8") as f:
		json.dump(report, f, indent="\t", sort_keys=True)
	print("relatório:", REPORT)


main()
