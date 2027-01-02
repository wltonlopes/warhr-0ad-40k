"""Helbrute do Caos (helbrutes.glb, 2027-01-02; prancha "Ficha Técnica do
Helbrute do Caos.png"): o Dreadnought corrompido, no lugar do Dreadnought
recolorido. Entra em CREATURES de rig_creature.py por register(globals()).

O modelo vem de braços abertos em T: o canhão Reaper no braço direito (-X), já
virado uns 58 graus para a frente, e o punho no esquerdo. A pose do jogo é
toda das animações (os ombros baixam os braços, o cotovelo dobra para a
frente). Peças rígidas; só as mangueiras penduradas dos braços têm peso
contínuo entre o casco, o ombro e o antebraço, para não rasgarem.

Frações da caixa (medidas em fatias da malha): pés abaixo de z 0,076 (e o
tornozelo, dentro da barra da canela, até 0,15), canelas até 0,262, joelheiras
até 0,342, coxas até 0,455, centro das pernas em x 0,515; ombros em x 0,31/0,71 e z 0,70; cotovelos em
x 0,23/0,82; bocas do canhão em (0,10, 0,05, 0,67).
"""
import math

from mathutils import Matrix, Vector

NAME = "ch_helbrute"
MID = 0.515
FRAMES = 42
STRIDE = 1.9        # quanto o pé de apoio corre para trás (m)
DUTY = 0.6
LIFT = 0.5
CROUCH = -0.22      # joelhos dobrados: sobra perna para o passo
# repouso dos braços: (giro do ombro para a frente, ombro para baixo, cotovelo)
REST_GUN = (6, 16, 10)
REST_FIST = (18, 42, 48)
AIM = (14, 2, 18)   # canhão reto para a frente (58 + 14 + 18 = 90)
# tornozelos: centro e raios (x, y) da elipse; o pé direito está mais à frente
ANKLE = {"R": (0.3525, 0.405, 0.055, 0.145), "L": (0.675, 0.47, 0.056, 0.15)}
G = None


def _step(x, a, b):
	u = min(1.0, max(0.0, (x - a) / (b - a)))
	return u * u * (3 - 2 * u)


def weights(co, lo, hi):
	x, y, z = ((co[i] - lo[i]) / (hi[i] - lo[i]) for i in range(3))
	side = "R" if x < MID else "L"
	d = abs(x - MID)
	arm_z = 0.42 if side == "R" else 0.46
	if z < 0.455 and not (side == "R" and x < 0.3 and z > 0.36):
		cx, cy, rx, ry = ANKLE[side]
		# a casca da canela desce em volta do tornozelo até z 0,076: fora da
		# elipse do tornozelo é canela, dentro é pé
		inside = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 < 1.12
		dy = y - cy
		# abaixo de z 0,09 a barra só existe do lado de dentro; o resto são dedos
		toes = z < 0.09 and (x < 0.38 if side == "R" else x > 0.635)
		if z < 0.076 or toes or (z < 0.15 and inside):
			return {"foot_" + side: 1.0}
		# joelheira (placa da frente com a caveira) e as abas de fora: canela;
		# o tabardo e as mangueiras do meio ficam no casco
		if d < 0.075:
			return {"body": 1.0}
		if z < 0.262 or (z < 0.342 and y < (0.353 if side == "L" else 0.345 if x < 0.356 else 0.310)) or (z < 0.288 and d > 0.163):
			return {"shin_" + side: 1.0}
		# coxa presa ao quadril (as mangueiras de dentro ficam no casco)
		leg = _step(d, 0.075, 0.10)
		return {b: k for b, k in {"thigh_" + side: leg, "body": 1 - leg}.items() if k > 1e-3}
	if z > arm_z:
		if side == "R":
			hose = 1 - _step(z, 0.54, 0.60)
			arm = (1 - hose) * (1 - _step(x, 0.321, 0.3225)) + hose * (1 - _step(x, 0.25, 0.335))
			hand = (1 - hose) * (1 - _step(x, 0.222, 0.236)) + hose * (1 - _step(x, 0.18, 0.24))
		else:
			hose = 1 - _step(z, 0.60, 0.64)
			arm = (1 - hose) * _step(x, 0.6865, 0.6885) + hose * _step(x, 0.695, 0.735)
			hand = _step(x, 0.812, 0.826)
		if arm > 0:
			w = {"hand_" + side: arm * hand, "arm_" + side: arm * (1 - hand), "body": 1 - arm}
			return {b: k for b, k in w.items() if k > 1e-3}
	return {"body": 1.0}


def _rot(axis, deg):
	return Matrix.Rotation(math.radians(deg), 4, axis)


def _mix(a, b, k):
	return tuple(p + (q - p) * k for p, q in zip(a, b))


def _body(H, bob=0.0, pitch=0.0, roll=0.0, back=0.0, yaw=0.0, sway=0.0, crouch=CROUCH):
	R = _rot("Z", yaw) @ _rot("Y", roll) @ _rot("X", pitch)
	return Matrix.Translation(Vector((sway, back, bob + crouch))) @ G["_pivot"](H["body"], R)


def _arms(D, H, body, gun=REST_GUN, fist=REST_FIST, kick=0.0, raise_L=0.0, twist=0.0):
	"""gun/fist: (ombro para a frente, ombro para baixo, cotovelo para a
	frente), graus; kick: recuo do canhão para trás; raise_L: o punho sobe
	(giro no eixo lateral); twist: o canhão roda no eixo do cano."""
	for side, sg, (yaw, down, elbow) in (("R", 1, gun), ("L", -1, fist)):
		R = _rot("Z", sg * yaw) @ _rot("Y", -sg * down)
		if side == "L" and raise_L:
			R = _rot("X", -raise_L) @ R
		M = body @ G["_pivot"](H["arm_" + side], R)
		D["arm_" + side] = M
		E = _rot("Z", sg * elbow)
		if side == "R":
			if twist:
				E = E @ Matrix.Rotation(math.radians(twist), 4, Vector((-math.cos(math.radians(58)), -math.sin(math.radians(58)), 0)))
			if kick:
				M = Matrix.Translation(Vector((0, kick, 0))) @ M
		D["hand_" + side] = M @ G["_pivot"](H["hand_" + side], E)
	return D


def _planted(D, H, body):
	D["body"] = body
	for side in ("R", "L"):
		G["_dd_leg"](D, side, H, body, H["foot_" + side].copy(), 0.0)
	return D


def walk(t, H, T):
	# Máquina de guerra enlouquecida: pisadas de marreta, o casco cai sobre a
	# perna de apoio e os braços sacodem atrasados.
	s = math.sin(2 * math.pi * t)
	thud = G["_thud"](min(t % 0.5, (t - 0.5) % 0.5))
	body = _body(H, bob=0.07 - 0.17 * thud, pitch=3 + 1.6 * thud, roll=-2.6 * s, yaw=3.5 * s, sway=-0.10 * s)
	D = {"body": body}
	for side, ph in (("R", 0.0), ("L", 0.5)):
		u = (t + ph) % 1.0
		if u < DUTY:
			y, z, fp = -STRIDE / 2 + STRIDE * (u / DUTY), 0.0, 0.0
		else:
			w = (u - DUTY) / (1 - DUTY)
			y = STRIDE / 2 - STRIDE * G["_smooth"](w)
			z = LIFT * math.sin(math.pi * w) ** 0.8
			fp = -10 * math.sin(math.pi * min(1.0, w * 1.15))
		G["_dd_leg"](D, side, H, body, H["foot_" + side] + Vector((0, y, z)), fp)
	lag = math.sin(2 * math.pi * (t - 0.06))
	return _arms(D, H, body, gun=(REST_GUN[0] + 5 * lag, REST_GUN[1] + 3 * thud, REST_GUN[2]),
		fist=(REST_FIST[0] - 11 * lag, REST_FIST[1] + 4 * thud, REST_FIST[2] - 5 * lag))


def idle(t, H, T):
	# O motor treme, o casco respira e o canhão fareja de um lado para o outro;
	# o punho abre o braço num espasmo.
	w = math.sin(2 * math.pi * t)
	jerk = max(0.0, math.sin(2 * math.pi * (t * 2 - 0.35))) ** 6
	body = _body(H, bob=0.03 * w + 0.008 * math.sin(2 * math.pi * 15 * t), pitch=2 + 0.8 * w, yaw=2.5 * math.sin(2 * math.pi * t + 0.8))
	D = _planted({}, H, body)
	return _arms(D, H, body, gun=(REST_GUN[0] + 6 * math.sin(2 * math.pi * t + 0.4), REST_GUN[1] + 1.5 * w, REST_GUN[2]),
		fist=(REST_FIST[0] + 5 * jerk, REST_FIST[1] - 3 * w - 6 * jerk, REST_FIST[2] + 9 * jerk))


def shoot(t, H, T):
	# Canhão Reaper: mirado para a frente o clipe inteiro; os canos batem um
	# atrás do outro e o casco segura o coice.
	b = G["shape"]("burst", t, 0)
	body = _body(H, back=0.07 * b, pitch=1 - 1.3 * b, yaw=-1.5 * b)
	D = _planted({}, H, body)
	return _arms(D, H, body, gun=AIM, fist=(REST_FIST[0] - 6, REST_FIST[1] + 6, REST_FIST[2] + 4 * b), kick=0.24 * b, twist=7 * math.sin(4 * math.pi * t) * math.sin(math.pi * t))


def attack(t, H, T):
	# O punho recua, sobe e desce como um martelo; a lâmina do canhão vem de
	# fora para dentro logo depois.
	l, r = G["shape"]("strike", t, 0.0), G["shape"]("strike", t, 0.22)
	m = max(l, r)
	body = _body(H, yaw=-16 * l + 15 * r, pitch=2 + 8 * max(0.0, m), back=-0.5 * m, bob=-0.10 * max(0.0, m))
	D = _planted({}, H, body)
	lp, rp = max(0.0, l), max(0.0, r)
	up = max(0.0, -l) / 0.35
	return _arms(D, H, body, gun=(REST_GUN[0] + 48 * r, REST_GUN[1] - 8 * rp, REST_GUN[2] + 16 * rp),
		fist=(REST_FIST[0] + 52 * lp - 14 * up, REST_FIST[1] - 24 * lp - 30 * up, REST_FIST[2] - 22 * lp), raise_L=16 * up - 10 * lp)


def death(t, H, T):
	# Um espasmo para trás, os joelhos cedem e o casco tomba para a frente.
	j = math.sin(math.pi * min(1.0, t / 0.25)) if t < 0.25 else 0.0
	k = min(1.0, max(0.0, (t - 0.15) / 0.65)) ** 1.9
	settle = math.sin(math.pi * min(1.0, max(0.0, (t - 0.8) / 0.2))) * 0.06
	body = _body(H, bob=-1.15 * k + settle, pitch=-7 * j + 27 * k, roll=-7 * k, back=0.15 * j - 0.35 * k, yaw=6 * k)
	D = _planted({}, H, body)
	return _arms(D, H, body, gun=_mix(REST_GUN, (4, 30, 2), k), fist=_mix(REST_FIST, (4, 46, 20), k), raise_L=18 * j)


def register(g):
	global G
	G = g
	legs = [("R", 0.355, 0.47, 0.40, 0.405), ("L", 0.672, 0.50, 0.44, 0.47)]
	bones = [("root", None, (MID, 0.45, 0.0), (MID, 0.55, 0.0)), ("body", "root", (MID, 0.5, 0.44), (MID, 0.5, 0.8)),
		("arm_R", "body", (0.31, 0.52, 0.70), (0.23, 0.53, 0.69)), ("arm_L", "body", (0.71, 0.52, 0.71), (0.82, 0.53, 0.70)),
		("hand_R", "arm_R", (0.23, 0.53, 0.69), (0.10, 0.05, 0.67)), ("hand_L", "arm_L", (0.82, 0.53, 0.70), (1.0, 0.53, 0.69)),
		("prop_muzzle", "hand_R", (0.10, 0.05, 0.67), (0.10, 0.05, 0.67)),
		("prop_exhaust_R", "body", (0.406, 0.86, 1.0), (0.406, 0.86, 1.0)),
		("prop_exhaust_L", "body", (0.637, 0.86, 1.0), (0.637, 0.86, 1.0))]
	for sd, x, hy, ky, ay in legs:
		bones += [("thigh_" + sd, "body", (x, hy, 0.385), (x, ky, 0.262)), ("shin_" + sd, "thigh_" + sd, (x, ky, 0.262), (x, ay, 0.112)),
			("foot_" + sd, "shin_" + sd, (x, ay, 0.112), (x, ay - 0.3, 0.02))]
	g["CREATURES"][NAME] = dict(g["_legion_src"](NAME), civ="chaos", height=8.2, pivot=(MID, 0.45), move_scale=1.0, tris=14000, smooth=45,
		tex_max=2048, faces=True, bake=True, anim_tris=3000, weights=weights, bones=bones, parts=[],
		anims={"idle": {"frames": 110, "loop": True, "fn": idle}, "walk": {"frames": FRAMES, "loop": True, "fn": walk},
			"shoot": {"frames": 24, "loop": False, "fn": shoot}, "attack": {"frames": 44, "loop": False, "fn": attack},
			"death": {"frames": 54, "loop": False, "fn": death}})
