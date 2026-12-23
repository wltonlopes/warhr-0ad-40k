"""Conserta faces do avesso num .dae fixo sem passar pelo Blender.

A mesma pergunta de tools/models/fix_faces.py (de que lado cada face é vista
pela câmera do jogo), mas a malha é editada no próprio XML: só o <p> dos
<triangles> e a lista de normais mudam. Assim os nós prop_* (encaixe de torre,
rastro de poeira, boca do canhão), os conjuntos de UV e o resto do arquivo
ficam como estavam; o collada_export do Blender perderia os nós vazios.

  - vista só (ou quase só) pelo verso: a ordem dos vértices é invertida e a
    normal passa a ser a oposta;
  - vista pelos dois lados com parte boa dos pixels: ganha uma cópia invertida;
  - as outras ficam como estão.

O critério de "quase só" é o de rig_creature.fix_faces (FACE_SHARE): nas
superfícies curvas o verso aparece em poucos pixels, de raspão, na silhueta.

Uso (na pasta do mod, python3 com numpy):
  python3 tools/models/fix_faces_dae.py [--dry] <malha.dae relativa a art/meshes> ...
"""
import os
import re
import sys

import numpy as np

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
FACE_SHARE = 0.3


def _load_visibility():
	path = os.path.join(MOD, "tools", "models", "fix_faces.py")
	src = open(path, encoding="utf-8").read()
	src = src[:src.index("\nmain()")]
	src = re.sub(r"^import (bmesh|bpy)\n", "", src, flags=re.M)
	ns = {"__file__": path}
	exec(compile(src, "fix_faces.py", "exec"), ns)
	return ns["visibility"], ns["MIN_PIXELS"]


def floats(text, arr_id):
	m = re.search(r'<float_array id="%s" count="\d+">([^<]*)</float_array>' % re.escape(arr_id), text)
	return np.array(m.group(1).split(), float), m


def fix(rel, dry, visibility, min_px):
	path = os.path.join(MOD, "art/meshes", rel)
	text = open(path, encoding="utf-8").read()
	# matriz do nó que instancia a geometria (para ver a malha como no jogo)
	m = re.search(r'<matrix sid="transform">([^<]*)</matrix>\s*<instance_geometry', text)
	mw = np.array(m.group(1).split(), float).reshape(4, 4) if m else np.eye(4)
	tris = list(re.finditer(r'<triangles[^>]*count="(\d+)">(.*?)</triangles>', text, re.S))
	if len(tris) != 1:
		sys.exit("%s: espero um bloco <triangles>, há %d" % (rel, len(tris)))
	block = tris[0].group(2)
	inputs = re.findall(r'<input semantic="(\w+)" source="#([^"]+)" offset="(\d+)"', block)
	nin = max(int(o) for _, _, o in inputs) + 1
	vsrc = next(s for sem, s, _ in inputs if sem == "VERTEX")
	pos_src = re.search(r'<vertices id="%s">\s*<input semantic="POSITION" source="#([^"]+)"' % re.escape(vsrc), text).group(1)
	nrm = [(s, int(o)) for sem, s, o in inputs if sem == "NORMAL"]
	voff = next(int(o) for sem, _, o in inputs if sem == "VERTEX")
	pos, _ = floats(text, pos_src + "-array")
	pos = pos.reshape(-1, 3)
	p = np.array(re.search(r"<p>([^<]*)</p>", block).group(1).split(), np.int64).reshape(-1, 3, nin)
	V = pos[p[:, :, voff]]
	P = V @ mw[:3, :3].T + mw[:3, 3]
	front, back = visibility(P)
	k = FACE_SHARE
	flip = (back >= min_px) & (front < k * back)
	both = (back >= np.maximum(min_px, k * front)) & (front >= np.maximum(min_px, k * back))
	only_front = int(((front >= min_px) & (back < min_px)).sum())
	print("@@ %s: %d invertidas, %d com verso novo (de %d; %d vistas só pela frente)"
		% (rel, int(flip.sum()), int(both.sum()), len(p), only_front), flush=True)
	if dry or not (flip.any() or both.any()):
		return
	# normais opostas no fim da lista: índice i -> i + n
	if nrm:
		nsrc, noff = nrm[0]
		narr, nm = floats(text, nsrc + "-array")
		n_cnt = len(narr) // 3
	def reversed_(q):
		q = q[:, ::-1, :].copy()
		if nrm:
			q[:, :, noff] += n_cnt
		return q
	newp = p.copy()
	newp[flip] = reversed_(p[flip])
	newp = np.concatenate([newp, reversed_(p[both])])
	ptxt = " ".join(map(str, newp.reshape(-1)))
	nb = re.sub(r"<p>[^<]*</p>", lambda _: "<p>%s</p>" % ptxt, block)
	head = re.sub(r'count="\d+"', 'count="%d"' % len(newp), text[tris[0].start():tris[0].start(2)], count=1)
	text = text[:tris[0].start()] + head + nb + text[tris[0].end(2):]
	if nrm:
		allnrm = np.concatenate([narr, -narr])
		txt = " ".join("%.6g" % x for x in allnrm)
		arr_id = nsrc + "-array"
		text = re.sub(r'<float_array id="%s" count="\d+">[^<]*</float_array>' % re.escape(arr_id),
			lambda _: '<float_array id="%s" count="%d">%s</float_array>' % (arr_id, len(allnrm), txt), text)
		text = re.sub(r'(<accessor source="#%s" count=")\d+' % re.escape(arr_id),
			lambda mm: mm.group(1) + str(2 * n_cnt), text)
	open(path, "w", encoding="utf-8").write(text)


def main():
	args = sys.argv[1:]
	dry = "--dry" in args
	visibility, min_px = _load_visibility()
	for rel in (a for a in args if not a.startswith("--")):
		fix(rel, dry, visibility, min_px)


main()
