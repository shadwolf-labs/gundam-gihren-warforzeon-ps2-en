"""English pictures. python tools/pics.py [FILE ...] draws previews in work/pic_en; build() gives {file: new raw data}.
Menu sheets are brightness maps (0-15): a cell (= pattern) is cleared and its English drawn in the same place."""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, 'tools'))
import ptns
RAW = lambda n: open(os.path.join(R, 'work', 'raw', '%04x.bin' % n), 'rb').read()
F = lambda n, s: ImageFont.truetype('C:/Windows/Fonts/%s.ttf' % n, s)
def cells(d, b):
    """{pattern: (place in d, [u, v, w, h, dx, dy] in 1/16 pixel)}"""
    g = d[b + 10]; p = b + 8 + ((3 + g + (sum(d[b + 11:b + 11 + g]) if d[b + 8] else 0) + 3) & ~3); t = p + 12
    return {i: (t + struct.unpack_from('<H', d, t + 2 * i)[0] + 2, list(struct.unpack_from('<4H2h', d, t + struct.unpack_from('<H', d, t + 2 * i)[0] + 2))) for i in range(d[b + 9])}
def words(text, font, h, w, least=0.5):
    """text as a mask, letters at height h (pixels of a capital), squeezed to width w"""
    S = 6; f = F(font, 100); c = f.getbbox('H'); f = F(font, max(8, round(100 * h * S / (c[3] - c[1])))); L = []
    for t in text.split('\n'):
        a = f.getbbox(t); c = f.getbbox('Hg'); im = Image.new('L', (a[2] - a[0] + 4 * S, c[3] - c[1] + 2 * S), 0); ImageDraw.Draw(im).text((2 * S - a[0], S - c[1]), t, 255, font=f)
        tw = im.width / S
        if tw > w: assert w / tw >= least, (text, 'squeezed to %.2f' % (w / tw)); tw = w
        L.append(im.resize((max(1, int(tw)), max(1, round(im.height / S))), Image.LANCZOS))
    return L
def place(W, H, L, gap=2, align='c', x0=1, y=None):
    m = Image.new('L', (W, H), 0); th = sum(i.height for i in L) + gap * (len(L) - 1); y = (H - th) // 2 if y is None else y
    for i in L: m.paste(i, ((W - i.width) // 2 if align == 'c' else x0, y)); y += i.height + gap
    return m
def ramp(m): return np.clip(np.round(np.asarray(m).astype(float) / 17), 0, 15).astype(np.uint8)
def grow(m, r): return m.filter(ImageFilter.MaxFilter(2 * r + 1))
def draw(W, H, text, style, font, cap, opt):
    """one cell as 0-15"""
    if style == 'bold': L = words(text.replace('\u25b3', '   '), font, cap, W - 1, .45); m = place(W, H, L, 1, opt.get('a', 'c'), opt.get('x', 0), opt.get('y')); return ramp(m)
    if style == 'edge':  # white with a grey border, as the gallery headings
        m = place(W, H, words(text, font, cap, W - 8), 2); e = grow(m, 2).filter(ImageFilter.GaussianBlur(.6)); return ramp(np.maximum(np.asarray(m).astype(int), np.asarray(e).astype(int) * 9 // 17).clip(0, 255))
    if style == 'hollow':  # only a glow around the letters, as the big menu characters
        m = place(W, H, words(text, font, cap, W - 16), 2, y=opt.get('y')); g = np.asarray(grow(m, 1).filter(ImageFilter.GaussianBlur(3))).astype(int) * 2; g = np.maximum(g, np.asarray(grow(m, 1))); return ramp((g.clip(0, 255) * (1 - np.asarray(m) / 255.)))
def sheet(d, b, jobs, move={}, special=None):
    """jobs {cell: (text, style, font, cap height, options)}; move {cell: new [u, v, w, h, dx, dy] in pixels}. New raw PTNS data."""
    s = ptns.slots(d, b)[0]; x = bytearray(ptns.dec0(d, s[1]) if s[2] else d[s[1]:b + struct.unpack_from('<I', d, b + 4)[0]]); bits, w, h = struct.unpack_from('<HHH', x, 8); px = ptns.pixels(bytes(x), (0, bits, w, h)).copy(); C = cells(d, b); d = bytearray(d); old = px.copy()
    for i in jobs: u, v, cw, ch = [k // 16 for k in C[i][1][:4]]; px[v:v + ch, u:u + cw] = 0
    for i in move: struct.pack_into('<4H2h', d, C[i][0], *[k * 16 for k in move[i]])
    C = cells(d, b)
    for i, (t, st, fo, cap, opt) in jobs.items():
        u, v, cw, ch = [k // 16 for k in C[i][1][:4]]; px[v:v + ch, u:u + cw] = draw(cw, ch, t, st, fo, cap, opt)
    if special: special(px, old, C)
    for i, (t, *_) in jobs.items():
        if t[0] == '\u25b3': u, v, cw, ch = [k // 16 for k in C[i][1][:4]]; px[v:v + ch, u:u + 15] = old[v:v + ch, u:u + 15]
    if bits == 4: q = px.reshape(-1, 2); body = (q[:, 0] | q[:, 1] << 4).astype(np.uint8).tobytes()
    else: body = px.astype(np.uint8).tobytes()
    x[16:16 + len(body)] = body; return put(bytes(d), b, s, bytes(x))
def put(d, b, s, x):
    """picture x (TX...) into slot s of the PTNS at b (which must be the last picture of that PTNS)"""
    size = struct.unpack_from('<I', d, b + 4)[0]; y = ptns.enc0(x) if s[2] else x; assert all(q[1] <= s[1] for q in ptns.slots(d, b))
    y += bytes(-len(y) % 16); n = s[1] - b + len(y); p = d[b:b + 4] + struct.pack('<I', n) + d[b + 8:s[1]] + y; return p, size
SHORT = 'arialbd'
def B(t, cap=13, font=SHORT, **o): return (t, 'bold', font, cap, o)
MENU = ['Info', 'Ops', 'Dev.', 'Prod.', 'Policy', 'Military', 'System']  # 情報 作戦 開発 生産 政策 軍事 機能
KEYS = [B('SELECT: Guide', 10, 'arial', a='l'), B('\u25b3: Military Map', 10, 'arial', a='l'), B('START: End Phase', 10, 'arial', a='l')]
def j0005(): D = RAW(5); J = {i: B(t) for i, t in enumerate(MENU)}; J.update({8: KEYS[0], 9: KEYS[1], 10: KEYS[2], 27: B('RES', 8)}); return sheet(D, 0, J)
def j0008(b): D = RAW(8); J = {7 + i: B(t, 14) for i, t in enumerate(MENU)}; J.update({38: KEYS[0], 39: KEYS[1], 40: KEYS[2], 26: B('RES', 8)}); return sheet(D, b, J)
def j0009():
    J = {21: B('Rank', 8), 38: B('Vehicle'), 39: B('Aircraft'), 40: B('Space'), 41: B('Ships'), 42: B('End', 14), 47: B('RES', 8)}
    J.update({c: B(MENU[k], 14) for c, k in {59: 0, 60: 5, 61: 3, 62: 2, 63: 4, 64: 1, 65: 6}.items()}); return sheet(RAW(9), 0, J)
def j000a():
    T = 'Move Wait Capture Load Sortie Attack Cancel Search Form. Transfer Merge Arms Special Stats Counter Defend OK Disperse Screen Separate Combine Transform Eject Mega_M Spread_M Bits Wire_M A-L P-L Nuke_Baz Resupply Evacuate'.split()
    assert len(T) == 32; J = {29 + i: B(t.replace('_', ' ')) for i, t in enumerate(T)}; J[21] = B('Rank', 8); return sheet(RAW(10), 0, J)
def j0210():
    def logo(px, old, C):
        W, H = 569, 146; big = Image.new('L', (W, H), 0)
        for t, y, h in (("MOBILE SUIT GUNDAM  GIHREN'S AMBITION", 2, 14), ('WAR FOR ZEON', 33, 45), ('INDEPENDENCE', 93, 45)):
            i = words(t, 'timesbd', h, 560 if h > 20 else 470)[0]; big.paste(i, ((W - i.width) // 2, y), i)
        px[0:H, 0:W] = ramp(big); g = Image.new('L', (581, 157), 0); g.paste(big, (0, 1)); g = np.asarray(grow(g, 1).filter(ImageFilter.GaussianBlur(3.2))).astype(float) * 1.25; px[146:303, 0:581] = ramp(g.clip(0, 255))
        u, v = 286, 320; px[v:v + 30, u:u + 470] = 0; px[v + 15:v + 30, u:u + 470] = old[320:335, 286:756]; t = words('Translation by shadwolf-labs', 'arial', 9, 300)[0]; t = t.crop((0, 0, t.width, min(15, t.height))); px[v:v + t.height, u + (470 - t.width) // 2:u + (470 - t.width) // 2 + t.width] = ramp(t)
    G = lambda t, c=20: (t, 'edge', 'georgiab', c, {}); H = lambda t, y: (t, 'hollow', 'georgiab', 38, {'y': y})
    J = {9: H('START', 28), 10: H('LOAD', 28), 11: H('RESUME', 34), 12: H('VIEW', 34), 18: G('Prologue'), 19: G('Zeon Campaign'), 20: G('Federation Campaign'), 21: G('Original Campaign'), 22: G('Mecha Guide'), 23: G('Character Guide'), 24: G('Movie Gallery')}
    return sheet(RAW(0x210), 0, J, {8: [286, 320, 470, 30, 0, -15], 9: [286, 350, 239, 107, 0, 0], 10: [525, 350, 226, 103, 0, 0]}, logo)
def j059(n, t): return lambda: sheet(RAW(n), 0, {0: (t, 'bold', 'georgiab', 22, {})})
def j140f(): return sheet(RAW(0x140F), 0, {0: ('Earth Federation Forces', 'bold', 'georgiab', 18, {'a': 'l', 'x': 2}), 1: ('Principality of Zeon', 'bold', 'georgiab', 18, {'a': 'l', 'x': 2})})
def color(n, lines):
    """whole-screen heading: cream letters with a dark red border in the picture's own colours. lines [(text, cap height, y centre, border)]"""
    d = RAW(n); s = ptns.slots(d, 0)[0]; x = bytearray(ptns.dec0(d, s[1])); w, h = struct.unpack_from('<HH', x, 10); P = ptns.pal(d, 0)[0].astype(int); old = ptns.pixels(bytes(x), (0, 8, w, h)); used = np.unique(old); rgb = np.zeros((h, w, 3)); al = np.zeros((h, w))
    for t, cap, y, bord in lines:
        m = place(w, h, words(t, 'timesbd' if t[:3] == 'U.C' else 'georgiab', cap, 550), y=y - round(cap * .75)); a = np.asarray(m) / 255.
        if bord: e = np.asarray(grow(m, 2).filter(ImageFilter.GaussianBlur(.7))) / 255.; rgb = rgb * (1 - e[..., None]) + np.array([170, 28, 0]) * e[..., None]; al = np.maximum(al, e)
        rgb = rgb * (1 - a[..., None]) + np.array([212, 212, 212]) * a[..., None]; al = np.maximum(al, a)
    op = [u for u in used if P[u][3] > 200]; zero = [u for u in used if P[u][3] == 0][0]; q = np.array([P[u][:3] for u in op]); f = rgb.reshape(-1, 1, 3); new = np.full(w * h, zero, np.uint8); on = (al.reshape(-1) > .35).nonzero()[0]
    new[on] = np.array(op)[((f[on] - q[None]) ** 2).sum(2).argmin(1)]; x[16:16 + w * h] = new.tobytes(); return put(d, 0, s, bytes(x))
WAR = "Gihren's Ambition"
JOBS = {5: {0: j0005}, 8: {0x11D80: lambda: j0008(0x11D80)}, 9: {0: j0009}, 10: {0: j000a}, 0x210: {0: j0210}, 0x59E: {0: j059(0x59E, 'Orders Phase')}, 0x59F: {0: j059(0x59F, 'Operation Phase')}, 0x140F: {0: j140f},
        0x140A: {0: lambda: color(0x140A, [('Strategy Phase', 38, 166, 1)])}, 0x140B: {0: lambda: color(0x140B, [('Operation Phase', 38, 166, 1)])}, 0x140C: {0: lambda: color(0x140C, [('Orders Phase', 38, 166, 1)])},
        0x140D: {0: lambda: color(0x140D, [('Attack Phase', 38, 166, 1)])}, 0x140E: {0: lambda: color(0x140E, [('Enemy Phase', 38, 166, 1)])},
        0x1410: {0: lambda: color(0x1410, [('War for Zeon Independence', 38, 166, 1)])}, 0x1411: {0: lambda: color(0x1411, [('History of the One Year War', 38, 166, 1)])},
        0x6DB: {0: lambda: color(0x6DB, [('War for Zeon Independence', 38, 160, 1), ('Prologue', 20, 268, 0), ('U.C.0079.1.3', 12, 314, 0)])},
        0x6DC: {0: lambda: color(0x6DC, [('History of the One Year War', 38, 160, 1), ('Federation Campaign', 20, 268, 0), ('U.C.0079.4.1', 12, 314, 0)])},
        0x6DD: {0: lambda: color(0x6DD, [('War for Zeon Independence', 38, 160, 1), ('Zeon Campaign', 20, 268, 0), ('U.C.0079.3.1', 12, 314, 0)])}}
def one(a):
    n, b = a; p, size = JOBS[n][b](); return n, b, p, size
def build(files=None):
    """{file: {offset of the PTNS: (new PTNS, old size)}}"""
    out = {}
    for n in JOBS:
        if files and n not in files: continue
        for b in JOBS[n]: _, _, p, size = one((n, b)); out.setdefault(n, {})[b] = (p, size)
    if not files:
        import diagrams
        for (n, b), (ops, lines) in diagrams.SPEC.items(): out.setdefault(n, {})[b] = diagrams.redraw(RAW(n), b, ops, lines)
        import roll
        out[roll.FILE] = roll.build(RAW(roll.FILE))[0]
    return out
if __name__ == '__main__':
    os.makedirs(os.path.join(R, 'work', 'pic_en'), exist_ok=True)
    for n, v in build([int(a, 16) for a in sys.argv[1:]] or None).items():
        for b, (p, size) in v.items():
            pal = ptns.pal(p, 0); im, bits = ptns.picture(p, 0, ptns.slots(p, 0)[0])
            if bits == 4: x = ptns.dec0(p, ptns.slots(p, 0)[0][1]); w, h = struct.unpack_from('<HH', x, 10); im = Image.fromarray(ptns.pixels(x, (0, 4, w, h)) * 17)
            else: bg = Image.new('RGBA', im.size, (60, 60, 90, 255)); bg.alpha_composite(im); im = bg.convert('RGB')
            im.save(os.path.join(R, 'work', 'pic_en', '%04x_%x.png' % (n, b))); print('%04x %x %s: %d -> %d bytes' % (n, b, im.size, size, len(p)), 'LARGER' if len(p) > size + 15 else '')
