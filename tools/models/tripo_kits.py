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
KIT_CAT = {"servitor_drone": "props/units/drones"}

# kit (subpasta): peças de baixo para cima, (nome, ("h"|"l", metros)).
# Escala: guarda imperial ~4,6 m no jogo, porta ~6 m, tanque ~10 m.
KITS = {
	# gothic ruins 3d model.zip
	"gothic_ruins": [
		("hive_rubble", ("l", 11.0)),        # monte de entulho com janela gótica
		("hive_sandbags", ("l", 9.0)),       # barricada de sacos de areia com placa imperial
		("hive_gate", ("l", 34.0)),          # portal com arco e estátuas (atravessa a avenida)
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
}


# Cortes forçados (altura no OBJ, 0 a 1): peças finas que atravessam o vão entre
# duas peças (corrimão, cano) iriam juntá-las; cada pedaço vai para o lado do seu centro.
CUTS = {"hive_structures": [0.374]}


def islands(obj, cuts=()):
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
		zs = [v.co.z for i in faces for v in bm.faces[i].verts]
		parts.append([min(zs), max(zs), faces])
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
	bands = islands(src, CUTS.get(kit, ()))
	if len(bands) != len(spec):
		sys.exit("%s: achei %d peças na altura, a tabela tem %d: %s" % (
			kit, len(bands), len(spec), [(round(a, 3), round(b, 3)) for a, b, _ in bands]))
	tex_rel, tex_abs = save_texture(tex_path, kit)
	skins = os.path.join(MOD, "art/textures/skins")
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
		maps = dict(kit_maps, ao="%s/ao/%s.png" % (cat, name))
		TS.bake_ao(piece, max(dims), os.path.join(skins, maps["ao"]), ground=not lift)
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
