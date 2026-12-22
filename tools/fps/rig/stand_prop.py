#!/usr/bin/env python3
"""Cópia "em pé" de um prop de arma deitado (tools/fps/rig/tripo_weapons.py:
cano/ponta para -Y, Z para cima) para os estilos que seguram a arma como uma
lança ou um cajado (bonesinger, em tools/animation/gen_biped_anims.py: ponta
para +Z, origem na empunhadura). Gira o nó raiz do .dae -90° em X (a ponta
vai de -Y para +Z, os pontos prop_shoot e prop_projectile vão junto) e grava
<nome>_standing.dae e o actor tripo_<nome>_standing.xml.

Uso (na pasta do mod):  python3 tools/fps/rig/stand_prop.py necron_staff_of_light [...]
"""
import os
import re
import sys

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
MESHES = os.path.join(MOD, "art", "meshes", "props", "tripo")
ACTORS = os.path.join(MOD, "art", "actors", "props", "units", "weapons")
ROT = "1 0 0 0 0 0 1 0 0 -1 0 0 0 0 0 1"


def stand(name):
	src = open(os.path.join(MESHES, name + ".dae"), encoding="utf-8").read()
	head = '<node id="%s" name="%s" type="NODE">' % (name, name)
	assert src.count(head) == 1, name
	i = src.index(head)
	m = re.compile(r'<matrix sid="transform">[^<]*</matrix>').search(src, i)
	out = src[:m.start()] + '<matrix sid="transform">%s</matrix>' % ROT + src[m.end():]
	out = out.replace('"%s' % name, '"%s_standing' % name).replace('#%s' % name, '#%s_standing' % name)
	open(os.path.join(MESHES, name + "_standing.dae"), "w", encoding="utf-8").write(out)
	actor = open(os.path.join(ACTORS, "tripo_%s.xml" % name), encoding="utf-8").read()
	actor = actor.replace("props/tripo/%s.dae" % name, "props/tripo/%s_standing.dae" % name)
	actor = re.sub(r"Cano para -Y, origem na empunhadura;",
		"Em pé (tools/fps/rig/stand_prop.py): ponta para +Z, origem na empunhadura;", actor)
	open(os.path.join(ACTORS, "tripo_%s_standing.xml" % name), "w", encoding="utf-8").write(actor)
	print("ok", name)


if __name__ == "__main__":
	for n in sys.argv[1:] or sys.exit(__doc__):
		stand(n)
