"""Tamanho (largura, profundidade, altura) de um actor a partir da malha principal (.dae)."""
import os, re
MOD = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # warhr/tools/fps -> warhr

def actor_mesh(actor):
    s = open(os.path.join(MOD, "art/actors", actor), encoding="utf-8").read()
    m = re.search(r"<mesh>([^<]+)</mesh>", s)
    if m:
        return m.group(1).strip()
    f = re.search(r'<variant[^>]*file="([^"]+)"', s)
    return None

def mesh_box(mesh):
    s = open(os.path.join(MOD, "art/meshes", mesh), encoding="utf-8", errors="ignore").read()
    up = re.search(r"<up_axis>(\w+)</up_axis>", s)
    up = up.group(1) if up else "Y_UP"
    lo = [1e9] * 3; hi = [-1e9] * 3
    for m in re.finditer(r'<float_array[^>]*id="[^"]*position[^"]*"[^>]*>([^<]*)</float_array>', s, re.I):
        v = list(map(float, m.group(1).split()))
        for i in range(0, len(v) - 2, 3):
            for k in range(3):
                lo[k] = min(lo[k], v[i + k]); hi[k] = max(hi[k], v[i + k])
    size = [hi[k] - lo[k] for k in range(3)]
    # 0 A.D.: X largura, Z profundidade, Y altura
    if up == "Z_UP":
        return size[0], size[1], size[2]
    return size[0], size[2], size[1]

def actor_box(actor):
    m = actor_mesh(actor)
    return mesh_box(m) if m else None

if __name__ == "__main__":
    import sys
    for a in sys.argv[1:]:
        print(a, actor_mesh(a), ["%.1f" % x for x in actor_box(a)])
