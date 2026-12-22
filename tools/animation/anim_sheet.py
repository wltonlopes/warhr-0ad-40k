#!/usr/bin/env python3
"""Folha de contato e medidas das animações de uma unidade, sem abrir o jogo.

Monta a unidade como o jogo (actor -> malha, textura, armas nos pontos de
encaixe, variantes -> animações), aplica quadros das animações (psa_pose) e:
  - mede, em cada quadro, a distância de cada mão até a arma que ela deveria
    segurar (vértice mais perto da malha da arma) e o comprimento dos
    braços e pernas em relação à pose de ligação (membro deslocado);
  - com --png, desenha os quadros (vista 3/4 de frente) numa folha.

Uso (na pasta do mod):
  python3 tools/animation/anim_sheet.py <actor> [--png saída.png] [--anims Idle,Walk,...] [--frames 4]
  python3 tools/animation/anim_sheet.py --all [--top 40]     (ranking de todas as unidades)
actor como em art/actors (units/w40k/imperial/commissar.xml).
"""
import glob
import os
import re
import sys
import xml.etree.ElementTree as ET

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import psa_pose as pp  # noqa: E402  (acerta LD_LIBRARY_PATH e reabre o processo)

MOD = pp.MOD
ART = os.path.join(MOD, "art")
_ZIP = None


def public():
	global _ZIP
	if _ZIP is None:
		import zipfile
		_ZIP = zipfile.ZipFile(sorted(glob.glob("/snap/0ad/*/binaries/data/mods/public/public.zip"))[-1])
	return _ZIP


def read_art(rel):
	for base in (ART, os.path.join(MOD, "..", "mars_wars", "art")):
		p = os.path.join(base, rel)
		if os.path.isfile(p):
			return open(p, "rb").read()
	try:
		return public().read("art/" + rel)
	except KeyError:
		return None


def art_path(rel):
	"""Arquivo no disco (extrai do public.zip para a pasta temporária)."""
	for base in (ART, os.path.join(MOD, "..", "mars_wars", "art")):
		p = os.path.join(base, rel)
		if os.path.isfile(p):
			return p
	data = read_art(rel)
	if data is None:
		return None
	tmp = os.path.join(os.environ.get("TMPDIR", "/tmp"), "anim_sheet", rel)
	os.makedirs(os.path.dirname(tmp), exist_ok=True)
	open(tmp, "wb").write(data)
	return tmp


def parse_actor(rel):
	"""Primeira variante de cada grupo: malha, textura, props, arquivos de variante."""
	data = read_art("actors/" + rel)
	if data is None:
		return None
	root = ET.fromstring(data)
	out = {"mesh": None, "tex": None, "props": [], "variants": []}

	def take(v):
		if v.get("file"):
			out["variants"].append(v.get("file"))
		m = v.find("mesh")
		if m is not None and m.text:
			out["mesh"] = m.text.strip()
		for t in v.iter("texture"):
			if t.get("name") == "baseTex":
				out["tex"] = t.get("file")
		for p in v.iter("prop"):
			if p.get("actor"):
				out["props"].append((p.get("actor"), p.get("attachpoint")))
	for g in root.findall("group"):
		vs = g.findall("variant")
		if not vs:
			continue
		first = vs[0]
		take(first)
		for v in vs[1:]:
			if v.get("file") and v.get("name") not in ("Idle", "Base"):
				out["variants"].append(v.get("file"))
	return out


def variant_anims(files, actor=None):
	"""{nome: [(arquivo, nome do variant)]} das variantes (e das animações
	escritas no próprio ator, como nas criaturas de rig_creature.py)."""
	anims = {}
	seen = set()
	roots = []
	if actor:
		data = read_art("actors/" + actor)
		if data is not None:
			roots.append((ET.fromstring(data), os.path.basename(actor)))
	for f in files:
		data = read_art("variants/" + f)
		if data is not None:
			roots.append((ET.fromstring(data), os.path.basename(f)))
	for root, label in roots:
		for a in root.iter("animation"):
			key = (a.get("name"), a.get("file"))
			if key in seen or not a.get("file"):
				continue
			seen.add(key)
			anims.setdefault(a.get("name"), []).append((a.get("file"), root.get("name") or label))
	return anims


def prop_meshes(props):
	"""[(ponto, pmd, textura)] (props com malha; um nível de props aninhados)."""
	out = []
	for actor, point in props:
		a = parse_actor(actor)
		if not a:
			continue
		if a["mesh"]:
			p = art_path("meshes/" + a["mesh"])
			if p:
				try:
					out.append((point, pp.pmd_of(p), a["tex"]))
				except SystemExit:
					pass
	return out


NAMES = None


def bone_index():
	global NAMES
	if NAMES is None:
		import retarget_actors as ra
		NAMES = {n: i for i, n in enumerate(ra.NAMES)}
	return NAMES


def skin(m, anim_m):
	sk = [anim_m[b] @ np.linalg.inv(m["bind"][b]) if b < len(anim_m) else np.eye(4) for b in range(len(m["bind"]))]
	p4 = np.c_[m["pos"], np.ones(len(m["pos"]))]
	pos = np.zeros((len(p4), 3))
	for k in range(4):
		w = m["weights"][:, k]
		used = w > 0
		for b in np.unique(m["bones"][used, k]):
			sel = used & (m["bones"][:, k] == b)
			pos[sel] += w[sel, None] * (p4[sel] @ sk[b].T)[:, :3]
	return pos


_PSA = {}


def psa_states(anim):
	if anim not in _PSA:
		_PSA[anim] = pp.read_psa(pp.animation_bytes(anim))
	return _PSA[anim]


class Unit:
	def __init__(self, actor, mesh=None, anim_map=None):
		self.actor = actor
		a = parse_actor(actor)
		if not a or not a["mesh"]:
			raise ValueError("sem malha")
		path = mesh or art_path("meshes/" + a["mesh"])
		if not path:
			raise ValueError("malha não achada: " + a["mesh"])
		self.m = pp.pmd_of(path)
		self.tex = a["tex"]
		self.props = [p for p in prop_meshes(a["props"]) if p[0] in self.m["props"]]
		self.anims = variant_anims(a["variants"], actor)
		if mesh:
			# animações originais (sem o retarget da malha): biped/rt/<malha>/x -> biped/x
			self.tex = None
			self.anims = {k: [(re.sub(r"^biped/rt/[^/]+/", "biped/", f), v) for f, v in lst] for k, lst in self.anims.items()}
		self.height = self.m["pos"][:, 1].max() - self.m["pos"][:, 1].min()
		bi = bone_index()
		self.bind_len = self.limb_lengths([b[:3, 3] for b in self.m["bind"]])

	def limb_lengths(self, P):
		bi = bone_index()
		pairs = [("arm_L", "forearm_L"), ("forearm_L", "hand_L"), ("arm_R", "forearm_R"), ("forearm_R", "hand_R"),
			("thigh_L", "calf_L"), ("calf_L", "foot_L"), ("thigh_R", "calf_R"), ("calf_R", "foot_R")]
		out = {}
		for a, b in pairs:
			if a in bi and b in bi and bi[b] < len(P):
				out[a + ">" + b] = float(np.linalg.norm(np.asarray(P[bi[b]]) - np.asarray(P[bi[a]])))
		return out

	def pose(self, anim, frac):
		states = psa_states(anim)
		f = int(round(frac * (len(states) - 1)))
		anim_m = [pp.quat_matrix(s[:3], s[3:]) for s in states[f]]
		body = skin(self.m, anim_m)
		props = []
		for point, pm, tex in self.props:
			local, bone = self.m["props"][point]
			place = (anim_m[bone] if bone != 255 and bone < len(anim_m) else np.eye(4)) @ local
			props.append((point, (np.c_[pm["pos"], np.ones(len(pm["pos"]))] @ place.T)[:, :3], pm, tex))
		return body, props, anim_m

	def measure(self, anim, frac):
		"""Distância (fração da altura) das mãos à arma do weapon_R, e o pior
		estiramento de membro."""
		body, props, anim_m = self.pose(anim, frac)
		bi = bone_index()
		P = [m[:3, 3] for m in anim_m]
		res = {}
		weapon = next((p for p in props if p[0] == "weapon_R"), None)
		if weapon is not None:
			for hand in ("hand_L", "hand_R"):
				# palma: um pouco além da junta do pulso, na direção do dedo
				d = np.min(np.linalg.norm(weapon[1] - P[bi[hand]], axis=1))
				res[hand] = d / self.height
		lens = self.limb_lengths(P)
		res["stretch"] = max((abs(lens[k] / v - 1) for k, v in self.bind_len.items() if v > 1e-4 and k in lens), default=0)
		return res


# ------------------------------------------------------------------ desenho
def load_tex(rel):
	from PIL import Image
	if not rel:
		return None
	p = art_path("textures/skins/" + rel)
	if not p:
		return None
	return np.asarray(Image.open(p).convert("RGB"), float) / 255


def raster(img, zb, P2, depth, faces, uv, tex, light, base=(0.7, 0.7, 0.7)):
	H, W = zb.shape
	for t, (a, b, c) in enumerate(faces):
		tri = P2[[a, b, c]]
		x0, x1 = int(max(0, tri[:, 0].min())), int(min(W - 1, tri[:, 0].max() + 1))
		y0, y1 = int(max(0, tri[:, 1].min())), int(min(H - 1, tri[:, 1].max() + 1))
		if x1 < x0 or y1 < y0:
			continue
		xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
		(ax, ay), (bx, by), (cx, cy) = tri
		den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
		if abs(den) < 1e-9:
			continue
		l1 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / den
		l2 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / den
		l3 = 1 - l1 - l2
		inside = (l1 >= -1e-4) & (l2 >= -1e-4) & (l3 >= -1e-4)
		if not inside.any():
			continue
		z = l1 * depth[a] + l2 * depth[b] + l3 * depth[c]
		sub = zb[y0:y1 + 1, x0:x1 + 1]
		win = inside & (z > sub)
		if not win.any():
			continue
		sub[win] = z[win]
		if tex is not None:
			u = l1 * uv[a, 0] + l2 * uv[b, 0] + l3 * uv[c, 0]
			v = l1 * uv[a, 1] + l2 * uv[b, 1] + l3 * uv[c, 1]
			th, tw = tex.shape[:2]
			col = tex[((1 - v[win] % 1) * (th - 1)).astype(int), ((u[win] % 1) * (tw - 1)).astype(int)]
		else:
			col = np.array(base)[None]
		img[y0:y1 + 1, x0:x1 + 1][win] = col * light[t]


def draw(unit, anim, frac, size, yaw=35, scale=None, marks=True):
	body, props, anim_m = unit.pose(anim, frac)
	parts = [(body, unit.m["faces"], unit.m["uv"], unit.texarr)]
	for point, pos, pm, tex in props:
		parts.append((pos, pm["faces"], pm["uv"], load_tex(tex)))
	t = np.radians(yaw)
	# câmera: olha de frente (o personagem olha para +Z no jogo), girada e inclinada 20°
	R = np.array([[np.cos(t), 0, np.sin(t)], [0, 1, 0], [-np.sin(t), 0, np.cos(t)]])
	tilt = np.radians(15)
	Rx = np.array([[1, 0, 0], [0, np.cos(tilt), -np.sin(tilt)], [0, np.sin(tilt), np.cos(tilt)]])
	M = Rx @ R
	img = np.full((size, size, 3), 0.16)
	zb = np.full((size, size), -1e9)
	s = scale or (size * 0.8 / unit.height)
	allp = body @ M.T
	cx = (allp[:, 0].min() + allp[:, 0].max()) / 2
	lift = unit.m["pos"][:, 1].min()
	L = np.array([0.4, 0.7, 0.6])
	L /= np.linalg.norm(L)
	for pos, faces, uv, tex in parts:
		Q = pos @ M.T
		P2 = np.c_[(-(Q[:, 0] - cx)) * s + size / 2, size * 0.92 - (Q[:, 1] - lift) * s]
		tri = Q[faces]
		n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
		n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
		light = 0.45 + 0.55 * np.abs(n @ L)
		raster(img, zb, P2, Q[:, 2], faces, uv, tex, light, (0.85, 0.75, 0.3) if tex is None else None)
	bi = bone_index()
	# marcas das mãos: só no esqueleto bípede (as criaturas têm o seu)
	if marks and len(anim_m) == len(bi):
		for name, col in (("hand_L", (0.2, 0.6, 1.0)), ("hand_R", (1.0, 0.3, 0.3))):
			p = anim_m[bi[name]][:3, 3] @ M.T
			x, y = int(-(p[0] - cx) * s + size / 2), int(size * 0.92 - (p[1] - lift) * s)
			img[max(0, y - 2):y + 3, max(0, x - 2):x + 3] = col
	return img


ORDER = ["Idle", "Walk", "Run", "attack_ranged", "attack_melee", "attack_slaughter", "gather", "build", "attack_capture", "promotion", "death"]


def sheet(unit, out, names, frames, size=170):
	from PIL import Image, ImageDraw
	unit.texarr = load_tex(unit.tex)
	rows = []
	for name in names:
		for anim, var in unit.anims.get(name, [])[:2]:
			rows.append((name, var, anim))
	if not rows:
		print("nenhuma animação", names)
		return
	W, H = size * frames + 220, size * len(rows)
	canvas = Image.new("RGB", (W, H), (30, 30, 30))
	d = ImageDraw.Draw(canvas)
	for r, (name, var, anim) in enumerate(rows):
		d.text((6, r * size + 8), "%s\n%s\n%s" % (name, var, "/".join(anim.split("/")[-3:])), fill=(230, 230, 230))
		for k in range(frames):
			frac = k / max(1, frames - 1) if name != "Idle" else k / frames
			try:
				img = draw(unit, anim, frac, size)
				meas = unit.measure(anim, frac)
			except Exception as e:  # animação ausente
				d.text((220 + k * size + 6, r * size + 60), str(e)[:30], fill=(255, 80, 80))
				continue
			canvas.paste(Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)), (220 + k * size, r * size))
			txt = " ".join("%s %.2f" % (k2[:6], v) for k2, v in meas.items())
			d.text((220 + k * size + 3, r * size + size - 12), txt, fill=(255, 220, 120))
	canvas.save(out)
	print(out, len(rows), "linhas")


def unit_actors():
	"""Actors das unidades usadas pelos templates (infantaria com esqueleto bípede)."""
	out = set()
	for p in glob.glob(os.path.join(MOD, "simulation/templates/units/**/*.xml"), recursive=True):
		s = open(p, encoding="utf-8", errors="ignore").read()
		for a in re.findall(r"<Actor>([^<]+)</Actor>", s):
			out.add(a.strip())
	return sorted(out)


def rank(top):
	rows = []
	for actor in unit_actors():
		try:
			u = Unit(actor)
		except Exception:
			continue
		if "hand_L" not in bone_index() or len(u.m["bind"]) != len(bone_index()):
			continue
		for name in ("Idle", "Walk", "Run", "attack_ranged", "attack_melee"):
			for anim, var in u.anims.get(name, [])[:1]:
				worst = {"hand_L": 0, "hand_R": 0, "stretch": 0}
				try:
					orig = psa_states(re.sub(r"^biped/rt/[^/]+/", "biped/", anim).split("#")[0])
					bi = bone_index()
					for frac in (0, 0.25, 0.5, 0.75):
						m = u.measure(anim, frac)
						f = int(round(frac * (len(orig) - 1)))
						two = np.linalg.norm(orig[f, bi["hand_L"], :3] - orig[f, bi["hand_R"], :3]) < 1.3
						if not two:
							m["hand_L"] = 0
						for k, v in m.items():
							worst[k] = max(worst[k], v)
				except Exception:
					continue
				rows.append((actor, name, anim, worst))
	rows.sort(key=lambda r: -max(r[3]["hand_L"], r[3]["stretch"]))
	print("%-50s %-14s %6s %6s %6s" % ("actor", "anim", "mãoE", "mãoD", "estica"))
	for actor, name, anim, w in rows[:top]:
		print("%-50s %-14s %6.2f %6.2f %6.2f  %s" % (actor[-50:], name, w["hand_L"], w["hand_R"], w["stretch"], anim.split("/", 3)[-1]))
	return rows


def main():
	args = sys.argv[1:]
	if not args:
		sys.exit(__doc__)
	if args[0] == "--all":
		top = int(args[args.index("--top") + 1]) if "--top" in args else 40
		rank(top)
		return
	u = Unit(args[0], mesh=os.path.join(MOD, "tools/fps/rig/ref/biped_reference.dae") if "--ref" in args else None)
	names = args[args.index("--anims") + 1].split(",") if "--anims" in args else [n for n in ORDER if n in u.anims]
	frames = int(args[args.index("--frames") + 1]) if "--frames" in args else 4
	print("animações:", {k: len(v) for k, v in u.anims.items()}, "props:", [p[0] for p in u.props], "altura %.2f" % u.height)
	if "--png" in args:
		sheet(u, args[args.index("--png") + 1], names, frames)
	else:
		for name in names:
			for anim, var in u.anims.get(name, [])[:2]:
				print(name, var, anim, [{k: round(v, 2) for k, v in u.measure(anim, f).items()} for f in (0, 0.25, 0.5, 0.75)])


if __name__ == "__main__":
	main()
