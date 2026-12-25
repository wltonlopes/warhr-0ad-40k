#!/usr/bin/env python3
"""Animações bípedes próprias do mod, feitas por código (sem Blender).

Cada animação parte de uma animação do jogo base (pernas, quadril, respiro)
e muda partes do corpo quadro a quadro: o tronco, a cabeça e os braços giram
como subárvores do esqueleto (a junta filha vai junto, então as posições
continuam coerentes), os braços vão por IK de dois ossos até um ponto
relativo ao ombro e a mão gira até a arma (weapon_R) apontar para onde se
quer. Eixos: no espaço do modelo a frente do personagem é -Z (Y para cima,
+X do lado dos ossos _L); aqui os pontos e direções são escritos no espaço do
personagem (x para o lado _L, y para cima, z PARA A FRENTE) e F() converte.
Arma no weapon_R: a boca do cano fica em -Z do prop e o cima da arma em +Y;
cajado e lança de pé: +Y = ponta (o +Z do Blender).

Grava art/animation/biped/w40k/<nome>.dae.cached.psa (no corpo do jogo;
tools/animation/retarget_actors.py ajusta a cada malha) e as variantes
art/variants/biped/<estilo>/... que os actors usam:
  bonesinger: cajado (anda e fica como o lanceiro), lançamento com o
     cajado e construção cantada (braços erguidos, como uma oração e uma
     ovação, curvando e erguendo de novo);
  harlequin: pistola numa mão só, tudo ágil e alegre: espera saltitante,
     caminhada aos pulinhos, corrida com o braço livre aberto, tiro de
     duelista (de lado, braço esticado, coice) e tiro com pirueta.

Uso (na pasta do mod):  python3 tools/animation/gen_biped_anims.py
"""
import math
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import retarget_actors as ra  # noqa: E402  (acerta LD_LIBRARY_PATH e reabre o processo)

MOD = ra.MOD
N = {n: i for i, n in enumerate(ra.NAMES)}
CHILDREN = [[c for c, p in enumerate(ra.PARENTS) if p == b] for b in range(len(ra.NAMES))]
HEADER = "Gerado por tools/animation/gen_biped_anims.py: mude lá e rode de novo."


def subtree(b):
	out, stack = [], [b]
	while stack:
		x = stack.pop()
		out.append(x)
		stack.extend(CHILDREN[x])
	return out


SUB = [subtree(b) for b in range(len(ra.NAMES))]


# ----------------------------------------------------------------- matemática
def rot_axis(axis, deg):
	a = np.asarray(axis, float)
	a = a / np.linalg.norm(a)
	t = math.radians(deg)
	x, y, z = a
	c, s, C = math.cos(t), math.sin(t), 1 - math.cos(t)
	return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s],
		[y * x * C + z * s, c + y * y * C, y * z * C - x * s],
		[z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def rot_between(u, v):
	u = u / np.linalg.norm(u)
	v = v / np.linalg.norm(v)
	c = float(np.clip(u @ v, -1, 1))
	axis = np.cross(u, v)
	if np.linalg.norm(axis) < 1e-8:
		if c > 0:
			return np.eye(3)
		axis = np.cross(u, [1, 0, 0] if abs(u[0]) < 0.9 else [0, 1, 0])
	return rot_axis(axis, math.degrees(math.acos(c)))


def frame_of(fwd, up):
	"""Rotação cujo +Z é fwd e +Y fica o mais perto possível de up."""
	z = np.asarray(fwd, float)
	z = z / np.linalg.norm(z)
	y = np.asarray(up, float) - z * (np.asarray(up, float) @ z)
	y = y / np.linalg.norm(y)
	x = np.cross(y, z)
	return np.column_stack((x, y, z))


def F(x, y=None, z=None):
	"""Espaço do personagem (z para a frente) -> espaço do modelo (frente -Z)."""
	if y is None:
		x, y, z = x
	return np.array((x, y, -z), float)


def smooth(a, b, t):
	t = min(1.0, max(0.0, (t - a) / (b - a)))
	return t * t * (3 - 2 * t)


def lerp(a, b, t):
	return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


# ----------------------------------------------------------------- pose
class Pose:
	def __init__(self, state):
		self.P = state[:, :3].astype(np.float64).copy()
		self.R = np.array([ra.quat_to_mat(q) for q in state[:, 3:]])

	def rotate(self, b, D, pivot=None):
		"""Gira o osso b e tudo abaixo dele (D no espaço do modelo)."""
		idx = SUB[b]
		c = self.P[b] if pivot is None else np.asarray(pivot, float)
		self.P[idx] = c + (self.P[idx] - c) @ D.T
		self.R[idx] = D @ self.R[idx]

	def move(self, b, d):
		self.P[SUB[b]] += d

	def aim(self, b, child, direction):
		self.rotate(b, rot_between(self.P[child] - self.P[b], np.asarray(direction, float)))

	def arm(self, side, offset, pole):
		"""IK de dois ossos: a mão do lado (R/L) vai ao ombro + offset, o
		cotovelo para pole (os dois no espaço do personagem)."""
		a, f, h = N["arm_" + side], N["forearm_" + side], N["hand_" + side]
		A = self.P[a]
		target = A + F(offset)
		pole = F(pole)
		l1 = np.linalg.norm(self.P[f] - A)
		l2 = np.linalg.norm(self.P[h] - self.P[f])
		d = np.asarray(target, float) - A
		dist = float(np.clip(np.linalg.norm(d), abs(l1 - l2) + 1e-3, (l1 + l2) * 0.995))
		dn = d / np.linalg.norm(d)
		cos_a = (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist)
		ang = math.acos(float(np.clip(cos_a, -1, 1)))
		p = np.asarray(pole, float)
		p = p - dn * (p @ dn)
		if np.linalg.norm(p) < 1e-6:
			p = np.array([0.0, -1.0, 0.0])
		p = p / np.linalg.norm(p)
		elbow = A + l1 * (math.cos(ang) * dn + math.sin(ang) * p)
		self.aim(a, f, elbow - A)
		self.aim(f, h, A + dn * dist - self.P[f])

	def weapon(self, muzzle, up, side="R"):
		"""Gira a mão até a arma do weapon_R (weapon_L) apontar a boca (ou a
		lâmina deitada) para muzzle e o cima dela (a ponta do cajado de pé)
		para up; as duas no espaço do personagem."""
		w = N["weapon_" + side]
		D = frame_of(-F(muzzle), F(up)) @ self.R[w].T
		self.rotate(N["hand_" + side], D)

	def twist(self, deg_yaw=0.0, deg_bow=0.0, deg_roll=0.0, head=None):
		"""Tronco: giro (yaw, + = ombro direito para a frente), curvar (+ = para
		a frente) e inclinar de lado (+ = para a esquerda), repartidos pela
		coluna; a cabeça olha de volta para a frente (head: graus extras de
		curvar a cabeça, + = para baixo)."""
		for name, part in (("spine", 0.35), ("spine1", 0.35), ("chest", 0.3)):
			b = N[name]
			D = rot_axis((0, 1, 0), -deg_yaw * part) @ rot_axis((1, 0, 0), -deg_bow * part) @ rot_axis((0, 0, 1), -deg_roll * part)
			self.rotate(b, D)
		nb = N["neck"]
		D = rot_axis((0, 1, 0), deg_yaw * 0.7)
		if head:
			D = rot_axis((1, 0, 0), -head) @ D
		self.rotate(nb, D)

	def state(self):
		out = np.zeros((len(self.P), 7))
		out[:, :3] = self.P
		out[:, 3:] = [ra.mat_to_quat(r) for r in self.R]
		return out


def base_states(anim):
	data = ra.sa.psa_of(anim)
	r = ra.pp.Reader(data, 12)
	r.string()
	frame, nb, nf = r.get("fII")
	return frame, ra.pp.read_psa(data).astype(np.float64)


def write_psa(name, frame_len, states):
	nf, nb = states.shape[:2]
	label = name.encode("latin-1")
	body = struct.pack("<I", len(label)) + label + struct.pack("<fII", frame_len, nb, nf) + states.astype("<f4").tobytes()
	data = b"PSSA" + struct.pack("<II", 1, len(body)) + body
	path = os.path.join(MOD, "art", "animation", "biped", "w40k", name + ".dae.cached.psa")
	os.makedirs(os.path.dirname(path), exist_ok=True)
	open(path, "wb").write(data)
	return "biped/w40k/%s.dae" % name


def make(name, base, frames, fn):
	"""fn(pose, t): muda a pose do quadro (t de 0 a 1, o último quadro fecha o
	laço no primeiro). O quadro de base corre em laço na mesma duração
	(frames 0: os quadros da base, mesma duração dela)."""
	frame_len, st = base_states(base)
	frames = frames or len(st)
	out = []
	for i in range(frames):
		t = i / frames
		p = Pose(st[int(round(t * len(st))) % len(st)])
		fn(p, t)
		out.append(p.state())
	rel = write_psa(name, frame_len, np.array(out))
	print("  %-44s %3d quadros (base %s)" % (rel, frames, base))
	return rel


# ----------------------------------------------------------------- Cantor dos Ossos
def chant(p, t):
	"""Oração e ovação: curvado com os braços à frente (t = 0) e erguido com os
	braços em V e o cajado ao alto (t = 0,5), as mãos pulsando lá em cima."""
	e = 0.5 - 0.5 * math.cos(2 * math.pi * t)
	pump = 0.1 * math.sin(6 * math.pi * t) * e
	p.twist(deg_bow=lerp(24, -9, e), deg_roll=4 * math.sin(2 * math.pi * t), head=float(lerp(14, -22, e)))
	r = lerp((-0.22, -0.42, 0.72), (-0.42, 1.0 + pump, 0.22), e)
	l = lerp((0.22, -0.32, 0.7), (0.5, 0.95 + pump, 0.18), e)
	p.arm("R", r, (-1, -0.3, -0.4))
	p.arm("L", l, (1, -0.3, -0.4))
	p.weapon(lerp((0, -0.75, 0.66), (0, 0.15, 1), e), lerp((0, 0.66, 0.75), (0, 1, -0.15), e))


def cast(p, t):
	"""Lançamento: o cajado sobe atrás da cabeça e desce apontado para o alvo
	(t = 0,5), a outra mão aberta à frente."""
	up = smooth(0.0, 0.35, t) * (1 - smooth(0.45, 0.55, t))
	hit = smooth(0.4, 0.52, t) * (1 - smooth(0.7, 1.0, t))
	p.twist(deg_yaw=lerp(-20, 25, hit) * max(up, hit), deg_bow=lerp(-6, 14, hit) * max(up, hit))
	rest = (-0.25, -0.75, 0.3)
	r = lerp(lerp(rest, (-0.3, 0.75, -0.15), up), (-0.08, 0.15, 1.0), hit)
	p.arm("R", r, (-1, -0.6, -0.2))
	l = lerp((0.25, -0.8, 0.2), (0.05, 0.05, 0.95), hit)
	p.arm("L", l, (1, -0.6, 0))
	staff_up = (0, 1, 0.1)
	p.weapon(lerp(lerp((0, 0, 1), (0, -0.3, 1), up), (0, -1, 0.15), hit),
		lerp(lerp(staff_up, (0, 1, 0.5), up), (0, 0.2, 1), hit))


# ----------------------------------------------------------------- Vidente
def seer_idle(p, t):
	"""De pé, sereno: a mão livre solta ao lado do corpo (a manga cai) e a
	espada baixa, de ponta para a frente e para baixo."""
	s = math.sin(2 * math.pi * t)
	p.twist(deg_bow=2, head=3 + 3 * s)
	p.arm("L", (0.12, -1.05, 0.12 + 0.03 * s), (1, 0, -1))
	p.arm("R", (-0.2, -0.85, 0.35), (-1, 0, -1))
	p.weapon((0, 0.83, 0.55), (0, -0.55, 0.83))


def seer_slash(p, t):
	"""Golpe de cima para baixo, de pé: a espada sobe por trás do ombro e
	desce em diagonal à frente (t = 0,5); a outra mão aberta à frente."""
	up = smooth(0.0, 0.38, t) * (1 - smooth(0.42, 0.52, t))
	hit = smooth(0.42, 0.52, t) * (1 - smooth(0.65, 1.0, t))
	p.twist(deg_yaw=lerp(-25, 30, hit) * max(up, hit), deg_bow=lerp(-4, 16, hit) * max(up, hit))
	rest = (-0.2, -0.85, 0.35)
	r = lerp(lerp(rest, (-0.35, 0.7, -0.05), up), (0.15, -0.2, 0.85), hit)
	p.arm("R", r, (-1, -0.3, -0.3))
	p.arm("L", lerp((0.12, -1.0, 0.15), (0.2, -0.2, 0.7), max(up, hit) * 0.8), (1, -0.5, 0))
	# weapon(lado chato da lâmina, direção da lâmina)
	p.weapon(lerp(lerp((0, 0.83, 0.55), (0, 0.2, 1), up), (0, 0.98, 0.2), hit),
		lerp(lerp((0, -0.55, 0.83), (0, 1, -0.2), up), (0.3, -0.25, 0.92), hit))


# ----------------------------------------------------------------- Arlequim
GUN_UP = ((0, 1, 0.12), (0, 0.1, -1))  # cano para cima, perto do rosto


def harlequin_idle(p, t):
	"""Espera saltitante: quica na ponta dos pés, balança o corpo, pistola
	erguida junto do rosto e a mão livre dançando ao lado."""
	s = math.sin(2 * math.pi * t)
	p.move(N["hip"], (0, 0.05 * abs(math.sin(4 * math.pi * t)), 0))
	p.twist(deg_yaw=8 * s, deg_roll=6 * s, head=-4 + 6 * math.sin(4 * math.pi * t))
	p.arm("R", (-0.12, 0.08 + 0.05 * s, 0.38), (-0.6, -1, -0.2))
	p.weapon(*GUN_UP)
	p.arm("L", (0.6, -0.35 + 0.25 * math.sin(2 * math.pi * t + 1), 0.2 + 0.15 * s), (0.4, -0.4, -1))


def harlequin_walk(p, t):
	"""Caminhada aos pulinhos: o corpo sobe a cada passo, gira de um lado
	para o outro e o braço livre abre e balança."""
	s = math.sin(2 * math.pi * t)
	p.move(N["hip"], (0, 0.09 * abs(math.sin(2 * math.pi * t)), 0))
	p.twist(deg_yaw=10 * s, deg_roll=7 * s, head=-3)
	p.arm("R", (-0.18, 0.02, 0.4 + 0.08 * s), (-0.6, -1, -0.2))
	p.weapon(*GUN_UP)
	p.arm("L", (0.62, -0.2 + 0.3 * abs(s), -0.25 * s), (0.3, -0.3, -1))


def harlequin_run(p, t):
	"""Corrida acrobática: inclinado para a frente, pistola apontada à
	frente e o braço livre aberto para trás, como asa."""
	s = math.sin(2 * math.pi * t)
	p.move(N["hip"], (0, 0.07 * abs(math.sin(2 * math.pi * t)), 0))
	p.twist(deg_yaw=6 * s, deg_bow=12, deg_roll=5 * s, head=-12)
	p.arm("R", (-0.05, -0.05, 0.95), (-1, -0.8, 0))
	p.weapon((0, -0.05, 1), (0, 1, 0))
	p.arm("L", (0.75, 0.15 + 0.1 * s, -0.55), (0, -1, 0.3))


def aim_shot(p, t, fire=0.5, turn=1.0):
	"""Tiro de duelista: de lado (ombro da arma à frente), braço esticado,
	o outro braço aberto para trás e para o alto; coice no disparo."""
	aim = smooth(0.05, 0.4, t) * turn
	kick = smooth(fire, fire + 0.05, t) * (1 - smooth(fire + 0.08, fire + 0.35, t))
	p.twist(deg_yaw=38 * aim, deg_bow=-4 * kick, head=-3 * aim)
	ready = (-0.12, 0.08, 0.38)
	shot = (0.0, 0.02 + 0.14 * kick, 1.12 - 0.2 * kick)
	p.arm("R", lerp(ready, shot, aim), (-1, -0.8, 0))
	pitch = math.radians(32 * kick)
	fwd = lerp(GUN_UP[0], (0, math.sin(pitch), math.cos(pitch)), aim)
	up = lerp(GUN_UP[1], (0, math.cos(pitch), -math.sin(pitch)), aim)
	p.weapon(fwd, up)
	p.arm("L", lerp((0.6, -0.4, 0.15), (0.7, 0.45, -0.45), aim), (0.2, -1, 0.3))


def harlequin_shoot(p, t):
	aim_shot(p, t)


def harlequin_spin(p, t):
	"""Pirueta com pulo (giro inteiro no ar) e o tiro na aterrissagem."""
	spin = smooth(0.0, 0.42, t)
	hop = math.sin(math.pi * min(1.0, t / 0.42)) if t < 0.42 else 0.0
	aim_shot(p, max(0.0, (t - 0.42) / 0.58) * 0.9 + 0.1 if t >= 0.42 else 0.0, fire=0.55)
	if t < 0.42:
		# braços recolhidos no giro: pistola junto ao peito
		p.arm("R", (0.1, -0.15, 0.35), (-1, -1, 0))
		p.weapon(*GUN_UP)
		p.arm("L", (-0.05, -0.2, 0.35), (1, -1, 0))
	hip = N["hip"]
	p.move(hip, (0, 0.55 * hop, 0))
	pivot = p.P[hip].copy()
	pivot[1] = 0
	p.rotate(hip, rot_axis((0, 1, 0), 360 * spin), pivot)


# ----------------------------------------------------------------- T'au
# Fuzil T'au: o soldado T'au tem a cabeça baixa entre ombreiras grandes, e o
# tiro do jogo base (mãos na altura do olho humano) deixa a arma acima do
# elmo. Aqui a coronha fica no ombro e o cano na altura do visor; parado e
# andando, o fuzil vai em "pronto baixo" (cano para a frente e para baixo).
def tau_hold(p, aim, kick=0.0, sway=0.0):
	"""aim 0: pronto baixo; 1: mirando. kick: coice do disparo (0 a 1)."""
	low, shot = (0.04, -0.6, 0.4), (-0.02, -0.24 + 0.05 * kick, 0.44 - 0.12 * kick)
	r = lerp(low, shot, aim) + np.array((0, 0.02 * sway, 0))
	p.arm("R", r, (-1, -1, -0.2))
	pitch = math.radians(float(lerp(-30, 0, aim)) + 14 * kick + 3 * sway)
	fwd = np.array((0, math.sin(pitch), math.cos(pitch)))
	p.weapon(fwd, (0, math.cos(pitch), -math.sin(pitch)))
	# mão de apoio no guarda-mão, à frente da mão do gatilho ao longo do cano
	grip = p.P[N["hand_R"]] + F(fwd) * 0.55 + F(0, -0.06, 0)
	p.arm("L", F(grip - p.P[N["arm_L"]]), (1, -1, 0))


def tau_idle(p, t):
	s = math.sin(2 * math.pi * t)
	p.twist(deg_bow=3, head=4 + 2 * s)
	tau_hold(p, 0.0, sway=s)


def tau_walk(p, t):
	p.twist(deg_bow=4, head=3)
	tau_hold(p, 0.15, sway=math.sin(4 * math.pi * t))


def tau_run(p, t):
	p.twist(deg_bow=12, head=-6)
	tau_hold(p, 0.3, sway=math.sin(4 * math.pi * t))


def tau_shoot(p, t, fire=0.35):
	aim = smooth(0.0, 0.25, t) * (1 - smooth(0.85, 1.0, t)) if t > 0.5 else smooth(0.0, 0.25, t)
	kick = smooth(fire, fire + 0.05, t) * (1 - smooth(fire + 0.08, fire + 0.4, t))
	p.twist(deg_yaw=12 * aim, deg_bow=6 * aim - 4 * kick, head=8 * aim)
	tau_hold(p, aim, kick)


def tau_kneel_shoot(p, t, fire=0.35):
	kick = smooth(fire, fire + 0.05, t) * (1 - smooth(fire + 0.08, fire + 0.4, t))
	p.twist(deg_yaw=10, deg_bow=4 - 4 * kick, head=8)
	tau_hold(p, 1.0, kick)


def tau_kneel_idle(p, t):
	s = math.sin(2 * math.pi * t)
	p.twist(deg_bow=2, head=5)
	tau_hold(p, 0.55, sway=s)


# ----------------------------------------------------------------- andadores
# Dreadnought, Brutamontes, Killa Kan, Sentinela, trajes de batalha: máquinas
# com braços que são suportes de arma. As animações de fuzil da infantaria
# dobram o cotovelo e juntam as mãos na arma, e a malha rígida rasga; a
# corrida de soldado não combina com uma máquina de toneladas. Aqui os braços
# ficam quase retos, apontados para a frente, o tronco gira pouco, o corpo
# afunda a cada pisada e não há corrida (Run é o mesmo passo, mais rápido).
WALKER_R, WALKER_L = (-0.22, -0.42, 0.82), (0.22, -0.42, 0.82)


def walker_arms(p, kick_r=0.0, kick_l=0.0, sway=0.0, lift=0.0):
	p.arm("R", np.array(WALKER_R) + (0, 0.04 * sway + lift + 0.1 * kick_r, -0.22 * kick_r), (-1, -1, -0.2))
	p.arm("L", np.array(WALKER_L) + (0, -0.04 * sway + lift + 0.1 * kick_l, -0.22 * kick_l), (1, -1, -0.2))


def walker_idle(p, t):
	s = math.sin(2 * math.pi * t)
	p.twist(deg_yaw=4 * s, deg_bow=3, head=2)
	walker_arms(p, sway=s)


def walker_walk(p, t):
	# duas pisadas por ciclo: o corpo afunda no impacto e o tronco balança
	step = abs(math.sin(2 * math.pi * t))
	p.move(N["hip"], (0, -0.07 * (1 - step), 0))
	s = math.sin(2 * math.pi * t)
	p.twist(deg_yaw=5 * s, deg_bow=5, deg_roll=3 * s, head=3)
	walker_arms(p, sway=s)


def walker_shoot(p, t):
	# rajada das duas armas, alternando, com coice no braço e no tronco
	kr = smooth(0.2, 0.25, t) * (1 - smooth(0.27, 0.5, t))
	kl = smooth(0.45, 0.5, t) * (1 - smooth(0.52, 0.75, t))
	p.twist(deg_yaw=3 * (kl - kr), deg_bow=4 - 3 * max(kr, kl), head=2)
	walker_arms(p, kr, kl, lift=0.08)


def walker_punch(p, t):
	# punho de combate: o braço direito recua, o tronco gira e o soco vai à
	# frente e para baixo (t = 0,5); o esquerdo continua apontado
	back = smooth(0.0, 0.35, t) * (1 - smooth(0.4, 0.5, t))
	hit = smooth(0.4, 0.5, t) * (1 - smooth(0.7, 1.0, t))
	p.twist(deg_yaw=-22 * back + 26 * hit, deg_bow=3 + 12 * hit, head=2)
	r = lerp(lerp(WALKER_R, (-0.45, -0.1, 0.1), back), (-0.05, -0.55, 1.0), hit)
	p.arm("R", r, (-1, -1, -0.2))
	p.arm("L", WALKER_L, (1, -1, -0.2))


def walker_death(p, t):
	# tomba para a frente sobre os joelhos: o quadril afunda e o corpo gira
	# em volta dos pés; os braços caem
	fall = smooth(0.0, 0.7, t)
	walker_arms(p, lift=-0.3 * fall)
	p.twist(deg_bow=5 + 25 * fall, head=10 * fall)
	hip = N["hip"]
	p.move(hip, (0, -0.45 * fall, 0))
	pivot = p.P[hip].copy()
	pivot[1] = 0
	p.rotate(hip, rot_axis((1, 0, 0), -float(lerp(0, 55, smooth(0.25, 0.9, t)))), pivot)


def walker_main(promo):
	"""Estilo biped/walker/{relax,ready,death}.xml."""
	spear = "biped/infantry/spearman/"
	i = make("walker_idle", spear + "idle_relax.dae", 80, walker_idle)
	w = make("walker_walk", spear + "walk_relax.dae", 0, walker_walk)
	sh = make("walker_shoot", spear + "idle_relax.dae", 40, walker_shoot)
	pu = make("walker_punch", spear + "idle_relax.dae", 36, walker_punch)
	de = make("walker_death", spear + "idle_relax.dae", 40, walker_death)
	rows = [A("Idle", i, 30, 1), A("Idle", i, 34, 2), A("Walk", w, 24, 3), A("Walk", w, 25, 4), A("Run", w, 16, 5), A("Run", w, 17, 6),
		A("attack_ranged", sh, 150, 1, event="0.25", load="0.6"), A("attack_melee", pu, 100, 1, event="0.5")] + promo
	for stance in ("relax", "ready"):
		variant("biped/walker/%s.xml" % stance, stance, rows,
			"Andador (Dreadnought, Killa Kan, Sentinela, trajes): braços retos como suportes de arma, passo pesado sem corrida, rajada alternada e punho de combate.")
	# como biped/death_infantry.xml: herda biped/base_death_infantry.xml
	variant("biped/walker/death.xml", "death", [A("Death", de, 60, 1)],
		"Andador destruído: tomba para a frente sobre os joelhos.")
	path = os.path.join(MOD, "art", "variants", "biped", "walker", "death.xml")
	text = open(path, encoding="utf-8").read().replace('<variant name="death">', '<variant file="biped/base_death_infantry.xml">')
	open(path, "w", encoding="utf-8").write(text)


# ----------------------------------------------------------------- robôs dos Mecânicos
# O Palatir (Adeptus Mechanicus) segue o Knight Paladin dos Cavaleiros
# Imperiais: canhão no braço direito e espada-serra no esquerdo. O tronco
# gira para mirar (o braço não dobra: é o suporte da arma), o canhão de
# plasma segura um instante carregando, e o disparo empurra o braço para trás
# e para cima, o tronco recua e o quadril afunda nas pernas. O Kataphron, no
# modelo, é um robô Kastelan do Legio Cybernetica: punhos com blasters de
# fósforo nos dois braços. Ele firma o corpo e solta três jatos alternados,
# direito, esquerdo, direito. O resto (parado, andar, corpo a corpo) segue o
# estilo brute (gen_civs.py).
def straight_hand(p, side):
	"""Mão e dedos no prolongamento do antebraço: nos robôs a arma (ou o
	punho) é parte da malha do braço, feita em pose T; o pulso e os dedos das
	animações-base (a lança de pé do lanceiro) apontariam o canhão para o alto."""
	f, h, g = N["forearm_" + side], N["hand_" + side], N["finger_" + side]
	d = p.P[h] - p.P[f]
	p.aim(h, g, d)
	# os dedos também: a mão fechada na lança curva o cano preso a eles
	p.aim(g, N["fingertip_" + side], d)


# Braços em repouso: esticados, pendendo um pouco afastados do corpo (o
# tronco largo e as ombreiras); as animações de civil do jogo base juntam as
# mãos na frente do corpo e o braço esquerdo atravessava o tronco.
REACH = 1.3
HANG_OUT, HANG_FWD = 0.38, 0.12


def hang(side, swing=0.0, out=HANG_OUT):
	"""Direção do braço pendente (espaço do personagem): swing > 0 vai à frente."""
	sgn = -1 if side == "R" else 1
	d = np.array((sgn * out, -1.0, HANG_FWD + swing))
	return d / np.linalg.norm(d)


def straight_arm(p, side, d, length=REACH):
	"""Braço esticado na direção d (o cotovelo dobra para trás e para fora se
	o alvo ficar ao alcance)."""
	sgn = -1 if side == "R" else 1
	p.arm(side, np.asarray(d, float) * length, (sgn * 0.6, -0.3, -1))
	straight_hand(p, side)


def toward(a, b, t):
	d = lerp(a, b, t)
	return d / np.linalg.norm(d)


def robot_idle(p, t):
	# parado: olha em volta devagar (o tronco gira), os braços quase imóveis
	s = math.sin(2 * math.pi * t)
	p.twist(deg_yaw=6 * s, deg_bow=2, head=-2)
	straight_arm(p, "R", hang("R", 0.03 * s))
	straight_arm(p, "L", hang("L", -0.03 * s))


def robot_walk(p, t):
	# andar pesado: as pernas da caminhada do jogo base, o tronco balança
	# pouco e os braços esticados oscilam ao lado do corpo, opostos às pernas
	s = math.sin(2 * math.pi * t)
	p.twist(deg_yaw=4 * s, deg_bow=3, deg_roll=2 * s, head=-2)
	straight_arm(p, "R", hang("R", 0.22 * s))
	straight_arm(p, "L", hang("L", -0.22 * s))


PAL_AIM_R = (-0.06, 0.04, 1.3)


def palatir_shoot(p, t, fire=0.45):
	aim = smooth(0.0, 0.3, t) * (1 - smooth(0.82, 1.0, t))
	kick = smooth(fire, fire + 0.04, t) * (1 - smooth(fire + 0.06, fire + 0.4, t))
	charge = smooth(0.28, 0.32, t) * (1 - smooth(fire - 0.01, fire, t))
	shake = 0.012 * charge * math.sin(2 * math.pi * t * 40)
	p.move(N["hip"], (0, -0.06 * kick - 0.02 * aim, 0))
	p.twist(deg_yaw=14 * aim - 4 * kick, deg_bow=2 * aim - 9 * kick, head=-2 * aim)
	# o braço gira esticado do repouso até a mira (direção, não posição: no
	# meio do caminho o cotovelo não dobra); o coice ergue um pouco o cano e
	# encolhe o braço
	d = toward(hang("R"), np.array(PAL_AIM_R) / np.linalg.norm(PAL_AIM_R), aim) + np.array((0.0, 0.1 * kick, 0.0))
	d = d / np.linalg.norm(d)
	p.arm("R", d * (REACH - 0.12 * kick) + np.array((0.0, shake, 0.0)), (-0.6, -1, 0))
	straight_hand(p, "R")
	# a espada fica baixa, um pouco à frente, afastada do corpo
	straight_arm(p, "L", hang("L", 0.25 * aim, out=HANG_OUT + 0.1 * aim))


KAS_AIM = (0.12, -0.08, 1.0)


def kastelan_shoot(p, t):
	ready = smooth(0.0, 0.15, t) * (1 - smooth(0.85, 1.0, t))
	kicks = []
	for at in (0.25, 0.45, 0.65):
		kicks.append(smooth(at, at + 0.03, t) * (1 - smooth(at + 0.05, at + 0.17, t)))
	kr, kl = max(kicks[0], kicks[2]), kicks[1]
	p.move(N["hip"], (0, -0.04 * ready - 0.02 * max(kr, kl), 0))
	p.twist(deg_yaw=4 * (kr - kl), deg_bow=5 * ready - 3 * max(kr, kl), head=-3 * ready)
	for side, k in (("R", kr), ("L", kl)):
		sgn = -1 if side == "R" else 1
		aim = np.array((sgn * KAS_AIM[0], KAS_AIM[1], KAS_AIM[2]))
		d = toward(hang(side), aim / np.linalg.norm(aim), ready) + np.array((0.0, 0.08 * k, 0.0))
		d = d / np.linalg.norm(d)
		p.arm(side, d * (REACH - 0.15 * k), (sgn, -1, -0.2))
		straight_hand(p, side)


def mech_robots_main(promo):
	"""Estilos biped/palatir e biped/kastelan: parado, andar e tiro próprios
	(braços esticados longe do tronco); o corpo a corpo segue o brute."""
	spear = "biped/infantry/spearman/"
	cit = "biped/citizen/"
	idle = make("robot_idle", spear + "idle_relax.dae", 90, robot_idle)
	walk = make("robot_walk", cit + "walk_relax_m_aggresive.dae", 0, robot_walk)
	sh_p = make("palatir_shoot", spear + "idle_relax.dae", 48, palatir_shoot)
	sh_k = make("kastelan_shoot", spear + "idle_relax.dae", 44, kastelan_shoot)
	knife = ["biped/infantry/knife/attack_melee_knife_%s.dae" % k for k in "abc"]
	base = [A("Idle", idle, 30, 1), A("Idle", idle, 33, 2), A("Walk", walk, 30, 3), A("Run", walk, 22, 4)] + \
		[A("attack_melee", a, 100, i + 1, event="0.5") for i, a in enumerate(knife)]
	for style, sh, event, note in (("palatir", sh_p, "0.45", "Palatir (Knight Paladin): o tronco gira e o braço do canhão sobe, o plasma carrega e o disparo dá o coice"),
			("kastelan", sh_k, "0.25", "Kataphron (robô Kastelan): firma o corpo e solta três jatos alternados dos punhos de fósforo")):
		for stance in ("relax", "ready"):
			variant("biped/%s/%s.xml" % (style, stance), stance,
				base + [A("attack_ranged", sh, 100, 1, event=event, load="0.6")] + promo,
				note + "; parado e andando com os braços esticados ao lado do corpo.")


# ----------------------------------------------------------------- Guarda
# Guarda Imperial capturando um ponto: em posição de sentido, batendo
# continência até a captura terminar (attack_capture corre em laço). A mão
# direita vai à testa, deitada na horizontal com os dedos para o meio da
# testa (a arma dela vai para o quadril durante a captura: retarget_actors.
# sling); o braço esquerdo fica esticado ao lado do corpo e o queixo erguido.
SALUTE_BROW = (0.3, 0.52, 0.3)    # mão na testa, a partir do ombro direito


def guard_salute(p, t):
	s = math.sin(2 * math.pi * t)
	p.twist(deg_bow=-3 + 0.6 * s, head=-6)
	p.arm("R", np.array(SALUTE_BROW) + (0, 0.01 * s, 0), (-1, -0.1, 0.35))
	p.weapon((1, 0.25, 0.15), (0, 0.3, -1))
	p.arm("L", hang("L", 0.0, out=0.12) * 1.15, (0.3, 0, -1))


def guard_main():
	"""Variante biped/guard/attack_capture.xml: a continência da Guarda
	(tools/animation/retarget_actors.py troca a captura dos actors da Guarda
	por esta)."""
	sal = make("guard_salute", "biped/infantry/spearman/idle_relax.dae", 60, guard_salute)
	variant("biped/guard/attack_capture.xml", "attack_capture", [A("attack_capture", sal, 100)],
		"Guarda Imperial capturando: em posição de sentido, batendo continência até a captura terminar.")


# ----------------------------------------------------------------- Ogryn
# Ogryn: ab-humano enorme com a arma ripper. Não é um soldado ampliado: o
# peso fica baixo e para a frente (tronco curvado, cabeça projetada entre os
# ombros), o passo é lento e balança de um lado para o outro, e a arma vai
# baixa, na altura do quadril, numa mão só (a direita): a ripper é pesada
# para um homem e leve para um Ogryn. A mão esquerda fica livre, fechada,
# balançando com o passo e servindo de contrapeso no tiro e na coronhada. O
# tiro é do quadril, com o corpo firmado e um coice que joga o braço e o
# tronco para trás; o corpo a corpo é a coronhada de uma mão: a arma sobe por
# cima do ombro direito e desce com o corpo todo.
OG_LOW = (-0.16, -0.8, 0.36)       # mão direita (do ombro): arma baixa ao lado do quadril
OG_AIM = (-0.1, -0.6, 0.6)         # tiro do quadril
OG_UP = (-0.3, 0.38, 0.12)         # coronhada: arma erguida acima do ombro direito
OG_DOWN = (0.05, -0.55, 0.8)       # coronhada: fim do golpe, à frente e embaixo
OG_FREE = (0.42, -0.86, 0.1)       # mão esquerda livre (do ombro), pendurada e um pouco aberta


def og_hold(p, r, pitch_deg, kick=0.0, free=OG_FREE):
	"""Mão direita em r (do ombro), arma apontando pitch_deg (graus, + = cano
	para cima) para a frente; a esquerda, livre, em free (do ombro)."""
	# cotovelo para baixo com a mão baixa; erguida, o cotovelo abre para o lado
	up = min(1.0, max(0.0, (r[1] + 0.3) / 0.6))
	p.arm("R", np.asarray(r, float) + (0, 0.06 * kick, -0.16 * kick), (-1.2 - 0.6 * up, -1 + 0.9 * up, -0.4 + 0.2 * up))
	pitch = math.radians(pitch_deg + 20 * kick)
	fwd = np.array((0.0, math.sin(pitch), math.cos(pitch)))
	p.weapon(fwd, (0, math.cos(pitch), -math.sin(pitch)))
	p.arm("L", np.asarray(free, float), (1.2, -1, -0.3))
	straight_hand(p, "L")


def ogryn_idle(p, t):
	# respira fundo (o peito sobe e desce), olha em volta devagar
	s = math.sin(2 * math.pi * t)
	look = math.sin(2 * math.pi * t + 1.0)
	p.twist(deg_yaw=6 * look, deg_bow=12 + 2 * s, head=-8 - 2 * s)
	og_hold(p, np.array(OG_LOW) + (0, 0.03 * s, 0), -16 + 3 * s, free=np.array(OG_FREE) + (0, 0.02 * s, 0.03 * s))


def ogryn_ready(p, t):
	s = math.sin(2 * math.pi * t)
	p.twist(deg_yaw=3 * s, deg_bow=16, head=-12)
	og_hold(p, np.array(OG_AIM) + (0, 0.02 * s, 0), -6, free=(0.46, -0.78, 0.2))


def ogryn_walk(p, t):
	# duas passadas por ciclo: o tronco balança de um lado para o outro sobre
	# o pé de apoio; a mão livre vai e vem, a da arma acompanha com atraso
	s = math.sin(2 * math.pi * t)
	p.twist(deg_yaw=5 * s, deg_bow=14, deg_roll=6 * s, head=-10)
	og_hold(p, np.array(OG_LOW) + (0, 0.03 * abs(s), 0.04 * s), -14 + 4 * s,
		free=(0.44, -0.84 + 0.05 * abs(s), 0.12 - 0.24 * s))


def ogryn_run(p, t):
	# braço livre dobrado, bombeando; arma erguida à frente do quadril
	s = math.sin(2 * math.pi * t)
	p.twist(deg_yaw=7 * s, deg_bow=22, deg_roll=5 * s, head=-16)
	og_hold(p, np.array(OG_AIM) + (0, 0.05 * abs(s), 0.05 * s), -2 + 5 * s,
		free=(0.4, -0.56, 0.3 - 0.35 * s))


def ogryn_shoot(p, t):
	# firma o corpo (o quadril baixa um pouco) e solta uma rajada de três com
	# coice forte; a mão livre abre para o lado, de contrapeso
	aim = smooth(0.0, 0.2, t) * (1 - smooth(0.85, 1.0, t))
	kick = max(smooth(at, at + 0.03, t) * (1 - smooth(at + 0.05, at + 0.14, t)) for at in (0.3, 0.42, 0.54))
	p.move(N["hip"], (0, -0.05 * aim, 0))
	p.twist(deg_yaw=4 * aim, deg_bow=float(lerp(12, 18, aim)) - 9 * kick, head=float(lerp(-8, -14, aim)) + 6 * kick)
	og_hold(p, lerp(OG_LOW, OG_AIM, aim), float(lerp(-16, -4, aim)), kick, free=lerp(OG_FREE, (0.6, -0.68, 0.22), aim))


def ogryn_smash(p, t):
	# coronhada de uma mão: ergue a arma acima do ombro (antecipação, o tronco
	# gira para trás e a mão livre vai à frente), desce com o corpo todo
	# (t ~ 0,55) com a mão livre recuando, e volta devagar
	up = smooth(0.05, 0.42, t) * (1 - smooth(0.45, 0.56, t))
	hit = smooth(0.45, 0.56, t) * (1 - smooth(0.7, 1.0, t))
	p.twist(deg_yaw=-24 * up + 18 * hit, deg_bow=float(lerp(12, 4, up)) + 22 * hit, head=-8 + 6 * up - 10 * hit)
	r = lerp(lerp(OG_LOW, OG_UP, up), OG_DOWN, hit)
	pitch = float(lerp(lerp(-16, 95, up), -50, hit))  # no alto, a arma segue o antebraço
	free = lerp(lerp(OG_FREE, (0.4, -0.45, 0.6), up), (0.55, -0.8, -0.2), hit)
	og_hold(p, r, pitch, free=free)


def ogryn_main(promo):
	"""Estilo biped/ogryn/{relax,ready}.xml (tools/animation/retarget_actors.py
	ajusta à malha do Ogryn)."""
	spear = "biped/infantry/spearman/"
	idle = make("ogryn_idle", spear + "idle_relax.dae", 90, ogryn_idle)
	ready = make("ogryn_ready", spear + "idle_ready.dae", 70, ogryn_ready)
	walk = make("ogryn_walk", spear + "walk_relax.dae", 0, ogryn_walk)
	run = make("ogryn_run", spear + "run_relax.dae", 0, ogryn_run)
	shoot = make("ogryn_shoot", spear + "idle_relax.dae", 44, ogryn_shoot)
	smash = make("ogryn_smash", spear + "idle_relax.dae", 40, ogryn_smash)
	move = [A("Walk", walk, 26, 2), A("Walk", walk, 27, 3), A("Run", run, 7, 4), A("Run", run, 8, 5)]
	act = [A("attack_ranged", shoot, 160, 1, event="0.3", load="0.6"), A("attack_melee", smash, 100, 1, event="0.55")]
	variant("biped/ogryn/relax.xml", "relax", [A("Idle", idle, 26, 1)] + move + act + promo,
		"Ogryn: peso baixo e para a frente, arma ripper no quadril numa mão só (a esquerda livre), passo que balança, tiro do quadril com coice forte e coronhada por cima do ombro.")
	variant("biped/ogryn/ready.xml", "ready", [A("Idle", ready, 30, 1)] + move + act + promo,
		"Ogryn pronto: a arma ripper sobe para a altura do tiro.")


# ----------------------------------------------------------------- Exterminador
# Exterminador (armadura tática dreadnought): o bolter de assalto vai numa mão
# só, a direita, e a esquerda é o punho de força. O tronco fica de frente
# (a armadura não deixa girar de lado como um atirador com fuzil), o braço da
# arma aponta à frente com o cotovelo um pouco dobrado e o punho fica baixo,
# afastado do corpo. Atira andando para a frente com rajadas curtas; no corpo
# a corpo dá um soco de punho de força com o braço esquerdo.
TM_LOW = (-0.2, -0.52, 0.74)      # bolter baixo, à frente da cintura
TM_AIM = (-0.06, -0.12, 0.98)       # bolter mirando, na altura do peito, braço quase esticado
TM_FIST = (0.46, -0.78, 0.2)      # punho de força em repouso (do ombro esquerdo)


def tm_gun(p, r, pitch_deg, kick=0.0):
	# cotovelo aberto para fora: a lateral da armadura é larga
	p.arm("R", np.asarray(r, float) + (0, 0.05 * kick, -0.16 * kick), (-1.4, -1, -0.3))
	pitch = math.radians(pitch_deg + 14 * kick)
	fwd = np.array((0.0, math.sin(pitch), math.cos(pitch)))
	p.weapon(fwd, (0, math.cos(pitch), -math.sin(pitch)))


def tm_fist(p, r):
	p.arm("L", r, (1.4, -1, -0.4))
	straight_hand(p, "L")


def terminator_idle(p, t):
	s = math.sin(2 * math.pi * t)
	p.twist(deg_yaw=3 * math.sin(2 * math.pi * t + 0.8), deg_bow=3, head=2)
	tm_gun(p, np.array(TM_LOW) + (0, 0.015 * s, 0), -22)
	tm_fist(p, np.array(TM_FIST) + (0, 0.015 * s, 0))


def terminator_ready(p, t):
	s = math.sin(2 * math.pi * t)
	p.twist(deg_bow=4, head=1)
	tm_gun(p, lerp(TM_LOW, TM_AIM, 0.45) + (0, 0.01 * s, 0), -10)
	tm_fist(p, np.array(TM_FIST) + (0, 0.01 * s, 0.06))


def terminator_walk(p, t):
	# passo pesado: o tronco quase não gira, balança pouco; o punho vai e vem
	# um pouco com a passada e o bolter fica firme
	s = math.sin(2 * math.pi * t)
	p.twist(deg_yaw=3 * s, deg_bow=5, deg_roll=2 * s, head=3)
	tm_gun(p, np.array(TM_LOW) + (0, 0.02 * abs(s), 0), -18)
	tm_fist(p, np.array(TM_FIST) + (0, 0.02 * abs(s), 0.12 * s))


def terminator_shoot(p, t):
	# ergue o bolter de assalto numa mão, de frente, e solta duas rajadas
	aim = smooth(0.0, 0.22, t) * (1 - smooth(0.85, 1.0, t))
	kick = max(smooth(at, at + 0.025, t) * (1 - smooth(at + 0.04, at + 0.1, t)) for at in (0.3, 0.37, 0.5, 0.57))
	p.twist(deg_yaw=-3 * aim, deg_bow=float(lerp(3, 6, aim)) - 4 * kick, head=float(lerp(2, 4, aim)))
	tm_gun(p, lerp(TM_LOW, TM_AIM, aim), float(lerp(-22, 0, aim)), kick)
	tm_fist(p, lerp(TM_FIST, (0.36, -0.7, 0.36), aim))


def terminator_punch(p, t):
	# punho de força: o braço esquerdo recua com o tronco girado (antecipação),
	# o soco vai à frente com o corpo (t ~ 0,5) e volta
	back = smooth(0.05, 0.38, t) * (1 - smooth(0.4, 0.5, t))
	hit = smooth(0.4, 0.5, t) * (1 - smooth(0.68, 1.0, t))
	p.twist(deg_yaw=-20 * back + 26 * hit, deg_bow=4 + 10 * hit, head=2)
	tm_gun(p, np.array(TM_LOW) + (-0.08 * hit, 0.05 * back, 0), -20)
	tm_fist(p, lerp(lerp(TM_FIST, (0.6, -0.55, -0.02), back), (0.08, -0.32, 1.12), hit))


def terminator_main(promo):
	"""Estilo biped/terminator_storm/{relax,ready}.xml."""
	spear = "biped/infantry/spearman/"
	idle = make("terminator_idle", spear + "idle_relax.dae", 80, terminator_idle)
	ready = make("terminator_ready", spear + "idle_ready.dae", 70, terminator_ready)
	walk = make("terminator_walk", spear + "walk_relax.dae", 0, terminator_walk)
	shoot = make("terminator_shoot", spear + "idle_relax.dae", 40, terminator_shoot)
	punch = make("terminator_punch", spear + "idle_relax.dae", 36, terminator_punch)
	# a armadura não corre: Run é o mesmo passo, mais rápido
	move = [A("Walk", walk, 24, 2), A("Walk", walk, 25, 3), A("Run", walk, 17, 4), A("Run", walk, 18, 5)]
	act = [A("attack_ranged", shoot, 150, 1, event="0.3", load="0.6"), A("attack_melee", punch, 100, 1, event="0.5")]
	variant("biped/terminator_storm/relax.xml", "relax", [A("Idle", idle, 28, 1)] + move + act + promo,
		"Exterminador: bolter de assalto numa mão só (direita), punho de força na esquerda, tronco de frente, passo pesado sem corrida, rajadas de frente e soco de punho de força.")
	variant("biped/terminator_storm/ready.xml", "ready", [A("Idle", ready, 30, 1)] + move + act + promo,
		"Exterminador pronto: bolter de assalto meio erguido.")


# ----------------------------------------------------------------- voo
# Unidades que voam (simulation/components/JetPack.js): no ar, as pernas
# pendem um pouco para trás, o corpo inclina para a frente e balança devagar
# (as animações do chão "andariam" no ar). Uma por estilo de arma.
def dangle(p, t, lean=8):
	s = math.sin(2 * math.pi * t)
	p.move(N["hip"], (0, 0.06 * s, 0))
	for side, sx in (("L", 1), ("R", -1)):
		k = 0.06 * math.sin(2 * math.pi * t + (0 if sx > 0 else 1.3))
		p.aim(N["thigh_" + side], N["leg_" + side], F(0.07 * sx, -1, -0.28 + k))
		p.aim(N["leg_" + side], N["foot_" + side], F(0.03 * sx, -1, -0.75 + k))
	p.twist(deg_bow=lean)


def hover_rifle(p, t):
	dangle(p, t)


def hover_rifle_shoot(p, t):
	dangle(p, 0.0)


def hover_tau(p, t):
	dangle(p, t)
	tau_hold(p, 0.35, sway=math.sin(2 * math.pi * t))


def hover_tau_shoot(p, t):
	dangle(p, 0.0, lean=4)
	tau_shoot(p, t)


def hover_sword(p, t):
	dangle(p, t, lean=14)


def pistols_aim(p, kick_r=0.0, kick_l=0.0):
	for side, sx, kick in (("R", -1, kick_r), ("L", 1, kick_l)):
		p.arm(side, (0.12 * sx, 0.05 + 0.1 * kick, 0.95 - 0.15 * kick), (sx, -0.8, 0))
		pitch = math.radians(25 * kick)
		p.weapon((0, math.sin(pitch), math.cos(pitch)), (0, math.cos(pitch), -math.sin(pitch)), side)


def hover_pistols(p, t):
	dangle(p, t, lean=12)
	s = math.sin(2 * math.pi * t)
	for side, sx in (("R", -1), ("L", 1)):
		p.arm(side, (0.3 * sx, -0.35 + 0.05 * s, 0.45), (sx, -1, -0.2))
		p.weapon((0, -0.25, 1), (0, 1, 0.25), side)


def hover_pistols_shoot(p, t):
	dangle(p, 0.0, lean=6)
	kr = smooth(0.25, 0.3, t) * (1 - smooth(0.32, 0.55, t))
	kl = smooth(0.6, 0.65, t) * (1 - smooth(0.67, 0.9, t))
	pistols_aim(p, kr, kl)


def jet_main(promo):
	"""Variantes biped/jet/<estilo>.xml (seleção "flying" dos actors de voo,
	tools/dow/flight_fx.py)."""
	ar = "biped/assault_rifle/"
	sw = "biped/infantry/swordsman/"
	styles = {
		"rifle": (make("hover_rifle", ar + "ready/idle_1.dae", 60, hover_rifle),
			make("hover_rifle_shoot", ar + "shooting/stand_1.dae", 30, hover_rifle_shoot), "0.35"),
		"tau": (make("hover_tau", ar + "relax/idle_a_1.dae", 60, hover_tau),
			make("hover_tau_shoot", ar + "shooting/stand_1.dae", 30, hover_tau_shoot), "0.35"),
		"sword": (make("hover_sword", sw + "idle_ready_2h.dae", 60, hover_sword), None, None),
		"pistols": (make("hover_pistols", sw + "idle_ready_shieldarm_01.dae", 60, hover_pistols),
			make("hover_pistols_shoot", sw + "idle_ready_shieldarm_01.dae", 30, hover_pistols_shoot), "0.3"),
	}
	for style, (idle, shoot, event) in styles.items():
		rows = [A("Idle", idle, 30, 1), A("Walk", idle, 30, 2), A("Run", idle, 30, 3)]
		if shoot:
			rows.append(A("attack_ranged", shoot, 200, 1, event=event, load="0.75"))
		variant("biped/jet/%s.xml" % style, "flying", rows,
			"No ar (JetPack.js): pernas pendentes, corpo inclinado e balançando; parado, andando e correndo é a mesma pose.")


# ----------------------------------------------------------------- variantes
# ----------------------------------------------------------------- Pilotos
# Piloto da moto dos Space Marines e da Jetbike dos Eldar (vai no ponto
# "rider" da máquina, tools/fps/rig/rig_creature.py prop_rider): as pernas
# montadas do cavaleiro do jogo, o tronco curvado para a frente e as duas mãos
# no guidão (palmas para baixo, cotovelos abertos). Andando curva mais e
# sacode com a máquina; atirando (as armas são da máquina) o tronco dá o
# tranco do coice. A jetbike vai quase deitada.
def rider_legs(p, thigh, shin):
	"""Pernas fechadas, coladas na máquina (o cavaleiro do jogo abre as
	pernas para os lados do cavalo): coxas para a frente, canelas para baixo
	e para trás até as pedaleiras; o pé fica como estava."""
	for side, sx in (("L", 1), ("R", -1)):
		foot = N["foot_" + side]
		keep = p.R[foot].copy()
		p.aim(N["thigh_" + side], N["leg_" + side], F(sx * thigh[0], thigh[1], thigh[2]))
		p.aim(N["leg_" + side], foot, F(sx * shin[0], shin[1], shin[2]))
		p.R[foot] = keep


def rider_pose(p, t, bow, hands, bounce=0.0, kick=0.0, sway=0.0, legs=None):
	w = math.sin(2 * math.pi * t)
	if legs:
		rider_legs(p, *legs)
	p.twist(deg_bow=bow + bounce * w - 6 * kick, deg_roll=sway * math.sin(math.pi * 2 * t + 0.5), head=float(-bow * 0.6))
	hx, hy, hz = hands
	for side, sx in (("R", -1), ("L", 1)):
		p.arm(side, np.array((sx * hx, hy + 0.02 * bounce * w, hz - 0.05 * kick)), (sx * 1.2, -0.4, -0.8))
		straight_hand(p, side)


def rider_kick(t):
	return max(0.0, 1 - abs(t - 0.15) / 0.15) if t < 0.3 else 0.0


def riders_main():
	base = "biped/rider/cavalry/generic/idle_relax_01.dae"
	# pernas da moto: coxas paralelas para a frente, canelas até as pedaleiras
	bike_legs = ((0.04, -0.3, 0.95), (0.02, -0.93, -0.36))
	for key, bow, hands, legs, note in (("bike", 16, (0.1, -0.26, 0.66), bike_legs,
			"Moto dos Space Marines: sentado com as pernas fechadas, mãos no guidão alto."),
			("jetbike", 34, (0.08, -0.32, 0.52), None, "Jetbike dos Eldar: quase deitado sobre o casco, mãos nos punhos baixos.")):
		idle = make("%s_rider_idle" % key, base, 60, lambda p, t, b=bow, h=hands, g=legs: rider_pose(p, t, b, h, sway=1.5, legs=g))
		move = make("%s_rider_move" % key, base, 24, lambda p, t, b=bow, h=hands, g=legs: rider_pose(p, t, b + 6, h, bounce=2.5, sway=2.5, legs=g))
		shoot = make("%s_rider_shoot" % key, base, 24, lambda p, t, b=bow, h=hands, g=legs: rider_pose(p, t, b, h, kick=rider_kick(t), legs=g))
		rows = [A("Idle", idle, 50, 1), A("Walk", move, 60, 2), A("Run", move, 80, 3),
			A("attack_ranged", shoot, 100, 1, event="0.4", load="0.8"), A("death", idle, 100, 1)]
		variant("biped/rider/%s.xml" % key, "rider_%s" % key, rows, note)


def variant(path, name, rows, comment, props=""):
	text = '<?xml version="1.0" encoding="UTF-8"?>\n<!-- %s\n     %s -->\n<variant name="%s">\n  <animations>\n' % (HEADER, comment, name)
	for attrs in rows:
		text += "    <animation %s/>\n" % " ".join('%s="%s"' % kv for kv in attrs)
	text += "  </animations>\n" + props + "</variant>\n"
	full = os.path.join(MOD, "art", "variants", path)
	os.makedirs(os.path.dirname(full), exist_ok=True)
	open(full, "w", encoding="utf-8").write(text)
	print("  variante", path)


def A(kind, anim, speed, n=None, **extra):
	row = [("file", anim), ("name", kind)]
	if n is not None:
		row.append(("id", "%s%d" % (kind.lower(), n)))
	row += list(extra.items())
	row.append(("speed", str(speed)))
	return row


def main():
	print("animações:")
	chant_a = make("bonesinger_chant", "biped/infantry/spearman/idle_relax.dae", 120, chant)
	cast_a = make("bonesinger_cast", "biped/infantry/spearman/idle_relax.dae", 36, cast)
	idle = make("harlequin_idle", "biped/infantry/swordsman/idle_ready_shieldarm_01.dae", 60, harlequin_idle)
	walk = make("harlequin_walk", "biped/infantry/swordsman/jog_ready_shieldarm.dae", 29, harlequin_walk)
	run = make("harlequin_run", "biped/infantry/swordsman/run_ready_shieldarm.dae", 24, harlequin_run)
	shoot = make("harlequin_shoot", "biped/infantry/swordsman/idle_ready_shieldarm_01.dae", 30, harlequin_shoot)
	spin = make("harlequin_spin", "biped/infantry/swordsman/idle_ready_shieldarm_01.dae", 44, harlequin_spin)

	print("variantes:")
	spear = "biped/infantry/spearman/"
	melee_staff = [A("attack_melee", spear + "attack_melee_01.dae", 100, i + 1, event="0.5") for i in range(1)] + \
		[A("attack_melee", "biped/infantry/hoplite/attack_melee_%02d.dae" % k, 100, k + 1, event="0.5") for k in (1, 2, 3)]
	ranged_staff = [A("attack_ranged", cast_a, 100, 1, event="0.5", load="0.2")]
	promo = [A("promotion", "biped/infantry/promotion.dae", 80)]
	for stance, rows in (("relax", [A("Idle", spear + "idle_relax.dae", 80, 1), A("Walk", spear + "walk_relax.dae", 30, 2),
			A("Walk", spear + "walk_relax.dae", 29, 3), A("Run", spear + "run_relax.dae", 8, 4), A("Run", spear + "run_relax.dae", 9, 5)]),
			("ready", [A("Idle", spear + "idle_ready.dae", 90, 1), A("Walk", spear + "walk_ready.dae", 30, 2),
			A("Run", spear + "run_ready.dae", 8, 3), A("Run", spear + "run_ready.dae", 9, 4)])):
		variant("biped/bonesinger/%s.xml" % stance, stance, rows + melee_staff + ranged_staff + promo,
			"Cantor dos Ossos: cajado de pé como a lança do jogo base, lançamento com o cajado (%s)." % cast_a)
	variant("biped/bonesinger/build.xml", "Build", [A("Build", chant_a, 100, event="0.5")],
		"Cantor dos Ossos constrói cantando: oração e ovação de braços erguidos, com o cajado (sem a marreta).",
		'  <props>\n    <prop attachpoint="shield"/>\n    <prop attachpoint="shield_arm"/>\n  </props>\n')

	# Vidente: de manto longo como o Cantor (de pé, nada de guarda agachada,
	# que amassa o manto), espada de energia e o mesmo lançamento.
	knife = ["biped/infantry/knife/attack_melee_knife_%s.dae" % k for k in "abc"]
	seer_i = make("farseer_idle", "biped/infantry/spearman/idle_relax.dae", 74, seer_idle)
	slash = make("farseer_slash", "biped/infantry/spearman/idle_relax.dae", 30, seer_slash)
	melee_seer = [A("attack_melee", slash, 100, 1, event="0.5")]
	for stance in ("relax", "ready"):
		rows = [A("Idle", seer_i, 80, 1), A("Walk", spear + "walk_relax.dae", 30, 2), A("Run", spear + "run_relax.dae", 8, 3)]
		variant("biped/farseer/%s.xml" % stance, stance, rows + melee_seer + ranged_staff + promo,
			"Vidente: de pé (o manto não amassa), golpe de cima para baixo da espada de energia e o raio psíquico lançado com a espada (%s)." % cast_a)

	melee_h = [A("attack_melee", a, 110, i + 1, event="0.5") for i, a in enumerate(knife)]
	ranged_h = [A("attack_ranged", shoot, 110, 1, event="0.5", load="0.2"), A("attack_ranged", spin, 100, 2, event="0.71", load="0.2")]
	for stance in ("relax", "ready"):
		rows = [A("Idle", idle, 90, 1), A("Walk", walk, 11, 2), A("Walk", walk, 12, 3), A("Run", run, 9, 4), A("Run", run, 10, 5)]
		variant("biped/harlequin/%s.xml" % stance, stance, rows + melee_h + ranged_h + promo,
			"Arlequim: pistola numa mão, espera saltitante, caminhada aos pulinhos, corrida acrobática, tiro de duelista e tiro com pirueta.")

	# Tecnomarine (Space Marines): supervisiona a montagem das estruturas que
	# descem em cápsulas com a animação de promoção do jogo base (arma erguida,
	# em loop), no lugar da marreta; o bolter continua na mão.
	variant("biped/techmarine/build.xml", "Build", [A("Build", "biped/infantry/promotion.dae", 80, event="0.5")],
		"Tecnomarine constrói com a animação de promoção (arma erguida), sem a marreta.")

	tau_main(promo)
	jet_main(promo)
	walker_main(promo)
	mech_robots_main(promo)
	guard_main()
	ogryn_main(promo)
	terminator_main(promo)
	riders_main()


def tau_main(promo):
	"""Estilos tau_rifle (de pé) e tau_rifle_kneel (Desbravador, ajoelhado)."""
	ar = "biped/assault_rifle/"
	i = make("tau_idle", ar + "relax/idle_a_1.dae", 60, tau_idle)
	w = make("tau_walk", "biped/infantry/spearman/walk_relax_shield.dae", 0, tau_walk)
	r = make("tau_run", ar + "ready/run_1.dae", 0, tau_run)
	sh = make("tau_shoot", ar + "shooting/stand_1.dae", 30, tau_shoot)
	ki = make("tau_kneel_idle", ar + "crouched/idle_1.dae", 60, tau_kneel_idle)
	ks = make("tau_kneel_shoot", ar + "shooting/crouched_1.dae", 30, tau_kneel_shoot)
	tracer = '  <props>\n    <prop actor="props/units/weapons/ammo/tracer_rifle.xml" attachpoint="projectile"/>\n  </props>\n'
	move = [A("Walk", w, 30, 1), A("Walk", w, 32, 2), A("Run", r, 5, 3)]
	shoot = [A("attack_ranged", sh, 200, 1, event="0.35", load="0.75")]
	for stance in ("relax", "ready"):
		variant("biped/tau_rifle/%s.xml" % stance, stance, [A("Idle", i, 30, 1), A("Idle", i, 33, 2)] + move + shoot + promo,
			"Fuzil T'au: pronto baixo parado e andando, coronha no ombro e cano na altura do visor no tiro.")
	variant("biped/tau_rifle_kneel/crouched.xml", "Base", [A("Idle", ki, 30, 1), A("Idle", ki, 33, 2)] + move +
		[A("attack_ranged", ks, 200, 1, event="0.35", load="0.75")],
		"Fuzil T'au ajoelhado (Desbravador): tiro de joelho com a coronha no ombro.", tracer)


if __name__ == "__main__":
	main()
