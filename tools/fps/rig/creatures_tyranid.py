"""Tirânidas dos modelos do usuário de 2026-12-27 (pranchas em refs/fichas/,
GLBs em refs/legions/ty_*.glb): Genestealer (no lugar do antigo), Broodlord,
Zoanthrope e Venom Brood. Registrados em rig_creature.py.

Cada osso é um segmento (cabeça, cauda) em frações da caixa (x, y com 0 na
frente, z do chão ao topo); o peso de cada vértice vai para os segmentos mais
próximos, de forma contínua (nada rasga). "raio" (m) engorda o segmento.
As animações são poses: por osso, giros (graus) em volta da cabeça dele,
somados ao pai. rx > 0 inclina o alto para a frente (e abaixa o que aponta
para a frente); para os membros laterais use down/fwd (arm()).
"""
import heapq
import math

from mathutils import Matrix, Vector

SIGMA = 0.012  # fração do maior lado: largura da mistura entre ossos vizinhos


def _seg_dist(p, a, b):
	ab = b - a
	u = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
	return (p - (a + ab * u)).length


def _weights(spec):
	"""cfg["weights"](co, lo, hi) -> {osso: peso}."""
	def weights(co, lo, hi):
		size = hi - lo
		at = lambda f: Vector((lo.x + f[0] * size.x, lo.y + f[1] * size.y, lo.z + f[2] * size.z))
		big = max(size)
		d = {n: _seg_dist(co, at(h), at(t)) - r * big for n, _, h, t, r in spec}
		low = min(d.values())
		w = {n: math.exp(-(x - low) / (SIGMA * big)) for n, x in d.items()}
		w = dict(sorted(((n, x) for n, x in w.items() if x > 0.02), key=lambda kv: -kv[1])[:3])
		total = sum(w.values())
		return {n: x / total for n, x in w.items()}
	return weights


def _pivot(p, R):
	return Matrix.Translation(p) @ R @ Matrix.Translation(-p)


def _rot(rx=0, ry=0, rz=0):
	r = math.radians
	return Matrix.Rotation(r(rz), 4, "Z") @ Matrix.Rotation(r(ry), 4, "Y") @ Matrix.Rotation(r(rx), 4, "X")


def arm(side, down=0.0, fwd=0.0, rx=0.0):
	"""Membro de lado: side +1 (x > 0) ou -1 (x < 0)."""
	return (rx, side * down, -side * fwd)


def _compose(spec, H, T, poses, body_move=(0, 0, 0), ground=None):
	"""Junta os giros pela hierarquia; ground = ossos cujas pontas pisam no chão."""
	D = {"root": Matrix.Identity(4)}
	for name, parent, _, _, _ in spec:
		if name not in H:
			continue
		R = poses.get(name, (0, 0, 0))
		M = _pivot(H[name], R if isinstance(R, Matrix) else _rot(*R))
		if name == "body":
			M = Matrix.Translation(Vector(body_move)) @ M
		D[name] = D[parent] @ M
	if ground:
		# os pés ficam no chão: o corpo desce ou sobe o que for preciso
		low = min((D[b] @ T[b]).z for b in ground)
		dz = min(T[b].z for b in ground) - low
		lift = Matrix.Translation(Vector((0, 0, dz)))
		D = {k: lift @ v for k, v in D.items()}
	return D


S = lambda t, p=0.0, c=1: math.sin(2 * math.pi * (c * t + p))
P = lambda t, p=0.0: max(0.0, S(t, p))


def _ramp(t):
	return min(1.0, t * 1.2) ** 1.6


def _anims(spec, idle, walk, attack, death, ground=None, frames=(90, 24, 30, 45)):
	def make(fn, gnd):
		def run(t, H, T):
			poses, body = fn(t)
			return _compose(spec, H, T, poses, body_move=body, ground=gnd)
		return run
	return {"idle": {"frames": frames[0], "loop": True, "fn": make(idle, ground)},
		"walk": {"frames": frames[1], "loop": True, "fn": make(walk, ground)},
		"attack": {"frames": frames[2], "loop": False, "fn": make(attack, ground)},
		"death": {"frames": frames[3], "loop": False, "fn": make(death, None)}}


def _mirror(rows):
	"""Ossos do lado direito (_R, x < 0,5) e o espelho (_L)."""
	out = []
	for name, parent, h, t, r in rows:
		out.append((name, parent, h, t, r))
		if name.endswith("_R"):
			m = lambda p: (1 - p[0], p[1], p[2])
			out.append((name[:-2] + "_L", parent[:-2] + "_L" if parent.endswith("_R") else parent, m(h), m(t), r))
	return out


# ------------------------------------------------------------- Broodlord
# De pé, braços abertos em cruz no modelo: as poses os baixam e dobram.
BROOD = _mirror([
	("body", "root", (0.5, 0.65, 0.52), (0.5, 0.62, 0.62), 0.04),
	("chest", "body", (0.5, 0.63, 0.62), (0.5, 0.65, 0.80), 0.07),
	("head", "chest", (0.5, 0.55, 0.82), (0.5, 0.18, 0.86), 0.045),
	("uarm_R", "chest", (0.39, 0.55, 0.77), (0.27, 0.57, 0.75), 0.012),
	("farm_R", "uarm_R", (0.27, 0.57, 0.75), (0.15, 0.57, 0.74), 0.008),
	("hand_R", "farm_R", (0.15, 0.57, 0.74), (0.03, 0.55, 0.62), 0.035),
	("thigh_R", "body", (0.46, 0.64, 0.52), (0.43, 0.57, 0.35), 0.022),
	("shin_R", "thigh_R", (0.43, 0.57, 0.35), (0.41, 0.68, 0.13), 0.012),
	("foot_R", "shin_R", (0.41, 0.68, 0.13), (0.39, 0.46, 0.01), 0.012),
])


def _brood_arms(poses, down=58, fwd=18, bend=35, extra=(0, 0)):
	for side, k, e in (("R", -1, extra[0]), ("L", 1, extra[1])):
		poses["uarm_" + side] = arm(k, down, fwd, rx=-e)
		poses["farm_" + side] = arm(k, 6, bend)
		poses["hand_" + side] = arm(k, -4, 10)


def _brood_idle(t):
	po = {"chest": (2 * S(t), 0, 2 * S(t, 0.2)), "head": (3 * S(t, 0.3), 0, 9 * S(t, 0.1))}
	_brood_arms(po, down=58 + 3 * S(t), bend=35 + 6 * S(t, 0.25))
	return po, (0, 0, 0)


def _brood_walk(t):
	po = {"chest": (14 + 2 * S(t, 0, 2), 0, 5 * S(t)), "head": (-9, 0, -4 * S(t))}
	_brood_arms(po, down=54, bend=45, extra=(26 * S(t), -26 * S(t)))
	for side, ph in (("R", 0.0), ("L", 0.5)):
		lift = P(t, ph + 0.25)
		po["thigh_" + side] = (-30 * S(t, ph) - 14 * lift, 0, 0)
		po["shin_" + side] = (46 * lift, 0, 0)
		po["foot_" + side] = (-22 * lift + 24 * S(t, ph), 0, 0)
	return po, (0, 0, 0)


def _brood_attack(t, strike):
	k = strike(t)
	po = {"chest": (8 + 22 * k, 0, 0), "head": (-14 * k, 0, 0)}
	# recua os braços e rasga para a frente e para baixo, cruzando
	_brood_arms(po, down=56 - 10 * k, fwd=18 + 20 * k, bend=40 - 15 * k, extra=(95 * k, 95 * k))
	po["thigh_R"], po["shin_R"], po["foot_R"] = (-24 * max(k, 0), 0, 0), (20 * max(k, 0), 0, 0), (4 * max(k, 0), 0, 0)
	po["thigh_L"], po["shin_L"], po["foot_L"] = (14 * max(k, 0), 0, 0), (6 * max(k, 0), 0, 0), (-20 * max(k, 0), 0, 0)
	return po, (0, -0.5 * k, 0)


def _brood_death(t):
	k = _ramp(t)
	po = {"body": (82 * k, 14 * k, 0), "head": (20 * k, 0, 25 * k), "chest": (8 * k, 0, 0)}
	_brood_arms(po, down=58 - 40 * k, bend=35 - 20 * k)
	for side in "RL":
		po["thigh_" + side], po["shin_" + side] = (-30 * k, 0, 0), (55 * k, 0, 0)
	return po, (0, -0.8 * k, -3.0 * k)


# ------------------------------------------------------------ Genestealer
# Curvado: anda nas pernas e nos braços de baixo; as garras de cima no ar.
STEALER = _mirror([
	("body", "root", (0.5, 0.68, 0.38), (0.5, 0.48, 0.54), 0.07),
	("head", "body", (0.5, 0.38, 0.55), (0.5, 0.1, 0.47), 0.06),
	("tail1", "body", (0.5, 0.72, 0.40), (0.5, 0.86, 0.29), 0.02),
	("tail2", "tail1", (0.5, 0.86, 0.29), (0.5, 0.99, 0.14), 0.01),
	("claw_R", "body", (0.34, 0.45, 0.57), (0.19, 0.27, 0.69), 0.03),
	("claw2_R", "claw_R", (0.19, 0.27, 0.69), (0.24, 0.23, 0.90), 0.02),
	("blade_R", "claw2_R", (0.24, 0.23, 0.92), (0.03, 0.04, 0.80), 0.02),
	("farm_R", "body", (0.30, 0.48, 0.49), (0.16, 0.49, 0.38), 0.03),
	("fore_R", "farm_R", (0.16, 0.49, 0.38), (0.23, 0.19, 0.17), 0.015),
	("hand_R", "fore_R", (0.23, 0.19, 0.17), (0.24, 0.05, 0.02), 0.02),
	("thigh_R", "body", (0.40, 0.69, 0.39), (0.27, 0.62, 0.30), 0.035),
	("shin_R", "thigh_R", (0.27, 0.62, 0.30), (0.29, 0.83, 0.14), 0.012),
	("foot_R", "shin_R", (0.29, 0.83, 0.14), (0.29, 0.66, 0.02), 0.015),
])
STEALER_FEET = ("hand_R", "hand_L", "foot_R", "foot_L")


def _stealer_claws(po, lift=0.0, reach=0.0, sway=0.0):
	for side, k in (("R", -1), ("L", 1)):
		po["claw_" + side] = (reach * 42 - lift * 10 + sway * k * 4, 0, 0)
		po["claw2_" + side] = (reach * 34, 0, 0)
		po["blade_" + side] = (reach * 20 + sway * 3, 0, 0)


def _stealer_idle(t):
	po = {"body": (2.0 * S(t), 0, 0), "head": (4 * S(t, 0.3), 0, 12 * S(t, 0.15)),
		"tail1": (0, 0, 9 * S(t)), "tail2": (0, 0, 14 * S(t, -0.2))}
	_stealer_claws(po, lift=S(t, 0.1), sway=S(t, 0, 2))
	return po, (0, 0, 0)


def _stealer_walk(t):
	po = {"body": (4 * S(t, 0, 2), 0, 3 * S(t)), "head": (-4 * S(t, 0, 2), 0, -3 * S(t)),
		"tail1": (0, 0, 12 * S(t)), "tail2": (0, 0, 18 * S(t, -0.2))}
	_stealer_claws(po, lift=0.4 * S(t, 0, 2))
	# pares em diagonal: braço direito com a perna esquerda
	for limb_, side, ph in (("front", "R", 0.0), ("front", "L", 0.5), ("back", "L", 0.0), ("back", "R", 0.5)):
		lift = P(t, ph + 0.25)
		swing = S(t, ph)
		if limb_ == "front":
			po["farm_" + side] = (-24 * swing - 12 * lift, 0, 0)
			po["fore_" + side] = (-20 * lift, 0, 0)
			po["hand_" + side] = (30 * lift + 14 * swing, 0, 0)
		else:
			po["thigh_" + side] = (-26 * swing - 12 * lift, 0, 0)
			po["shin_" + side] = (36 * lift, 0, 0)
			po["foot_" + side] = (-18 * lift + 20 * swing, 0, 0)
	return po, (0, 0, 0)


def _stealer_attack(t, strike):
	k = strike(t)
	# ergue o tronco no preparo e dá o bote com as garras de cima
	po = {"body": (14 * k, 0, 0), "head": (-10 * k, 0, 0), "tail1": (-12 * k, 0, 0), "tail2": (-16 * k, 0, 0)}
	_stealer_claws(po, reach=k)
	for side in "RL":
		po["farm_" + side] = (-16 * max(k, 0), 0, 0)
	return po, (0, -0.8 * k, 0)


def _stealer_death(t):
	k = _ramp(t)
	po = {"body": (10 * k, 78 * k, 0), "head": (24 * k, 0, 20 * k), "tail1": (0, 0, 20 * k)}
	_stealer_claws(po, reach=0.6 * k)
	for side, s in (("R", -1), ("L", 1)):
		po["thigh_" + side], po["shin_" + side] = (-25 * k, 0, 0), (40 * k, 0, 0)
		po["farm_" + side] = (20 * k, 0, 0)
	return po, (0, 0, -1.2 * k)


# ------------------------------------------------------------- Zoanthrope
# Flutua: a cauda enrolada ondula e as garras de lado se mexem.
ZOAN = _mirror([
	("body", "root", (0.5, 0.50, 0.38), (0.5, 0.45, 0.58), 0.08),
	("head", "body", (0.5, 0.48, 0.62), (0.5, 0.40, 0.88), 0.22),
	("claw_R", "body", (0.34, 0.48, 0.50), (0.05, 0.52, 0.40), 0.02),
	("claw2_R", "body", (0.34, 0.52, 0.43), (0.18, 0.55, 0.30), 0.02),
	("tail1", "body", (0.5, 0.52, 0.38), (0.5, 0.42, 0.28), 0.04),
	("tail2", "tail1", (0.5, 0.42, 0.28), (0.5, 0.22, 0.16), 0.02),
	("tail3", "tail2", (0.5, 0.22, 0.16), (0.5, 0.36, 0.015), 0.02),
	("tail4", "tail3", (0.5, 0.36, 0.015), (0.5, 0.62, 0.10), 0.015),
])


def _zoan_parts(po, t, amp=1.0, spread=0.0):
	for i in range(4):
		po["tail%d" % (i + 1)] = (amp * (4 + i * 2) * S(t, -0.14 * i), 0, amp * (5 + i * 3) * S(t, -0.14 * i + 0.25))
	for side, k in (("R", -1), ("L", 1)):
		po["claw_" + side] = arm(k, 8 * S(t, 0.1, 2) - 22 * spread, 10 * S(t, 0.3, 2) + 30 * spread)
		po["claw2_" + side] = arm(k, 8 * S(t, 0.4, 2) - 16 * spread, 10 * S(t, 0.6, 2) + 22 * spread)


def _zoan_idle(t):
	po = {"body": (2 * S(t, 0.2), 2 * S(t, 0.4), 4 * S(t)), "head": (2.5 * S(t, 0.1, 2), 0, -3 * S(t))}
	_zoan_parts(po, t)
	return po, (0, 0, 0.3 * S(t))


def _zoan_walk(t):
	po = {"body": (13 + 2 * S(t), 3 * S(t, 0.25), 0), "head": (-6, 0, 0)}
	_zoan_parts(po, t, amp=1.3)
	for i in range(4):
		rx, ry, rz = po["tail%d" % (i + 1)]
		po["tail%d" % (i + 1)] = (rx + 5, ry, rz)  # a cauda fica para trás
	return po, (0, 0, 0.18 * S(t, 0, 2))


def _zoan_attack(t, strike):
	k = strike(t)
	# recolhe e solta a descarga psíquica
	po = {"body": (16 * k, 0, 0), "head": (10 * k, 0, 0)}
	_zoan_parts(po, t, amp=0.5, spread=k)
	for i in range(4):
		rx, ry, rz = po["tail%d" % (i + 1)]
		po["tail%d" % (i + 1)] = (rx - 10 * k, ry, rz)
	return po, (0, -0.6 * k, 0.5 * max(k, 0))


def _zoan_death(t):
	k = _ramp(t)
	po = {"body": (70 * k, 25 * k, 0), "head": (10 * k, 0, 0)}
	for i in range(4):
		po["tail%d" % (i + 1)] = (-14 * k, 0, 8 * k)
	return po, (0, -1.0 * k, -2.6 * k)


# ------------------------------------------------------------- Venom Brood
# Flutua baixo sobre os tentáculos, que ondulam; cada um tem dois segmentos.
# nome: (base, meio, ponta) em frações; medidos na malha por _venom_skin.
TENT_NAMES = "abcdefgh"
TENT = {n: ((0.5, 0.5, 0.45), (0.5, 0.4, 0.25), (0.5, 0.3, 0.05)) for n in TENT_NAMES}
VENOM = [("body", "root", (0.5, 0.55, 0.52), (0.5, 0.52, 0.72), 0.10),
	("fins", "body", (0.5, 0.60, 0.72), (0.5, 0.68, 0.96), 0.09),
	("head", "body", (0.5, 0.40, 0.58), (0.5, 0.22, 0.55), 0.06)]
# o miolo do corpo (centro e meios-eixos em frações); o que sobra fora dele se
# separa sozinho em um pedaço por tentáculo
CORE, CORE_R, CORE_TOP = (0.5, 0.52, 0.64), (0.21, 0.27, 0.27), 0.72


def _smooth(a, b, x):
	k = min(1.0, max(0.0, (x - a) / (b - a)))
	return k * k * (3 - 2 * k)


def _venom_skin(mesh, lo, hi, bones):
	"""Pesos pela própria superfície: a distância ao longo do tentáculo, do
	corpo (0) até a ponta (1). Põe os ossos de cada um no caminho dele."""
	size = hi - lo
	frac = lambda co: Vector(((co.x - lo.x) / size.x, (co.y - lo.y) / size.y, (co.z - lo.z) / size.z))
	weld, P = [], []
	index = {}
	for v in mesh.vertices:
		key = tuple(int(round(c / 1e-4)) for c in v.co)
		if key not in index:
			index[key] = len(P)
			P.append(v.co.copy())
		weld.append(index[key])
	adj = [set() for _ in P]
	for e in mesh.edges:
		a, b = weld[e.vertices[0]], weld[e.vertices[1]]
		if a != b:
			adj[a].add(b)
			adj[b].add(a)
	F = [frac(p) for p in P]
	core = [f.z > CORE_TOP or sum(((f[i] - CORE[i]) / CORE_R[i]) ** 2 for i in range(3)) < 1 for f in F]
	seen, parts = list(core), []
	for i in range(len(P)):
		if seen[i]:
			continue
		seen[i], stack, part = True, [i], [i]
		while stack:
			for y in adj[stack.pop()]:
				if not seen[y]:
					seen[y] = True
					stack.append(y)
					part.append(y)
		if len(part) > 250 and min(F[k].z for k in part) < 0.4:
			parts.append(part)
	parts = sorted(parts, key=len, reverse=True)[:len(TENT_NAMES)]
	# distância pela superfície a partir do miolo
	dist = {}
	heap = [(0.0, i) for i in range(len(P)) if core[i]]
	heapq.heapify(heap)
	while heap:
		d, x = heapq.heappop(heap)
		if x in dist:
			continue
		dist[x] = d
		for y in adj[x]:
			if y not in dist and not core[y]:
				heapq.heappush(heap, (d + (P[x] - P[y]).length, y))
	spec_body = _weights(VENOM)
	per = {}
	for name, part in zip(TENT_NAMES, parts):
		top = max(dist.get(k, 0.0) for k in part) or 1.0
		s = {k: dist.get(k, 0.0) / top for k in part}
		mean = lambda a, b: sum((F[k] for k in part if a <= s[k] <= b), Vector()) / max(1, sum(a <= s[k] <= b for k in part))
		TENT[name] = (tuple(mean(0.0, 0.1)), tuple(mean(0.45, 0.55)), tuple(mean(0.92, 1.0)))
		for k in part:
			body = 1.0 - _smooth(0.0, 0.18, s[k])
			outer = _smooth(0.35, 0.65, s[k])
			per[k] = {"body": body, "t%s1" % name: max(0.0, 1.0 - body - outer), "t%s2" % name: outer}
	print("@@    tentáculos:", len(parts), flush=True)
	for name in TENT_NAMES[:len(parts)]:
		base, mid, tip = TENT[name]
		bones += [("t%s1" % name, "body", base, mid), ("t%s2" % name, "t%s1" % name, mid, tip)]
	for v in mesh.vertices:
		yield v.index, per.get(weld[v.index]) or spec_body(v.co, lo, hi)


def _tentacles(po, t, amp=1.0, cycles=1, reach=0.0, limp=0.0):
	for i, (n, (a, m, b)) in enumerate(TENT.items()):
		ph = i * 0.37
		out = Vector((b[0] - a[0], b[1] - a[1], 0))
		front = b[1] < 0.45
		out = out.normalized() if out.length > 1e-3 else Vector((0, -1, 0))
		# levanta a ponta (giro na tangente) e rabeia em volta do corpo
		side = Vector((-out.y, out.x, 0))
		for seg, k, lag in ((1, 1.0, 0.0), (2, 1.7, -0.18)):
			up = amp * k * 8 * S(t, ph + lag, cycles) + reach * (34 if front else 8) * k - limp * 14 * k
			turn = amp * k * 7 * S(t, ph + lag + 0.25, cycles)
			R = Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(-up), 4, side)
			po["t%s%d" % (n, seg)] = R


def _venom_idle(t):
	po = {"body": (2 * S(t, 0.1), 2 * S(t, 0.35), 3 * S(t)), "head": (4 * S(t, 0, 2), 0, 8 * S(t, 0.2)), "fins": (3 * S(t, 0.3, 2), 0, 0)}
	_tentacles(po, t)
	return po, (0, 0, 0.18 * S(t))


def _venom_walk(t):
	po = {"body": (12, 3 * S(t), 4 * S(t, 0.25)), "head": (-6, 0, 0), "fins": (4 * S(t, 0, 2), 0, 0)}
	_tentacles(po, t, amp=1.7)
	return po, (0, 0, 0.2 * S(t, 0, 2))


def _venom_attack(t, strike):
	k = strike(t)
	po = {"body": (14 * k, 0, 0), "head": (-8 * k, 0, 0), "fins": (-10 * k, 0, 0)}
	_tentacles(po, t, amp=0.6, reach=k)
	return po, (0, -0.4 * k, 0.3 * max(k, 0))


def _venom_death(t):
	k = _ramp(t)
	po = {"body": (55 * k, 30 * k, 0), "head": (15 * k, 0, 0)}
	_tentacles(po, t, amp=1.0 - k, limp=k)
	return po, (0, 0, -2.0 * k)


# ------------------------------------------------------------- Gárgula
# Voadora: as duas asas (tools/models/gargoyle_wings.py, espelhadas) têm braço
# e mão; o peso delas vem só da distância ao centro, para a membrana dobrar sem
# rasgar.
GARG_BODY = [("body", "root", (0.5, 0.47, 0.55), (0.5, 0.31, 0.70), 0.05),
	("head", "body", (0.5, 0.27, 0.74), (0.5, 0.05, 0.82), 0.05),
	("tail1", "body", (0.5, 0.53, 0.51), (0.5, 0.70, 0.39), 0.02),
	("tail2", "tail1", (0.5, 0.70, 0.39), (0.5, 0.92, 0.03), 0.02)]
GARG = GARG_BODY + _mirror([
	("wing_R", "body", (0.465, 0.38, 0.78), (0.344, 0.44, 0.83), 0),
	("tip_R", "wing_R", (0.344, 0.44, 0.83), (0.01, 0.50, 0.97), 0),
])


def _garg_weights(co, lo, hi):
	size = hi - lo
	out = abs((co.x - lo.x) / size.x - 0.5)
	z = (co.z - lo.z) / size.z
	side = "R" if (co.x - lo.x) / size.x < 0.5 else "L"
	body = _weights(GARG_BODY)(co, lo, hi)
	# 0 no tronco, 1 na asa
	wing = _smooth(0.038, 0.07, out) * _smooth(0.70, 0.75, z)
	if wing <= 0.0:
		return body
	tip = _smooth(0.13, 0.19, out)
	w = {k: v * (1.0 - wing) for k, v in body.items()}
	w["wing_" + side] = wing * (1.0 - tip)
	w["tip_" + side] = wing * tip
	return {k: v for k, v in w.items() if v > 0.01}


def _flap(po, t, cycles, amp=1.0, fold=0.0, hold=0.0):
	for side, k in (("R", 1), ("L", -1)):
		po["wing_" + side] = (0, k * (hold + amp * 32 * S(t, 0.0, cycles)), k * fold * 0.6)
		po["tip_" + side] = (0, k * (amp * 24 * S(t, -0.16, cycles) - fold), 0)


def _garg_idle(t):
	po = {"body": (3 * S(t, 0.1), 0, 0), "head": (5 * S(t, 0.2), 0, 10 * S(t)),
		"tail1": (7 * S(t, 0, 2), 0, 6 * S(t)), "tail2": (10 * S(t, -0.15, 2), 0, 9 * S(t, -0.15))}
	_flap(po, t, 4)
	return po, (0, 0, 0.3 * S(t, 0.25, 4))


def _garg_walk(t):
	po = {"body": (26, 0, 0), "head": (-18, 0, 0), "tail1": (16 + 6 * S(t), 0, 0), "tail2": (10 + 9 * S(t, -0.15), 0, 0)}
	_flap(po, t, 1, amp=1.2)
	return po, (0, 0, 0.3 * S(t, 0.25))


def _garg_attack(t, strike):
	k = strike(t)
	po = {"body": (20 * k, 0, 0), "head": (-12 * k, 0, 0), "tail1": (-24 * k, 0, 0), "tail2": (-34 * k, 0, 0)}
	_flap(po, t, 2, amp=0.7)
	return po, (0, -0.5 * k, 0.2 * S(t, 0.25, 2))


def _garg_death(t):
	k = _ramp(t)
	po = {"body": (75 * k, 25 * k, 0), "head": (20 * k, 0, 0), "tail1": (-30 * k, 0, 0), "tail2": (-35 * k, 0, 0)}
	_flap(po, t, 2, amp=1.0 - k, fold=65 * k, hold=12 * k)
	return po, (0, 0, -2.8 * k)


def register(g):
	"""g: os globais de rig_creature.py."""
	shape = g["shape"]
	strike = lambda t: shape("strike", t, 0.0)
	table = (
		("ty_broodlord", BROOD, dict(height=7.0, tris=40000),
			(_brood_idle, _brood_walk, lambda t: _brood_attack(t, strike), _brood_death), ("foot_R", "foot_L")),
		("ty_genestealer", STEALER, dict(height=4.6, tris=25000),
			(_stealer_idle, _stealer_walk, lambda t: _stealer_attack(t, strike), _stealer_death), STEALER_FEET),
		("ty_zoanthrope", ZOAN, dict(height=7.0, lift=1.2, tris=30000),
			(_zoan_idle, _zoan_walk, lambda t: _zoan_attack(t, strike), _zoan_death), None),
		("ty_venom", VENOM, dict(height=5.5, lift=0.45, tris=25000),
			(_venom_idle, _venom_walk, lambda t: _venom_attack(t, strike), _venom_death), None),
		("ty_gargoyle", GARG, dict(height=4.4, lift=1.6, tris=20000),
			(_garg_idle, _garg_walk, lambda t: _garg_attack(t, strike), _garg_death), None),
	)
	for name, spec, cfg, fns, ground in table:
		bones = [("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0))] + [(n, p, h, t) for n, p, h, t, _ in spec]
		skin = None
		weigh = _garg_weights if name == "ty_gargoyle" else None
		if name == "ty_venom":
			# os ossos dos tentáculos entram quando a malha é medida
			skin = lambda mesh, lo, hi, b=bones: _venom_skin(mesh, lo, hi, b)
			spec = spec + [("t%s%d" % (n, k), "body" if k == 1 else "t%s1" % n, None, None, 0) for n in TENT_NAMES for k in (1, 2)]
		anims = _anims(spec, *fns, ground=ground, frames=(90, 24 if ground else 40, 30, 45))
		g["CREATURES"][name] = dict(g["_legion_src"](name), civ="tyranids", bones=bones, parts=[], anims=anims,
			weights=None if skin else weigh or _weights(spec), skin=skin, smooth=50, tex_max=2048, faces=True, anim_tris=800, move_scale=1.0, **cfg)
