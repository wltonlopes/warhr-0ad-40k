# Separa a folha de armas em grupos (peças soltas próximas viram uma arma),
# grava clusters.json (caixas) e um render de cada grupo.
import bpy, bmesh, sys, os, glob, json, mathutils, math, mathutils.kdtree
args = sys.argv[sys.argv.index("--")+1:]
src_dir, out = args
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=glob.glob(src_dir + "/*.obj")[0])
o = [x for x in bpy.context.scene.objects if x.type == 'MESH'][0]
me = o.data
bm = bmesh.new(); bm.from_mesh(me)
bm.verts.ensure_lookup_table()
# ilhas
seen = set(); islands = []
for v in bm.verts:
    if v.index in seen: continue
    stack = [v]; isl = []
    seen.add(v.index)
    while stack:
        a = stack.pop(); isl.append(a.index)
        for e in a.link_edges:
            b = e.other_vert(a)
            if b.index not in seen:
                seen.add(b.index); stack.append(b)
    islands.append(isl)
MW = o.matrix_world
WC = [MW @ v.co for v in bm.verts]
def box(isl):
    xs = [WC[i].x for i in isl]; zs = [WC[i].z for i in isl]
    return [min(xs), min(zs), max(xs), max(zs)]
boxes = [box(i) for i in islands]
BIG = float(os.environ.get("SPLIT_BIG", "0.3"))  # peças maiores que isso ficam de fora (moldura)
big = [k for k, b in enumerate(boxes) if b[2] - b[0] > BIG or b[3] - b[1] > BIG]
print("@@ peças grandes (fora):", [(k, len(islands[k]), [round(v, 3) for v in boxes[k]]) for k in big])
islands = [isl for k, isl in enumerate(islands) if k not in big]
boxes = [b for k, b in enumerate(boxes) if k not in big]
R = float(os.environ.get("SPLIT_R", "0.003"))
label = {}
for k, isl in enumerate(islands):
    for i in isl:
        label[i] = k
kd = mathutils.kdtree.KDTree(len(WC))
for i, c in enumerate(WC):
    kd.insert(c, i)
kd.balance()
parent = list(range(len(islands)))
def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a
for k, isl in enumerate(islands):
    for i in isl:
        for (_, j, _) in kd.find_range(WC[i], R):
            if j in label and label[j] != k:
                parent[find(label[j])] = find(k)
comp = {}
for k in range(len(islands)):
    comp.setdefault(find(k), []).append(k)
items = []
for g in comp.values():
    b = [min(boxes[k][0] for k in g), min(boxes[k][1] for k in g), max(boxes[k][2] for k in g), max(boxes[k][3] for k in g)]
    items.append((b, g))
# Fragmentos pequenos vão para a arma grande cuja caixa os contém (a menor
# delas), ou para a mais próxima.
MIN_W = float(os.environ.get("SPLIT_MIN", "0.045"))
major = [it for it in items if max(it[0][2] - it[0][0], it[0][3] - it[0][1]) >= MIN_W]
minor = [it for it in items if max(it[0][2] - it[0][0], it[0][3] - it[0][1]) < MIN_W]
print("@@ grandes", len(major), "fragmentos", len(minor))
for b, g in minor:
    cx, cz = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    inside = [m for m in major if m[0][0] - 0.004 <= cx <= m[0][2] + 0.004 and m[0][1] - 0.004 <= cz <= m[0][3] + 0.004]
    if inside:
        m = min(inside, key=lambda m: (m[0][2] - m[0][0]) * (m[0][3] - m[0][1]))
    else:
        m = min(major, key=lambda m: ((m[0][0] + m[0][2]) / 2 - cx) ** 2 + ((m[0][1] + m[0][3]) / 2 - cz) ** 2)
    m[1].extend(g)
    m[0][:] = [min(m[0][0], b[0]), min(m[0][1], b[1]), max(m[0][2], b[2]), max(m[0][3], b[3])]
items = major
# ordem de leitura: fileira pelo centro (passo de 0,1), depois x
items.sort(key=lambda t: (-round((t[0][1] + t[0][3]) / 2 / 0.1), t[0][0]))
info = []
for n, (b, g) in enumerate(items):
    verts = sorted(set(i for k in g for i in islands[k]))
    info.append({"id": n, "box": b, "nverts": len(verts), "islands": len(g), "verts": verts})
json.dump(info, open(os.path.join(out, "clusters.json"), "w"), indent=1)
print("@@", len(islands), "ilhas ->", len(items), "armas")
# render de cada uma: câmera ortográfica de frente (-Y) enquadrando a caixa
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'TEXTURE'
sc.render.resolution_x = 360; sc.render.resolution_y = 200
sc.world = bpy.data.worlds.new("w"); sc.world.color = (0.25, 0.25, 0.25)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.rotation_euler = (math.radians(90), 0, 0)
for it in info:
    b = it["box"]
    cx, cz = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    cam.location = (cx, -5, cz)
    cam.data.ortho_scale = max(b[2] - b[0], (b[3] - b[1]) * 1.8) * 1.1
    sc.render.filepath = os.path.join(out, "w%02d.png" % it["id"])
    bpy.ops.render.render(write_still=True)
