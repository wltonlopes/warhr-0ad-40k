"""Reaver Jetbike e Talos dos Dark Eldar (tools/dow/drukhari_vehicles.py):
modelados aqui, sem arquivo de origem, pelo atlas "Atlas Ortofráfico das
Unidades Drukhari" (vistas de frente, lado e costas).

  - de_reaver: moto a jato de casco roxo e bico de lâmina, lâminas de osso
    curvas por baixo e nas asas, turbina com o brilho ciano atrás e o piloto
    de elmo com crista, deitado sobre o guidão.
  - de_talos: a Máquina de Dor do Hemónculo: carapaça roxa com espinhos de
    osso, braços de carne com as garras de foice, pernas curtas e grossas,
    máscara de osso na frente e os frascos de veneno verde nas costas.

Grava, como os kits de tools/models/legion_kits.py, <trabalho>/dl_legion/
<peça>/<peça>.obj (frente em +Z, Y para cima, como os GLB) e
<peça>_basecolor.png: uma paleta 4x4 em que cada cor escurece para baixo; o
V de cada face segue a altura dela na peça (sombra de oclusão barata). O
esqueleto e as animações vêm depois, de tools/fps/rig/rig_creature.py.

Uso (na pasta do mod):
  blender -b --python tools/models/drukhari_engines.py -- <trabalho>
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

PALETTE = [
	("purple_dark", (0.13, 0.05, 0.20)),
	("purple", (0.30, 0.12, 0.42)),
	("purple_light", (0.52, 0.28, 0.66)),
	("black", (0.05, 0.04, 0.07)),
	("bone", (0.86, 0.78, 0.62)),
	("bone_dark", (0.58, 0.48, 0.34)),
	("steel", (0.36, 0.34, 0.40)),
	("brass", (0.62, 0.48, 0.24)),
	("cyan", (0.35, 1.0, 1.0)),
	("green", (0.45, 1.0, 0.30)),
	("flesh", (0.80, 0.55, 0.52)),
	("flesh_dark", (0.52, 0.30, 0.32)),
	("skin", (0.88, 0.84, 0.86)),
	("red", (0.55, 0.06, 0.08)),
	("glass", (0.20, 0.45, 0.20)),
	("white", (0.92, 0.92, 0.95)),
]
KEYS = [k for k, _ in PALETTE]
GRID = 4
TEX = 256


# ----------------------------------------------------------------- formas
class Kit:
	"""bmesh com a cor de cada face numa camada inteira."""

	def __init__(self):
		self.bm = bmesh.new()
		self.layer = self.bm.faces.layers.int.new("key")

	def tag(self, verts, key, faces=None):
		faces = faces if faces is not None else {f for v in verts for f in v.link_faces}
		for f in faces:
			f[self.layer] = KEYS.index(key)
		return verts

	def ellipsoid(self, center, radii, key, seg=12, rings=8, rot=None):
		res = _uvsphere(self.bm, seg, rings)
		v = res["verts"]
		bmesh.ops.scale(self.bm, vec=radii, verts=v)
		if rot:
			bmesh.ops.rotate(self.bm, verts=v, cent=(0, 0, 0), matrix=_euler(rot))
		bmesh.ops.translate(self.bm, verts=v, vec=center)
		return self.tag(v, key)

	def limb(self, p0, p1, r0, r1, key, seg=8):
		"""Tronco de cone de p0 a p1 (raios r0, r1)."""
		p0, p1 = Vector(p0), Vector(p1)
		d = p1 - p0
		res = _cone(self.bm, seg, r0, r1, d.length)
		v = res["verts"]
		bmesh.ops.translate(self.bm, verts=v, vec=(0, 0, d.length / 2))
		q = Vector((0, 0, 1)).rotation_difference(d.normalized())
		bmesh.ops.rotate(self.bm, verts=v, cent=(0, 0, 0), matrix=q.to_matrix())
		bmesh.ops.translate(self.bm, verts=v, vec=p0)
		return self.tag(v, key)

	def chain(self, points, radii, key, seg=6):
		"""Lâmina ou garra curva: troncos de cone encadeados (o último raio ~0)."""
		for (a, b), (ra, rb) in zip(zip(points, points[1:]), zip(radii, radii[1:])):
			self.limb(a, b, ra, rb, key, seg)

	def plate(self, outline, thick, key, axis="x", at=0.0):
		"""Polígono extrudado: outline em (y, z) com axis x, (x, y) com axis z, (x, z) com axis y."""
		def pos(a, b, c):
			return {"x": (c, a, b), "z": (a, b, c), "y": (a, c, b)}[axis]
		verts = [self.bm.verts.new(pos(a, b, at - thick / 2)) for a, b in outline]
		face = self.bm.faces.new(verts)
		res = bmesh.ops.extrude_face_region(self.bm, geom=[face])
		moved = [e for e in res["geom"] if isinstance(e, bmesh.types.BMVert)]
		bmesh.ops.translate(self.bm, verts=moved, vec=pos(0, 0, thick))
		self.tag(moved + verts, key)
		return moved + verts

	def loft_y(self, rings, key, cap=True):
		"""Casco pelos anéis [(y, [(x, z), ...]), ...] com o mesmo número de pontos."""
		layers = [[self.bm.verts.new((x, y, z)) for x, z in pts] for y, pts in rings]
		n = len(layers[0])
		faces = []
		for a, b in zip(layers, layers[1:]):
			for i in range(n):
				j = (i + 1) % n
				faces.append(self.bm.faces.new((a[i], a[j], b[j], b[i])))
		if cap:
			faces.append(self.bm.faces.new(list(reversed(layers[0]))))
			faces.append(self.bm.faces.new(layers[-1]))
		self.tag([], key, faces)

	def mirror(self, build):
		"""Chama build(s) com s = +1 e -1 (as duas metades)."""
		for s in (1, -1):
			build(s)


def _euler(rot):
	from mathutils import Euler
	return Euler([math.radians(a) for a in rot]).to_matrix()


def _uvsphere(bm, seg, rings):
	try:
		return bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
	except TypeError:  # Blender 2.80: "diameter" funciona como raio
		return bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, diameter=1.0)


def _cone(bm, seg, r0, r1, depth):
	try:
		return bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r0, radius2=r1, depth=depth)
	except TypeError:
		return bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, diameter1=r0, diameter2=r1, depth=depth)


def ring(rx, rz, cz, n=10, cx=0.0, keel=1.0):
	"""Anel elíptico em (x, z); keel > 1 afina a quilha (metade de baixo)."""
	pts = []
	for i in range(n):
		a = 2 * math.pi * i / n
		z = math.sin(a) * rz
		x = math.cos(a) * rx * (1.0 if z >= 0 else 1.0 / keel ** abs(math.sin(a)))
		pts.append((cx + x, cz + z))
	return pts


# ------------------------------------------------------------ Reaver Jetbike
def reaver():
	k = Kit()
	# Casco: bico de lâmina na frente (-Y), turbina atrás (+Y).
	k.loft_y([(-1.75, ring(0.02, 0.02, 0.62)), (-1.35, ring(0.10, 0.07, 0.62, keel=1.6)),
		(-0.7, ring(0.24, 0.15, 0.66, keel=1.8)), (0.0, ring(0.30, 0.20, 0.70, keel=1.8)),
		(0.6, ring(0.28, 0.21, 0.72, keel=1.5)), (1.0, ring(0.23, 0.21, 0.72))], "purple")
	k.loft_y([(-1.1, ring(0.05, 0.05, 0.80)), (-0.75, ring(0.16, 0.08, 0.84)), (-0.45, ring(0.12, 0.05, 0.88))], "purple_light")
	# Turbina e o brilho ciano.
	k.limb((0, 0.95, 0.72), (0, 1.45, 0.72), 0.24, 0.2, "steel", seg=12)
	k.limb((0, 1.45, 0.72), (0, 1.5, 0.72), 0.17, 0.15, "cyan", seg=12)
	k.limb((0, 1.0, 0.72), (0, 1.12, 0.72), 0.27, 0.27, "brass", seg=12)
	# Quilha de osso: a grande lâmina curva debaixo do casco, ponta para a frente.
	k.plate([(-1.55, 0.25), (-1.1, 0.45), (-0.2, 0.55), (0.7, 0.55), (0.9, 0.42), (0.2, 0.36), (-0.6, 0.28), (-1.2, 0.18)],
		0.05, "bone", axis="x")
	# Leme: barbatana alta atrás, de roxo, com a borda de osso.
	k.plate([(0.55, 0.9), (1.5, 1.45), (1.65, 1.5), (1.3, 1.05), (1.1, 0.85)], 0.05, "purple_dark", axis="x")
	k.plate([(1.5, 1.45), (1.9, 1.62), (1.65, 1.5)], 0.06, "bone", axis="x")

	def side(s):
		# Asas-lâmina laterais, curvas para trás, e a lâmina de baixo (bladevane).
		k.plate([(0.25 * s, -0.3), (0.95 * s, 0.35), (1.15 * s, 0.85), (0.85 * s, 0.45), (0.25 * s, 0.25)], 0.04, "bone", axis="z", at=0.66)
		k.plate([(0.24 * s, -0.25), (0.6 * s, 0.1), (0.24 * s, 0.15)], 0.05, "purple_dark", axis="z", at=0.69)
		k.chain([(0.22 * s, -0.55, 0.55), (0.38 * s, -0.8, 0.32), (0.42 * s, -1.25, 0.22), (0.38 * s, -1.6, 0.3)],
			[0.06, 0.05, 0.035, 0.005], "bone", seg=5)
		k.chain([(0.2 * s, 0.6, 0.6), (0.36 * s, 0.85, 0.42), (0.45 * s, 1.35, 0.35), (0.48 * s, 1.7, 0.48)],
			[0.05, 0.045, 0.03, 0.005], "bone_dark", seg=5)
		# Guidão e estribo.
		k.limb((0.08 * s, -0.55, 0.9), (0.3 * s, -0.5, 0.95), 0.025, 0.025, "steel", seg=5)
		k.limb((0.22 * s, 0.1, 0.62), (0.34 * s, 0.35, 0.62), 0.04, 0.04, "steel", seg=5)
		# Piloto: braço ao guidão, coxa e canela dobradas no estribo.
		k.limb((0.2 * s, -0.05, 1.27), (0.27 * s, -0.3, 1.08), 0.065, 0.055, "purple_dark")
		k.limb((0.27 * s, -0.3, 1.08), (0.28 * s, -0.5, 0.96), 0.05, 0.045, "black")
		k.ellipsoid((0.28 * s, -0.53, 0.95), (0.05, 0.05, 0.045), "black", seg=6, rings=5)
		k.ellipsoid((0.2 * s, -0.02, 1.3), (0.1, 0.11, 0.08), "purple_light", seg=8, rings=6)
		k.limb((0.14 * s, 0.35, 0.98), (0.28 * s, 0.05, 0.86), 0.085, 0.07, "purple_dark")
		k.limb((0.28 * s, 0.05, 0.86), (0.31 * s, 0.38, 0.66), 0.065, 0.05, "black")
		k.ellipsoid((0.31 * s, 0.43, 0.64), (0.05, 0.1, 0.04), "black", seg=6, rings=5)
		# Lâminas do ombro (as ombreiras pontudas).
		k.chain([(0.22 * s, 0.05, 1.36), (0.3 * s, 0.15, 1.48), (0.34 * s, 0.3, 1.56)], [0.035, 0.02, 0.003], "bone", seg=4)

	k.mirror(side)
	# Tronco deitado para a frente, cintura e elmo com a crista.
	k.ellipsoid((0, 0.12, 1.18), (0.19, 0.3, 0.17), "purple_dark", rot=(28, 0, 0))
	k.ellipsoid((0, 0.32, 1.0), (0.17, 0.14, 0.12), "black")
	k.ellipsoid((0, -0.22, 1.36), (0.1, 0.13, 0.12), "purple", seg=10, rings=7)
	k.ellipsoid((0, -0.32, 1.33), (0.07, 0.05, 0.06), "skin", seg=8, rings=6)
	k.plate([(-0.25, 1.42), (0.05, 1.62), (0.3, 1.6), (0.0, 1.47)], 0.03, "bone", axis="x")
	return k


# ------------------------------------------------------------------- Talos
def talos():
	k = Kit()
	# Corpo: ventre preto, tronco roxo e a carapaça corcunda com a crista de espinhos.
	k.ellipsoid((0, 0.05, 1.0), (0.42, 0.38, 0.28), "black")
	k.ellipsoid((0, 0.0, 1.45), (0.6, 0.52, 0.48), "purple_dark")
	k.ellipsoid((0, 0.12, 1.78), (0.74, 0.66, 0.42), "purple", seg=14, rings=9)
	k.ellipsoid((0, 0.18, 2.0), (0.42, 0.45, 0.2), "purple_light")
	for i in range(6):
		t = i / 5.0
		y = -0.25 + 0.95 * t
		z = 2.15 - 0.55 * t * t
		k.chain([(0, y, z - 0.05), (0, y + 0.12, z + 0.22 - 0.1 * t), (0, y + 0.28, z + 0.32 - 0.12 * t)],
			[0.09 - 0.03 * t, 0.05, 0.004], "bone", seg=5)
	# Máscara de osso com a crista alta (o rosto na frente, -Y).
	k.ellipsoid((0, -0.52, 1.42), (0.2, 0.14, 0.24), "bone", seg=10, rings=7)
	k.ellipsoid((0, -0.62, 1.44), (0.04, 0.03, 0.05), "green", seg=6, rings=4)
	k.plate([(-0.55, 1.6), (-0.6, 2.0), (-0.45, 2.45), (-0.4, 2.0), (-0.38, 1.6)], 0.05, "bone", axis="x")
	k.ellipsoid((0, -0.45, 1.15), (0.24, 0.12, 0.08), "steel")

	def side(s):
		# Ombro, braço de carne e a garra dupla de foice.
		sh, el, wr = (0.72 * s, -0.02, 1.78), (1.08 * s, -0.25, 1.38), (1.12 * s, -0.7, 1.08)
		k.ellipsoid(sh, (0.28, 0.28, 0.24), "purple")
		k.chain([(0.62 * s, 0.05, 2.0), (0.78 * s, 0.15, 2.25), (0.86 * s, 0.32, 2.38)], [0.08, 0.04, 0.004], "bone", seg=5)
		k.limb(sh, el, 0.2, 0.16, "flesh", seg=10)
		k.ellipsoid(el, (0.16, 0.16, 0.16), "flesh_dark", seg=8, rings=6)
		k.limb(el, wr, 0.17, 0.14, "purple_dark", seg=10)
		k.limb((1.1 * s, -0.35, 1.3), (1.12 * s, -0.6, 1.12), 0.2, 0.18, "purple", seg=10)
		k.ellipsoid(wr, (0.15, 0.15, 0.14), "black", seg=8, rings=6)
		for dx, drop in ((0.1, 0.0), (-0.12, 0.18)):
			x = wr[0] + dx * s
			k.chain([(x, wr[1], wr[2]), (x + 0.08 * s, wr[1] - 0.45, wr[2] - 0.1 - drop * 0.3),
				(x + 0.05 * s, wr[1] - 0.75, wr[2] - 0.45 - drop), (x - 0.12 * s, wr[1] - 0.72, wr[2] - 0.85 - drop),
				(x - 0.3 * s, wr[1] - 0.48, wr[2] - 1.0 - drop * 0.5)],
				[0.1, 0.085, 0.06, 0.035, 0.004], "bone", seg=6)
		# Ferrão de baixo (macro-escalpelo), preso ao tronco.
		k.limb((0.32 * s, -0.4, 1.2), (0.42 * s, -0.72, 1.05), 0.08, 0.06, "flesh_dark")
		k.chain([(0.42 * s, -0.72, 1.05), (0.46 * s, -0.95, 1.05), (0.4 * s, -1.08, 0.98)], [0.05, 0.025, 0.003], "steel", seg=5)
		# Perna curta e grossa: coxa de carne, canela blindada e o pé de garras.
		hip, knee, ankle = (0.34 * s, 0.1, 1.0), (0.48 * s, -0.15, 0.58), (0.44 * s, 0.12, 0.16)
		k.limb(hip, knee, 0.2, 0.16, "flesh", seg=10)
		k.ellipsoid(knee, (0.17, 0.17, 0.16), "purple", seg=8, rings=6)
		k.chain([(knee[0], knee[1] - 0.05, knee[2] + 0.1), (knee[0], knee[1] - 0.22, knee[2] + 0.3)], [0.06, 0.004], "bone", seg=5)
		k.limb(knee, ankle, 0.16, 0.12, "purple_dark", seg=10)
		k.ellipsoid((ankle[0], ankle[1] - 0.05, 0.1), (0.17, 0.22, 0.1), "black", seg=8, rings=6)
		for dx in (-0.1, 0.0, 0.1):
			k.chain([(ankle[0] + dx * s, ankle[1] - 0.15, 0.1), (ankle[0] + dx * 1.4 * s, ankle[1] - 0.4, 0.05),
				(ankle[0] + dx * 1.6 * s, ankle[1] - 0.5, 0.0)], [0.05, 0.03, 0.004], "bone", seg=5)
		# Frascos de veneno verde nas costas, com tampas e tubos.
		vb, vt = (0.34 * s, 0.55, 1.95), (0.42 * s, 0.68, 2.35)
		k.limb(vb, vt, 0.11, 0.11, "green", seg=10)
		k.limb((vt[0], vt[1], vt[2]), (0.43 * s, 0.7, 2.42), 0.13, 0.08, "steel", seg=10)
		k.limb((0.33 * s, 0.54, 1.9), (vb[0], vb[1], vb[2]), 0.13, 0.13, "steel", seg=10)
		k.chain([(0.43 * s, 0.72, 2.4), (0.6 * s, 0.85, 2.2), (0.75 * s, 0.7, 1.8), (0.85 * s, 0.35, 1.7)],
			[0.03, 0.03, 0.03, 0.03], "black", seg=5)

	k.mirror(side)
	return k


# --------------------------------------------------------------- arquivos
def palette_png(path):
	img = bpy.data.images.new("palette", TEX, TEX)
	cell = TEX // GRID
	px = []
	for y in range(TEX):
		gy = y // cell
		shade = 0.55 + 0.6 * ((y % cell) / (cell - 1))  # escuro embaixo, claro em cima
		for x in range(TEX):
			gx = x // cell
			name, c = PALETTE[gy * GRID + gx]
			s = 1.0 if name in ("cyan", "green") else min(shade, 1.15)
			px += [min(1.0, c[0] * s), min(1.0, c[1] * s), min(1.0, c[2] * s), 1.0]
	img.pixels = px
	img.filepath_raw = path
	img.file_format = "PNG"
	img.save()


def write_obj(k, path):
	bm = k.bm
	bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
	bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
	zs = [v.co.z for v in bm.verts]
	zmin, zmax = min(zs), max(zs)
	cell = 1.0 / GRID
	pad = 0.12 * cell
	lines = ["# tools/models/drukhari_engines.py", "mtllib %s.mtl" % os.path.basename(path)[:-4]]
	index = {}
	for v in bm.verts:
		index[v] = len(index) + 1
		lines.append("v %.5f %.5f %.5f" % (v.co.x, v.co.z, -v.co.y))  # Blender (-Y frente, Z em cima) -> GLB (+Z frente, Y em cima)
	vt = 0
	faces = []
	for f in bm.faces:
		key = f[k.layer]
		gx, gy = key % GRID, key // GRID
		ids = []
		for loop in f.loops:
			t = (loop.vert.co.z - zmin) / max(zmax - zmin, 1e-6)
			u = (gx + 0.5) * cell
			v = gy * cell + pad + t * (cell - 2 * pad)  # V cresce para cima, como as linhas da imagem do Blender
			lines.append("vt %.5f %.5f" % (u, v))
			vt += 1
			ids.append("%d/%d" % (index[loop.vert], vt))
		faces.append("f " + " ".join(ids))
	lines += ["usemtl palette"] + faces
	open(path, "w").write("\n".join(lines) + "\n")
	open(path[:-4] + ".mtl", "w").write("newmtl palette\nmap_Kd %s\n" % (os.path.basename(path)[:-4] + "_basecolor.png"))
	lo = [min(v.co[i] for v in bm.verts) for i in range(3)]
	hi = [max(v.co[i] for v in bm.verts) for i in range(3)]
	print("@@", os.path.basename(path), len(bm.verts), "verts", len(bm.faces), "faces, caixa (Blender)",
		["%.2f..%.2f" % (a, b) for a, b in zip(lo, hi)])
	bm.free()


def main():
	work = sys.argv[sys.argv.index("--") + 1]
	for name, build in (("de_reaver", reaver), ("de_talos", talos)):
		folder = os.path.join(work, "dl_legion", name)
		os.makedirs(folder, exist_ok=True)
		palette_png(os.path.join(folder, name + "_basecolor.png"))
		write_obj(build(), os.path.join(folder, name + ".obj"))


main()
