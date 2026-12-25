"""Staff roll (file 13A3): 34 pages that scroll as one 640 x 15000 picture. script/en/roll.txt has one line per line of the original, columns split by |.
Each text starts where the Japanese did. python tools/roll.py = preview in work/roll_en"""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, 'tools'))
import pics, ptns, script
FILE = 0x13A3; SIZE = 21; RIGHT = 618
def rows(on):
    e = np.flatnonzero(np.diff(np.r_[0, on.any(1), 0])); out = []
    for y0, y1 in zip(e[::2], e[1::2]):
        x = np.flatnonzero(on[y0:y1].any(0)); g = np.flatnonzero(np.diff(x) > 34); out.append((int(y0), int(y1), [int(x[0])] + [int(x[i + 1]) for i in g], int(x[-1])))
    return out
def text(t, w, S=4):
    for z in range(SIZE, 14, -1):  # smaller letters rather than narrow ones
        f = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', z * S); m = Image.new('L', (int(f.getlength(t)) + 8, 30 * S), 0); ImageDraw.Draw(m).text((4, 24 * S), t, 255, font=f, anchor='ls'); n = m.width / S
        if w / n > .86: return np.asarray(m.resize((int(min(n, w)), 30), Image.LANCZOS))
    raise ValueError((t, w, n))
def build(d):
    M = [m[0] for m in script.members(d)]; X = []
    for b in M:
        s = ptns.slots(d, b)[0]; x = bytearray(ptns.dec0(d, s[1])); w, h = struct.unpack_from('<HH', x, 10); P = ptns.pal(d, b)[0][:16].astype(int); lum = P[:, :3].mean(1) * P[:, 3] / 255; X.append((b, s, x, ptns.pixels(bytes(x), (0, 4, w, h)), lum))
    old = np.concatenate([l[p] for *_, p, l in X]); new = np.zeros(old.shape); T = open(os.path.join(R, 'script', 'en', 'roll.txt'), encoding='utf-8').read().split('\n')[:-1]; Q = rows(old > 60); assert len(T) == len(Q)
    for t, (y0, y1, xs, end) in zip(T, Q):
        c = t.split('|'); mid = y0 > 14100
        if len(c) > len(xs): xs = xs + [462 if y0 > 9000 else 438]
        assert len(c) == len(xs), (t, xs)
        xs = [min((82, 437, 51, 297, 461, 417, 306, 378, 363, 327, 390), key=lambda q: abs(q - x)) if min(abs(q - x) for q in (82, 437, 51, 297, 461, 417, 306, 378, 363, 327, 390)) < 13 else x for x in xs]
        for k, (q, x) in enumerate(zip(c, xs)):
            lim = xs[k + 1] - 12 if k + 1 < len(xs) else RIGHT; m = text(q, 420 if mid else lim - x)
            if mid: x = (640 - m.shape[1]) // 2
            y = y0 - 4; z = new[y:y + 30, x:x + m.shape[1]]; np.maximum(z, m[:z.shape[0]], out=z)
    out = {}; y = 0
    for b, s, x, p, lum in X:
        h = p.shape[0]; v = new[y:y + h] * lum.max() / 255; y += h; i = np.abs(v[..., None] - lum).argmin(2).astype(np.uint8); q = i.reshape(-1, 2); body = (q[:, 0] | q[:, 1] << 4).astype(np.uint8).tobytes(); x[16:16 + len(body)] = body; out[b] = pics.put(d, b, s, bytes(x))
    return out, new
if __name__ == '__main__':
    d = open(os.path.join(R, 'work', 'raw', '%04x.bin' % FILE), 'rb').read(); o, n = build(d); print('bytes', sum(len(p) for p, _ in o.values()), 'was', sum(z for _, z in o.values()), 'larger pages', [hex(b) for b, (p, z) in o.items() if len(p) > z + 15])
    a = [ptns.picture(p, 0, ptns.slots(p, 0)[0])[0] for p, _ in o.values()]; os.makedirs(os.path.join(R, 'work', 'roll_en'), exist_ok=True)
    for k in range(0, 34, 12):
        W = Image.new('RGB', (4 * 650, 3 * 458), (60, 0, 0))
        for j, i in enumerate(a[k:k + 12]): g = Image.new('RGBA', i.size, (0, 0, 0, 255)); g.alpha_composite(i); W.paste(g.convert('RGB'), (j % 4 * 650, j // 4 * 458))
        W.save(os.path.join(R, 'work', 'roll_en', '%d.png' % (k // 12)))
