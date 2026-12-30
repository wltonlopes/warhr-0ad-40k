"""Cidade Colmeia (mapa "Hive City"): terrenos, peças e a planta do mapa.

Referência: as pranchas do usuário em refs/hive/atlas/ (planta tática, montagem
dos setores, texturas e transições). Grava:
  - terrenos: art/textures/terrain/types/warhr_hive/<nome>.png (+ _norm, _spec,
    feitos aqui a partir da cor) e art/terrains/warhr_hive/<nome>.xml, das
    texturas de solo do usuário em refs/hive/terrain/;
  - peças (modelos de tools/models/tripo_kits.py): art/actors/props/hive/<nome>.xml
    e simulation/templates/gaia/w40k/hive/<nome>.xml;
  - a planta: maps/random/w40k/hive_city_plan.json, lida pelo script do mapa
    (maps/random/w40k/hive_city.js), e o desenho dela para as prévias (plan_image).

Uso: python3 tools/dow/gen_hive.py   (gen_maps.py chama)
"""
import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MARK = "Gerado por tools/dow/gen_hive.py"
REPORT = json.load(open(os.path.join(MOD, "tools", "models", "export_report.json"), encoding="utf-8"))
T = "gaia/w40k/hive/"


def write(rel, text):
	path = os.path.join(MOD, rel)
	os.makedirs(os.path.dirname(path), exist_ok=True)
	with open(path, "w", encoding="utf-8") as f:
		f.write(text)


# ------------------------------------------------------------------ terrenos
# nome: (arquivo do usuário em refs/hive/terrain/, metros por repetição, giro, brilho do metal, relevo do normal)
TERRAINS = {
	"warhr_hive_gothic": ("Pavimento gótico de pedra desgastada-2.png", 28, 0, 0.25, 2.5),
	"warhr_hive_basalt": ("Calçamento de basalto da cidade-colmeia-3.png", 14, 0, 0.2, 3.0),
	"warhr_hive_concrete": ("Pavimento de concreto rachado com faixas ocres-6.png", 26, 0, 0.2, 2.0),
	# o mesmo concreto com as faixas no outro sentido (avenidas leste-oeste)
	"warhr_hive_concrete_ew": ("Pavimento de concreto rachado com faixas ocres-6.png", 26, 90, 0.2, 2.0),
	"warhr_hive_metal": ("Piso industrial de placas metálicas-1.png", 20, 0, 0.6, 2.5),
	"warhr_hive_grate": ("Passarela de ferro da subcidade-5.png", 12, 0, 0.7, 4.0),
	"warhr_hive_grate_ew": ("Passarela de ferro da subcidade-5.png", 12, 90, 0.7, 4.0),
	"warhr_hive_soot": ("Pavimento industrial rachado e coberto de fuligem-4.png", 30, 0, 0.15, 3.0),
}


def terrains():
	src_dir = os.path.join(MOD, "refs", "hive", "terrain")
	out_dir = os.path.join(MOD, "art", "textures", "terrain", "types", "warhr_hive")
	os.makedirs(out_dir, exist_ok=True)
	done = {}
	for name, (src, size, angle, metal, bump) in TERRAINS.items():
		tex = done.get(src)
		if not tex:
			tex = name
			done[src] = tex
			base = os.path.join(out_dir, tex + ".png")
			path = os.path.join(src_dir, src)
			if os.path.isfile(path):
				img = Image.open(path).convert("RGB").resize((1024, 1024), Image.LANCZOS)
				img.save(base)
				# normal (espaço tangente) da luminância, specular cinza
				lum = np.asarray(img.convert("L").filter(ImageFilter.GaussianBlur(1.2)), dtype=float) / 255
				gy, gx = np.gradient(lum)
				nx, ny, nz = -gx * bump * 8, gy * bump * 8, np.ones_like(lum)
				n = np.sqrt(nx * nx + ny * ny + nz * nz)
				norm = np.stack([nx / n, ny / n, nz / n], -1) * 0.5 + 0.5
				Image.fromarray((norm * 255).astype(np.uint8)).save(os.path.join(out_dir, tex + "_norm.png"))
				spec = np.clip(lum * metal * 255 + 20, 0, 255).astype(np.uint8)
				Image.fromarray(np.stack([spec] * 3, -1)).save(os.path.join(out_dir, tex + "_spec.png"))
			elif not os.path.isfile(base):
				raise SystemExit("falta a textura %s (refs/hive/terrain/%s)" % (base, src))
		write("art/terrains/warhr_hive/%s.xml" % name, """<?xml version="1.0" encoding="utf-8"?>
<!-- %s (textura do usuário: %s) -->
<terrain>
	<textures>
		<texture name="baseTex" file="types/warhr_hive/%s.png"/>
		<texture name="normTex" file="types/warhr_hive/%s_norm.png"/>
		<texture name="specTex" file="types/warhr_hive/%s_spec.png"/>
	</textures>
	<props size="%.1f" angle="%.1f"/>
	<material>terrain_normweak_spec.xml</material>
</terrain>
""" % (MARK, src, tex, tex, tex, size, angle))
	write("art/terrains/warhr_hive/terrains.xml", """<?xml version="1.0" encoding="utf-8" standalone="no"?>

<Terrains>
	<Terrain groups="warhr_hive" />
</Terrains>
""")


# ------------------------------------------------------------------ peças
# nome: (título, bloqueio, extras)
#   bloqueio: "box" (90% da planta), "none", ("pillars", largura do vão em m)
#   extras: alt = altura acima do chão (lanterna de parede), props = partículas
PIECES = {
	"hive_rubble": ("Entulho", "box", {}),
	"hive_sandbags": ("Barricada de sacos de areia", "box", {}),
	"hive_gate": ("Portal da colmeia", ("pillars", 14.0), {}),
	"hive_wall": ("Muralha gótica", "box", {}),
	"hive_townhouse": ("Habitação da colmeia", "box", {}),
	"hive_chapel_ruin": ("Capela em ruínas", "box", {}),
	"hive_barrier": ("Barreira de perigo", "box", {}),
	"hive_cogitator": ("Terminal cogitador", "box", {}),
	"hive_barrel": ("Barril de promethium", "box", {}),
	"hive_crate": ("Caixa de munição", "box", {}),
	"hive_lantern": ("Lanterna", "none", {"alt": 3.6}),
	"hive_streetlamp": ("Poste de luz", "none", {}),
	"hive_flatcar": ("Vagonete", "box", {}),
	"hive_boxcar": ("Vagão de carga", "box", {}),
	"hive_pipe_bridge": ("Ponte de canos", ("pillars", 18.0), {}),
	"hive_statue": ("Estátua do Santo", "box", {}),
	"hive_kiosk": ("Guarita", "box", {}),
	"hive_pump": ("Estação de bombas", "box", {"props": ["particle/smoke_small_light.xml"]}),
	# hive_city estructures.zip e hivecity_street decorações.zip (2026-12-17)
	"hive_hab_bastion": ("Bastião habitacional", "box", {}),
	"hive_manufactorum": ("Manufatório", "box", {"props": ["particle/smoke_small_light.xml"]}),
	"hive_tower_block": ("Bloco-torre", "box", {}),
	"hive_warehouse": ("Armazém da colmeia", "box", {}),
	"hive_bastion_deck": ("Plataforma fortificada", "box", {}),
	"hive_cathedral": ("Catedral da colmeia", "box", {}),
	"hive_planter": ("Canteiro gótico", "box", {}),
	"hive_shrine": ("Santuário", "box", {}),
	"hive_gatepost": ("Portão de pilares", ("pillars", 6.0), {}),
	"hive_lamppost": ("Poste de lanternas", "none", {}),
	"hive_obelisk": ("Obelisco imperial", "box", {}),
	"hive_marine_statue": ("Estátua do Astartes", "box", {}),
	# PREDIOS DA HIVECITY.glb (2026-12-21): moradias, retexturizadas
	# (tools/models/tripo_structures.py, RETEXTURE)
	"hive_worker_house": ("Casa operária", "box", {}),
	"hive_hab_block": ("Bloco popular", "box", {}),
	"hive_tenement": ("Cortiço", "box", {}),
	"hive_dormitory": ("Dormitório operário", "box", {}),
	"hive_hab_tower": ("Torre residencial", "box", {}),
	"hive_stepped_complex": ("Complexo escalonado", "box", {}),
}


def refined(e):
	"""Malha e textura próprias, refeitas por tools/dow/scenery_refine.py."""
	with open(os.path.join(MOD, "art", "meshes", e["mesh"]), encoding="utf-8") as f:
		return "scenery_refine.py" in f.read(400)


def textures(e):
	"""Cor, e com o acabamento das estruturas Tripo (tools/models/tripo_kits.py) também relevo, especular e AO."""
	own = "props/hive/" + os.path.basename(e["mesh"])[:-4]
	if refined(e):
		return "".join('\t\t\t\t<texture file="%s%s.png" name="%s"/>\n' % (own, end, n) for end, n in (("", "baseTex"), ("_norm", "normTex"), ("_spec", "specTex")))
	tex = [(e["texture"], "baseTex")]
	if "ao" in e:
		tex += [(e["norm"], "normTex"), (e["spec"], "specTex"), (e["ao"], "aoTex")]
	return "".join('\t\t\t\t<texture file="%s" name="%s"/>\n' % t for t in tex)


def box(name):
	e = REPORT[name]
	return tuple(e["max"][i] - e["min"][i] for i in range(3))


def pieces():
	for name, (title, block, extra) in PIECES.items():
		e = REPORT[name]
		w, d, h = box(name)
		props = "".join('\n\t\t\t\t<prop actor="%s" attachpoint="root"/>' % p for p in extra.get("props", []))
		if props:
			props = "\n\t\t\t<props>%s\n\t\t\t</props>" % props
		write("art/actors/props/hive/%s.xml" % name, """<?xml version="1.0" encoding="utf-8"?>
<!-- %s -->
<!-- %s: modelo Tripo3D do usuário (kit %s, tools/models/%s). -->
<actor version="1">
	<castshadow/>
	<group>
		<variant frequency="1" name="Base">
			<mesh>%s</mesh>%s
			<textures>
%s			</textures>
		</variant>
	</group>
	<material>%s</material>
</actor>
""" % (MARK, title, e["kit"], "tripo_structures.py" if e["kit"] == "hive_housing" else "tripo_kits.py", e["mesh"], props, textures(e), "warhr_glow_norm_spec.xml" if refined(e) else "no_trans_ao_parallax_spec.xml" if "ao" in e else "default.xml"))
		if block == "none":
			obstruction = '  <Obstruction disable=""/>\n'
		elif block == "box":
			obstruction = '  <Obstruction>\n    <Static width="%.1f" depth="%.1f"/>\n  </Obstruction>\n' % (max(1.5, w * 0.9), max(1.5, d * 0.9))
		else:
			gap = block[1]
			pw = (w - gap) / 2
			x = gap / 2 + pw / 2
			obstruction = ('  <Obstruction>\n    <Static disable=""/>\n    <Obstructions>\n'
				'      <Left width="%.1f" depth="%.1f" x="%.1f" z="0"/>\n      <Right width="%.1f" depth="%.1f" x="%.1f" z="0"/>\n'
				'    </Obstructions>\n  </Obstruction>\n') % (pw, d * 0.9, -x, pw, d * 0.9, x)
		position = "  <Position>\n    <Altitude>%.1f</Altitude>\n  </Position>\n" % extra["alt"] if "alt" in extra else ""
		write("simulation/templates/%s%s.xml" % (T, name), """<?xml version="1.0" encoding="utf-8"?>
<!-- %s -->
<Entity parent="template_gaia">
  <Footprint>
    <Square width="%.1f" depth="%.1f"/>
    <Height>%.1f</Height>
  </Footprint>
  <Identity>
    <GenericName>%s</GenericName>
    <Icon>gaia/geology_stone.png</Icon>
  </Identity>
  <Minimap>
    <Color r="96" g="92" b="86"/>
  </Minimap>
%s%s  <VisualActor>
    <Actor>props/hive/%s.xml</Actor>
  </VisualActor>
</Entity>
""" % (MARK, w, d, h, title, obstruction, position, name))


# ------------------------------------------------------------------ planta
# Frações do mapa, x para a direita, y para baixo (norte em cima), como na
# prancha "01 / Planta da Hive City". Larguras das ruas em tiles (4 m).
PLAN = {
	"border": 0.035,
	# bases: as quatro praças dos cantos (A1, A2, B1, B2) e mais quatro para 5-8 jogadores
	"bases": [[0.10, 0.20], [0.10, 0.80], [0.90, 0.20], [0.90, 0.80], [0.30, 0.075], [0.70, 0.925], [0.70, 0.075], [0.30, 0.925]],
	"baseRadius": 15,
	# zonas pintadas inteiras: [terreno, x0, y0, x1, y1]
	"zones": [
		["warhr_hive_metal", 0.16, 0.13, 0.84, 0.27, "yard"],          # pátio ferroviário
		["warhr_hive_soot", 0.16, 0.73, 0.84, 0.87, "industrial"],     # distrito industrial
		["warhr_hive_gothic", 0.415, 0.29, 0.585, 0.71, "plaza"],      # praça central
	],
	# ruas: [terreno, eixo ("x" corre leste-oeste), posição, de, até, largura em tiles]
	"roads": [
		["warhr_hive_concrete_ew", "x", 0.52, 0.035, 0.965, 12],       # avenida principal
		["warhr_hive_basalt", "z", 0.285, 0.035, 0.965, 9],            # avenidas norte-sul
		["warhr_hive_basalt", "z", 0.715, 0.035, 0.965, 9],
		["warhr_hive_basalt", "z", 0.075, 0.20, 0.80, 6],              # ruas laterais das bases
		["warhr_hive_basalt", "z", 0.925, 0.20, 0.80, 6],
		["warhr_hive_basalt", "x", 0.20, 0.035, 0.16, 8],              # bases -> pátio
		["warhr_hive_basalt", "x", 0.20, 0.84, 0.965, 8],
		["warhr_hive_concrete_ew", "x", 0.80, 0.035, 0.965, 9],        # rua do distrito industrial
	],
	# trilhos do pátio (faixas de grade de ferro)
	"rails": {"y": [0.165, 0.20, 0.235], "from": 0.17, "to": 0.83, "width": 2},
	# pontos estratégicos: as cinco águias da avenida, o pátio e o distrito
	"points": [[0.14, 0.52], [0.33, 0.52], [0.5, 0.52], [0.67, 0.52], [0.86, 0.52], [0.5, 0.20], [0.5, 0.80]],
	# marcos fixos: [peça, x, y, giro em graus (0 = frente para o norte)]
	"landmarks": [
		["hive_statue", 0.5, 0.37, 180],
		["hive_marine_statue", 0.44, 0.63, 0], ["hive_marine_statue", 0.56, 0.63, 0],
		["hive_obelisk", 0.44, 0.37, 180], ["hive_obelisk", 0.56, 0.37, 180], ["hive_shrine", 0.5, 0.63, 0],
		["hive_gate", 0.285, 0.285, 0], ["hive_gate", 0.715, 0.285, 0],
		["hive_gate", 0.285, 0.715, 0], ["hive_gate", 0.715, 0.715, 0],
		["hive_pipe_bridge", 0.075, 0.36, 0], ["hive_pipe_bridge", 0.925, 0.36, 0],
		["hive_pipe_bridge", 0.075, 0.64, 0], ["hive_pipe_bridge", 0.925, 0.64, 0],
	],
	# fachadas ao longo das ruas: [rua ou zona, estilo]
	"facades": {
		"gothic": ["hive_townhouse", "hive_townhouse", "hive_chapel_ruin", "hive_kiosk", "hive_wall", "hive_hab_bastion", "hive_cathedral",
			"hive_tower_block", "hive_planter", "hive_gatepost", "hive_worker_house", "hive_worker_house", "hive_hab_block", "hive_tenement",
			"hive_hab_tower", "hive_stepped_complex", "hive_dormitory"],
		"industrial": ["hive_pump", "gaia/w40k/imperial_reactor", "gaia/w40k/imperial_generator", "hive_cogitator", "hive_pump", "hive_boxcar",
			"hive_manufactorum", "hive_warehouse", "hive_tower_block", "hive_dormitory", "hive_tenement", "hive_worker_house"],
		"yard": ["hive_kiosk", "hive_boxcar", "hive_pump", "hive_townhouse", "hive_warehouse", "hive_bastion_deck"],
		"ruin": ["hive_chapel_ruin", "hive_rubble", "hive_wall", "hive_rubble", "hive_townhouse", "hive_bastion_deck"],
	},
	# faixas da cidade e o estilo das fachadas de cada uma: [y0, y1, estilo]
	"bands": [[0.0, 0.13, "gothic"], [0.27, 0.46, "gothic"], [0.58, 0.73, "industrial"], [0.87, 1.0, "industrial"]],
	# miolo dos quarteirões: grade de prédios (célula em tiles, chance de pátio vazio)
	"interior": {
		"cell": 10, "courtyard": 0.4,
		"gothic": ["hive_townhouse", "hive_townhouse", "hive_chapel_ruin", "hive_wall", "hive_townhouse", "hive_hab_bastion", "hive_cathedral",
			"hive_tower_block", "hive_bastion_deck", "hive_worker_house", "hive_worker_house", "hive_hab_block", "hive_tenement", "hive_hab_tower",
			"hive_stepped_complex"],
		"industrial": ["hive_pump", "gaia/w40k/imperial_reactor", "gaia/w40k/imperial_generator", "hive_townhouse", "hive_wall",
			"hive_manufactorum", "hive_warehouse", "hive_tower_block", "hive_worker_house", "hive_tenement", "hive_dormitory"],
		"ruin": ["hive_chapel_ruin", "hive_rubble", "hive_wall", "hive_townhouse", "hive_bastion_deck"],
	},
	"clutter": {
		"gothic": ["hive_rubble", "hive_barrel", "hive_crate", "hive_sandbags", "hive_cogitator", "hive_lamppost", "hive_planter",
			"hive_obelisk", "hive_shrine"],
		"industrial": ["hive_barrel", "hive_barrel", "hive_crate", "hive_cogitator", "hive_pump", "hive_barrier"],
		"yard": ["hive_crate", "hive_crate", "hive_barrel", "hive_barrier", "hive_cogitator", "hive_flatcar", "hive_lamppost"],
		"ruin": ["hive_rubble", "hive_rubble", "hive_sandbags", "hive_barrel"],
	},
}


def catalog():
	"""Planta (largura, fundo) em metros de cada peça que o mapa usa."""
	out = {}
	names = set(PIECES)
	lists = list(PLAN["facades"].values()) + list(PLAN["clutter"].values())
	lists += [v for v in PLAN["interior"].values() if isinstance(v, list)]
	for lst in lists:
		names.update(lst)
	for n in sorted(names):
		if n.startswith("gaia/"):
			key = {"gaia/w40k/imperial_reactor": "marines_reator_level2", "gaia/w40k/imperial_generator": "imperial_reator_level_01"}[n]
			w, d, _ = box(key)
			out[n] = [round(w, 2), round(d, 2)]
		else:
			w, d, _ = box(n)
			out[T + n] = [round(w, 2), round(d, 2)]
	return out


def plan():
	data = dict(PLAN, catalog=catalog(), prefix=T, _comment=MARK + ": planta do mapa Hive City (maps/random/w40k/hive_city.js).")
	write("maps/random/w40k/hive_city_plan.json", json.dumps(data, ensure_ascii=False, indent="\t") + "\n")


# ------------------------------------------------------------------ desenho
def plan_image(w, h, accent=(255, 190, 90)):
	"""Planta tática estilizada (prévia e cartão do seletor de mapas)."""
	n = max(w, h)
	img = Image.new("RGB", (n, n), (34, 32, 30))
	d = ImageDraw.Draw(img, "RGBA")
	col = {"warhr_hive_metal": (78, 74, 70), "warhr_hive_soot": (58, 54, 50), "warhr_hive_gothic": (112, 106, 96),
		"warhr_hive_basalt": (70, 68, 66), "warhr_hive_concrete_ew": (104, 100, 94)}
	px = lambda f: f * n
	# quarteirões
	rng = np.random.default_rng(7)
	for y0, y1, style in PLAN["bands"]:
		for _ in range(140):
			x, y = rng.uniform(0.04, 0.96), rng.uniform(max(y0, 0.04), min(y1, 0.96))
			s = rng.uniform(0.012, 0.03)
			shade = (22, 20, 19) if style == "gothic" else (26, 23, 20)
			d.rectangle((px(x - s), px(y - s * 0.6), px(x + s), px(y + s * 0.6)), fill=shade + (255,), outline=(60, 56, 50, 255))
	for t, x0, y0, x1, y1, _ in PLAN["zones"]:
		d.rectangle((px(x0), px(y0), px(x1), px(y1)), fill=col[t])
	for t, axis, pos, a, b, wt in PLAN["roads"]:
		half = wt / 2 / 256
		box_ = (px(a), px(pos - half), px(b), px(pos + half)) if axis == "x" else (px(pos - half), px(a), px(pos + half), px(b))
		d.rectangle(box_, fill=col[t])
	for y in PLAN["rails"]["y"]:
		d.line((px(PLAN["rails"]["from"]), px(y), px(PLAN["rails"]["to"]), px(y)), fill=(130, 100, 60), width=max(1, n // 200))
	for x, y in PLAN["bases"][:4]:
		r = 0.065
		d.rectangle((px(x - r), px(y - r), px(x + r), px(y + r)), fill=(84, 82, 80), outline=accent + (255,), width=max(1, n // 170))
	b = PLAN["border"]
	d.rectangle((0, 0, n, px(b)), fill=(22, 20, 18))
	d.rectangle((0, n - px(b), n, n), fill=(22, 20, 18))
	d.rectangle((0, 0, px(b), n), fill=(22, 20, 18))
	d.rectangle((n - px(b), 0, n, n), fill=(22, 20, 18))
	for t, x, y, _ in PLAN["landmarks"]:
		if t == "hive_statue":
			d.ellipse((px(x) - n * 0.012, px(y) - n * 0.012, px(x) + n * 0.012, px(y) + n * 0.012), fill=(200, 190, 170))
		elif t == "hive_gate":
			d.rectangle((px(x - 0.02), px(y - 0.006), px(x + 0.02), px(y + 0.006)), fill=(150, 140, 120))
	for x, y in PLAN["points"]:
		r = n * 0.02
		d.ellipse((px(x) - r, px(y) - r, px(x) + r, px(y) + r), outline=accent + (255,), width=max(2, n // 150))
		d.ellipse((px(x) - r * 0.4, px(y) - r * 0.4, px(x) + r * 0.4, px(y) + r * 0.4), fill=accent + (255,))
	# vinheta
	arr = np.asarray(img, dtype=float)
	yy, xx = np.mgrid[0:n, 0:n]
	arr *= np.clip(1.2 - np.hypot(xx - n / 2, yy - n / 2) / (n * 0.75), 0.4, 1)[..., None]
	img = Image.fromarray(arr.astype(np.uint8)).convert("RGBA")
	return img.crop(((n - w) // 2, (n - h) // 2, (n - w) // 2 + w, (n - h) // 2 + h))


def main():
	terrains()
	pieces()
	plan()
	print("colmeia: %d terrenos, %d peças" % (len(TERRAINS), len(PIECES)))


if __name__ == "__main__":
	main()
