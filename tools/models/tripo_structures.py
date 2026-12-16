"""Estruturas do usuário feitas no Tripo3D (um OBJ + basecolor por prédio).

Para cada prédio em STRUCTURES:
  - importa o OBJ (frente em -Y, Z para cima, como os outros prédios do mod);
  - põe na escala do jogo: o maior lado da planta (X ou Y) vira `size`;
  - centra a planta na origem e encosta o chão em z = 0 (afunda `sink` para
    a base não flutuar no terreno irregular);
  - grava art/meshes/structural/<civ>/<nome>.dae e
    art/textures/skins/structural/<civ>/<nome>.png;
  - registra o modelo "<civ>_<nome>" em tools/models/export_report.json
    (min/max/malha/textura), que tools/dow/gen_dow.py usa para a planta,
    a obstrução e o actor (factions.py: structures=...).

Os zips originais ficam em refs/structures/<civ>/.

Uso (na pasta do mod):
  blender -b --python tools/models/tripo_structures.py -- <pasta com uma subpasta por prédio> [nome ...]
  (cada subpasta <nome>/ com o tripo_convert_*.obj e o *_basecolor.jpg do zip)
"""
import glob
import json
import os
import sys

import bpy
from mathutils import Vector

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
REPORT = os.path.join(MOD, "tools", "models", "export_report.json")

# nome (subpasta): (civ, maior lado da planta no jogo, afundamento[, categoria[, nome no jogo]])
# Categoria "structural" (padrão: chave "<civ>_<nome>" no relatório); "vehicle" e
# "props" (veículos de malha fixa, peças do mapa) gravam art/meshes/<categoria>/<civ>/
# e entram no relatório com o nome no jogo (o gen_civs.py procura o veículo por ele).
STRUCTURES = {
	"settlement": ("orks", 34.0, 0.4),       # Forte da Turba (QG)
	"da_boys_hut": ("orks", 27.0, 0.4),      # Kabana dos Garotos (caserna)
	"power_reator": ("orks", 17.0, 0.3),     # Gerador Ork
	"pile_a_gunz": ("orks", 22.0, 0.3),      # Pilha di Armas (armaria / pesquisa)
	"da_mek_shop": ("orks", 27.0, 0.4),      # Oficina do Mek (veículos)
	"listem_post": ("orks", 11.0, 0.2),      # Posto de Vigia (ponto estratégico)
	"wagaag_banner": ("orks", 12.0, 0.2),    # Estandarte da WAAAGH!
	# Astartes (Ultramarines).
	"stronghold": ("marines", 36.0, 0.4),           # Fortaleza (QG)
	"chapel_barracks": ("marines", 28.0, 0.4),      # Capela-Quartel
	"reator_level1": ("marines", 16.0, 0.3),        # Reator de Plasma (gerador)
	"reator_level2": ("marines", 18.0, 0.3),        # Reator Avançado (termogerador)
	"armoury": ("marines", 27.5, 0.3),              # Armaria (+25%)
	"machine_cult": ("marines", 32.5, 0.4),         # Culto da Máquina (veículos, +25%)
	"orbtal_relay": ("marines", 22.0, 0.3),         # Relé Orbital (estrutura de nível)
	"sacret_arctefact": ("marines", 20.0, 0.3),     # Artefato Sagrado (Irmãs de Batalha)
	"listerning_post": ("marines", 13.0, 0.2),      # Posto de Escuta
	"heavy_bolter_turret": ("marines", 9.0, 0.2),   # Torre de Bólter Pesado
	# Orks, lote 2: veículos e o ponto de controle (todas as facções).
	"dl_wartrack": ("orks", 9.5, 0.1, "vehicle", "wartrak"),             # Wartrak (lagartas, lança-rokkits)
	"dl_fighta_bomb": ("orks", 15.0, 0.0, "vehicle", "fighta_bommer"),   # Fighta-Bommer (aeronave e o bombardeiro do poder)
	"dl_point_control": ("dow", 9.0, 0.4, "props", "point_control"),    # ponto estratégico neutro
	"dl_looted_tank": ("orks", 11.0, 0.0, "vehicle", "looted_tank"),     # Tanque Saqueado
	# Guarda Imperial (Astra Militarum).
	"field_command": ("imperial", 36.0, 0.4),          # Comando de Campo (QG)
	"military_barracks": ("imperial", 28.0, 0.4),      # Comando de Infantaria (caserna)
	"reator_level_01": ("imperial", 16.0, 0.3),        # Gerador de Plasma
	"tatical_control": ("imperial", 26.0, 0.3),        # Controle Tático (armaria / pesquisa)
	"mechanical_control": ("imperial", 30.0, 0.4),     # Comando Mecanizado (veículos leves)
	"mars_partner_command": ("imperial", 32.0, 0.4),   # Comando Padrão Marte (blindados; estrutura de nível)
	"listerning_outpost": ("imperial", 13.0, 0.2),     # Posto de Escuta
	"heavy_botter_tower": ("imperial", 9.0, 0.2),      # Torre de Bólter Pesado
}


def build(name, folder):
	entry = STRUCTURES[name]
	civ, size, sink = entry[:3]
	cat = entry[3] if len(entry) > 3 else "structural"
	out = entry[4] if len(entry) > 4 else name
	obj_path = glob.glob(os.path.join(folder, "*.obj"))[0]
	tex_path = glob.glob(os.path.join(folder, "*basecolor*"))[0]
	bpy.ops.wm.read_factory_settings(use_empty=True)
	bpy.ops.wm.obj_import(filepath=obj_path)
	objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
	if len(objs) != 1:
		sys.exit("%s: esperava uma malha, achei %d" % (name, len(objs)))
	o = objs[0]
	bpy.context.view_layer.objects.active = o
	o.select_set(True)
	bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
	pts = [v.co for v in o.data.vertices]
	lo = Vector([min(p[k] for p in pts) for k in range(3)])
	hi = Vector([max(p[k] for p in pts) for k in range(3)])
	k = size / max(hi.x - lo.x, hi.y - lo.y)
	shift = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
	for v in o.data.vertices:
		v.co = (v.co - shift) * k - Vector((0, 0, sink))
	o.data.update()
	o.name = out
	# Textura: PNG ao lado das outras do mod; o material aponta para ela.
	tex_rel = "%s/%s/%s.png" % (cat, civ, out)
	tex_abs = os.path.join(MOD, "art/textures/skins", tex_rel)
	os.makedirs(os.path.dirname(tex_abs), exist_ok=True)
	img = bpy.data.images.load(tex_path, check_existing=True)
	scene = bpy.context.scene
	scene.render.image_settings.file_format = "PNG"
	scene.render.image_settings.color_mode = "RGB"
	scene.view_settings.view_transform = "Standard"
	img.save_render(tex_abs, scene=scene)
	img.filepath = tex_abs  # o .dae aponta para a cópia do mod, não para a pasta de trabalho
	mesh_rel = "%s/%s/%s.dae" % (cat, civ, out)
	mesh_abs = os.path.join(MOD, "art/meshes", mesh_rel)
	os.makedirs(os.path.dirname(mesh_abs), exist_ok=True)
	bpy.ops.wm.collada_export(filepath=mesh_abs, selected=True, apply_modifiers=True, triangulate=True,
		use_texture_copies=False)
	text = open(mesh_abs, encoding="utf-8").read().replace(tex_abs, os.path.relpath(tex_abs, os.path.dirname(mesh_abs)))
	open(mesh_abs, "w", encoding="utf-8").write(text)
	if text.count("<triangles") != 1:
		sys.exit("%s: o jogo só aceita um bloco <triangles>" % mesh_abs)
	pts = [v.co for v in o.data.vertices]
	lo = [round(min(p[i] for p in pts), 3) for i in range(3)]
	hi = [round(max(p[i] for p in pts), 3) for i in range(3)]
	tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
	print("  %s: %s x %s x %s, %d tris" % (out, *(round(b - a, 1) for a, b in zip(lo, hi)), tris))
	return ("%s_%s" % (civ, name) if cat == "structural" else out), {"mesh": mesh_rel, "texture": tex_rel, "min": lo, "max": hi, "tris": tris, "tris_original": tris}


def main():
	args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
	if not args:
		sys.exit(__doc__)
	work, only = os.path.abspath(args[0]), args[1:] or list(STRUCTURES)
	report = json.load(open(REPORT, encoding="utf-8"))
	for name in only:
		key, entry = build(name, os.path.join(work, name))
		report[key] = entry
	with open(REPORT, "w", encoding="utf-8") as f:
		json.dump(report, f, indent="\t", sort_keys=True)
	print("relatório:", REPORT)


main()
