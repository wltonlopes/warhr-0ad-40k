#!/usr/bin/env python3
"""Auditoria anatômica das animações de uma unidade bípede, quadro a quadro,
sem abrir o jogo (monta a unidade como tools/animation/anim_sheet.py).

Em cada quadro de cada animação do actor mede:
  cotovelo   dobra (graus) e se dobra PARA TRÁS (hiperextensão): a direção
             da dobra do antebraço, no espaço do braço, contra a direção
             dominante das animações do jogo base;
  joelho     o mesmo para a perna (joelho invertido);
  pulso      giro da mão em relação ao antebraço, além da pose de ligação;
  estica     comprimento de braço/perna em relação à ligação (membro solto);
  chão       pé abaixo do chão (vértices do pé, fração da altura);
  peito      antebraço/mão dentro do tronco (cápsula do tronco medida nos
             vértices da própria malha);
  arma       mão longe da arma que deveria segurar (só quando as duas mãos
             seguram a arma na animação original);
  tronco     oscilação do peito no clipe (graus, só nas animações em laço);
  laço       salto entre o último e o primeiro quadro (fração da altura).
Imprime os quadros fora do limite com o osso responsável.

Uso (na pasta do mod):
  python3 tools/animation/anim_audit.py <actor> [<actor> ...] [--json saída.json]
"""
import json
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import anim_sheet as sh  # noqa: E402

LOOPS = ("Idle", "Walk", "Run", "attack_capture", "Build", "build", "gather", "Gather")
# Limites
ELBOW_BACK = 12.0     # graus de dobra para trás tolerados
KNEE_BACK = 8.0
WRIST_MAX = 70.0      # giro da mão em relação ao antebraço, além da ligação
STRETCH_MAX = 0.06
FLOOR_MAX = 0.03      # fração da altura abaixo do chão
CHEST_IN = 0.80       # antebraço mais perto do eixo do tronco que 80% do raio dele
GRIP_MAX = 0.12       # fração da altura entre a mão esquerda e a arma
SWAY_MAX = 14.0       # graus de oscilação do peito no Idle
LOOP_MAX = 0.035


def rot_angle(R):
	return math.degrees(math.acos(float(np.clip((np.trace(R) - 1) / 2, -1, 1))))


class Audit:
	def __init__(self, actor, ref=False):
		# ref: o corpo do jogo base com as animações originais (sem retarget)
		self.u = sh.Unit(actor, mesh=os.path.join(sh.MOD, "tools/fps/rig/ref/biped_reference.dae")) if ref else sh.Unit(actor)
		self.bi = sh.bone_index()
		if len(self.u.m["bind"]) != len(self.bi):
			raise ValueError("não é o esqueleto bípede")
		bi, m = self.bi, self.u.m
		self.flip = None
		self.bindR = [b[:3, :3] for b in m["bind"]]
		self.bindP = [b[:3, 3] for b in m["bind"]]
		self.h = self.u.height
		# vértices do tronco (peso principal em hip/spine/spine1/chest) e dos pés
		main = m["bones"][np.arange(len(m["bones"])), np.argmax(m["weights"], axis=1)]
		torso_b = [bi[n] for n in ("spine", "spine1", "chest")]
		self.torso_v = np.isin(main, torso_b)
		self.foot_v = {s: np.isin(main, [bi["foot_" + s]]) for s in "LR"}
		self.arm_v = {s: np.isin(main, [bi["forearm_" + s], bi["hand_" + s]]) for s in "LR"}
		# subamostra (a busca do vizinho é quadrática)
		for d in (self.arm_v,):
			for s in "LR":
				idx = np.flatnonzero(d[s])
				keep = np.zeros_like(d[s])
				keep[idx[::max(1, len(idx) // 400)]] = True
				d[s] = keep
		idx = np.flatnonzero(self.torso_v)
		keep = np.zeros_like(self.torso_v)
		keep[idx[::max(1, len(idx) // 1500)]] = True
		self.torso_v = keep
		self.weights_main = main
		# raio do tronco na ligação: distância horizontal mediana dos vértices
		# do tronco ao eixo spine->neck
		a, b = self.bindP[bi["spine"]], self.bindP[bi["neck"]]
		self.torso_r = float(np.median(self.seg_dist(m["pos"][self.torso_v], a, b))) if self.torso_v.any() else 0.0
		self.ground = float(m["pos"][:, 1].min())

	def normals(self, pos):
		f = self.u.m["faces"]
		tri = pos[f]
		fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
		n = np.zeros_like(pos)
		for k in range(3):
			np.add.at(n, f[:, k], fn)
		n = n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12)
		# o sentido dos triângulos varia de malha para malha: normais para fora
		if self.flip is None:
			c = pos.mean(0)
			self.flip = float((((pos - c) * n).sum(1)).mean()) < 0
		return -n if self.flip else n

	@staticmethod
	def seg_dist(P, a, b):
		ab = b - a
		t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
		return np.linalg.norm(P - (a + t[:, None] * ab), axis=1)

	def local_dir(self, R, P, parent, child, grand):
		"""Direção do osso filho->neto no espaço do osso pai (rotação de pai)."""
		d = P[grand] - P[child]
		d = d / (np.linalg.norm(d) + 1e-9)
		return R[parent].T @ d

	def frames(self, anim):
		st = sh.psa_states(anim)
		for f in range(len(st)):
			mats = [sh.pp.quat_matrix(s[:3], s[3:]) for s in st[f]]
			yield f, len(st), mats

	def hinge_dirs(self, R, P, upper, lower, end, bR, bP):
		"""(ângulo de dobra, vetor perpendicular da dobra no espaço do osso de cima)."""
		cur = self.local_dir(R, P, upper, lower, end)
		ref = self.local_dir(bR, bP, upper, lower, end)
		ang = math.degrees(math.acos(float(np.clip(cur @ ref, -1, 1))))
		perp = cur - ref * (cur @ ref)
		n = np.linalg.norm(perp)
		return ang, (perp / n if n > 1e-6 else np.zeros(3))


def dominant(samples):
	"""Direção média ponderada das dobras (as animações do jogo base dobram certo)."""
	v = sum((w * d for w, d in samples), np.zeros(3))
	n = np.linalg.norm(v)
	return v / n if n > 1e-6 else None


def audit(actor, ref=False):
	A = Audit(actor, ref)
	bi, u = A.bi, A.u
	bR, bP = A.bindR, A.bindP
	rows, per_clip = [], {}
	hinge = {"elbow_L": [], "elbow_R": [], "knee_L": [], "knee_R": []}
	JOINTS = {"elbow_L": ("arm_L", "forearm_L", "hand_L"), "elbow_R": ("arm_R", "forearm_R", "hand_R"),
		"knee_L": ("thigh_L", "leg_L", "foot_L"), "knee_R": ("thigh_R", "leg_R", "foot_R")}
	clips = []
	for name, lst in sorted(u.anims.items()):
		for anim, var in lst:
			anim = anim.split("#")[0]
			try:
				sh.psa_states(anim)
			except Exception:
				rows.append((name, anim, -1, "arquivo", "-", "animação não encontrada"))
				continue
			clips.append((name, anim))
	# 1ª passada: direções dominantes das dobras
	data = {}
	for name, anim in clips:
		fr = []
		for f, n, mats in A.frames(anim):
			R = [m[:3, :3] for m in mats]
			P = [m[:3, 3] for m in mats]
			hd = {}
			for j, (a, b, c) in JOINTS.items():
				ang, perp = A.hinge_dirs(R, P, bi[a], bi[b], bi[c], bR, bP)
				hd[j] = (ang, perp)
				if ang > 25:
					hinge[j].append((ang, perp))
			fr.append((f, n, mats, R, P, hd))
		data[(name, anim)] = fr
	dom = {j: dominant(s) for j, s in hinge.items()}
	orig_cache = {}
	for name, anim in clips:
		fr = data[(name, anim)]
		orig_name = re.sub(r"^biped/rt/[^/]+/", "biped/", anim)
		try:
			orig = orig_cache.setdefault(orig_name, sh.psa_states(orig_name))
		except Exception:
			orig = None
		chestR = []
		worst = {}

		def flag(f, n, kind, bone, txt, value):
			rows.append((name, anim, f, kind, bone, txt))
			w = worst.setdefault(kind, [0, []])
			w[0] = max(w[0], value)
			w[1].append(f)
		for f, n, mats, R, P, hd in fr:
			# cotovelo e joelho dobrando para trás
			for j, (ang, perp) in hd.items():
				d = dom[j]
				if d is None or ang < 10:
					continue
				back = ang * max(0.0, -(perp @ d))
				lim = ELBOW_BACK if j.startswith("elbow") else KNEE_BACK
				if back > lim:
					flag(f, n, j.split("_")[0] + " invertido", JOINTS[j][1], "%s dobra %.0f° para o lado errado" % (j, back), back)
			# pulso
			for s in "LR":
				# dobra do pulso (o giro em volta do antebraço, pronação, os
				# rigs guardam na mão: não conta)
				def bend(PP):
					a = PP[bi["hand_" + s]] - PP[bi["forearm_" + s]]
					b = PP[bi["finger_" + s]] - PP[bi["hand_" + s]]
					return math.degrees(math.acos(float(np.clip(a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9), -1, 1))))
				tw = abs(bend(P) - bend(bP))
				if tw > WRIST_MAX:
					flag(f, n, "pulso dobrado", "hand_" + s, "pulso %s dobrado %.0f° além do natural" % (s, tw), tw)
			# estiramento
			for a, b in (("arm_L", "forearm_L"), ("forearm_L", "hand_L"), ("arm_R", "forearm_R"), ("forearm_R", "hand_R"),
					("thigh_L", "leg_L"), ("leg_L", "foot_L"), ("thigh_R", "leg_R"), ("leg_R", "foot_R")):
				l0 = np.linalg.norm(bP[bi[b]] - bP[bi[a]])
				l1 = np.linalg.norm(P[bi[b]] - P[bi[a]])
				if l0 > 1e-4 and abs(l1 / l0 - 1) > STRETCH_MAX:
					flag(f, n, "membro esticado", b, "%s->%s %+.0f%%" % (a, b, 100 * (l1 / l0 - 1)), abs(l1 / l0 - 1))
			chestR.append(R[bi["chest"]])
			# mão esquerda na arma (se a original segura com as duas mãos)
			if orig is not None and any(p[0] == "weapon_R" for p in u.props):
				fo = min(f, len(orig) - 1)
				if np.linalg.norm(orig[fo, bi["hand_L"], :3] - orig[fo, bi["hand_R"], :3]) < 1.3:
					meas = u.measure(anim, f / max(1, n - 1))
					if meas.get("hand_L", 0) > GRIP_MAX:
						flag(f, n, "mão fora da arma", "hand_L", "mão esquerda a %.2f da arma" % meas["hand_L"], meas["hand_L"])
		# pés no chão e braço dentro do tronco (vértices): só alguns quadros, o skin é caro
		for f, n, mats, R, P, hd in fr[::max(1, len(fr) // 10)]:
			body = sh.skin(u.m, mats)
			nrm = A.normals(body)
			T, TN = body[A.torso_v], nrm[A.torso_v]
			for s in "LR":
				arm = body[A.arm_v[s]]
				if not len(arm) or not len(T):
					continue
				d2 = ((arm[:, None, :] - T[None, :, :]) ** 2).sum(-1)
				k = d2.argmin(1)
				near = np.sqrt(d2[np.arange(len(arm)), k])
				depth = -((arm - T[k]) * TN[k]).sum(1)
				inside = (depth > 0.015 * A.h) & (near < 0.08 * A.h)
				frac = inside.mean()
				if frac > 0.04:
					flag(f, n, "braço no peito", "forearm_" + s, "%.0f%% do antebraço/mão %s dentro do tronco (até %.0f%% da altura)" %
						(100 * frac, s, 100 * depth[inside].max() / A.h), frac)
			for s in "LR":
				if A.foot_v[s].any():
					low = (A.ground - body[A.foot_v[s], 1].min()) / A.h
					if low > FLOOR_MAX:
						flag(f, n, "pé no chão", "foot_" + s, "pé %s %.0f%% da altura abaixo do chão" % (s, 100 * low), low)
		# tronco e laço
		if name in LOOPS and len(fr) > 2:
			sway = max(rot_angle(r @ chestR[0].T) for r in chestR)
			if name == "Idle" and sway > SWAY_MAX:
				flag(0, len(fr), "tronco oscila", "chest", "peito oscila %.0f° no clipe" % sway, sway)
			# o jogo emenda o último quadro no primeiro: a emenda deve ser um
			# passo como os outros (não um salto), medido sem o quadril
			rel = [np.array(x[4]) - np.array(x[4])[0] for x in fr]
			steps = [np.linalg.norm(rel[i + 1] - rel[i], axis=1).max() for i in range(len(rel) - 1)]
			seam = np.linalg.norm(rel[0] - rel[-1], axis=1).max()
			typical = max(steps) if steps else 0
			if seam > LOOP_MAX * A.h and seam > 1.6 * typical:
				flag(len(fr) - 1, len(fr), "laço com salto", "-", "emenda do laço de %.0f%% da altura (passo normal até %.0f%%)" %
					(100 * seam / A.h, 100 * typical / A.h), seam / A.h)
		per_clip[(name, anim)] = {k: (round(v[0], 2), "%d-%d de %d" % (min(v[1]), max(v[1]), len(fr))) for k, v in worst.items()}
	return A, rows, per_clip, dom


def main():
	args = [a for a in sys.argv[1:] if not a.startswith("--")]
	out_json = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
	if out_json in args:
		args.remove(out_json)
	if not args:
		sys.exit(__doc__)
	report = {}
	for actor in args:
		A, rows, per_clip, dom = audit(actor, "--ref" in sys.argv)
		print("=" * 100)
		print("%s  (altura %.2f, raio do tronco %.2f)" % (actor, A.h, A.torso_r))
		for (name, anim), w in per_clip.items():
			tag = "ok" if not w else "; ".join("%s: pior %.2f, quadros %s" % (k, v[0], v[1]) for k, v in w.items())
			print("  %-16s %-58s %s" % (name, anim.split("/", 3)[-1][-58:], tag))
		report[actor] = {"%s|%s" % k: v for k, v in per_clip.items()}
	if out_json:
		json.dump(report, open(out_json, "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
	main()
