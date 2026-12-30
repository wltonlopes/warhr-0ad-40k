"""Screamer de Tzeentch (modelo do usuário de 2026-12-30): a arraia demoníaca
que plana sobre o campo. Registrado em rig_creature.py; as contas de pose vêm
de creatures_tyranid.py (mesma convenção: frações da caixa, y 0 na frente).

As asas batem em onda (raiz e ponta) e a cauda chicoteia; os pesos são
contínuos, para a pele dobrar sem rasgar.
"""
import math

from mathutils import Matrix

from creatures_tyranid import S, _anims, _mirror, _ramp, _smooth

# O arquivo vem com o focinho caído uns 32 graus: nivelado.
LEVEL = Matrix.Rotation(math.radians(-32), 4, "X")
LIFT = 2.4

SCREAMER = [("body", "root", (0.5, 0.45, 0.40), (0.5, 0.20, 0.45), 0),
	("tail1", "body", (0.5, 0.56, 0.36), (0.5, 0.70, 0.52), 0),
	("tail2", "tail1", (0.5, 0.70, 0.52), (0.52, 0.86, 0.74), 0),
	("tail3", "tail2", (0.52, 0.86, 0.74), (0.70, 0.98, 0.58), 0)] + _mirror([
	("wing_R", "body", (0.38, 0.42, 0.42), (0.18, 0.44, 0.50), 0),
	("tip_R", "wing_R", (0.18, 0.44, 0.50), (0.03, 0.62, 0.62), 0)])


def _weigh(co, lo, hi):
	x, y = (co.x - lo.x) / (hi.x - lo.x) - 0.5, (co.y - lo.y) / (hi.y - lo.y)
	out, side = abs(x), "R" if x < 0 else "L"
	# cauda: a tira do meio atrás das asas e a garra da ponta, que vai para o lado
	if y > 0.52 and (out < 0.15 or y > 0.84):
		a, b, c = _smooth(0.52, 0.64, y), _smooth(0.66, 0.76, y), _smooth(0.82, 0.90, y)
		w = {"body": 1 - a, "tail1": a * (1 - b), "tail2": a * b * (1 - c), "tail3": a * b * c}
	else:
		wing, tip = _smooth(0.10, 0.24, out), _smooth(0.25, 0.37, out)
		w = {"body": 1 - wing, "wing_" + side: wing * (1 - tip), "tip_" + side: wing * tip}
	return {k: v for k, v in w.items() if v > 0.01}


def _flap(po, t, cycles, amp=1.0, hold=0.0):
	# a ponta segue a raiz com atraso: a onda corre pela asa
	for side, k in (("R", 1), ("L", -1)):
		po["wing_" + side] = (0, k * (hold + amp * 13 * S(t, 0.0, cycles)), 0)
		po["tip_" + side] = (0, k * (hold + amp * 16 * S(t, -0.22, cycles)), 0)


def _tail(po, t, cycles, amp=1.0, rx=0.0):
	for i in (1, 2, 3):
		po["tail%d" % i] = (rx + 5 * amp * S(t, -0.12 * i, cycles), 0, 9 * amp * S(t, 0.25 - 0.12 * i, cycles))


def _idle(t):
	# uma batida longa por ciclo (4 s): o corpo sobe quando a asa desce
	po = {"body": (2 * S(t, 0.1), 2.5 * S(t, 0.3), 0)}
	_flap(po, t, 1)
	_tail(po, t, 1)
	return po, (0, 0, 0.3 * S(t, 0.25))


def _walk(t):
	# planando: focinho um pouco baixo, a mesma batida longa (3,2 s)
	po = {"body": (6 + 1.5 * S(t, 0.1), 2 * S(t, 0.3), 0)}
	_flap(po, t, 1, amp=1.1)
	_tail(po, t, 1, amp=1.1)
	return po, (0, 0, 0.3 * S(t, 0.25))


def _attack(t, strike):
	# mergulha com os chifres e sobe; a cauda chicoteia por cima
	k = strike(t)
	po = {"body": (24 * k, 0, 0)}
	_flap(po, t, 1, amp=0.6, hold=14 * k)
	_tail(po, t, 1, amp=0.6, rx=10 * k)
	return po, (0, -1.3 * k, -0.7 * k)


def _death(t):
	# perde o voo, vira de lado e se espatifa
	k = _ramp(t)
	po = {"body": (14 * k, 28 * k, 35 * k)}
	_flap(po, t, 3, amp=1.0 - k, hold=-16 * k)
	_tail(po, t, 1, amp=1.0 - k, rx=-12 * k)
	return po, (0, 0, -LIFT * k)


def register(g):
	"""g: os globais de rig_creature.py."""
	strike = lambda t: g["shape"]("strike", t, 0.0)
	bones = [("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0))] + [(n, p, h, t) for n, p, h, t, _ in SCREAMER]
	g["CREATURES"]["ts_screamer"] = dict(g["_legion_src"]("ts_screamer"), civ="chaos", matrix=LEVEL, length=9.5, lift=LIFT, tris=14000,
		bones=bones, parts=[], weights=_weigh, smooth=50, tex_max=2048, faces=True, anim_tris=800, move_scale=1.0,
		anims=_anims(SCREAMER, _idle, _walk, lambda t: _attack(t, strike), _death, frames=(120, 96, 28, 40)))
