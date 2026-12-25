"""TIM2 pictures inside UNITARY.DAT.
  python -X utf8 tools/tim2.py      -> work/pics/HASH.png (unique pictures) + work/pics.tsv
pics.tsv: hash, width, height, picture type (4 = 4-bit, 5 = 8-bit, 3 = 32-bit), copies, entries, first offset."""
import hashlib, os, struct, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from game import ORIGINAL, ROOT
BASE = 1688112 * 2048          # UNITARY.DAT on the disc
OUT = os.path.join(ROOT, "work", "pics")

def csm1(p):
    """PS2 256-colour palettes are stored with rows 1 and 2 of every 4 swapped."""
    return p.reshape(-1, 4, 8, p.shape[1])[:, [0, 2, 1, 3]].reshape(-1, p.shape[1]) if len(p) == 256 else p

def parse(d, p):
    q = p + (16 if d[p + 5] == 0 else 128)
    tot, cs, ims, hs, cc, pf, mm, ct, it, w, h = struct.unpack_from("<IIIHHBBBBHH", d, q)
    return q, tot, cs, ims, hs, cc, ct, it, w, h

def decode(d, p):
    q, tot, cs, ims, hs, cc, ct, it, w, h = parse(d, p)
    b = np.frombuffer(d, np.uint8, count=ims, offset=q + hs)
    if it == 3: a = b[:w * h * 4].reshape(h, w, 4).copy()
    elif it == 2: a = np.dstack([b[:w * h * 3].reshape(h, w, 3), np.full((h, w), 128, np.uint8)])
    elif it in (4, 5):
        if it == 4:
            b = np.stack([b & 15, b >> 4], 1).reshape(-1)
        n = 4 if ct & 0x3F == 3 else 3 if ct & 0x3F == 2 else 2
        c = np.frombuffer(d, np.uint8, count=cc * n, offset=q + hs + ims).reshape(-1, n)[:256 if it == 5 else 16]
        if n == 2:
            v = c.copy().view("<u2")[:, 0]
            c = np.stack([(v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3, np.full(len(v), 128)], 1).astype(np.uint8)
        elif n == 3: c = np.hstack([c, np.full((len(c), 1), 128, np.uint8)])
        if not ct & 0x80: c = csm1(c)
        if len(c) < 256: c = np.vstack([c, np.zeros((256 - len(c), 4), np.uint8)])
        a = c[b[:w * h].reshape(h, w)].copy()
    else: raise ValueError(it)
    a[..., 3] = np.minimum(a[..., 3].astype(int) * 2, 255)
    return Image.fromarray(a, "RGBA")

def work(job):
    out = []
    with open(ORIGINAL, "rb") as f:
        for i, o in job:
            f.seek(BASE + o); d = f.read(256)
            q, tot, *_ = parse(d, 0)
            f.seek(BASE + o); d = f.read(q + tot)
            h = hashlib.sha1(d[q:]).hexdigest()[:12]
            out.append((h, i, o))
            path = os.path.join(OUT, h + ".png")
            if not os.path.exists(path):
                try: decode(d, 0).save(path, compress_level=1)
                except Exception as e: out[-1] = (h, i, o, repr(e))
    return out

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    R = [l.split("\t") for l in open(os.path.join(ROOT, "work", "tim2.tsv"))]
    J = [(int(r[0]), int(r[1])) for r in R]; size = {int(r[1]): (r[3], r[4], r[5]) for r in R}
    T, bad = {}, []
    with ProcessPoolExecutor(6) as ex:
        for r in ex.map(work, [J[k:k + 400] for k in range(0, len(J), 400)]):
            for x in r:
                T.setdefault(x[0], []).append(x[1:3])
                if len(x) > 3: bad.append(x)
    with open(os.path.join(ROOT, "work", "pics.tsv"), "w") as f:
        for h, l in T.items():
            f.write("\t".join([h, *size[l[0][1]], str(len(l)), ",".join(map(str, sorted({a for a, _ in l}))), hex(l[0][1])]) + "\n")
    print(len(T), "unique pictures;", len(bad), "could not be read", bad[:3])
