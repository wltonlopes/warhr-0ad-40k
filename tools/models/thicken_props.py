"""Engrossa props de arma já gravados: multiplica a largura (X, o lado da arma;
o cano corre em Y e a altura em Z) em volta do plano x = 0, onde fica a mão,
e acerta as normais. Comprimento e altura ficam iguais.

As armas do Tripo saíam de folhas com o corte limitado a 7,5% do comprimento
(tools/fps/rig/tripo_weapons.py DEPTH): no jogo pareciam tábuas. O gerador
agora já aplica THICKEN; este script corrige as malhas gravadas sem precisar
das folhas de origem.

Uso (na pasta do mod; numpy no PYTHONPATH):
  python3 tools/models/thicken_props.py fator malha.dae ...
"""
import re
import sys

import numpy as np


def scale_array(text, kind, fn):
	def sub(m):
		vals = np.array(m.group(2).split(), float).reshape(-1, 3)
		return m.group(1) + " ".join("%.6g" % v for v in fn(vals).ravel()) + m.group(3)
	return re.sub(r'(<float_array id="[^"]*-%s-array" count="\d+">)([^<]+)(</float_array>)' % kind, sub, text)


def main():
	k = float(sys.argv[1])
	for path in sys.argv[2:]:
		text = open(path, encoding="utf-8").read()
		text = scale_array(text, "positions", lambda p: p * (k, 1, 1))
		def normals(n):
			n = n / (k, 1, 1)
			return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
		text = scale_array(text, "normals", normals)
		open(path, "w", encoding="utf-8").write(text)
		print("%s: largura x%g" % (path, k))


main()
