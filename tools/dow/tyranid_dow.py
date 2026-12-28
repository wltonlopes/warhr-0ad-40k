"""Bioformas dos modelos do usuário de 2026-12-27 (pranchas em refs/fichas/,
GLBs em refs/legions/ty_*.glb): Zoanthrope, Venom Brood e Broodlord (novas) e
o Genestealer (no lugar do antigo). Malhas e animações:
tools/fps/rig/creatures_tyranid.py. As regras ficam em factions.py.
"""
import legion_units as LU

SKEL = "skeletal/tyranids/"
# chave "civ:unidade": (largura, profundidade, altura) para a seleção
FOOTPRINT = {"tyranids:genestealer": (3.2, 3.8, 4.6), "tyranids:zoanthrope": (3.2, 3.6, 8.2),
	"tyranids:venom": (4.8, 4.4, 6.0), "tyranids:broodlord": (6.5, 3.5, 7.0),
	"tyranids:gargoyle": (5.0, 4.0, 6.0)}


def actors():
	unit = lambda mesh, note, walk, run, **kw: LU._creature(mesh, note, walk_speed=walk, run_speed=run, skel=SKEL, **kw)
	return {
		"units/tyranids/genestealer.xml": unit("ty_genestealer", "Genestealer", 13, 15),
		"units/tyranids/broodlord.xml": unit("ty_broodlord", "Broodlord", 8, 10),
		"units/tyranids/zoanthrope.xml": unit("ty_zoanthrope", "Zoanthrope", 9, 11, melee=False, shoot="attack"),
		"units/tyranids/gargoyle.xml": unit("ty_gargoyle", "Gárgula", 10, 13, melee=False, shoot="attack"),
		"units/tyranids/venom.xml": unit("ty_venom", "Venom Brood", 10, 12, melee=False, shoot="attack"),
	}


def assets(write):
	for path, text in actors().items():
		write("art/actors/" + path, text)
