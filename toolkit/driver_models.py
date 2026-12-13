"""driver_models.py - the driver of Forza Horizon 1 (media/cars/Driver.zip): list, export to OBJ, replace with your own model.

The driver is one archive shared by every car. Its skinned meshes are `.skinbin` files (big endian):
  40 bytes   ten words: 1, 1, 1, 1, 1, INDEX_COUNT, 1, 1, VERTEX_COUNT, 1
  VERTEX_COUNT x 36 bytes: position (3 floats), normal (3 floats), UV (two UNORM16), bone indices (2 bytes), bone weights (2 bytes), the word 1
  4 bytes    0 and INDEX_COUNT (two u16), then INDEX_COUNT u16 indices of a triangle list
  8 bytes    VERTEX_COUNT and INDEX_COUNT again
A replacement OBJ has no bone data, so each new vertex takes the bone indices and weights of the nearest vertex of the file it replaces.
Replacing a file keeps the skeleton, so the model must be built around the original pose and size.
"""
from __future__ import annotations

import struct
from pathlib import Path

import numpy as np

DRIVER_ZIP = "media/cars/Driver.zip"
# The two drivers a player sees. The texture of Driver01 is a T-shirt and a bare head; the texture of Driver02 is a leather jacket and a white
# helmet (the one the multiplayer driver wears). Each also has small pose variants: one model can replace them all, every file keeps its own skinning.
DRIVERS = [
    {"key": "driver1", "label": "Driver 1: T-shirt, bare head", "primary": "Driver01.skinbin",
     "members": ["Driver01.skinbin", "Driver01_left.skinbin", "Driver01-WorkingCorrectSeatbelt.skinbin"]},
    {"key": "driver2", "label": "Driver 2: leather jacket and helmet (multiplayer)", "primary": "Driver02.skinbin",
     "members": ["Driver02.skinbin", "Driver02_left.skinbin", "Driver02_New.skinbin"]},
]
MAX_VERTICES = 65535
_HEAD = 40
_VERT = 36


class SkinbinError(ValueError):
    pass


def parse(data: bytes) -> dict:
    """{'pos','nrm','uv','bones','weights','index'} as numpy arrays; raises SkinbinError when the size does not fit the layout."""
    if len(data) < _HEAD + 12:
        raise SkinbinError("too short for a .skinbin")
    w = struct.unpack_from(">10I", data, 0)
    ic, vc = w[5], w[8]
    if _HEAD + _VERT * vc + 2 * (ic + 2) + 8 != len(data):
        raise SkinbinError("size does not match the .skinbin layout")
    raw = np.frombuffer(data, dtype=np.uint8, count=_VERT * vc, offset=_HEAD).reshape(vc, _VERT)
    f = raw[:, :24].copy().view(">f4").reshape(vc, 6).astype(np.float32)
    uv = raw[:, 24:28].copy().view(">u2").reshape(vc, 2).astype(np.float32) / 65535.0
    bones, weights = raw[:, 28:30].copy(), raw[:, 30:32].copy()
    start, cnt = struct.unpack_from(">2H", data, _HEAD + _VERT * vc)
    if cnt != ic:
        raise SkinbinError("index header does not match")
    index = np.frombuffer(data, dtype=">u2", count=ic, offset=_HEAD + _VERT * vc + 4).astype(np.uint32)
    if ic and int(index.max()) >= vc:
        raise SkinbinError("index out of range")
    return {"pos": f[:, :3], "nrm": f[:, 3:], "uv": uv, "bones": bones, "weights": weights, "index": index}


def build(m: dict) -> bytes:
    pos, nrm, uv, bones, weights, index = (m[k] for k in ("pos", "nrm", "uv", "bones", "weights", "index"))
    vc, ic = len(pos), len(index)
    if vc > MAX_VERTICES:
        raise SkinbinError(f"{vc} vertices; the game's 16-bit indices allow {MAX_VERTICES}")
    if ic % 3:
        raise SkinbinError("the index count is not a multiple of 3")
    out = bytearray(struct.pack(">10I", 1, 1, 1, 1, 1, ic, 1, 1, vc, 1))
    rec = np.zeros((vc, _VERT), dtype=np.uint8)
    rec[:, :12] = np.ascontiguousarray(pos.astype(">f4")).view(np.uint8).reshape(vc, 12)
    rec[:, 12:24] = np.ascontiguousarray(nrm.astype(">f4")).view(np.uint8).reshape(vc, 12)
    q = np.clip(np.rint(uv * 65535.0), 0, 65535).astype(">u2")
    rec[:, 24:28] = np.ascontiguousarray(q).view(np.uint8).reshape(vc, 4)
    rec[:, 28:30] = bones
    rec[:, 30:32] = weights
    rec[:, 32:36] = np.frombuffer(struct.pack(">I", 1), dtype=np.uint8)
    out += rec.tobytes()
    out += struct.pack(">2H", 0, ic) + np.ascontiguousarray(index.astype(">u2")).tobytes() + struct.pack(">2I", vc, ic)
    return bytes(out)


def to_obj(m: dict, name: str = "") -> str:
    pos, nrm, uv, idx = m["pos"], m["nrm"], m["uv"], m["index"]
    lines = [f"# {name}: {len(pos)} vertices, {len(idx) // 3} triangles (Forza Horizon 1 driver, game art: keep it local)"]
    lines += [f"v {p[0]:.6f} {p[1]:.6f} {p[2]:.6f}" for p in pos]
    lines += [f"vt {u[0]:.6f} {1 - u[1]:.6f}" for u in uv]
    lines += [f"vn {n[0]:.5f} {n[1]:.5f} {n[2]:.5f}" for n in nrm]
    for t in range(0, len(idx) - 2, 3):
        a, b, c = (int(idx[t + k]) + 1 for k in range(3))
        lines.append(f"f {a}/{a}/{a} {b}/{b}/{b} {c}/{c}/{c}")
    return "\n".join(lines) + "\n"


def parse_obj(text: str) -> dict:
    """A triangulated or polygon OBJ -> one vertex per distinct (position, uv, normal) corner. Quads and larger faces are fanned into triangles."""
    v, vt, vn = [], [], []
    corners: dict[tuple, int] = {}
    pos, uvs, nrm, tris = [], [], [], []

    def corner(token: str) -> int:
        parts = token.split("/")
        def ref(i, n):
            if i >= len(parts) or not parts[i]:
                return None
            k = int(parts[i])
            return k - 1 if k > 0 else n + k
        key = (ref(0, len(v)), ref(1, len(vt)), ref(2, len(vn)))
        got = corners.get(key)
        if got is None:
            if key[0] is None or not 0 <= key[0] < len(v):
                raise SkinbinError("a face uses a vertex that does not exist")
            got = corners[key] = len(pos)
            pos.append(v[key[0]])
            uvs.append(vt[key[1]] if key[1] is not None and 0 <= key[1] < len(vt) else (0.0, 0.0))
            nrm.append(vn[key[2]] if key[2] is not None and 0 <= key[2] < len(vn) else None)
        return got

    for line in text.splitlines():
        t = line.split()
        if not t:
            continue
        if t[0] == "v" and len(t) >= 4:
            v.append((float(t[1]), float(t[2]), float(t[3])))
        elif t[0] == "vt" and len(t) >= 3:
            vt.append((float(t[1]), 1.0 - float(t[2])))
        elif t[0] == "vn" and len(t) >= 4:
            vn.append((float(t[1]), float(t[2]), float(t[3])))
        elif t[0] == "f" and len(t) >= 4:
            ids = [corner(x) for x in t[1:]]
            for k in range(1, len(ids) - 1):
                tris += [ids[0], ids[k], ids[k + 1]]
    if not tris:
        raise SkinbinError("the OBJ has no faces")
    pos = np.array(pos, dtype=np.float32)
    index = np.array(tris, dtype=np.uint32)
    if any(n is None for n in nrm):
        normals = _vertex_normals(pos, index)
        nrm = np.array([n if n is not None else normals[i] for i, n in enumerate(nrm)], dtype=np.float32)
    else:
        nrm = np.array(nrm, dtype=np.float32)
    return {"pos": pos, "nrm": nrm, "uv": np.array(uvs, dtype=np.float32), "index": index}


def _vertex_normals(pos: np.ndarray, index: np.ndarray) -> np.ndarray:
    acc = np.zeros_like(pos)
    tri = index.reshape(-1, 3)
    face = np.cross(pos[tri[:, 1]] - pos[tri[:, 0]], pos[tri[:, 2]] - pos[tri[:, 0]])
    for k in range(3):
        np.add.at(acc, tri[:, k], face)
    length = np.linalg.norm(acc, axis=1, keepdims=True)
    length[length == 0] = 1
    return (acc / length).astype(np.float32)


def skin_from(template: dict, new: dict) -> dict:
    """The new model with bone indices and weights copied from the nearest vertex of the template (the model it replaces)."""
    src = template["pos"]
    out_b = np.zeros((len(new["pos"]), 2), dtype=np.uint8)
    out_w = np.zeros((len(new["pos"]), 2), dtype=np.uint8)
    for start in range(0, len(new["pos"]), 512):
        chunk = new["pos"][start:start + 512]
        d = ((chunk[:, None, :] - src[None, :, :]) ** 2).sum(axis=2)
        nearest = d.argmin(axis=1)
        out_b[start:start + 512] = template["bones"][nearest]
        out_w[start:start + 512] = template["weights"][nearest]
    return dict(new, bones=out_b, weights=out_w)


def replace(template_bytes: bytes, obj_text: str) -> bytes:
    """A new .skinbin made from an OBJ, skinned like `template_bytes`."""
    tpl = parse(template_bytes)
    return build(skin_from(tpl, parse_obj(obj_text)))


def skinbin_names(zf) -> list[str]:
    return sorted(n for n in zf.namelist() if n.lower().endswith(".skinbin"))


def describe(data: bytes) -> dict:
    m = parse(data)
    return {"vertices": int(len(m["pos"])), "triangles": int(len(m["index"]) // 3),
            "size": [round(float(x), 3) for x in (m["pos"].max(axis=0) - m["pos"].min(axis=0))]}


def safe_member(zf, name: str) -> str:
    """The archive's own spelling of `name`, only for a .skinbin the archive really has (no paths from the client)."""
    for n in skinbin_names(zf):
        if n.lower() == str(name).lower():
            return n
    raise KeyError(f"{name} is not a .skinbin of the driver archive")


def any_member(zf, name: str, suffixes: tuple[str, ...]) -> str:
    """The archive's own spelling of `name`, only for a member of the driver archive with one of `suffixes` (no paths from the client)."""
    low = str(name).lower()
    for n in zf.namelist():
        if n.lower() == low and n.lower().endswith(suffixes):
            return n
    raise KeyError(f"{name} is not a {'/'.join(suffixes)} file of the driver archive")
