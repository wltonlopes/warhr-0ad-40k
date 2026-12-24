"""Engrossa ou reduz props de arma já gravados: multiplica a largura (X, o
lado da arma; o cano corre em Y e a altura em Z) e, com escala, a arma
inteira, em volta da origem (a mão); acerta as normais e os pontos da boca
(prop_shoot, prop_projectile).

As armas do Tripo saíam de folhas com o corte limitado a 7,5% do comprimento
(tools/fps/rig/tripo_weapons.py DEPTH): no jogo pareciam tábuas. O gerador
agora já aplica THICKEN; este script corrige as malhas gravadas sem precisar
das folhas de origem.

Uso (na pasta do mod):
  python3 tools/models/thicken_props.py largura[:escala] malha.dae ...
"""
import re
import sys

import math


def scale_array(text, kind, fn):
	def sub(m):
		v = [float(x) for x in m.group(2).split()]
		out = []
		for i in range(0, len(v), 3):
			out += fn(v[i:i + 3])
		return m.group(1) + " ".join("%.6g" % x for x in out) + m.group(3)
	return re.sub(r'(<float_array id="[^"]*-%s-array" count="\d+">)([^<]+)(</float_array>)' % kind, sub, text)


def main():
	w, _, sc = sys.argv[1].partition(":")
	sc = float(sc or 1.0)
	k = float(w)
	f = (k * sc, sc, sc)
	for path in sys.argv[2:]:
		text = open(path, encoding="utf-8").read()
		text = scale_array(text, "positions", lambda p: [p[i] * f[i] for i in range(3)])
		def normals(n):
			n = [n[i] / f[i] for i in range(3)]
			ln = max(math.sqrt(sum(c * c for c in n)), 1e-9)
			return [c / ln for c in n]
		text = scale_array(text, "normals", normals)
		# translação dos nós (boca do cano): a última coluna das matrizes
		def node(m):
			v = [float(x) for x in m.group(2).split()]
			v[3], v[7], v[11] = v[3] * f[0], v[7] * f[1], v[11] * f[2]
			return m.group(1) + " ".join("%.7g" % x for x in v) + m.group(3)
		text = re.sub(r'(<matrix sid="transform">)([^<]+)(</matrix>)', node, text)
		open(path, "w", encoding="utf-8").write(text)
		print("%s: largura x%g, escala x%g" % (path, k, sc))


main()
