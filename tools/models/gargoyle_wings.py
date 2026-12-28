"""Gárgula dos Tirânidas: o GLB do usuário (refs/legions/ty_gargoyle.glb) vem de
perfil (frente em +X) e com uma asa só, em pé no plano do meio do corpo. Aqui
o corpo vira para a frente padrão (+Z), a asa é recortada, deitada para um lado
e copiada espelhada para o outro.

Uso (na pasta do mod, logo depois do legion_kits; numpy no PYTHONPATH):
  python3 tools/models/legion_kits.py <trabalho> ty_gargoyle
  python3 tools/models/gargoyle_wings.py <trabalho>
Regrava <trabalho>/dl_legion/ty_gargoyle/ty_gargoyle.obj (rodar uma vez só por
legion_kits) e imprime onde ficam as juntas das asas
(tools/fps/rig/creatures_tyranid.py).
"""
import sys

import numpy as np

# contorno da asa na vista de perfil, em frações da caixa (x, altura)
WING = [(-0.05, 1.05), (0.68, 1.05), (0.66, 0.66), (0.64, 0.60), (0.61, 0.575), (0.58, 0.545), (0.60, 0.52),
	(0.63, 0.505), (0.62, 0.492), (0.565, 0.482), (0.52, 0.470), (0.47, 0.448), (0.40, 0.46), (-0.05, 0.46)]
SHOULDER, WRIST = (0.62, 0.50), (0.56, 0.63)
HALF_WIDTH = 0.07  # onde a asa nasce, para o lado (unidades do GLB)
ANGLE = np.radians(76)  # da vertical até quase deitada (um pouco em V)


def inside(points, polygon):
	x, y = points[:, 0], points[:, 1]
	result = np.zeros(len(points), bool)
	for (x0, y0), (x1, y1) in zip(polygon, polygon[1:] + polygon[:1]):
		if y0 != y1:
			result ^= ((y0 > y) != (y1 > y)) & (x < x0 + (y - y0) * (x1 - x0) / (y1 - y0))
	return result


def main():
	path = sys.argv[1] + "/dl_legion/ty_gargoyle/ty_gargoyle.obj"
	V, VT, F, head = [], [], [], []
	for line in open(path):
		p = line.split()
		if not p:
			continue
		if p[0] == "v":
			V.append([float(x) for x in p[1:4]])
		elif p[0] == "vt":
			VT.append(line)
		elif p[0] == "f":
			F.append([c.split("/") for c in p[1:]])
		elif p[0] != "vn":
			head.append(line)
	V = np.array(V)
	lo, hi = V.min(0), V.max(0)
	at = lambda f: np.array([lo[0] + f[0] * (hi[0] - lo[0]), lo[1] + f[1] * (hi[1] - lo[1])])
	tri = np.array([[int(c[0]) - 1 for c in face] for face in F])
	centre = V[tri].mean(1)
	frac = (centre - lo) / (hi - lo)
	wing = inside(frac[:, :2], WING) & (np.abs(centre[:, 2]) < 0.09)

	shoulder, wrist = at(SHOULDER), at(WRIST)
	# corpo: a frente sai de +X para +Z
	out_v = [(-z, y, x) for x, y, z in V]
	# o legion_kits grava um vt por vértice (f i/i): a cópia leva o do original
	assert len(VT) == len(V) and all(c[0] == c[1] for face in F for c in face)
	out_vt = list(VT)
	faces = [F[i] for i in np.where(~wing)[0]]
	used = np.unique(tri[wing])
	sin, cos = np.sin(ANGLE), np.cos(ANGLE)
	tip = 0.0
	for side in (1, -1):
		index = {}
		for i in used:
			x, y, z = V[i]
			across, up = -z, y - shoulder[1]
			new = (side * (HALF_WIDTH + across * cos + up * sin), shoulder[1] + up * cos - across * sin, x)
			index[i] = len(out_v)
			out_v.append(new)
			out_vt.append(VT[i])
			tip = max(tip, abs(new[0]))
		for i in np.where(wing)[0]:
			face = [[str(index[int(c[0]) - 1] + 1)] * 2 for c in F[i]]
			faces.append(face if side > 0 else face[::-1])

	# só os vértices usados
	keep = sorted({int(c[0]) - 1 for face in faces for c in face})
	remap = {old: new + 1 for new, old in enumerate(keep)}
	with open(path, "w") as f:
		f.writelines(line for line in head if not line.startswith("s "))
		f.writelines("v %.6f %.6f %.6f\n" % tuple(out_v[i]) for i in keep)
		f.writelines(out_vt[i] for i in keep)
		for face in faces:
			f.write("f %s\n" % " ".join("%d/%d" % ((remap[int(c[0]) - 1],) * 2) for c in face))

	P = np.array([out_v[i] for i in keep])
	lo2, size = P.min(0), P.max(0) - P.min(0)
	# juntas em frações do rig: (x, y com 0 na frente, altura)
	def rig(p):
		return tuple(round(float(v), 3) for v in ((p[0] - lo2[0]) / size[0], (lo2[2] + size[2] - p[2]) / size[2], (p[1] - lo2[1]) / size[1]))
	up = wrist[1] - shoulder[1]
	print("asa: %d triângulos; caixa %s" % (wing.sum(), np.round(size, 3)))
	print("ombro", rig((-HALF_WIDTH, shoulder[1], shoulder[0])), "punho",
		rig((-HALF_WIDTH - up * sin, shoulder[1] + up * cos, wrist[0])), "ponta x", round(float((-tip - lo2[0]) / size[0]), 3))


main()
