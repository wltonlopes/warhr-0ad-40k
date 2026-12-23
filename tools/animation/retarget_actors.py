#!/usr/bin/env python3
"""Animações bípedes ajustadas a cada malha (retarget), para nada se espremer.

As animações do jogo (.psa) dão a posição ABSOLUTA de cada osso. Uma malha
cujo esqueleto foi ajustado ao corpo dela (rig_infantry.py: ombros e quadris
mais largos, braços mais longos, outra altura) é puxada de volta para as
juntas do esqueleto original: ombros e quadris se espremem, braços encolhem.
A escala uniforme (scale_anims.py, grupos astartes/terminator) só corrige a
altura, não a largura.

Aqui, para cada malha bípede do mod usada por um actor:
  - a rotação de cada osso continua a da animação;
  - a posição é refeita osso a osso a partir da pose de ligação DA MALHA: a
    junta filha vai junto com o osso pai, como um ponto preso a ele
    (P = P_pai + R_pai . R_pai_ligação^-1 . (P_ligação - P_pai_ligação));
  - o quadril (raiz) anda na escala da perna da malha (quadril ao tornozelo)
    em relação à do corpo do jogo, com os pés no chão; andar e correr
    aceleram na mesma proporção;
  - corpo largo (ombros alargados por rig_infantry.py, widen: Astartes,
    Ogryn): o tronco de lado das animações de fuzil volta quase de frente
    (fica 35% da torção; braços e cabeça mantêm a direção, a arma continua
    mirando), a mão esquerda volta à arma (IK, grip_left) e a caminhada
    do lanceiro com escudo vira a do fuzil.

Grava art/animation/biped/rt/<malha>/... (.cached.psa), as variantes em
art/variants/biped/rt/<malha>/... e troca, nos actors, as variantes
biped/... pelas da malha. Roda por último no pipeline (os geradores de actors
escrevem as variantes originais): tools/dow/gen_dow.py chama.

Uso (na pasta do mod):  python3 tools/animation/retarget_actors.py [actor ...]
"""
import glob
import os
import re
import sys
import xml.etree.ElementTree as ET

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scale_anims as sa  # noqa: E402  (acerta LD_LIBRARY_PATH e reabre o processo)
import psa_pose as pp  # noqa: E402

MOD = sa.MOD
REFERENCE = os.path.join(MOD, "tools", "fps", "rig", "ref", "biped_reference.dae")
GROUP = "rt"
HEADER = "Gerado por tools/animation/retarget_actors.py"


def biped_bones():
	root = ET.fromstring(sa.PUBLIC.read("art/skeletons/biped.xml"))
	std = next(s for s in root.iter("standard_skeleton") if s.get("id") == "Biped")
	names, parents = [], []

	def walk(node, parent):
		for b in node.findall("bone"):
			names.append(b.get("name"))
			parents.append(parent)
			walk(b, len(names) - 1)
	walk(std, -1)
	return names, parents


NAMES, PARENTS = biped_bones()


def quat_to_mat(q):
	return pp.quat_matrix((0, 0, 0), q)[:3, :3]


def bind_of(mesh_rel):
	"""Pose de ligação (posição, rotação 3x3) de cada osso da malha, ou None
	se ela não é bípede."""
	path = os.path.join(MOD, "art", "meshes", mesh_rel)
	if not os.path.isfile(path) or not path.endswith(".dae"):
		return None
	try:
		m = pp.pmd_of(path)
	except SystemExit:
		return None
	if len(m["bind"]) != len(NAMES):
		return None
	return [(b[:3, 3].copy(), b[:3, :3].copy()) for b in m["bind"]]


SOURCE = None


FOOT_L, FOOT_R = NAMES.index("foot_L"), NAMES.index("foot_R")


def legs(hip_y, foot_ys):
	"""(altura do quadril acima do tornozelo, altura do tornozelo)."""
	foot = sum(foot_ys) / len(foot_ys)
	return hip_y - foot, foot


def source_legs():
	global SOURCE
	if SOURCE is None:
		m = pp.read_pmd(sa.check_dae.to_bytes("pmd", open(REFERENCE, "rb").read())[1])
		b = m["bind"]
		SOURCE = legs(b[0][1, 3], [b[FOOT_L][1, 3], b[FOOT_R][1, 3]])
	return SOURCE


def root_map(bind):
	"""Escala e deslocamento vertical do quadril: a perna da malha (quadril ao
	tornozelo) no lugar da perna do corpo do jogo, com os pés no chão."""
	src_len, src_foot = source_legs()
	tgt_len, tgt_foot = legs(bind[0][0][1], [bind[FOOT_L][0][1], bind[FOOT_R][0][1]])
	ratio = tgt_len / src_len
	return ratio, tgt_foot - src_foot * ratio


def mat_to_quat(m):
	"""Matriz de rotação 3x3 -> quatérnio (x, y, z, w)."""
	t = m[0, 0] + m[1, 1] + m[2, 2]
	if t > 0:
		s = 2 * np.sqrt(t + 1)
		q = ((m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4)
	else:
		i = int(np.argmax(np.diag(m)))
		j, k = (i + 1) % 3, (i + 2) % 3
		s = 2 * np.sqrt(1 + m[i, i] - m[j, j] - m[k, k])
		q = [0.0] * 4
		q[i] = s / 4
		q[j] = (m[j, i] + m[i, j]) / s
		q[k] = (m[k, i] + m[i, k]) / s
		q[3] = (m[k, j] - m[j, k]) / s
	q = np.array(q)
	return q / np.linalg.norm(q)


def yaw_matrix(deg):
	"""Giro em torno do eixo vertical (Y do jogo)."""
	c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
	return np.array(((c, 0, s), (0, 1, 0), (-s, 0, c)))


def yaw_of(v):
	return np.degrees(np.arctan2(v[..., 2], v[..., 0]))


ARM_L, ARM_R, HEAD = NAMES.index("arm_L"), NAMES.index("arm_R"), NAMES.index("head")
# Corpo largo: o tronco se desvira por partes (coluna, peito); braços e cabeça
# guardam a direção da animação (a arma continua apontada para a frente).
UNTWIST = {"spine": 1 / 3, "spine1": 2 / 3, "chest": 1.0}
KEEP_WORLD = ("arm_L", "arm_R", "head", "shield_arm")
# Fração da torção que fica (o resto sai) e o mínimo, em graus, para mexer.
UNTWIST_KEEP, UNTWIST_MIN = 0.35, 15.0


def bulky(bind):
	"""Malha de ombros alargados (rig_infantry.py, widen): a distância entre
	os ombros, pela altura do quadril, passa 1,2 vez a do corpo do jogo."""
	ref = SOURCE_BIND or source_bind()
	def width(b):
		return abs(b[ARM_L][0][0] - b[ARM_R][0][0]) / b[0][0][1]
	return width(bind) / width(ref) > 1.2


SOURCE_BIND = None


def source_bind():
	global SOURCE_BIND
	m = pp.read_pmd(sa.check_dae.to_bytes("pmd", open(REFERENCE, "rb").read())[1])
	SOURCE_BIND = [(b[:3, 3].copy(), b[:3, :3].copy()) for b in m["bind"]]
	return SOURCE_BIND


def descendants(b):
	out = []
	for c in range(len(NAMES)):
		p = c
		while p >= 0:
			p = PARENTS[p]
			if p == b:
				out.append(c)
				break
	return out


HAND_L, HAND_R = NAMES.index("hand_L"), NAMES.index("hand_R")
FOREARM_L = NAMES.index("forearm_L")
# Mãos a menos que isso uma da outra na animação (unidades do corpo do jogo,
# 3,85 de altura): as duas seguram a arma. Entre GRIP e GRIP_FADE, aos poucos.
GRIP, GRIP_FADE = 1.1, 1.5


def turn_between(a, b):
	"""Menor rotação que leva a direção a à direção b."""
	a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
	v, c = np.cross(a, b), float(np.dot(a, b))
	if c < -0.999999:
		axis = np.cross(a, (1, 0, 0) if abs(a[0]) < 0.9 else (0, 1, 0))
		axis /= np.linalg.norm(axis)
		return 2 * np.outer(axis, axis) - np.eye(3)
	k = np.array(((0, -v[2], v[1]), (v[2], 0, -v[0]), (-v[1], v[0], 0)))
	return np.eye(3) + k + k @ k / (1 + c)


def arm_ik(out, rots, local, f, upper_b, fore_b, hand_b, target, bias=None):
	"""IK de dois ossos: leva a mão ao alvo com o cotovelo do lado em que
	estava (mais bias, se houver: direção para onde o cotovelo deve abrir).
	A mão (e o que ela segura) mantém a rotação no mundo."""
	a, b = np.linalg.norm(local[fore_b]), np.linalg.norm(local[hand_b])
	S, E0 = out[f, upper_b, :3], out[f, fore_b, :3]
	to = target - S
	dist = min(max(np.linalg.norm(to), abs(a - b) + 1e-3), a + b - 1e-3)
	u = to / np.linalg.norm(to)
	pole = (E0 - S) - np.dot(E0 - S, u) * u
	if np.linalg.norm(pole) < 1e-6:
		return
	pole /= np.linalg.norm(pole)
	if bias is not None:
		pole = pole + bias - np.dot(bias, u) * u
		pole /= np.linalg.norm(pole)
	cos_a = (a * a + dist * dist - b * b) / (2 * a * dist)
	E = S + u * a * cos_a + pole * a * np.sqrt(max(0.0, 1 - cos_a * cos_a))
	H = S + u * dist
	upper = turn_between(E0 - S, E - S)
	rots[f, upper_b] = upper @ rots[f, upper_b]
	fore_old = rots[f, fore_b] @ local[hand_b]
	fore = turn_between(upper @ fore_old, H - E) @ upper
	sub = [upper_b] + descendants(upper_b)
	for c in sub:
		if c != upper_b and (c == fore_b or PARENTS[c] == fore_b and c != hand_b):
			rots[f, c] = fore @ rots[f, c]
	for c in sub:
		if c != upper_b:
			out[f, c, :3] = out[f, PARENTS[c], :3] + rots[f, PARENTS[c]] @ local[c]
		out[f, c, 3:] = mat_to_quat(rots[f, c])


def grip_weight(states, f):
	"""1 onde a animação segura a arma com as duas mãos (0 longe disso)."""
	d = np.linalg.norm(states[f, HAND_L, :3] - states[f, HAND_R, :3])
	return min(1.0, max(0.0, (GRIP_FADE - d) / (GRIP_FADE - GRIP)))


def grip_left(out, rots, states, local):
	"""Corpo largo: os ombros mais afastados (e o tronco desvirado) tiram a
	mão esquerda da arma. Onde a animação segura a arma com as duas mãos, a
	esquerda volta ao mesmo ponto em relação à direita (a arma pende da
	direita e mantém a direção da animação), com o braço resolvido por IK de
	dois ossos (o cotovelo fica do lado em que estava)."""
	arm_l = NAMES.index("arm_L")
	for f in range(len(out)):
		w = grip_weight(states, f)
		if w <= 0:
			continue
		d = states[f, HAND_L, :3] - states[f, HAND_R, :3]
		H0 = out[f, HAND_L, :3]
		# o cotovelo abre para fora e para baixo: com ele junto ao corpo, o
		# antebraço que cruza até a arma atravessava o peitoral largo
		side = out[f, arm_l, :3] - out[f, ARM_R, :3]
		side[1] = 0.0
		side /= np.linalg.norm(side) + 1e-9
		bias = w * ELBOW_OUT * (side + np.array((0.0, -0.6, 0.0)))
		arm_ik(out, rots, local, f, arm_l, FOREARM_L, HAND_L, H0 + w * (out[f, HAND_R, :3] + d - H0), bias)


# Quanto o cotovelo esquerdo abre para fora (e para baixo) ao voltar à arma.
ELBOW_OUT = 1.5

CHEST = NAMES.index("chest")
# Armadura pesada sobre esqueleto de largura normal (sem widen): o corpo é
# largo mas os ombros não; a folga do peitoral, a mão esquerda na arma e o
# corpo rígido valem para elas também (o tronco não é desvirado).
HEAVY_ARMOR = ("cataphractii_terminator",)
CHEST_BONES = ("spine", "spine1", "chest")


def chest_front(m):
	"""Quanto o peitoral avança à frente da junta do peito (pose de ligação;
	percentil 98, sem pontas soltas) e a direção da frente (lado da ponta do
	pé)."""
	dom = m["bones"][np.arange(len(m["bones"])), np.argmax(m["weights"], 1)]
	foot = NAMES.index("foot_L")
	toe = m["pos"][dom == foot].mean(0) - m["bind"][foot][:3, 3]
	fwd = np.array((0.0, 0.0, 1.0 if toe[2] >= 0 else -1.0))
	sel = np.isin(dom, [NAMES.index(n) for n in CHEST_BONES])
	if not sel.any():
		return None
	return float(np.percentile((m["pos"][sel] - m["bind"][CHEST][:3, 3]) @ fwd, 98)), fwd


SOURCE_CHEST = None


def push_weapon(out, rots, states, local, bind, chest):
	"""Corpo largo: a arma das duas mãos fica à mesma distância da SUPERFÍCIE
	do peito que na animação (não do centro). Num peitoral de Astartes, mais
	grosso, ela ficava colada e a mão esquerda entrava na armadura para
	alcançá-la: a mão direita (e a arma) avança, por IK, o quanto o peito
	desta malha é mais fundo que o do corpo do jogo."""
	global SOURCE_CHEST
	if SOURCE_CHEST is None:
		SOURCE_CHEST = chest_front(pp.read_pmd(sa.check_dae.to_bytes("pmd", open(REFERENCE, "rb").read())[1]))
	src_depth, src_fwd = SOURCE_CHEST
	tgt_depth, tgt_fwd = chest
	ref = SOURCE_BIND or source_bind()
	for f in range(len(out)):
		w = grip_weight(states, f)
		if w <= 0:
			continue
		# Frente do peito neste quadro, na animação e na malha.
		fs = quat_to_mat(states[f, CHEST, 3:]) @ ref[CHEST][1].T @ src_fwd
		ft = rots[f, CHEST] @ bind[CHEST][1].T @ tgt_fwd
		gap = np.dot(states[f, HAND_R, :3] - states[f, CHEST, :3], fs) - src_depth
		now = np.dot(out[f, HAND_R, :3] - out[f, CHEST, :3], ft) - tgt_depth
		push = w * (gap + CHEST_MARGIN - now)
		if push > 0:
			arm_ik(out, rots, local, f, ARM_R, NAMES.index("forearm_R"), HAND_R, out[f, HAND_R, :3] + push * ft)


# Folga a mais entre a arma e o peitoral (unidades do corpo do jogo, 3,85 de
# altura): as placas e as ombreiras não são lisas como o peito do corpo do jogo.
CHEST_MARGIN = 1.4

# Armadura pesada parada: o balanço da coluna, do peito, do pescoço, da cabeça
# e do braço da arma nas animações Idle cai a esta fração (o quadril e as
# pernas ficam como estão, para os pés não escorregarem).
IDLE_SWAY = 0.5
IDLE_DAMP = ("spine", "spine1", "chest", "neck", "head", "shoulder_R", "arm_R", "forearm_R", "hand_R", "shoulder_L")


def damp_idle(states):
	"""Aproxima a rotação de cada osso de IDLE_DAMP da média dele (corpo rígido)."""
	for name in IDLE_DAMP:
		b = NAMES.index(name)
		q = states[:, b, 3:].copy()
		q[np.einsum("ij,j->i", q, q[0]) < 0] *= -1
		mean = q.mean(0)
		mean /= np.linalg.norm(mean)
		mix = mean + IDLE_SWAY * (q - mean)
		states[:, b, 3:] = mix / np.linalg.norm(mix, axis=1, keepdims=True)


# Braço esquerdo apontado para a frente (pistola: Berserker atirando enquanto
# corre). Animação "x.dae#aimL" no variant: a x.dae com o braço esquerdo
# (e o que ele segura) esticado para a frente, um pouco para baixo, parado
# no mundo enquanto o corpo corre.
AIM_SUFFIX = "#aimL"
AIM_PITCH = 6.0


def aim_matrix():
	"""Giro que leva o braço da pose T (+X) para a frente (+Z), inclinado."""
	pitch = np.radians(AIM_PITCH)
	c, s = np.cos(pitch), np.sin(pitch)
	down = np.array(((1, 0, 0), (0, c, -s), (0, s, c)))
	return down @ yaw_matrix(-90.0)


def retarget_psa(data, bind, root, untwist=False, aim_left=False, chest=None, idle=False):
	"""Refaz as posições dos ossos de cada quadro (mesmo formato PSSA). Com
	untwist (corpo largo), o tronco de lado (fuzil no ombro: 55 graus) volta
	para perto da frente: de lado, um corpo largo parece estreito e o braço
	da arma entra no elmo."""
	r = pp.Reader(data, 12)
	r.string()
	off = r.o + 12
	_frame, nb, nf = r.get("fII")
	if nb != len(NAMES):
		sys.exit("animação com %d ossos (o bípede tem %d)" % (nb, len(NAMES)))
	states = np.frombuffer(data, "<f4", nb * nf * 7, off).reshape(nf, nb, 7).astype(np.float64)
	if chest is not None and idle:
		damp_idle(states)
	out = states.copy()
	rots = np.array([[quat_to_mat(states[f, b, 3:]) for b in range(nb)] for f in range(nf)])
	if untwist:
		turn = yaw_of(states[:, ARM_L, :3] - states[:, ARM_R, :3]).mean()
		if abs(turn) >= UNTWIST_MIN:
			# yaw_of cresce no sentido contrário ao do giro de yaw_matrix.
			fix = turn * (1 - UNTWIST_KEEP)
			world = rots.copy()
			for name, part in UNTWIST.items():
				b = NAMES.index(name)
				rots[:, b] = yaw_matrix(fix * part) @ world[:, b]
				for c in descendants(b):
					if NAMES[c] not in UNTWIST:
						rots[:, c] = yaw_matrix(fix) @ world[:, c]
			for name in KEEP_WORLD:
				b = NAMES.index(name)
				for c in [b] + descendants(b):
					rots[:, c] = world[:, c]
			for f in range(nf):
				for b in range(nb):
					out[f, b, 3:] = mat_to_quat(rots[f, b])
	if aim_left:
		arm_l = NAMES.index("arm_L")
		q = aim_matrix()
		for c in [arm_l] + descendants(arm_l):
			rots[:, c] = q @ bind[c][1]
			for f in range(nf):
				out[f, c, 3:] = mat_to_quat(rots[f, c])
	# vetor de cada osso no referencial do pai, na ligação da malha
	local = [None] * nb
	for b in range(nb):
		p = PARENTS[b]
		if p >= 0:
			local[b] = bind[p][1].T @ (bind[b][0] - bind[p][0])
	for f in range(nf):
		for b in range(nb):
			p = PARENTS[b]
			if p < 0:
				out[f, b, :3] = states[f, b, :3] * root[0]
				out[f, b, 1] += root[1]
			else:
				out[f, b, :3] = out[f, p, :3] + rots[f, p] @ local[b]
	if (untwist or chest is not None) and not aim_left:
		if chest is not None:
			push_weapon(out, rots, states, local, bind, chest)
		grip_left(out, rots, states, local)
	result = bytearray(data)
	result[off:off + nb * nf * 28] = out.astype("<f4").tobytes()
	return bytes(result)


def original_of(rel):
	"""Variante original de uma escalada por scale_anims.py (biped/astartes/x
	-> biped/x) ou de uma já refeita aqui (biped/rt/<malha>/x -> biped/x)."""
	m = re.match(r"biped/%s/[^/]+/(.*)" % GROUP, rel)
	if m:
		return "biped/" + m.group(1)
	data = sa.read_file("variants/" + rel)
	if data is not None:
		h = re.search(rb"scale_anims\.py \(([^ ]+) x [0-9.]+\)", data[:400])
		if h:
			return h.group(1).decode()
	return rel


def target_name(mesh, rel):
	return "biped/%s/%s/%s" % (GROUP, mesh, rel[len("biped/"):])


# Corpo largo: a caminhada do lanceiro com escudo ergue o braço contra o
# elmo e as ombreiras; vai a do fuzil (mars_wars), de tronco de frente.
# Guarda Imperial: captura batendo continência (gen_biped_anims.guard_main),
# no lugar da captura genérica; actors relativos a art/actors.
GUARD_SALUTE = ("units/w40k/imperial/guardsman.xml", "units/w40k/imperial/grenadier.xml",
	"units/w40k/imperial/cadian.xml", "units/w40k/imperial/kasrkin.xml", "units/w40k/imperial/ogryn.xml",
	"units/w40k/imperial/commissar.xml", "units/imperial/ratling.xml", "units/imperial/lord_general.xml",
	"units/imperial/scion.xml")
CAPTURE = "biped/attack_capture.xml"



def sling(text, capture):
	"""Na continência a mão direita vai à testa: a arma dela fica pendurada
	no quadril esquerdo (prop-sheath_L, a tiracolo) enquanto a captura dura
	(nas costas, prop-back, ela atravessaria os ombros)."""
	m = re.search(r'<prop actor="([^"]+)" attachpoint="weapon_R"/>', text)
	if not m:
		return text
	# a variante já expandida (rodada anterior) volta à forma curta antes
	text = re.sub(r'<variant file="%s">.*?</variant>' % re.escape(capture), '<variant file="%s"/>' % capture, text, flags=re.S)
	return text.replace('<variant file="%s"/>' % capture,
		'<variant file="%s">\n\t\t\t<props>\n\t\t\t\t<prop actor="" attachpoint="weapon_R"/>\n'
		'\t\t\t\t<prop actor="%s" attachpoint="sheath_L"/>\n\t\t\t</props>\n\t\t</variant>' % (capture, m.group(1)))


WALK_SWAP = {"biped/infantry/spearman/walk_relax_shield.dae": "biped/assault_rifle/relax/walk_1.dae"}


def stride_rate(anim=None, data=None):
	"""Quanto o pé de apoio corre para trás por segundo (a animação anda no
	lugar): a velocidade em que ela não escorrega no chão."""
	if data is None:
		data = sa.psa_of(anim)
	r = pp.Reader(data, 12)
	r.string()
	off = r.o + 12
	frame, nb, nf = r.get("fII")
	s = np.frombuffer(data, "<f4", nb * nf * 7, off).reshape(nf, nb, 7)
	sweep = sum(s[:, b, 2].max() - s[:, b, 2].min() for b in (FOOT_L, FOOT_R))
	return sweep / (nf * frame)


TARGET_RATES = {}


def moving_speed(speed, source, target):
	"""speed de Walk/Run para a animação refeita. No motor a unidade anda
	duração/(speed/100) por ciclo da animação: o ciclo precisa cobrir a passada,
	senão o pé escorrega (passada longa demais) ou a perna gira em passinhos
	(curta demais). Mantém a proporção passada/ciclo do variante original
	(calibrado à mão): malha maior, passada maior, ciclo mais lento."""
	if target not in TARGET_RATES:
		TARGET_RATES[target] = stride_rate(data=open(os.path.join(MOD, "art", "animation", target + ".cached.psa"), "rb").read())
	return "%g" % max(0.1, round(float(speed) * stride_rate(source) / TARGET_RATES[target], 1))


def convert_variant(mesh, bind, ratio, rel, done, written, bulk=False, chest=None):
	if rel in done:
		return
	done.add(rel)
	tree = sa.variant_tree(rel)
	root = tree.getroot()
	parent = root.get("file")
	if parent and sa.has_animations(parent):
		parent = original_of(parent)
		convert_variant(mesh, bind, ratio, parent, done, written, bulk, chest)
		root.set("file", target_name(mesh, parent))
	for a in root.iter("animation"):
		anim = a.get("file")
		original = anim[:-len(AIM_SUFFIX)] if anim.endswith(AIM_SUFFIX) else anim
		if bulk and anim in WALK_SWAP:
			anim = WALK_SWAP[anim]
		aim = anim.endswith(AIM_SUFFIX)
		source = anim[:-len(AIM_SUFFIX)] if aim else anim
		target = target_name(mesh, source[:-4] + "_aimL.dae" if aim else source)
		# Pela origem (não pelo nome no variant): o mesmo arquivo serve a vários.
		idle = "idle" in os.path.basename(source)
		if target not in written:
			out = os.path.join(MOD, "art", "animation", target + ".cached.psa")
			os.makedirs(os.path.dirname(out), exist_ok=True)
			open(out, "wb").write(retarget_psa(sa.psa_of(source), bind, ratio, bulk, aim, chest, idle))
			written.add(target)
		a.set("file", target)
		if a.get("name", "").lower() in sa.MOVING and a.get("speed"):
			a.set("speed", moving_speed(a.get("speed"), original, target))
	out = os.path.join(MOD, "art", "variants", target_name(mesh, rel))
	os.makedirs(os.path.dirname(out), exist_ok=True)
	header = "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<!-- %s (%s, malha %s): não edite à mão. -->\n" % (HEADER, rel, mesh)
	open(out, "w", encoding="utf-8").write(header + ET.tostring(root, encoding="unicode") + "\n")


def actors():
	for path in sorted(glob.glob(os.path.join(MOD, "art", "actors", "units", "**", "*.xml"), recursive=True)):
		text = open(path, encoding="utf-8").read()
		# Actor com várias malhas (guarda homem/mulher): as animações são
		# comuns, ajustadas à primeira (as outras têm o mesmo corpo).
		meshes = re.findall(r"<mesh>(skeletal/[^<]+\.dae)</mesh>", text)
		if meshes and re.search(r'<variant[^>]*file="biped/', text):
			yield path, text, meshes[0]


def main():
	only = set(sys.argv[1:])
	binds, done_variants, written, chests = {}, {}, {}, {}
	changed = 0
	for path, text, mesh_rel in actors():
		if only and os.path.basename(path)[:-4] not in only:
			continue
		if mesh_rel not in binds:
			binds[mesh_rel] = bind_of(mesh_rel)
		bind = binds[mesh_rel]
		if bind is None:
			continue
		mesh = os.path.splitext(os.path.basename(mesh_rel))[0]
		ratio = root_map(bind)
		bulk = bulky(bind)
		heavy = bulk or mesh in HEAVY_ARMOR
		if heavy and mesh_rel not in chests:
			chests[mesh_rel] = chest_front(pp.pmd_of(os.path.join(MOD, "art", "meshes", mesh_rel)))
		chest = chests.get(mesh_rel) if heavy else None
		done = done_variants.setdefault(mesh, set())
		w = written.setdefault(mesh, set())
		salute = os.path.relpath(path, os.path.join(MOD, "art", "actors")) in GUARD_SALUTE

		def swap(m):
			rel = m.group(2)
			if not rel.startswith("biped/"):
				return m.group(0)
			original = original_of(rel)
			if original == CAPTURE and salute:
				original = "biped/guard/attack_capture.xml"
			if not sa.has_animations(original):
				return m.group(0)
			convert_variant(mesh, bind, ratio, original, done, w, bulk, chest)
			return m.group(1) + target_name(mesh, original) + m.group(3)
		new = re.sub(r'(<variant[^>]*file=")([^"]+)(")', swap, text)
		if salute:
			new = sling(new, target_name(mesh, "biped/guard/attack_capture.xml"))
		if new != text:
			open(path, "w", encoding="utf-8").write(new)
			changed += 1
	print("retarget: %d actors, %d malhas, %d animações" % (changed, len(written), sum(len(v) for v in written.values())))


if __name__ == "__main__":
	main()
