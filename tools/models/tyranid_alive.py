"""Prédios vivos dos Tirânidas: esqueleto, pesos e animação "Idle" em cima das
malhas já exportadas (art/meshes/structural/tyranids/<prédio>.dae), que ficam
como estão (mesma forma, UVs da textura e do AO).

  env -u PYTHONPATH blender -b --python tools/models/tyranid_alive.py -- . [prédio ...]

Grava art/meshes/skeletal/tyranids/tyranids_<prédio>.dae, o esqueleto e
art/animation/creature/tyranids_<prédio>/idle.dae (o gen_dow.py põe no actor).

Os pesos são uma função contínua da posição do vértice: nada rasga, e o que
toca o chão fica parado. Posições em frações da caixa da malha (x da esquerda
para a direita, y 0 na frente, z do chão ao topo); amplitudes em metros e graus.
  todos      respiração do corpo e raízes/tentáculos do chão que se contorcem
  organ      bolsa que incha e murcha (ovos, gargantas, bocas, a espinha)
  limb       membro ou placa que gira a partir da base (garras, chifres, braços)
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
_RC = os.path.join(HERE, "..", "fps", "rig", "rig_creature.py")
_src = open(_RC, encoding="utf-8").read()
R = {"__file__": _RC, "__name__": "rig_creature"}
sys.path.insert(0, os.path.dirname(_RC))
exec(compile(_src[:_src.index("\nmain()")], _RC, "exec"), R)
em, MOD = R["em"], R["MOD"]

FRAMES = 150      # 5 s a 30 quadros
ANIM_TRIS = 800
# Amplitude geral do movimento: na câmera do jogo o valor 1 quase não aparece.
GAIN = 1.4


def smooth(a, b, x):
	k = min(1.0, max(0.0, (x - a) / (b - a)))
	return k * k * (3 - 2 * k)


def beat(t):
	"""Batida de coração dupla, duas vezes por ciclo."""
	u = (2 * t) % 1.0
	g = lambda c, w: math.exp(-((u - c) / w) ** 2)
	return g(0.18, 0.08) + 0.6 * g(0.40, 0.09)


def wave(t, phase=0.0, cycles=1):
	return math.sin(2 * math.pi * (cycles * t + phase))


def organ(c, r, amp, form="breath", phase=0.0):
	return {"kind": "organ", "c": c, "r": r, "amp": amp, "form": form, "phase": phase}


def limb(base, tip, rad, deg, axis="y", phase=0.0, cycles=1, move=(0, 0, 0)):
	"""Gira em volta da base; o peso cresce da base para a ponta."""
	return {"kind": "limb", "a": base, "b": tip, "rad": rad, "deg": deg, "axis": axis, "phase": phase,
		"cycles": cycles, "move": move}


def pair(base, tip, rad, deg, axis="y", phase=0.0, cycles=1):
	"""O membro e o espelho dele (abrem e fecham juntos)."""
	m = lambda p: (1 - p[0], p[1], p[2])
	return [limb(base, tip, rad, deg, axis, phase, cycles), limb(m(base), m(tip), rad, -deg if axis != "x" else deg, axis, phase, cycles)]


# nome: (amplitude da respiração, teto das raízes em z, amplitude das raízes
# em graus, partes)
BUILDINGS = {
	# QG: a espinha e a boca pulsam, a coroa de placas balança, as ancas mexem.
	"hive_spire": (0.45, 0.14, 4.0, [
		organ((0.5, 0.35, 0.55), (0.13, 0.25, 0.4), 0.45, "beat"),
		organ((0.5, 0.15, 0.13), (0.14, 0.2, 0.18), 0.55, "gulp"),
		organ((0.14, 0.72, 0.25), (0.16, 0.2, 0.22), 0.4, "breath", 0.25),
		organ((0.86, 0.72, 0.25), (0.16, 0.2, 0.22), 0.4, "breath", 0.5),
		limb((0.5, 0.55, 0.55), (0.5, 0.55, 1.0), 0.09, 2.5, "x"),
		*pair((0.40, 0.55, 0.5), (0.32, 0.55, 0.95), 0.11, 4.5, "y", 0.15)]),
	# Agulha Tyranicus: as duas garras abrem e fecham.
	"brood_spire": (0.25, 0.10, 4.0, [
		*pair((0.24, 0.55, 0.15), (0.20, 0.55, 0.70), 0.17, 6.0, "y"),
		*pair((0.42, 0.5, 0.62), (0.34, 0.5, 0.9), 0.08, 5.0, "y", 0.3),
		limb((0.5, 0.5, 0.35), (0.5, 0.5, 1.0), 0.14, 2.0, "x", 0.2),
		organ((0.5, 0.3, 0.3), (0.14, 0.3, 0.25), 0.3, "beat")]),
	# Torre Capilar: os seis braços ondulam, cada um no seu tempo.
	"capillary_tower": (0.14, 0.14, 5.0, [
		limb((0.45, 0.6, 0.76), (0.23, 0.7, 0.72), 0.09, 11, "y", 0.0),
		limb((0.55, 0.6, 0.76), (0.77, 0.7, 0.72), 0.09, -11, "y", 0.35),
		limb((0.43, 0.6, 0.55), (0.09, 0.75, 0.45), 0.10, 10, "y", 0.55),
		limb((0.57, 0.6, 0.55), (0.91, 0.75, 0.45), 0.10, -10, "y", 0.9),
		limb((0.43, 0.6, 0.45), (0.22, 0.7, 0.33), 0.09, 12, "y", 0.2),
		limb((0.57, 0.6, 0.45), (0.77, 0.7, 0.36), 0.09, -12, "y", 0.7),
		limb((0.5, 0.5, 0.3), (0.5, 0.5, 1.0), 0.16, 1.8, "x", 0.4),
		organ((0.5, 0.35, 0.5), (0.12, 0.3, 0.35), 0.16, "beat")]),
	# Chaminé de Esporos: o talo engole de baixo para cima e o chapéu tosse.
	"spore_chimney": (0.12, 0.14, 4.0, [
		organ((0.5, 0.55, 0.30), (0.22, 0.25, 0.18), 0.35, "cough", -0.16),
		organ((0.5, 0.55, 0.55), (0.2, 0.22, 0.17), 0.4, "cough", -0.08),
		organ((0.5, 0.55, 0.90), (0.45, 0.45, 0.2), 0.55, "cough"),
		limb((0.5, 0.55, 0.45), (0.5, 0.55, 1.0), 0.42, 2.5, "y")]),
	# Poço de Reclamação: o caldo borbulha.
	"reclamation_pool": (0.14, 0.3, 4.0, [
		organ((0.5, 0.5, 0.82), (0.16, 0.16, 0.5), 0.35, "lift"),
		*[organ((0.5 + 0.18 * math.cos(a * math.tau / 5), 0.5 + 0.18 * math.sin(a * math.tau / 5), 0.82),
			(0.12, 0.12, 0.45), 0.3, "lift", 0.2 + a * 0.4) for a in range(5)]]),
	# Fenda de Magma: as duas metades da carapaça abrem e mostram o magma.
	"magma_vent": (0.18, 0.14, 4.0, [
		limb((0.36, 0.5, 0.12), (0.40, 0.5, 0.95), 0.22, -4.5, "y"),
		limb((0.64, 0.5, 0.12), (0.60, 0.5, 0.95), 0.22, 4.5, "y"),
		organ((0.5, 0.2, 0.35), (0.12, 0.25, 0.4), 0.25, "beat")]),
	# Útero de Xenótipos: os ovos verdes pulsam, o grande como um coração.
	"brood_womb": (0.22, 0.10, 3.5, [
		organ((0.45, 0.35, 0.56), (0.15, 0.22, 0.26), 0.75, "beat"),
		organ((0.24, 0.38, 0.18), (0.08, 0.13, 0.13), 0.45, "breath", 0.1),
		organ((0.59, 0.32, 0.28), (0.09, 0.14, 0.15), 0.5, "breath", 0.45),
		organ((0.74, 0.40, 0.14), (0.08, 0.13, 0.12), 0.45, "breath", 0.75),
		*pair((0.2, 0.5, 0.25), (0.15, 0.5, 0.55), 0.07, 5.0, "y", 0.2)]),
	# Colmeia Gaunt: as bolsas e as três bocas.
	"gaunt_hive": (0.35, 0.08, 3.0, [
		organ((0.12, 0.28, 0.13), (0.12, 0.18, 0.22), 0.55, "beat"),
		organ((0.88, 0.28, 0.13), (0.12, 0.18, 0.22), 0.55, "beat", 0.25),
		organ((0.5, 0.12, 0.18), (0.14, 0.2, 0.3), 0.6, "gulp"),
		organ((0.27, 0.14, 0.1), (0.1, 0.15, 0.2), 0.4, "gulp", 0.3),
		organ((0.73, 0.14, 0.1), (0.1, 0.15, 0.2), 0.4, "gulp", 0.6),
		*pair((0.25, 0.5, 0.45), (0.22, 0.5, 0.82), 0.08, 4.0, "y", 0.4)]),
	# Câmara dos Carnifex: a garganta engole, os chifres se mexem.
	"carnifex_chamber": (0.4, 0.08, 3.0, [
		organ((0.5, 0.14, 0.3), (0.2, 0.28, 0.42), 0.9, "gulp"),
		*pair((0.24, 0.4, 0.55), (0.22, 0.4, 0.88), 0.1, 4.5, "y", 0.25)]),
	# Toca do Trygon: a goela e os chifres gigantes; muitos tentáculos.
	"trygon_warren": (0.3, 0.16, 6.0, [
		organ((0.5, 0.18, 0.36), (0.18, 0.26, 0.4), 0.8, "gulp"),
		*pair((0.24, 0.3, 0.15), (0.30, 0.3, 1.0), 0.12, 4.5, "y"),
		*pair((0.12, 0.45, 0.15), (0.12, 0.45, 0.7), 0.07, 5.0, "y", 0.45)]),
}

DIRS = [Vector(d) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1))]
FORMS = {
	"breath": lambda t, p: wave(t, p),
	"beat": lambda t, p: beat(t + p),
	# engole: fecha devagar e solta
	"gulp": lambda t, p: -max(0.0, wave(t, p)) ** 3 + 0.45 * max(0.0, -wave(t, p)),
	# tosse de esporos: um inchaço rápido por ciclo
	"cough": lambda t, p: math.exp(-((((t + p) % 1.0) - 0.5) / 0.09) ** 2),
}
SECTORS = 8


def build(key):
	breath, root_z, root_deg, parts = BUILDINGS[key]
	name = "tyranids_" + key
	bpy.ops.wm.read_factory_settings(use_empty=True)
	bpy.ops.wm.collada_import(filepath=os.path.join(MOD, "art", "meshes", "structural", "tyranids", key + ".dae"))
	char = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
	char.data.transform(char.matrix_world)
	char.parent = None
	char.matrix_world = Matrix.Identity(4)
	for o in list(bpy.context.scene.objects):
		if o is not char:
			bpy.data.objects.remove(o, do_unlink=True)
	char.name = name
	for p in char.data.polygons:
		p.use_smooth = True
	char.data.use_auto_smooth = True
	char.data.auto_smooth_angle = math.radians(50)

	lo, hi = em.bounds([char])
	size = hi - lo
	at = lambda f: Vector((lo.x + f[0] * size.x, lo.y + f[1] * size.y, lo.z + f[2] * size.z))
	mid = at((0.5, 0.5, 0.0))

	# ossos: (nome, pai, cabeça, cauda), em frações
	bones = [("root", None, (0.5, 0.5, 0.0), (0.5, 0.6, 0.0))]
	add = lambda n, f: bones.append((n, "root", f, (f[0], f[1] + 0.05, f[2])))
	for i in range(len(DIRS)):
		add("breath%d" % i, (0.5, 0.5, 0.3))
	for i in range(SECTORS):
		a = i * math.tau / SECTORS
		add("root%d" % i, (0.5 + 0.25 * math.cos(a), 0.5 + 0.25 * math.sin(a), 0.02))
	for j, p in enumerate(parts):
		if p["kind"] == "organ":
			for i in range(len(DIRS) if p["form"] != "lift" else 1):
				add("p%d_%d" % (j, i), p["c"])
		else:
			add("p%d" % j, p["a"])

	def radial(prefix, co, c, fall):
		"""Divide o peso entre os ossos de direção (incha para todos os lados)."""
		d = co - c
		if d.length < 1e-6:
			return {}
		n = d.normalized()
		return {"%s%d" % (prefix, i): fall * max(0.0, n.dot(u)) ** 2 for i, u in enumerate(DIRS)}

	def weights(co):
		f = Vector(((co.x - lo.x) / size.x, (co.y - lo.y) / size.y, (co.z - lo.z) / size.z))
		ground = smooth(0.015, 0.16, f.z)
		w = {}
		# respiração: o corpo (não os tentáculos do chão)
		rx, ry = 2 * (f.x - 0.5), 2 * (f.y - 0.5)
		rr = math.hypot(rx, ry)
		body = ground * (1.0 - 0.6 * smooth(0.55, 1.0, rr))
		w.update(radial("breath", co, at((0.5, 0.5, 0.2)), 0.75 * body))
		# raízes e tentáculos: a parte baixa e afastada do centro, por setor
		tent = smooth(0.42, 0.85, rr) * (1.0 - smooth(root_z, root_z + 0.1, f.z))
		if tent > 0:
			s = (math.atan2(ry, rx) / math.tau * SECTORS) % SECTORS
			i, k = int(s), s - int(s)
			for b, x in ((i, 1 - k), ((i + 1) % SECTORS, k)):
				w["root%d" % b] = tent * x
		for j, p in enumerate(parts):
			if p["kind"] == "organ":
				c = at(p["c"])
				d = math.sqrt(sum(((f[i] - p["c"][i]) / p["r"][i]) ** 2 for i in range(3)))
				fall = (1.0 - smooth(0.6, 1.5, d)) * smooth(0.0, 0.08, f.z)
				if fall > 0:
					if p["form"] == "lift":
						w["p%d_0" % j] = fall
					else:
						w.update(radial("p%d_" % j, co, c, 1.6 * fall))
			else:
				# distância à linha base-ponta no plano de frente (x, z)
				a, b = Vector((p["a"][0], p["a"][2])), Vector((p["b"][0], p["b"][2]))
				q = Vector((f.x, f.z))
				ab = b - a
				u = (q - a).dot(ab) / ab.length_squared
				d = (q - (a + ab * min(1.3, max(0.0, u)))).length / p["rad"]
				fall = (1.0 - smooth(0.7, 1.5, d)) * smooth(0.0, 0.55, u) * ground
				if fall > 0:
					w["p%d" % j] = 1.5 * fall
		w = dict(sorted(((k, x) for k, x in w.items() if x > 0.01), key=lambda kv: -kv[1])[:3])
		total = sum(w.values())
		if total > 1.0:
			w = {k: x / total for k, x in w.items()}
		else:
			w["root"] = 1.0 - total
		return w

	def anim(t, H, T):
		D = {}
		swell = lambda pre, amp: D.update({"%s%d" % (pre, i): Matrix.Translation(u * amp * (0.6 if i == 4 else 1.0))
			for i, u in enumerate(DIRS)})
		swell("breath", GAIN * breath * wave(t))
		for i in range(SECTORS):
			a = i * math.tau / SECTORS
			out = Vector((math.cos(a), math.sin(a), 0))
			side = Vector((-out.y, out.x, 0))
			b = "root%d" % i
			# a ponta só sobe (nunca entra no chão) e rabeia para os lados
			up = GAIN * root_deg * (0.5 + 0.5 * wave(t, i * 0.37, 1 + i % 2))
			turn = 0.8 * GAIN * root_deg * wave(t, i * 0.61)
			D[b] = R["_pivot"](H[b], Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(-up), 4, side))
		for j, p in enumerate(parts):
			if p["kind"] == "organ":
				if p["form"] == "lift":
					D["p%d_0" % j] = Matrix.Translation(Vector((0, 0, GAIN * p["amp"] * max(0.0, wave(t, p["phase"], 3)) ** 2)))
				else:
					swell("p%d_" % j, FORMS[p["form"]](t, p["phase"]) * GAIN * p["amp"])
			else:
				b = "p%d" % j
				k = wave(t, p["phase"], p["cycles"])
				ax = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[p["axis"]]
				D[b] = R["_pivot"](H[b], Matrix.Rotation(math.radians(GAIN * p["deg"] * k), 4, Vector(ax)))
		return D

	groups = {b[0]: char.vertex_groups.new(name=R["bone_name"](name, b[0])) for b in bones}
	for v in char.data.vertices:
		for b, x in weights(v.co).items():
			groups[b].add([v.index], x, "REPLACE")

	# armadura (mesma montagem do rig_creature)
	data = bpy.data.armatures.new(name)
	arm = bpy.data.objects.new(name, data)
	bpy.context.scene.collection.objects.link(arm)
	em.select([arm])
	bpy.ops.object.mode_set(mode="EDIT")
	for bname, parent, head, tail in bones:
		b = data.edit_bones.new(R["bone_name"](name, bname))
		b.head, b.tail = at(head), at(tail)
		if parent:
			b.parent = data.edit_bones[R["bone_name"](name, parent)]
	bpy.ops.object.mode_set(mode="OBJECT")
	char.parent = arm
	char.modifiers.new("Armature", "ARMATURE").object = arm

	cfg = {"bones": bones}
	R["skeleton_xml"](cfg, name)
	sk = os.path.join(MOD, "art", "skeletons", name + ".xml")
	text = open(sk, encoding="utf-8").read().replace("tools/fps/rig/rig_creature.py", "tools/models/tyranid_alive.py")
	open(sk, "w", encoding="utf-8").write(text)
	R["export_dae"](os.path.join(MOD, "art", "meshes", "skeletal", "tyranids", name + ".dae"), [arm, char])

	# o .dae de animação só interessa pelos ossos: vai com uma malha leve
	mod = char.modifiers.new("Leve", "DECIMATE")
	mod.ratio = min(1.0, ANIM_TRIS / em.tri_count(char))
	em.select([char])
	bpy.ops.object.modifier_apply(modifier="Leve")
	act, frames = R["make_action"](arm, name, "idle", {"frames": FRAMES, "loop": True, "fn": anim}, cfg)
	scene = bpy.context.scene
	scene.render.fps = R["FPS"]
	scene.frame_start, scene.frame_end = 0, frames
	R["export_dae"](os.path.join(MOD, "art", "animation", "creature", name, "idle.dae"), [arm, char], anim=True)
	print("OK", name, len(bones), "ossos")


for _k in BUILDINGS:
	if not R["ONLY"] or _k in R["ONLY"]:
		build(_k)
