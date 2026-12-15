"""Cenário: converte os modelos de impressão 3D de refs/cenario/ (3MF do
Bambu/Prusa e zips de STL) em peças soltas, uma por item de montagem, para o
Blender (tools/dow/scenery_mesh.py) reduzir, mapear e texturizar.

Saída: refs/cenario_cache/<fonte>/<n>.ply (binário, milímetros, Z para cima)
e refs/cenario_cache/inventory.json com o tamanho e os triângulos de cada peça.

Uso (na pasta do mod):  python3 tools/dow/scenery_import.py [fonte ...]
"""
import json
import os
import re
import sys
import zipfile

import numpy as np

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(MOD, "refs", "cenario")
OUT = os.path.join(MOD, "refs", "cenario_cache")

NS = re.compile(rb'xmlns(:\w+)?="[^"]*"')


def slug(name):
	base = os.path.splitext(name)[0]
	return re.sub(r"[^a-z0-9]+", "_", base.lower()).strip("_")


def parse_mesh(data):
	"""Lê <vertices> e <triangles> de um <mesh> (bytes) com o NumPy, sem montar
	a árvore XML (alguns arquivos passam de 500 MB)."""
	a = data.find(b"<vertices>")
	b = data.find(b"</vertices>", a)
	block = data[a + 10:b]
	for old in (b'<vertex x="', b'" y="', b'" z="', b'"/>', b'" />'):
		block = block.replace(old, b" ")
	verts = np.array(block.split(), dtype=np.float64).reshape(-1, 3)
	c = data.find(b"<triangles>", b)
	d = data.find(b"</triangles>", c)
	block = data[c + 11:d]
	try:
		fast = block
		for old in (b'<triangle v1="', b'" v2="', b'" v3="', b'"/>', b'" />'):
			fast = fast.replace(old, b" ")
		tris = np.array(fast.split(), dtype=np.int64).reshape(-1, 3)
	except ValueError:  # triângulos com atributos extras (pintura, pid)
		tris = np.array(re.findall(rb'v1="(\d+)" v2="(\d+)" v3="(\d+)"', block), dtype=np.int64)
	return verts, tris


def matrix(text):
	if not text:
		return np.eye(4)
	v = [float(x) for x in text.split()]
	m = np.eye(4)
	m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = v[0:3], v[3:6], v[6:9], v[9:12]
	return m


def objects_in(data):
	"""{id: ("mesh", (start, end)) | ("components", [(path, objectid, M)])}"""
	found = {}
	for m in re.finditer(rb'<object ([^>]*)>', data):
		oid = re.search(rb'\bid="(\d+)"', m.group(1)).group(1).decode()
		end = data.find(b"</object>", m.end())
		body_start = m.end()
		if data.find(b"<mesh", body_start, end) >= 0:
			found[oid] = ("mesh", (body_start, end))
		else:
			comps = []
			for c in re.finditer(rb'<component ([^>]*)/>', data[body_start:end]):
				attrs = dict((k.decode().split(":")[-1], v.decode()) for k, v in re.findall(rb'([\w:]+)="([^"]*)"', c.group(1)))
				comps.append((attrs.get("path"), attrs["objectid"], matrix(attrs.get("transform"))))
			found[oid] = ("components", comps)
	return found


class ThreeMF:
	def __init__(self, path):
		self.zip = zipfile.ZipFile(path)
		self.files = {}
		self.root = "3D/3dmodel.model"

	def file(self, name):
		name = (name or self.root).lstrip("/")
		if name not in self.files:
			data = self.zip.read(name)
			self.files[name] = (data, objects_in(data))
		return self.files[name]

	def gather(self, fname, oid, M, out):
		data, objs = self.file(fname)
		kind, val = objs[oid]
		if kind == "mesh":
			v, t = parse_mesh(data[val[0]:val[1]])
			v = v @ M[:3, :3].T + M[:3, 3]
			out.append((v, t))
		else:
			for path, cid, cm in val:
				self.gather(path or fname, cid, M @ cm, out)

	def items(self):
		data, _ = self.file(None)
		for m in re.finditer(rb'<item ([^>]*)/>', data):
			attrs = dict((k.decode().split(":")[-1], v.decode()) for k, v in re.findall(rb'([\w:]+)="([^"]*)"', m.group(1)))
			parts = []
			self.gather(None, attrs["objectid"], matrix(attrs.get("transform")), parts)
			# arquivos grandes: solta o XML lido para não acumular memória
			for k in [k for k in self.files if k != self.root.lstrip("/")]:
				del self.files[k]
			yield merge(parts)


def merge(parts):
	vs, ts, n = [], [], 0
	for v, t in parts:
		vs.append(v)
		ts.append(t + n)
		n += len(v)
	return np.concatenate(vs), np.concatenate(ts)


def read_stl(data):
	if data[:5] == b"solid" and b"facet" in data[:400]:
		nums = re.findall(rb"vertex\s+(\S+)\s+(\S+)\s+(\S+)", data)
		v = np.array(nums, dtype=np.float64)
	else:
		n = int.from_bytes(data[80:84], "little")
		rec = np.frombuffer(data, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), count=n, offset=84)
		v = rec["v"].reshape(-1, 3).astype(np.float64)
	# solda os vértices repetidos
	uniq, inv = np.unique(np.round(v, 4), axis=0, return_inverse=True)
	return uniq, inv.reshape(-1, 3)


def write_ply(path, v, t):
	with open(path, "wb") as f:
		f.write(("ply\nformat binary_little_endian 1.0\nelement vertex %d\nproperty float x\nproperty float y\nproperty float z\n"
			"element face %d\nproperty list uchar int vertex_indices\nend_header\n" % (len(v), len(t))).encode())
		f.write(v.astype("<f4").tobytes())
		faces = np.empty(len(t), dtype=[("n", "u1"), ("i", "<i4", 3)])
		faces["n"] = 3
		faces["i"] = t
		f.write(faces.tobytes())


def main():
	os.makedirs(OUT, exist_ok=True)
	inv_path = os.path.join(OUT, "inventory.json")
	inventory = json.load(open(inv_path)) if os.path.exists(inv_path) else {}
	only = set(sys.argv[1:])
	for name in sorted(os.listdir(SRC)):
		key = slug(name)
		if only and key not in only:
			continue
		path = os.path.join(SRC, name)
		pieces = []
		if name.endswith(".3mf"):
			pieces = ThreeMF(path).items()
		elif name.endswith(".zip"):
			z = zipfile.ZipFile(path)
			pieces = ((slug(n),) + read_stl(z.read(n)) for n in sorted(z.namelist()) if n.lower().endswith(".stl"))
		else:
			continue
		folder = os.path.join(OUT, key)
		os.makedirs(folder, exist_ok=True)
		entry = []
		for i, p in enumerate(pieces):
			label, (v, t) = (p[0], p[1:]) if len(p) == 3 else ("%02d" % i, p)
			write_ply(os.path.join(folder, label + ".ply"), v, t)
			lo, hi = v.min(0), v.max(0)
			entry.append({"piece": label, "tris": int(len(t)), "min": lo.round(2).tolist(), "max": hi.round(2).tolist()})
			print("%-40s %-28s %9d tris  %s mm" % (key, label, len(t), (hi - lo).round(1).tolist()), flush=True)
		inventory[key] = {"source": name, "pieces": entry}
		json.dump(inventory, open(inv_path, "w"), indent=1)


if __name__ == "__main__":
	main()
