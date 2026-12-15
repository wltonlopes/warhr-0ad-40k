"""Exporta os modelos de refs/ para o jogo (civs imperial e necron), simplificados.

Para cada modelo em MODELS (tabelas em models_imperial.py e models_necron.py):
  - importa o arquivo original (pasta de trabalho de extract_refs.py);
  - incorpora as transformações dos objetos nos vértices e vira o modelo para
    o padrão do mod: frente em -Y, Z para cima, chão em z = 0, origem no
    centro do casco;
  - põe na escala do jogo (medida real em metros x K_*, ou a medida no jogo
    com K = 1);
  - tira as peças marcadas em "drop" (nos kits do Dawn of War, um arquivo traz
    vários prédios: "drop" deixa só um) e as peças soltas minúsculas;
  - separa as partes (casco, torre...), reduz os triângulos de cada peça até
    o limite da parte (Decimate) e junta cada parte em uma malha só;
  - refaz o UV de todas as partes em um atlas único e copia para ele a cor das
    texturas originais (bake de emissão: sem luz nem sombra);
  - cria os pontos de encaixe (prop_projectile, prop_w_01...) e grava
    art/meshes/<cat>/<civ>/<parte>.dae e art/textures/skins/<cat>/<civ>/<modelo>.png.

A torre sai com a origem no seu eixo de giro (z = 0 na base): a posição dela
no casco vai para tools/models/export_report.json ("mount"), de onde saem os
TurretPoints dos templates (X = -x, Y = z, Z = -y do Blender).

Os arquivos de refs/ não são alterados.

Uso (na pasta do mod):
  python3 tools/models/extract_refs.py <trabalho>
  blender -b --python tools/models/export_models.py -- <trabalho> [modelo ...]
"""
import glob
import json
import math
import os
import re
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if not ARGS:
	sys.exit(__doc__)
WORK = os.path.abspath(ARGS[0])
ONLY = ARGS[1:]
CIV = "imperial"
REPORT = os.path.join(MOD, "tools", "models", "export_report.json")

# Unidades do jogo por metro real. Os veículos seguem os do mars_wars
# (cavelion: 17,8 de comprimento); as aeronaves são menores para caber no mapa.
K_GROUND = 2.8
K_AIR = 2.0
K_HEAVY_AIR = 1.6
# Navios: bem menores que a escala dos veículos, para caberem no mapa.
K_SHIP = 0.8
# Peça solta com diagonal menor que esta fração do comprimento do modelo some.
SMALL = 0.02
# Triângulos que cada peça do modelo original conserva, no mínimo ("floor").
FLOOR = 60


def rot_z(deg):
	return Matrix.Rotation(math.radians(deg), 4, "Z")


def about(point, deg):
	p = Vector(point)
	return Matrix.Translation(p) @ rot_z(deg) @ Matrix.Translation(-p)


def under(name):
	return lambda o: name in o["anc"]


def named(*names):
	return lambda o: o["name"] in names


def mat_prefix(*prefixes):
	return lambda o: any(m.startswith(prefixes) for m in o["mats"])


# src      arquivo original, dentro da pasta de trabalho
# matrix   correção de orientação aplicada antes de tudo (frente -> -Y)
# scale    (o que medir: "hull" | "all" | nome de objeto, metros reais, K[, eixo]);
#          eixo 1 = Y (padrão), 2 = Z, "xy" = maior medida horizontal (prédios)
# drop     objetos descartados
# gain          multiplica a cor das texturas (clareia texturas muito escuras)
# fix_faces normais das peças fechadas para fora; peças abertas com face dupla
# double_sided  cada face ganha uma cópia virada (modelos feitos de chapas de
#          um lado só, que no jogo somem vistas por trás)
# drop_materials  faces desses materiais são apagadas (peça que divide o objeto
#          com outras, como os discos de rotor borrados do Z-10)
# parts    [(parte, quem entra nela)], na ordem; o que sobra vai para "hull"
# tris     limite de triângulos por parte; floor = mínimo por peça original;
#          join_first = junta a parte antes de reduzir
# pivot    objetos cujo centro é o eixo de giro da torre (padrão: a torre toda)
# pivot_at eixo de giro da torre, em (x, y) do arquivo original (em vez de pivot)
# mount_at onde esse eixo fica no casco, em (x, y) do arquivo original, quando
#          a torre do modelo original está fora do lugar
# tex      texturas quando o arquivo não acha as suas: "{m}" = nome do material,
#          "{h}" = hash de 8 caracteres do nome dele (kits do Dawn of War);
#          ou um dicionário material -> arquivo
#          ("*" casa com qualquer trecho do nome do arquivo)
# kind     pontos de encaixe: ground | air | cargo | rifle | none
# rotor_point  ponto "rotor" no topo do mastro (vértice mais alto), para pendurar
#          o rotor de outro modelo
# rotors   partes que giram com o casco (não são torres): parte -> ponto de
#          encaixe criado no casco (prop_<ponto>), onde o actor a pendura
# fit      capacete: (peça de referência, largura dela no jogo, altura do topo
#          dela acima do ponto "helmet" do esqueleto); substitui "scale"
# colors   cor lisa para materiais sem textura ("*" = todos os outros)
# align    gira o modelo para o eixo mais comprido (no plano XY) ficar em Y
#          (armas tortas no arquivo); -1 vira a ponta para o outro lado
# concrete clareia o atlas e puxa a pintura para cinza de concreto (0 a 1)
# camo     pinta o veículo com a camuflagem do exército (manchas verde-oliva,
#          marrom-terra e preto, CAMO): cobre os materiais de cor lisa clara
#          e, com "textured": True, também as partes claras das texturas
#          (a pintura), mantendo o sombreado e a sujeira delas. Pneus, vidros
#          e o que mais for escuro ficam como estão.
# flatten  .dae do SketchUp achatado antes por dae_flatten.py: (arquivo, fração
#          mínima do comprimento para uma peça entrar); "src" é o .obj gerado
# texdir   pasta onde procurar, pelo nome, as texturas que o arquivo cita
# ground   altura (z do arquivo original) que vira o z = 0 do jogo: a linha
#          d'água dos navios (padrão: o ponto mais baixo do modelo; nas
#          estruturas, a base mais baixa das peças com 5% da planta ou mais,
#          solid_ground(), para que restos finos embaixo não as levantem)
# center   origem no centro do modelo (projéteis)
# melee    arma de corpo a corpo: lâmina para cima (como as espadas do jogo);
#          com a ponta em -Y depois de "matrix"/"align". Escala no eixo 2 e
#          origem (origin_at) com z = 0 no pomo
# origin_at origem em frações da caixa do modelo: (x, y, z), com y = 0 na
#          frente e z = 0 embaixo. No fuzil é a mão: a empunhadura
# planar   antes de reduzir, funde as faces quase coplanares (graus): para
#          modelos de superfícies planas muito subdivididas, que o Decimate
#          comum rasga (fuzil low poly, bomba)
# straighten partes (torres) que vêm giradas no arquivo: são alinhadas com a
#          frente pelo ponto mais distante do eixo (a boca do canhão)
# remesh   refaz a casca do modelo antes de reduzir (Remesh por voxels de
#          comprimento / remesh) e copia as cores do original para ela. Para
#          modelos do SketchUp: peças soltas, faces duplas e interior, que o
#          Decimate sozinho rasga
# Tabelas das civs (mesmos campos da lista acima, mais "civ").
MODELS = {}
for _table in ("models_imperial.py", "models_necron.py", "models_tau.py", "models_marines.py", "models_eldar.py", "models_chaos.py"):
	exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), _table), encoding="utf-8").read())
MODELS.update(MODELS_IMPERIAL)
MODELS.update(MODELS_NECRON)
MODELS.update(MODELS_TAU)
MODELS.update(MODELS_MARINES)
MODELS.update(MODELS_ELDAR)
MODELS.update(MODELS_CHAOS)


def name_has(*parts):
	return lambda o: any(p in o["name"] for p in parts)


def log(*a):
	print("@@", *a, flush=True)


def load(path, cfg={}):
	ext = path.lower().rsplit(".", 1)[1]
	if ext == "blend":
		# Arquivo do Blender: abre e aplica os modificadores (geometry nodes,
		# espelhos) para sobrar só malha.
		bpy.ops.wm.open_mainfile(filepath=path)
		# Arquivo salvo em modo de edição ou de pose: volta para o modo objeto.
		active = bpy.context.view_layer.objects.active
		if active and active.mode != "OBJECT":
			bpy.ops.object.mode_set(mode="OBJECT")
		meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
		for o in meshes:
			o.hide_set(False)
		select(meshes)
		bpy.ops.object.convert(target="MESH")
		return
	bpy.ops.wm.read_factory_settings(use_empty=True)
	if ext == "obj" and cfg.get("obj_zup"):
		bpy.ops.wm.obj_import(filepath=path, forward_axis="Y", up_axis="Z")
	elif ext == "dae":
		bpy.ops.wm.collada_import(filepath=path)
	elif ext == "fbx":
		bpy.ops.import_scene.fbx(filepath=path)
	elif ext == "obj":
		bpy.ops.wm.obj_import(filepath=path)
	elif ext in ("glb", "gltf"):
		bpy.ops.import_scene.gltf(filepath=path)
	else:
		sys.exit("formato não suportado: " + path)


def select(objs):
	# Sem select_all: alguns .blend abrem num contexto em que ele não roda.
	for o in bpy.context.view_layer.objects:
		if o is not None:
			o.select_set(False)
	for o in objs:
		o.select_set(True)
	bpy.context.view_layer.objects.active = objs[0]


def bounds(objs):
	lo, hi = Vector((1e18,) * 3), Vector((-1e18,) * 3)
	for o in objs:
		for v in o.data.vertices:
			for i in range(3):
				lo[i] = min(lo[i], v.co[i])
				hi[i] = max(hi[i], v.co[i])
	return lo, hi


def solid_ground(objs, share=0.05):
	"""Chão de uma estrutura: a base mais baixa entre as peças soltas cuja
	caixa em planta cobre ao menos share (5%) da planta do modelo. Barras,
	placas e restos finos que o modelo original deixa abaixo da construção
	ficam enterrados em vez de levantá-la do chão."""
	import bmesh
	lo, hi = bounds(objs)
	footprint = max(1e-9, (hi.x - lo.x) * (hi.y - lo.y))
	best = None
	for o in objs:
		bm = bmesh.new()
		bm.from_mesh(o.data)
		bm.verts.ensure_lookup_table()
		seen = set()
		for start in bm.verts:
			if start.index in seen:
				continue
			stack, comp = [start], []
			seen.add(start.index)
			while stack:
				v = stack.pop()
				comp.append(v.co)
				for e in v.link_edges:
					w = e.other_vert(v)
					if w.index not in seen:
						seen.add(w.index)
						stack.append(w)
			area = (max(c.x for c in comp) - min(c.x for c in comp)) * (max(c.y for c in comp) - min(c.y for c in comp))
			if area >= share * footprint:
				z = min(c.z for c in comp)
				best = z if best is None else min(best, z)
		bm.free()
	return lo.z if best is None else best


def tri_count(o):
	return sum(len(p.vertices) - 2 for p in o.data.polygons)


# ---------------------------------------------------------------- materiais
# Camuflagem do exército: cores (lineares) e tamanho das manchas, em unidades do jogo.
CAMO = {
	"green": (0.062, 0.085, 0.034, 1.0),
	"brown": (0.115, 0.066, 0.031, 1.0),
	"black": (0.014, 0.016, 0.013, 1.0),
	"size": 5.0,
	# Luminância da pintura original: abaixo de "dark" não é pintura (pneu,
	# vidro, sombra); "paint" é o tom que vira a cor cheia da camuflagem.
	"dark": (0.035, 0.075), "paint": 0.17,
	# Ganho da camuflagem nos materiais de cor lisa (sem textura para sombrear).
	"flat": 1.6,
}


def camo_nodes(nodes, links, source, flat):
	"""Cor de camuflagem (manchas no espaço do objeto, sem emendas entre as
	ilhas do atlas) no lugar da cor de `source`. Devolve a saída a ligar."""
	coord = nodes.new("ShaderNodeTexCoord")

	def blotch(scale, threshold, offset):
		move = nodes.new("ShaderNodeMapping")
		move.inputs["Location"].default_value = (offset, offset * 0.7, offset * 1.3)
		links.new(coord.outputs["Object"], move.inputs["Vector"])
		noise = nodes.new("ShaderNodeTexNoise")
		noise.inputs["Scale"].default_value = scale
		noise.inputs["Detail"].default_value = 1.5
		noise.inputs["Roughness"].default_value = 0.45
		noise.inputs["Distortion"].default_value = 0.6
		links.new(move.outputs[0], noise.inputs["Vector"])
		cut = nodes.new("ShaderNodeMath")
		cut.operation = "GREATER_THAN"
		cut.inputs[1].default_value = threshold
		links.new(noise.outputs["Fac"], cut.inputs[0])
		return cut.outputs[0]

	two = nodes.new("ShaderNodeMixRGB")
	two.inputs["Color1"].default_value = CAMO["green"]
	two.inputs["Color2"].default_value = CAMO["brown"]
	links.new(blotch(1.0 / CAMO["size"], 0.53, 0.0), two.inputs["Fac"])
	three = nodes.new("ShaderNodeMixRGB")
	three.inputs["Color2"].default_value = CAMO["black"]
	links.new(two.outputs[0], three.inputs["Color1"])
	links.new(blotch(1.3 / CAMO["size"], 0.62, 37.0), three.inputs["Fac"])
	if flat:
		# Cor lisa: no tom da pintura bem iluminada das texturas (CAMO["flat"]).
		bright = nodes.new("ShaderNodeVectorMath")
		bright.operation = "SCALE"
		bright.inputs["Scale"].default_value = CAMO["flat"]
		links.new(three.outputs[0], bright.inputs[0])
		return bright.outputs[0]

	# Textura: a camuflagem cobre só a pintura (partes claras) e leva junto o
	# claro-escuro da textura original.
	lum = nodes.new("ShaderNodeRGBToBW")
	links.new(source, lum.inputs[0])
	gain = nodes.new("ShaderNodeMapRange")
	gain.inputs["From Min"].default_value = 0.0
	gain.inputs["From Max"].default_value = CAMO["paint"]
	gain.inputs["To Min"].default_value = 0.25
	gain.inputs["To Max"].default_value = 1.0
	gain.clamp = False
	links.new(lum.outputs[0], gain.inputs["Value"])
	limit = nodes.new("ShaderNodeMath")
	limit.operation = "MINIMUM"
	limit.inputs[1].default_value = 1.9
	links.new(gain.outputs[0], limit.inputs[0])
	shaded = nodes.new("ShaderNodeVectorMath")
	shaded.operation = "SCALE"
	links.new(three.outputs[0], shaded.inputs[0])
	links.new(limit.outputs[0], shaded.inputs["Scale"])
	mask = nodes.new("ShaderNodeMapRange")
	mask.inputs["From Min"].default_value = CAMO["dark"][0]
	mask.inputs["From Max"].default_value = CAMO["dark"][1]
	links.new(lum.outputs[0], mask.inputs["Value"])
	mix = nodes.new("ShaderNodeMixRGB")
	links.new(mask.outputs[0], mix.inputs["Fac"])
	links.new(source, mix.inputs["Color1"])
	links.new(shaded.outputs[0], mix.inputs["Color2"])
	return mix.outputs[0]


def find_texture(mat, patterns, texdir=None):
	"""Imagem ligada à cor base do material, ou a cor lisa dele."""
	color = (0.5, 0.5, 0.5, 1.0)
	image = None
	if mat.use_nodes:
		shader = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
		if shader:
			color = tuple(shader.inputs["Base Color"].default_value)
			todo = [l.from_node for l in shader.inputs["Base Color"].links]
			seen = set()
			while todo and not image:
				node = todo.pop(0)
				if node.name in seen:
					continue
				seen.add(node.name)
				if node.type == "TEX_IMAGE" and node.image:
					image = node.image
				todo += [l.from_node for i in node.inputs for l in i.links]
	else:
		color = tuple(mat.diffuse_color)
	if image and not image.packed_file and not os.path.isfile(bpy.path.abspath(image.filepath)):
		# O arquivo cita a textura com outro caminho: procura pelo nome em texdir
		# (o Sketchfab troca espaços por "_").
		name = os.path.basename(image.filepath.replace("\\", "/"))
		image = None
		stem = os.path.splitext(name)[0]
		# O Sketchfab troca espaços por "_" e converte .dds/.tga para .png (às
		# vezes guardando a extensão antiga: "x.tga.png").
		for candidate in (name, name.replace(" ", "_"), name + ".png", stem + ".png", stem + ".jpg", stem + ".jpeg"):
			path = os.path.join(WORK, texdir, candidate) if texdir else ""
			if os.path.isfile(path):
				image = bpy.data.images.load(path, check_existing=True)
				break
	if not image:
		base = re.sub(r"\.\d+$", "", mat.name)
		for pattern in patterns:
			for name in (base, base.lower(), base.capitalize()):
				# Dicionário: material -> arquivo, para nomes que não se parecem.
				if isinstance(pattern, dict):
					pattern = pattern.get(base, "")
				h = re.search(r"[0-9a-f]{8}", base)
				path = os.path.join(WORK, pattern.format(m=name, h=h.group(0) if h else name)) if pattern else ""
				if "*" in path:
					# Padrão com "*": o primeiro arquivo que casar, em ordem alfabética.
					path = next(iter(sorted(glob.glob(path))), "")
				if os.path.isfile(path):
					image = bpy.data.images.load(path, check_existing=True)
					break
			if image:
				break
	return image, color


def bake_material(mat, patterns, atlas, colors={}, texdir=None, camo=None, gain=1.0):
	"""Troca o material por: textura original (UV "src") -> emissão, com o
	atlas como destino do bake."""
	image, color = find_texture(mat, patterns, texdir)
	if not image:
		color = colors.get(re.sub(r"\.\d+$", "", mat.name), colors.get("*", color))
	mat.use_nodes = True
	nodes, links = mat.node_tree.nodes, mat.node_tree.links
	nodes.clear()
	painted = False
	out = nodes.new("ShaderNodeOutputMaterial")
	emit = nodes.new("ShaderNodeEmission")
	links.new(emit.outputs[0], out.inputs[0])
	if image:
		uv = nodes.new("ShaderNodeUVMap")
		uv.uv_map = "src"
		tex = nodes.new("ShaderNodeTexImage")
		# Alguns pacotes guardam brilho/especular no alfa da cor: o alfa não
		# pode escurecer a cor no bake.
		image.alpha_mode = "CHANNEL_PACKED"
		tex.image = image
		links.new(uv.outputs[0], tex.inputs[0])
		color_out = tex.outputs[0]
		if gain != 1.0:
			# "gain": clareia texturas escuras demais (feitas para luz especular forte).
			scale = nodes.new("ShaderNodeVectorMath")
			scale.operation = "SCALE"
			scale.inputs["Scale"].default_value = gain
			links.new(color_out, scale.inputs[0])
			color_out = scale.outputs[0]
		if camo is not None and camo.get("textured"):
			links.new(camo_nodes(nodes, links, color_out, False), emit.inputs[0])
		else:
			links.new(color_out, emit.inputs[0])
	elif camo is not None and 0.2126 * color[0] + 0.7152 * color[1] + 0.0722 * color[2] > 0.15:
		links.new(camo_nodes(nodes, links, None, True), emit.inputs[0])
		painted = True
	else:
		emit.inputs[0].default_value = color
	target = nodes.new("ShaderNodeTexImage")
	target.image = atlas
	nodes.active = target
	if painted:
		return "camuflagem"
	if image and camo is not None and camo.get("textured"):
		return image.name + " + camuflagem"
	return image.name if image else "cor lisa (%.2f %.2f %.2f)" % color[:3]


# ------------------------------------------------------------------- malhas
def prepare(cfg):
	"""Objetos de malha com a transformação incorporada; devolve as fichas."""
	scene = bpy.context.scene
	infos = []
	fix = cfg.get("matrix", Matrix.Identity(4))
	for o in list(scene.objects):
		if o.type != "MESH":
			continue
		anc, p = [], o.parent
		while p:
			anc.append(p.name)
			p = p.parent
		world = fix @ o.matrix_world
		if o.data.users > 1:
			o.data = o.data.copy()
		infos.append({"obj": o, "name": o.name, "anc": anc, "world": world,
			"mats": [m.name for m in o.data.materials if m]})
	for i in infos:
		o = i["obj"]
		o.parent = None
		o.modifiers.clear()
		if o.data.shape_keys:
			# Formas extras (expressões, morfos): fica a base; o Decimate não
			# roda em malha com shape keys.
			o.shape_key_clear()
		o.data.transform(i["world"])
		if i["world"].determinant() < 0:
			o.data.flip_normals()
		o.matrix_world = Matrix.Identity(4)
		# Um só UV, chamado "src", para as malhas poderem ser juntadas.
		layers = o.data.uv_layers
		keep = next((l for l in layers if l.active_render), layers[0] if layers else None)
		for l in [l for l in layers if l != keep]:
			layers.remove(l)
		if not layers:
			layers.new(name="src")
		layers[0].name = "src"
		i["lo"], i["hi"] = bounds([o])
	for o in [o for o in scene.objects if o.type != "MESH"]:
		bpy.data.objects.remove(o, do_unlink=True)
	return infos


def clean(o, weld, small):
	"""Solda vértices coincidentes e apaga as peças soltas pequenas."""
	bm = bmesh.new()
	bm.from_mesh(o.data)
	bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld)
	for v in bm.verts:
		v.tag = False
	kill = []
	for start in bm.verts:
		if start.tag:
			continue
		start.tag = True
		island, stack = [], [start]
		lo, hi = start.co.copy(), start.co.copy()
		while stack:
			v = stack.pop()
			island.append(v)
			for i in range(3):
				lo[i] = min(lo[i], v.co[i])
				hi[i] = max(hi[i], v.co[i])
			for e in v.link_edges:
				w = e.other_vert(v)
				if not w.tag:
					w.tag = True
					stack.append(w)
		if (hi - lo).length < small or not any(v.link_faces for v in island):
			kill += island
	if kill:
		bmesh.ops.delete(bm, geom=kill, context="VERTS")
	bmesh.ops.triangulate(bm, faces=bm.faces)
	bm.to_mesh(o.data)
	bm.free()


def fix_faces(o):
	"""Faces viradas para dentro somem no jogo (ele não desenha o lado de trás).
	Peças fechadas: normais recalculadas para fora. Peças abertas (chapas,
	treliças, bandeiras, de face única nos kits do Dawn of War): ganham a face
	do outro lado. Devolve (faces viradas, faces duplicadas)."""
	bm = bmesh.new()
	bm.from_mesh(o.data)
	bm.faces.ensure_lookup_table()
	before = {f.index: f.normal.copy() for f in bm.faces}
	bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
	flipped = sum(1 for f in bm.faces if f.normal.dot(before[f.index]) < 0)
	seen, open_faces = set(), []
	for start in bm.faces:
		if start in seen:
			continue
		island, todo = [], [start]
		seen.add(start)
		while todo:
			f = todo.pop()
			island.append(f)
			for e in f.edges:
				for g in e.link_faces:
					if g not in seen:
						seen.add(g)
						todo.append(g)
		if any(e.is_boundary or not e.is_manifold for f in island for e in f.edges):
			open_faces += island
	if open_faces:
		copies = bmesh.ops.duplicate(bm, geom=open_faces)["geom"]
		bmesh.ops.reverse_faces(bm, faces=[g for g in copies if isinstance(g, bmesh.types.BMFace)])
	bm.to_mesh(o.data)
	bm.free()
	return flipped, len(open_faces)


def dissolve_planar(o, degrees):
	"""Funde as faces quase coplanares e triangula de novo."""
	select([o])
	mod = o.modifiers.new("planar", "DECIMATE")
	mod.decimate_type = "DISSOLVE"
	mod.angle_limit = math.radians(degrees)
	mod.delimit = {"UV"}
	bpy.ops.object.modifier_apply(modifier=mod.name)
	bm = bmesh.new()
	bm.from_mesh(o.data)
	bmesh.ops.triangulate(bm, faces=bm.faces)
	bm.to_mesh(o.data)
	bm.free()


def decimate(group, limit, floor):
	"""Reduz as peças de uma parte até somarem ~limit triângulos. Cada peça é
	reduzida sozinha e fica com pelo menos floor triângulos: juntas, as peças
	planas e finas (estabilizadores, antenas) sumiriam primeiro."""
	counts = {o.name: tri_count(o) for o in group}
	total = sum(counts.values())
	spare = sum(min(c, floor) for c in counts.values())
	ratio = 1.0 if total <= limit else max(0.0, (limit - spare) / max(1, total - spare))
	for o in group:
		count = counts[o.name]
		target = min(count, floor) + ratio * (count - min(count, floor))
		# Em etapas de no máximo 4x: de uma vez só, uma redução grande
		# (173 mil -> 6 mil) colapsa peças inteiras.
		for _ in range(8):
			now = tri_count(o)
			if now <= target * 1.05:
				break
			select([o])
			mod = o.modifiers.new("dec", "DECIMATE")
			mod.ratio = max(target / now, 0.25)
			bpy.ops.object.modifier_apply(modifier=mod.name)
	return total


def only_triangles(o):
	"""Deixa só triângulos: apaga faces degeneradas e as arestas e vértices
	sem face que o Decimate deixa para trás. O Blender exporta aresta solta
	como <lines>, e o jogo recusa a malha ("mesh is made of triangles")."""
	bm = bmesh.new()
	bm.from_mesh(o.data)
	bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges)
	bmesh.ops.triangulate(bm, faces=bm.faces)
	loose = [e for e in bm.edges if not e.link_faces]
	if loose:
		bmesh.ops.delete(bm, geom=loose, context="EDGES")
	loose = [v for v in bm.verts if not v.link_faces]
	if loose:
		bmesh.ops.delete(bm, geom=loose, context="VERTS")
	bm.to_mesh(o.data)
	bm.free()


def shell(o, voxel, limit):
	"""Casca nova do objeto: Remesh por voxels, sem as cascas internas (o
	interior oco vira uma superfície virada para dentro, de volume negativo),
	reduzida a limit triângulos. Devolve o objeto novo; o original fica para
	servir de fonte das cores."""
	low = o.copy()
	low.data = o.data.copy()
	bpy.context.scene.collection.objects.link(low)
	select([low])
	mod = low.modifiers.new("remesh", "REMESH")
	mod.mode = "VOXEL"
	mod.voxel_size = voxel
	mod.adaptivity = 0.0
	bpy.ops.object.modifier_apply(modifier=mod.name)

	bm = bmesh.new()
	bm.from_mesh(low.data)
	bmesh.ops.triangulate(bm, faces=bm.faces)
	for v in bm.verts:
		v.tag = False
	kill = []
	for start in bm.verts:
		if start.tag:
			continue
		start.tag = True
		island, stack = [], [start]
		while stack:
			v = stack.pop()
			island.append(v)
			for e in v.link_edges:
				w = e.other_vert(v)
				if not w.tag:
					w.tag = True
					stack.append(w)
		faces = {f for v in island for f in v.link_faces}
		volume = sum(f.verts[0].co.dot(f.verts[1].co.cross(f.verts[2].co)) for f in faces) / 6.0
		if volume <= 0:
			kill += island
	if kill:
		bmesh.ops.delete(bm, geom=kill, context="VERTS")
	bm.to_mesh(low.data)
	bm.free()
	low.data.materials.clear()
	while low.data.uv_layers:
		low.data.uv_layers.remove(low.data.uv_layers[0])
	decimate([low], limit, 0)
	return low


# Concreto: cor e variação das manchas (em unidades de textura).
CONCRETE = {"color": (0.74, 0.72, 0.68), "low": 0.62, "high": 1.12, "lift": 0.45}


def concrete(atlas, amount):
	"""Clareia o atlas e puxa a pintura para concreto: o tom de cinza da cor
	original (com as sombras levantadas, gama CONCRETE["lift"]) vira o claro-
	escuro de um cinza de concreto, com manchas suaves. As partes coloridas
	(luzes, detalhes pintados) ficam mais perto da cor original."""
	import numpy as np
	w, h = atlas.size
	px = np.array(atlas.pixels[:], dtype=np.float32).reshape(h, w, 4)
	rgb = px[..., :3]
	lum = rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
	# Saturação relativa (a do HSV): nas texturas escuras do Dawn of War um
	# vermelho escuro tem pouca diferença absoluta entre os canais, mas é cor.
	top = rgb.max(axis=2)
	sat = (top - rgb.min(axis=2)) / np.maximum(top, 1e-4)
	shade = CONCRETE["low"] + (CONCRETE["high"] - CONCRETE["low"]) * np.clip(lum, 0, 1) ** CONCRETE["lift"]
	# Manchas: ruído suave de baixa frequência (soma de senos), sem emendas visíveis.
	y, x = np.mgrid[0:h, 0:w].astype(np.float32) / max(w, h)
	stain = 1.0 + 0.06 * (np.sin(x * 23.0 + np.sin(y * 9.0) * 2.0) * np.sin(y * 19.0 + np.cos(x * 7.0) * 2.0))
	grey = np.array(CONCRETE["color"], dtype=np.float32) * (shade * stain)[..., None]
	# Cor de verdade: saturação alta e não quase preta. Essas partes ficam com a
	# cor original, só mais claras.
	keep = (np.clip((sat - 0.28) * 3.0, 0, 1) * np.clip((top - 0.04) * 12.0, 0, 1))[..., None]
	mix = amount * (1.0 - keep)
	bright = np.clip(rgb * (1.0 + amount), 0, 1)
	px[..., :3] = np.clip(bright * (1.0 - mix) + grey * mix, 0, 1)
	atlas.pixels[:] = px.ravel()
	atlas.update()


def unwrap_and_bake(objs, cfg, model, path, sources={}):
	size = cfg["atlas"]
	atlas = bpy.data.images.new(CIV + "_" + model, size, size, alpha=False)
	atlas.generated_color = (0.2, 0.22, 0.17, 1.0)
	used = {}
	# Destino do bake nas cascas refeitas (remesh): material só com o atlas.
	target = bpy.data.materials.new("destino_do_bake")
	target.use_nodes = True
	node = target.node_tree.nodes.new("ShaderNodeTexImage")
	node.image = atlas
	target.node_tree.nodes.active = node
	for o in objs + list(sources.values()):
		if o in objs and o.name in sources:
			o.data.materials.append(target)
		elif not o.data.materials:
			o.data.materials.append(bpy.data.materials.new("sem_material"))
		for mat in o.data.materials:
			if mat and mat != target and mat.name not in used:
				used[mat.name] = bake_material(mat, cfg.get("tex", []), atlas, cfg.get("colors", {}), cfg.get("texdir"), cfg.get("camo"), cfg.get("gain", 1.0))
		if o in objs:
			layer = o.data.uv_layers.new(name="atlas")
			o.data.uv_layers.active = layer
	for name, source in sorted(used.items()):
		log("   material", name, "<-", source)
	select(objs)
	bpy.ops.object.mode_set(mode="EDIT")
	bpy.ops.mesh.select_all(action="SELECT")
	bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0)
	bpy.ops.uv.select_all(action="SELECT")
	bpy.ops.uv.pack_islands(margin=4.0 / size)
	bpy.ops.object.mode_set(mode="OBJECT")

	scene = bpy.context.scene
	scene.render.engine = "CYCLES"
	scene.cycles.device = "CPU"
	scene.cycles.samples = 1
	direct = [o for o in objs if o.name not in sources]
	if direct:
		select(direct)
		bpy.ops.object.bake(type="EMIT", use_clear=False, margin=4)
	for o in objs:
		if o.name in sources:
			# Casca refeita: copia a cor do modelo original, por raios.
			reach = cfg["voxel"] * 3
			select([sources[o.name], o])
			bpy.context.view_layer.objects.active = o
			bpy.ops.object.bake(type="EMIT", use_clear=False, margin=4, use_selected_to_active=True,
				cage_extrusion=reach, max_ray_distance=reach * 2)
	for source in sources.values():
		bpy.data.objects.remove(source, do_unlink=True)
	if cfg.get("concrete"):
		concrete(atlas, cfg["concrete"])
	os.makedirs(os.path.dirname(path), exist_ok=True)
	atlas.filepath_raw = path
	atlas.file_format = "PNG"
	atlas.save()

	final = bpy.data.materials.new(CIV + "_" + model)
	final.use_nodes = True
	tex = final.node_tree.nodes.new("ShaderNodeTexImage")
	tex.image = atlas
	shader = next(n for n in final.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
	final.node_tree.links.new(tex.outputs[0], shader.inputs["Base Color"])
	for o in objs:
		if "src" in o.data.uv_layers:
			o.data.uv_layers.remove(o.data.uv_layers["src"])
		o.data.uv_layers[0].name = "UVMap"
		o.data.materials.clear()
		o.data.materials.append(final)


def add_prop(parent, name, pos):
	e = bpy.data.objects.new("prop_" + name, None)
	e.empty_display_size = 0.5
	bpy.context.scene.collection.objects.link(e)
	e.parent = parent
	e.location = pos
	return [round(c, 3) for c in pos]


def muzzle(o):
	"""Centro dos vértices mais à frente (boca do cano)."""
	ymin = min(v.co.y for v in o.data.vertices)
	ymax = max(v.co.y for v in o.data.vertices)
	front = [v.co for v in o.data.vertices if v.co.y < ymin + 0.01 * (ymax - ymin)]
	return sum(front, Vector()) / len(front)


def roof(o, x, y):
	tree = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
	hit = tree.ray_cast(Vector((x, y, 1000)), Vector((0, 0, -1)))
	return hit[0].z if hit[0] else None


def props_for(cfg, hull, name, o, is_turret):
	lo, hi = bounds([o])
	size = hi - lo
	out = {}
	kind = cfg["kind"]
	if kind == "none" or name in cfg.get("rotors", {}):
		return out
	if kind == "rifle":
		tip = muzzle(o)
		out["shoot"] = add_prop(o, "shoot", tip)
		out["projectile"] = add_prop(o, "projectile", tip)
	elif is_turret:
		out["projectile"] = add_prop(o, "projectile", muzzle(o))
		for point, pos in cfg.get("split", {}).get(name, {}).get("props", {}).items():
			out[point] = add_prop(o, point, Vector(pos))
	elif kind == "ship":
		# Navio: disparo na proa, acima do convés; esteira na popa, na água.
		out["projectile"] = add_prop(o, "projectile", Vector((0, lo.y * 0.6, max(hi.z * 0.3, 1.0))))
		out["wake"] = add_prop(o, "wake", Vector((0, hi.y * 0.95, 0)))
	elif kind == "ground":
		# Poeira nas rodas/lagartas de trás (como prop_w_01/w_02 do mars_wars).
		out["w_01"] = add_prop(o, "w_01", Vector((hi.x * 0.85, hi.y * 0.6, 0)))
		out["w_02"] = add_prop(o, "w_02", Vector((lo.x * 0.85, hi.y * 0.6, 0)))
		if cfg.get("gun_on_roof"):
			out["projectile"] = add_prop(o, "projectile", Vector((0, lo.y * 0.1, hi.z)))
		elif cfg.get("muzzle"):
			# Canhão sem torre separada: o disparo sai da boca do cano.
			out["projectile"] = add_prop(o, "projectile", muzzle(o))
	else:
		# Aeronave: disparo sob o nariz, armas sob as asas, rastro atrás.
		out["projectile"] = add_prop(o, "projectile", Vector((0, lo.y * 0.55, lo.z + size.z * 0.3)))
		out["weapons_01"] = add_prop(o, "weapons_01", Vector((hi.x * 0.45, 0, lo.z + size.z * 0.3)))
		out["weapons_02"] = add_prop(o, "weapons_02", Vector((lo.x * 0.45, 0, lo.z + size.z * 0.3)))
		out["engine"] = add_prop(o, "engine", Vector((0, hi.y * 0.9, lo.z + size.z * 0.4)))
		if kind == "cargo":
			# Rampa traseira: de onde sai a carga lançada.
			out["drop"] = add_prop(o, "drop", Vector((0, hi.y * 0.55, lo.z + size.z * 0.15)))
	return out


def export(o, path):
	os.makedirs(os.path.dirname(path), exist_ok=True)
	select([o] + list(o.children))
	bpy.ops.wm.collada_export(filepath=path, selected=True, include_children=True,
		apply_modifiers=True, triangulate=True, use_texture_copies=False)
	text = open(path, encoding="utf-8").read()
	other = sorted(set(re.findall(r"<(lines|linestrips|polylist|polygons|tristrips|trifans)[ >]", text)))
	if other or text.count("<triangles") != 1:
		sys.exit("%s: o jogo só aceita um bloco <triangles>; achei %s e %d <triangles>"
			% (path, other, text.count("<triangles")))


def split_part(hull, part, split, report):
	"""Tira do casco, já reduzido, as peças soltas que cabem inteiras na caixa
	split["box"] (unidades do jogo) e faz delas uma torre: origem no eixo
	split["pivot"] (x, y), com z = 0 na base. Para armas que o modelo traz
	fundidas no casco (a metralhadora do teto do LMV)."""
	(x0, y0, z0), (x1, y1, z1) = split["box"]
	bm = bmesh.new()
	bm.from_mesh(hull.data)
	bm.faces.ensure_lookup_table()
	inside = set()
	seen = set()
	for start in bm.faces:
		if start in seen:
			continue
		island, todo = [], [start]
		seen.add(start)
		while todo:
			f = todo.pop()
			island.append(f)
			for e in f.edges:
				for other in e.link_faces:
					if other not in seen:
						seen.add(other)
						todo.append(other)
		verts = {v for f in island for v in f.verts}
		if all(x0 <= v.co.x <= x1 and y0 <= v.co.y <= y1 and z0 <= v.co.z <= z1 for v in verts):
			inside.update(f.index for f in island)
	bm.free()
	if not inside:
		sys.exit("%s: nenhuma peça dentro da caixa %s" % (part, split["box"]))
	# Os índices das faces do bmesh são os dos polígonos da malha.
	for poly in hull.data.polygons:
		poly.select = poly.index in inside
	for edge in hull.data.edges:
		edge.select = False
	for vert in hull.data.vertices:
		vert.select = False
	select([hull])
	bpy.ops.object.mode_set(mode="EDIT")
	bpy.ops.mesh.separate(type="SELECTED")
	bpy.ops.object.mode_set(mode="OBJECT")
	o = next(obj for obj in bpy.context.selected_objects if obj != hull)
	o.name = o.data.name = part
	plo, phi = bounds([o])
	pivot = Vector((split["pivot"][0], split["pivot"][1], plo.z))
	o.data.transform(Matrix.Translation(-pivot))
	report[part] = {"tris_original": tri_count(o), "tris": tri_count(o), "mount": [round(c, 3) for c in pivot]}
	report[hull.name]["tris"] = tri_count(hull)
	log("   %s separada do casco: %d tris, eixo em %s" % (part, tri_count(o), [round(c, 2) for c in pivot]))
	return o


def build(model, cfg):
	# Civ do modelo: pastas art/meshes/<cat>/<civ>/ e art/textures/skins/<cat>/<civ>/.
	global CIV
	CIV = cfg.get("civ", "imperial")
	log("=====", model)
	if "flatten" in cfg:
		source, fraction = cfg["flatten"]
		target = os.path.join(WORK, cfg["src"])
		if not os.path.isfile(target) or os.path.getmtime(target) < os.path.getmtime(os.path.join(WORK, source)):
			sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
			import dae_flatten
			log("   achatando", source, dae_flatten.flatten(os.path.join(WORK, source), target, fraction))
	load(os.path.join(WORK, cfg["src"]), cfg)
	infos = prepare(cfg)
	if cfg.get("drop_materials"):
		# Faces de materiais descartados (peças que dividem o objeto com outras).
		for i in infos:
			o = i["obj"]
			bad = {n for n, m in enumerate(o.data.materials) if m and re.sub(r"\.\d+$", "", m.name) in cfg["drop_materials"]}
			if not bad:
				continue
			bm = bmesh.new()
			bm.from_mesh(o.data)
			bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in bad], context="FACES")
			bm.to_mesh(o.data)
			bm.free()
	hull = cfg.get("hull", model)
	parts = cfg.get("parts", [])
	for i in infos:
		i["part"] = next((p for p, test in parts if test(i)), hull)

	if cfg.get("align"):
		# Arma girada no arquivo: o eixo mais comprido no plano XY (análise de
		# componentes principais dos vértices) vai para Y; "align" = -1 vira a
		# ponta para o outro lado.
		import numpy as np
		kept = [i for i in infos if not (cfg.get("drop") and cfg["drop"](i))]
		pts = np.array([(v.co.x, v.co.y) for i in kept for v in i["obj"].data.vertices])
		pts -= pts.mean(axis=0)
		_, vecs = np.linalg.eigh(pts.T @ pts)
		ax, ay = vecs[:, -1]
		angle = math.atan2(ax, ay) + (math.pi if cfg["align"] == -1 else 0.0)
		turn = Matrix.Rotation(angle, 4, "Z")
		for i in infos:
			i["obj"].data.transform(turn)
			i["lo"], i["hi"] = bounds([i["obj"]])
		log("   alinhado: girado %.1f graus" % math.degrees(angle))

	if cfg.get("melee"):
		# Arma de corpo a corpo: as espadas do jogo têm a lâmina para cima
		# (+Z aqui, +Y no jogo), não para a frente como o cano dos fuzis. A
		# ponta, já em -Y, vai para +Z.
		turn = Matrix.Rotation(math.radians(-90), 4, "X")
		for i in infos:
			i["obj"].data.transform(turn)
			i["lo"], i["hi"] = bounds([i["obj"]])

	fit = None
	if "fit" in cfg:
		# Capacete: escala pela largura da peça de referência.
		test, width, top = cfg["fit"]
		lo, hi = bounds([i["obj"] for i in infos if test(i) and not (cfg.get("drop") and cfg["drop"](i))])
		scale = width / (hi.x - lo.x)
		# O centro fica um pouco à frente do ponto "helmet", como nos capacetes do jogo.
		fit = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2 + 0.02 / scale, hi.z - top / scale))
	else:
		# Escala: mede em Y o casco, tudo, ou um objeto de referência.
		what, meters, k = cfg["scale"][:3]
		axis = cfg["scale"][3] if len(cfg["scale"]) > 3 else 1
		# "all": só o que fica (nos kits, o arquivo traz outros prédios, descartados).
		kept = [i for i in infos if not (cfg.get("drop") and cfg["drop"](i))]
		ref = [i for i in (kept if what == "all" else infos)
			if what == "all" or (what == "hull" and i["part"] == hull) or i["name"] == what]
		lo, hi = bounds([i["obj"] for i in ref])
		extent = max(hi[0] - lo[0], hi[1] - lo[1]) if axis == "xy" else hi[axis] - lo[axis]
		scale = meters * k / extent

	drop = cfg.get("drop")
	for i in [i for i in infos if drop and drop(i)]:
		bpy.data.objects.remove(i["obj"], do_unlink=True)
		infos.remove(i)

	# Eixo da torre, antes de juntar as malhas.
	pivots = {}
	for part, test in cfg.get("pivot", {}).items():
		plo, phi = bounds([i["obj"] for i in infos if test(i)])
		pivots[part] = (plo + phi) / 2

	for part in cfg.get("straighten", []):
		group = [i["obj"] for i in infos if i["part"] == part]
		plo, phi = bounds(group)
		# Eixo: centro da base da torre (os 15% mais baixos).
		low = [v.co for o in group for v in o.data.vertices if v.co.z < plo.z + 0.15 * (phi.z - plo.z)]
		axis = Vector((sum(v.x for v in low) / len(low), sum(v.y for v in low) / len(low), 0))
		tip = max((v.co for o in group for v in o.data.vertices), key=lambda c: (c.x - axis.x) ** 2 + (c.y - axis.y) ** 2)
		angle = math.atan2(tip.x - axis.x, -(tip.y - axis.y))
		turn = Matrix.Translation(axis) @ Matrix.Rotation(angle, 4, "Z") @ Matrix.Translation(-axis)
		for o in group:
			o.data.transform(turn)
		pivots[part] = axis
		log("   %s girada %.1f graus para alinhar com a frente" % (part, math.degrees(angle)))
	for part, (x, y) in cfg.get("pivot_at", {}).items():
		pivots[part] = Vector((x, y, 0))
	targets = {part: Vector((x, y, 0)) for part, (x, y) in cfg.get("mount_at", {}).items()}

	# Origem: centro do casco (ou do modelo) no chão.
	if fit:
		origin = fit
	elif cfg.get("turret_only"):
		origin = Vector((pivots[hull].x, pivots[hull].y, 0))
	else:
		base = [i["obj"] for i in infos if i["part"] == hull]
		blo, bhi = bounds(base)
		alo, _ = bounds([i["obj"] for i in infos])
		if "ground" in cfg:
			ground = cfg["ground"]
		elif cfg.get("cat") == "structural" and not cfg.get("lowest_ground"):
			ground = solid_ground([i["obj"] for i in infos])
			if ground - alo.z > 1e-6:
				log("   chão na base das peças grandes: %.3f (unidades do original) acima do ponto mais baixo; restos finos ficam enterrados" % (ground - alo.z))
		else:
			ground = alo.z
		origin = Vector(((blo.x + bhi.x) / 2, (blo.y + bhi.y) / 2, ground))
		if cfg.get("center"):
			origin.z = (blo.z + bhi.z) / 2
		if "origin_at" in cfg:
			fx, fy, fz = cfg["origin_at"]
			origin = Vector((blo.x + (bhi.x - blo.x) * fx, blo.y + (bhi.y - blo.y) * fy, blo.z + (bhi.z - blo.z) * fz))
	place = Matrix.Scale(scale, 4) @ Matrix.Translation(-origin)
	for i in infos:
		i["obj"].data.transform(place)
	pivots = {p: place @ v for p, v in pivots.items()}
	targets = {p: place @ v for p, v in targets.items()}

	alo, ahi = bounds([i["obj"] for i in infos])
	length = ahi.y - alo.y
	for i in infos:
		clean(i["obj"], 1e-5 * length, cfg.get("small", SMALL) * length)
	for i in [i for i in infos if not i["obj"].data.polygons]:
		bpy.data.objects.remove(i["obj"], do_unlink=True)
		infos.remove(i)

	objs, report, sources = {}, {}, {}
	for part in [hull] + [p for p, _ in parts]:
		group = [i["obj"] for i in infos if i["part"] == part]
		if not group:
			sys.exit("%s: parte %s vazia" % (model, part))
		if cfg.get("planar"):
			before_planar = sum(tri_count(o) for o in group)
			for o in group:
				dissolve_planar(o, cfg["planar"])
			log("   faces coplanares fundidas: %d -> %d tris" % (before_planar, sum(tri_count(o) for o in group)))
		if cfg.get("remesh"):
			# A casca é refeita depois de juntar: as peças ficam inteiras.
			before = sum(tri_count(o) for o in group)
		elif not cfg.get("join_first"):
			before = decimate(group, cfg["tris"][part], cfg.get("floor", FLOOR))
		select(group)
		if len(group) > 1:
			bpy.ops.object.join()
		o = bpy.context.view_layer.objects.active
		if cfg.get("join_first"):
			before = decimate([o], cfg["tris"][part], 0)
		elif tri_count(o) > cfg["tris"][part] * 1.1 and not cfg.get("remesh"):
			# Muitas peças (modelos do SketchUp): o mínimo por peça estoura o
			# limite. Segunda redução, na malha já unida e soldada.
			clean(o, 1e-5 * length, 0.0)
			decimate([o], cfg["tris"][part], 0)
		if cfg.get("remesh"):
			cfg["voxel"] = length / cfg["remesh"]
			o.name = part + "_original"
			sources[part] = o
			o = shell(o, cfg["voxel"], cfg["tris"][part])
		o.name = o.data.name = part
		objs[part] = o
		only_triangles(o)
		if cfg.get("fix_faces"):
			flipped, doubled = fix_faces(o)
			log("   faces: %d viradas para fora, %d de peças abertas com face dupla" % (flipped, doubled))
		if cfg.get("double_sided"):
			# Chapas de um lado só (pernas finas, carenagens abertas): o jogo
			# não desenha o avesso, então cada face ganha uma cópia virada.
			bm = bmesh.new()
			bm.from_mesh(o.data)
			copies = bmesh.ops.duplicate(bm, geom=list(bm.faces))["geom"]
			bmesh.ops.reverse_faces(bm, faces=[g for g in copies if isinstance(g, bmesh.types.BMFace)])
			bm.to_mesh(o.data)
			bm.free()
		entry = {"tris_original": before, "tris": tri_count(o)}
		if part != hull or cfg.get("turret_only", False):
			# Origem da torre: eixo de giro, com z = 0 na base dela.
			plo, phi = bounds([o])
			pivot = pivots.get(part, (plo + phi) / 2)
			o.data.transform(Matrix.Translation(-Vector((pivot.x, pivot.y, plo.z))))
			# Onde a torre fica no casco: no lugar original ou em mount_at.
			target = targets.get(part, pivot)
			mount = Vector((target.x, target.y, plo.z))
			entry["mount"] = [round(c, 3) for c in mount]
		report[part] = entry
		select([o])
		bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))

	for part, split in cfg.get("split", {}).items():
		objs[part] = split_part(objs[hull], part, split, report)

	cat = cfg.get("cat", "vehicle")
	texture = os.path.join(MOD, "art", "textures", "skins", cat, CIV, model + ".png")
	unwrap_and_bake(list(objs.values()), cfg, model, texture, sources)

	for part, o in objs.items():
		entry = report[part]
		is_turret = "mount" in entry
		lo, hi = bounds([o])
		entry["min"] = [round(c, 3) for c in lo]
		entry["max"] = [round(c, 3) for c in hi]
		entry["props"] = props_for(cfg, hull, part, o, is_turret)
		if not is_turret and cfg.get("rotor_point"):
			# Ponto "rotor" no vértice mais alto (o topo do mastro), para um rotor de outro actor.
			top = max(o.data.vertices, key=lambda v: v.co.z).co
			entry["props"]["rotor"] = add_prop(o, "rotor", Vector((0.0, top.y, top.z)))
		if not is_turret:
			for rotor, point in cfg.get("rotors", {}).items():
				entry["props"][point] = add_prop(o, point, Vector(report[rotor]["mount"]))
		entry["texture"] = "%s/%s/%s.png" % (cat, CIV, model)
		entry["mesh"] = "%s/%s/%s.dae" % (cat, CIV, part)
		if not is_turret:
			for label, frac in cfg.get("probe", {}).items():
				y = lo.y + frac * (hi.y - lo.y)
				z = roof(o, 0.0, y)
				entry.setdefault("probe", {})[label] = [0.0, round(y, 3), round(z, 3) if z is not None else None]
		export(o, os.path.join(MOD, "art", "meshes", cat, CIV, part + ".dae"))
		log("  ", part, "%d -> %d tris" % (entry["tris_original"], entry["tris"]),
			"caixa", entry["min"], entry["max"], "mount", entry.get("mount"))
	return report


def main():
	done = {}
	for model, cfg in MODELS.items():
		if ONLY and model not in ONLY:
			continue
		done.update(build(model, cfg))
	# Relido agora: outra exportação (rig_infantry.py) pode ter gravado nele.
	report = json.load(open(REPORT, encoding="utf-8")) if os.path.isfile(REPORT) else {}
	report.update(done)
	with open(REPORT, "w", encoding="utf-8") as f:
		json.dump(report, f, indent="\t", sort_keys=True)
		f.write("\n")
	log("relatório:", REPORT)


if __name__ == "__main__":
	main()
