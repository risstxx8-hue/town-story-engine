"""Give a built character a woman-shaped torso (like Roblox's classic "Woman" torso): narrower waist, a little
wider at the hips, a soft rounded chest. The shirt picture keeps its place (the UVs do not change).

    python3 woman_torso.py ../../assets/avatars_classic/<name>/avatar.json

The R6 torso is a bevelled 2 x 2 x 1 box (x: width, y: up, z: depth; the front is -z). It is subdivided so it can
bend, then every point is moved by a smooth function of its position (same position -> same move, so no cracks
along the texture seams). Shoulders keep their full width, so the arms still meet the body.
"""
import json
import sys

import numpy as np
from scipy.interpolate import PchipInterpolator

# width scale by height y (-1 = bottom/hips, +1 = top/shoulders)
WIDTH = PchipInterpolator([-1.0, -0.75, -0.35, -0.05, 0.35, 0.7, 1.0], [0.95, 0.95, 0.84, 0.83, 0.93, 0.99, 1.0])
DEPTH = PchipInterpolator([-1.0, -0.4, 0.0, 0.5, 1.0], [1.0, 0.92, 0.9, 0.98, 0.95])
CHEST = 0.11          # how far the chest curve comes forward (studs, on a 1-stud-deep torso)


def subdivide(V, UV, F, times):
    V, UV, F = list(map(tuple, V)), list(map(tuple, UV)), [tuple(f) for f in F]
    for _ in range(times):
        mid, nf = {}, []

        def m(i, j):
            k = (min(i, j), max(i, j))
            if k not in mid:
                mid[k] = len(V)
                V.append(tuple((np.array(V[i]) + np.array(V[j])) / 2))
                UV.append(tuple((np.array(UV[i]) + np.array(UV[j])) / 2))
            return mid[k]
        for a, b, c in F:
            ab, bc, ca = m(a, b), m(b, c), m(c, a)
            nf += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
        F = nf
    return np.array(V), np.array(UV), np.array(F)


def shape(V):
    x, y, z = V[:, 0], V[:, 1], V[:, 2]
    yc = np.clip(y, -1, 1)
    xo = x * WIDTH(yc)
    zo = z * DEPTH(yc)
    front = np.clip(-z / 0.5, 0, 1)                                   # 1 on the front face, 0 at the back half
    across = np.cos(np.clip(x / 1.0, -1, 1) * np.pi / 2) ** 0.6       # strongest in the middle, 0 at the sides
    zo = zo - CHEST * np.exp(-((yc - 0.42) / 0.3) ** 2) * across * front
    return np.stack([xo, y, zo], 1)


def normals(V, F):
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])     # area-weighted face normals
    N = np.zeros_like(V)
    for k in range(3):
        np.add.at(N, F[:, k], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)


def reshape(path, times=4):
    a = json.load(open(path))
    t = a["parts"]["Torso"]
    if t.get("body") == "woman":
        print("already woman-shaped:", path)
        return
    V, UV, F = subdivide(t["verts"], t["uvs"], t["faces"], times)
    V = shape(V)
    t.update(verts=np.round(V, 5).tolist(), uvs=np.round(UV, 5).tolist(), faces=F.tolist(),
             normals=np.round(normals(V, F), 4).tolist(), body="woman")
    json.dump(a, open(path, "w"))
    print("woman torso: %d points, %d triangles -> %s" % (len(V), len(F), path))


if __name__ == "__main__":
    reshape(sys.argv[1])
