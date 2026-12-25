"""Tutorial diagrams with English labels. Positions are read off the ruler pictures of work/diag.py (twice the size): origin O = place of the picture on that page.
t(x0, y0, x1, y1, text, align) erases the Japanese (background rebuilt from the edges of the box) and writes text in the same colour; lines = pointer lines that cross a box."""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, 'tools'))
import ptns
A = [2, 2, 'c']
def font(s, b=0): return ImageFont.truetype('C:/Windows/Fonts/%s.ttf' % ('arialbd' if b else 'arial'), s)
def fit(text, w, h, big, S=4):
    """largest size at which the text, wrapped, fits w x h: (lines, size, squeeze)"""
    for sq in (1, .92, .84, .76, .68, .6):
        for s in range(big, (9 if sq > .8 else 10) - 1, -1):
            f = font(s * S); L = []
            for p in text.split('\n'):
                cur = ''
                for q in p.split(' '):
                    n = (cur + ' ' + q).strip()
                    if cur and f.getlength(n) * sq / S > w: L.append(cur); cur = q
                    else: cur = n
                L.append(cur)
            if max(f.getlength(x) for x in L) * sq / S <= w and len(L) * round(s * 1.16) <= h + 2: return L, s, sq
    raise ValueError('does not fit: %r in %dx%d' % (text, w, h))
def label(img, orig, x0, y0, x1, y1, text, al='l', big=14, skip=None):
    x0, y0, x1, y1 = [int(round(v)) for v in (x0, y0, x1, y1)]; box = orig[y0:y1, x0:x1].astype(float); h, w = box.shape[:2]; no = np.zeros((h, w), bool) if skip is None else skip[y0:y1, x0:x1]
    k = (box // 12).astype(int); key = k[..., 0] * 10000 + k[..., 1] * 100 + k[..., 2]; u, c = np.unique(key[~no], return_counts=True); score = [c[np.abs(np.stack([u // 10000 - v // 10000, u // 100 % 100 - v // 100 % 100, u % 100 - v % 100])).max(0) <= 1].sum() for v in u]; m0 = u[int(np.argmax(score))]
    base = np.median(box[(key == m0) & ~no], 0); dist = np.abs(box - base).sum(2); like = (dist < 16) & ~no; like = like if like.mean() > .3 else (dist < 34) & ~no; bg = np.empty_like(box); last = base
    for i in range(w):
        a, z = max(0, i - 8), i + 9; q = box[:, a:z][like[:, a:z]]
        if len(q) > h: last = np.median(q, 0)
        bg[:, i] = last
    if al == 'C': bg[:] = orig[y1, x0:x1]; al = 'c'  # panel with a colour gradient: background = the clean row below the box
    d = np.abs(box - bg).sum(2); d[no] = 0; on = d > .72 * np.percentile(d[~no], 99); fg = np.median(box[on], 0) if on.any() else np.array([200, 200, 200.]); v = fg - base; n = max(1., (v ** 2).sum())
    for y in (y0 - 1, y0 - 2, y1, y1 + 1):  # tips of Japanese letters just outside the box
        if not 0 <= y < orig.shape[0]: continue
        r = orig[y, x0:x1].astype(float); s = ((r - base) * v).sum(1) / n; res = np.abs(r - base - np.clip(s, 0, 1)[:, None] * v).sum(1); hit = (s > .2) & (res < 30)
        if hit.mean() < .5: img[y, x0:x1][hit] = bg[0][hit]
    L, s, sq = fit(text, w - 1, h, big); S = 4; f = font(s * S); lh = round(s * 1.16); m = Image.new('L', (w, h), 0); y = (h - lh * len(L)) / 2.
    for q in L:
        tw = f.getlength(q); im = Image.new('L', (int(tw) + 8, lh * S), 0); ImageDraw.Draw(im).text((4, (lh * S - s * S * 1.15) / 2), q, 255, font=f); nw = max(1, round(im.width * sq / S)); im = im.resize((nw, lh), Image.LANCZOS)
        X = 0 if al == 'l' else (w - nw) // 2 if al == 'c' else w - nw; m.paste(im, (max(0, X), int(round(y)))); y += lh
    a = (np.asarray(m) / 255. * 1.15).clip(0, 1)[..., None]; img[y0:y1, x0:x1] = bg * (1 - a) + fg * a
def redraw(d, b, ops, lines=()):
    """English version of the PTNS at b of d: (new PTNS, old size)"""
    import pics
    s = ptns.slots(d, b)[0]; x = bytearray(ptns.dec0(d, s[1]) if s[2] else d[s[1]:b + struct.unpack_from('<I', d, b + 4)[0]]); bits, w, h = struct.unpack_from('<HHH', x, 8); assert bits == 8
    P = ptns.pal(d, b)[0].astype(int); px = ptns.pixels(bytes(x), (0, 8, w, h)).copy(); used = np.array([u for u in np.unique(px) if P[u][3] > 200]); orig = P[px][:, :, :3]; img = orig.astype(float).copy(); touched = np.zeros((h, w), bool)
    yy, xx = np.mgrid[0:h, 0:w]; skip = np.zeros((h, w), bool)
    def seg(X0, Y0, X1, Y1, r): n = max(1e-6, (X1 - X0) ** 2 + (Y1 - Y0) ** 2); t = (((xx - X0) * (X1 - X0) + (yy - Y0) * (Y1 - Y0)) / n).clip(0, 1); return (xx - X0 - t * (X1 - X0)) ** 2 + (yy - Y0 - t * (Y1 - Y0)) ** 2 <= r * r
    for l in lines: skip |= seg(*l, 2.6)
    for o in ops: label(img, orig, *o, skip=skip); touched[max(0, int(round(o[1])) - 2):int(round(o[3])) + 2, int(round(o[0])):int(round(o[2]))] = True
    new = px.copy(); f = img[touched]; q = P[used][:, :3]
    touched &= np.abs(img - orig).sum(2) > 0; f = img[touched]
    if len(f): new[touched] = used[((f[:, None] - q[None]) ** 2).sum(2).argmin(1)]
    for l in lines: near = seg(*l, 1.3); new[near] = px[near]
    x[16:16 + w * h] = new.astype(np.uint8).tobytes(); return pics.put(d, b, s, bytes(x))
SPEC = {}
def D(f, b, ox, oy, ops, lines=()):
    c = lambda r: [(r[0] - ox - 24) / 2, (r[1] - oy - 12) / 2, (r[2] - ox - 24) / 2, (r[3] - oy - 12) / 2]
    SPEC[f, b] = ([tuple(c(o)) + tuple(o[4:]) for o in ops], [tuple(c(l)) for l in lines])
C = 'c'
# maps (pages a-d: 12 more pixels of title above each picture)
D(0x5FB, 0x100, 0, 12, [(137, 164, 366, 200, 'Our Routes', C), (445, 252, 709, 288, 'Federation Routes', C)]); D(0x5FD, 0xD0, 846, 12, [(997, 99, 1226, 136, 'Our Route', C), (1389, 250, 1653, 286, 'Federation Route', C)])
D(0x5FF, 0x110, 0, 328, [(47, 396, 364, 432, 'Dozle Fleet Route', C), (339, 526, 516, 562, 'Revil Fleet', C)]); D(0x602, 0xC0, 846, 328, [(1048, 434, 1182, 462, 'Madras', C), (1333, 427, 1436, 454, 'Hawaii', C)])
D(0x60F, 0xD0, 0, 644, [(321, 700, 424, 728, 'Beijing', C), (158, 751, 291, 778, 'Madras', C), (62, 856, 292, 884, 'Kilimanjaro', C), (368, 832, 533, 859, 'Torrington', C)])
D(0x603, 0xF0, 0, 12, [(244, 169, 345, 196, 'Beijing', C)]); D(0x604, 0x100, 558, 12, [(864, 177, 1061, 205, 'New York', C)]); D(0x60E, 0x100, 558, 12, [(864, 177, 1061, 205, 'New York', C)]); D(0x605, 0xF0, 1116, 12, [(1338, 147, 1471, 174, 'Odessa', C)])
D(0x606, 0x110, 0, 528, [(238, 733, 467, 761, 'Kilimanjaro', C)]); D(0x607, 0xF0, 558, 528, [(676, 716, 937, 743, 'California', C)]); D(0x608, 0xE0, 1116, 528, [(1478, 585, 1611, 612, 'Solomon', C)])
D(0x609, 0xF0, 0, 12, [(94, 165, 355, 192, 'A Baoa Qu', C)]); D(0x60A, 0x110, 558, 12, [(622, 307, 755, 334, 'Side 3', C), (838, 331, 971, 358, 'Granada', C)]); D(0x60B, 0xE0, 1116, 12, [(1180, 307, 1313, 334, 'Side 3', C)])
D(0x60C, 0x100, 0, 528, [(70, 562, 267, 590, 'Above Odessa', C), (376, 980, 508, 1008, 'Odessa', C)]); D(0x60D, 0x110, 558, 528, [(628, 562, 857, 590, 'Above N. America', C), (807, 980, 1067, 1008, 'California', C)]); D(0x610, 0x110, 1116, 528, [(1256, 812, 1357, 839, 'Hawaii', C)])
D(0x611, 0x110, 0, 12, [(150, 144, 347, 171, 'Belfast', C)]); D(0x612, 0x120, 558, 12, [(624, 81, 885, 108, 'California', C), (868, 385, 1033, 412, 'Jaburo', C), (846, 172, 1008, 202, 'Air Route')]); D(0x613, 0x110, 1116, 12, [(1416, 166, 1549, 193, 'Luna II', C)])
D(0x614, 0x130, 0, 528, [(304, 760, 469, 787, 'Jaburo', C)]); D(0x618, 0xD0, 558, 528, [(774, 760, 922, 810, 'Route', C)])
D(0x61F, 0x140, 1116, 528, [(1204, 668, 1328, 710, 'Info', C), (1356, 668, 1480, 710, 'Military', C), (1512, 668, 1640, 710, 'Prod.', C), (1412, 808, 1606, 845, 'Max Cost'), (1262, 864, 1492, 902, 'Current Cost')])
D(0x601, 0xD0, 0, 12, [(104, 258, 478, 292, 'Core Block Development', 'C'), (124, 564, 460, 598, 'MS Carrier Development', 'C')]); D(0x616, 0x110, 654, 12, [(716, 288, 1178, 324, 'Zeon Home Base: Side 3', C), (708, 576, 1190, 612, 'Federation Home Base: Jaburo', C)])
D(0x617, 0x110, 1308, 12, [(1420, 104, 1494, 142, 'Strategy', C), (1420, 246, 1494, 314, 'Operation', C), (1420, 380, 1494, 450, 'Orders', C), (1420, 520, 1494, 588, 'Attack', C), (1510, 56, 1922, 194, "Decide the army's strategy: weapons, production, policy, intelligence, operations, corps movements."),
    (1510, 246, 1922, 314, 'Operations are carried out as set in the Strategy Phase.'), (1510, 366, 1922, 468, 'If a battle breaks out in the Operation Phase, give your units their orders.'), (1510, 520, 1922, 588, 'Units attack as ordered in the Orders Phase.')])
D(0x619, 0x120, 0, 12, [(230, 40, 486, 78, 'Before Offensive', 'r'), (230, 338, 486, 374, 'After Offensive', 'r'), (164, 524, 336, 558, 'New Route', C)])
D(0x61A, 0x100, 558, 12, [(700, 62, 1000, 94, 'Side 3', C)] + [(688, y, 900, y + 27, t) for y, t in ((368, 'Income'), (407, 'Production'), (446, 'Defense'), (483, 'Units'))] + [(688, 522, 868, 550, 'State'), (880, 522, 996, 550, 'In Battle', C)])
def army(f, b, ox): D(f, b, ox, 12, [(ox + a, y, ox + c, y + h, t) + r for a, y, c, h, t, *r in [(78, 64, 284, 34, 'Player Army'), (74, 110, 504, 36, 'Corps 1: Gen. Player')] + [(74, y, 174, 30, t) for y, t in ((154, 'Units'), (192, 'Officers'), (230, 'Mobility'), (268, 'Stealth'))] + [(288, y, 386, 30, t) for y, t in ((154, 'Loyalty'), (192, 'Fatigue'), (230, 'Morale'), (268, 'Supply'))] + [(74, 310, 502, 34, 'Terrain', 'c')] + [(80, y, 358, 30, t) for y, t in ((352, 'Land Route (Land/Air)'), (390, 'Sea Route (Sea/Air)'), (428, 'Air Route (Air only)'), (466, 'Space Route (Space only)'))] + [(78, 514, 484, 30, 'Moving to Madras')] for r in [tuple(r)]])
army(0x61B, 0x100, 1116); army(0x6BA, 0xD6D0, 558)
for f, b, ox, T in ((0x61C, 0x100, 0, ['Technology level rises', 'Development proposes a plan', 'New weapon development begins', 'The required turns pass', '[Weapon Production] can make it']), (0x61D, 0x110, 558, ['Battles reduce your units', 'Make weapons in [Weapon Production]', 'The required turns pass', '[Finished weapons] go to storage', '[Deploy] them to your corps'])):
    D(f, b, ox, 12, [(ox + 64, y, ox + 516, y + 40, t, C) for y, t in zip((72, 188, 306, 423, 540), T)])
D(0x61E, 0x120, 1116, 12, [(1384, 144, 1448, 178, 'Board', C), (1180, 258, 1630, 292, 'Boarding improves the weapon', C), (1470, 336, 1630, 366, 'Command Range', C), (1230, 506, 1640, 540, 'Units with the command bonus'), (1230, 541, 1640, 574, 'Units without it')])
D(0x6BA, 0x170, 0, 12, [(120, 46, 526, 86, 'Easy route for a [Surprise]', C), (80, 268, 486, 306, 'Easy route for a [Raid]', C)]); D(0x6BA, 0x21740, 1116, 12, [(1286, 46, 1564, 86, '[Flank] can be used', C)])
D(0x6BB, 0x140, 0, 12, [(134, 56, 502, 94, 'Wait on the route beforehand', C), (80, 230, 376, 268, 'Intercept the enemy', C), (296, 452, 448, 490, 'Prep Stratagem', C), (88, 538, 352, 576, 'Reinforce from areas', C)])
def card(f, b): D(f, b, 558, 12, [(704, 42, 990, 74, 'Corps 1    Gen.'), (704, 84, 988, 114, 'Player', C), (708, 350, 770, 376, 'Rank')] + [(712, y, 782, y + 28, t) for y, t in ((384, 'Loyal'), (418, 'Charm'), (454, 'Cmd.'), (488, 'Strat'))] + [(854, y, 926, y + 28, t) for y, t in ((384, 'Shoot'), (418, 'Melee'), (454, 'Dur.'), (488, 'React'))] + [(782, 522, 896, 552, 'Shp Air Veh', C), (712, 560, 780, 590, 'Apt.')])
card(0x6C3, 0x150); card(0x6C4, 0x120); card(0x6C4, 0x143B0)
D(0x6CB, 0x170, 1116, 12, [(1334, 56, 1640, 88, 'Supplies, fatigue recover'), (1334, 104, 1640, 136, 'Durability also recovers'), (1388, 172, 1636, 206, 'No recovery')])
DOM = [('Assembly', 'Peace', 'War'), ('Support', 'Anger', 'Favor'), ('Occupied', 'Rebel', 'Obey'), ('Anti-War', 'Calm', 'High')]
D(0x6C5, 0x130, 0, 12, [(50, 40, 300, 72, 'Domestic')] + [o for y, (a, m, z) in zip((85, 127, 169, 211), DOM) for o in ((54, y, 184, y + 32, a), (194, y, 290, y + 32, m, C), (530, y, 626, y + 32, z, C))])
def dip(x, w, cols, ys, h, names='Side 6|Lunar City|Jupiter Group|Zeonic|Zimmad|MIP'.split('|')): return [(x, y, x + w, y + h, t) for y, t in zip(ys, names)] + [(cols[c], ys[r], cols[c] + (cols[1] - cols[0]) - 14, ys[r] + h, t, C) for r, c, t in ((0, 0, 'Funds'), (0, 1, 'Pass'), (0, 2, 'Info'), (1, 0, 'Funds'), (1, 1, 'Pass'), (2, 0, 'Res.'), (3, 2, 'Dev.'), (4, 0, 'Basic'))]
D(0x6C6, 0x140, 654, 12, [(706, 40, 960, 74, 'Diplomacy')] + dip(706, 224, (1052, 1132, 1212), (84, 126, 168, 210, 252, 294), 30))
D(0x6C7, 0x1D0, 0, 366, [(170, 396, 490, 428, 'Operation Setup', C), (56, 439, 500, 469, 'Stratagem'), (522, 439, 624, 469, '5', C)] + [o for i, (n, m) in enumerate((('Gen. Player', 'Order'), ('Gen. Gihren', 'Auto'), ('LGen. Dozle', 'Normal'), ('MGen. Kycilia', 'Attack'), ('Col. Garma', 'Defend'), ('Maj. Char', 'Rush'), ("Maj. M'Quve", 'Hold'))) for o in ((56, 477 + 38 * i, 500, 507 + 38 * i, 'Corps %d: %s' % (i + 1, n)), (522, 477 + 38 * i, 624, 507 + 38 * i, m, C))] + [(170, 742, 490, 772, 'Finish', C)])
D(0x6CC, 0x180, 0, 12, [(52, 42, 300, 74, 'Musai')] + [(294, y, 462, y + 27, t, 'r') for y, t in zip((81, 117, 152, 187, 223, 258, 293, 329), ('Improve Lv.', 'Output Up', 'Thrust Up', 'Armor Up', 'Fuel Up', 'Sensor', 'Stealth', 'Strategic'))] + [(56, 364, 580, 394, 'Special'), (58, 400, 590, 428, 'Can leave the atmosphere'), (58, 436, 590, 463, 'Can spread Minovsky particles'), (58, 471, 590, 498, 'Can separate'), (56, 543, 126, 572, 'Attack'), (138, 543, 440, 572, 'Space'), (452, 543, 524, 572, 'Load', C)])
# manual pages (584 wide)
D(0x6CE, 0x40, 0, 0, [(44, 36, 266, 70, 'Army name, home base'), (46, 104, 302, 138, 'Income'), (46, 148, 302, 214, 'Income and resources gained each turn'), (46, 240, 302, 274, 'Budget'), (46, 286, 302, 350, 'Budget split among the divisions'), (46, 380, 206, 414, 'Domestic'), (46, 422, 208, 490, 'Resistance and state at home'), (46, 518, 238, 552, 'Development'), (46, 560, 238, 628, 'Weapons and research'),
    (352, 24, 838, 58, 'Military'), (352, 66, 838, 98, 'State of the army: areas, units and so on'), (908, 24, 1164, 58, 'Units'), (908, 66, 1164, 98, 'Units of each type'), (340, 114, 640, 142, 'Player Army'), (900, 114, 1148, 142, 'Home base: Side 3', 'r'),
    (336, 154, 460, 180, 'Resources'), (336, 191, 460, 217, 'Budget'), (632, 154, 702, 180, 'Base'), (784, 154, 878, 180, '+Capt.'), (624, 191, 702, 217, '(Base'), (784, 191, 878, 217, '+Capt.'), (970, 191, 1064, 217, ')x Tax')]
    + [(336, y, 484, y + 25, t) for y, t in zip((231, 268, 307, 345, 383, 421), ('Intelligence', 'Military', 'Production', 'Development', 'Policy', 'Operations'))] + [(636, y, 784, y + 25, t) for y, t in zip((231, 268, 307, 345, 383, 421), ('Areas', 'Corps', 'Units', 'Reserves', 'Officers', 'Avg. Loyalty'))] + [(934, y, 1048, y + 25, t) for y, t in zip((307, 345, 383, 421), ('Vehicles', 'Aircraft', 'Space', 'Ships'))]
    + [(336, y, 484, y + 25, t) for y, t in zip((460, 498, 537, 574), ('Assembly', 'Public', 'Order', 'Riots'))] + [(634, 460, 754, 485, 'Basic'), (634, 498, 754, 524, 'MS Tech'), (634, 537, 754, 563, 'MA Tech'), (636, 575, 1150, 600, 'Weapons   50 / 60   (5 in development)', C), (1016, 612, 1140, 640, 'Change')],
    [(272, 56, 356, 126), (312, 162, 456, 184), (312, 298, 466, 338), (216, 438, 448, 498), (248, 574, 754, 512), (602, 104, 752, 336), (1038, 104, 1040, 336)])
D(0x6CF, 0x40, 0, 668, [(52, 736, 254, 768, 'Area name'), (52, 926, 346, 1000, 'Income from the area each turn'), (52, 1060, 346, 1134, 'Affects how many units defend it'), (52, 1190, 346, 1264, 'Affects what the corps there can do'), (866, 1022, 1162, 1096, 'Supplies from the area each turn'), (830, 1156, 1162, 1264, '(Corps) - (total units) stationed in the area'), (460, 738, 750, 768, 'Side 3', C)]
    + [(450, y, 640, y + 25, t) for y, t in ((1046, 'Income'), (1084, 'Production'), (1122, 'Defense'), (1160, 'Units'))] + [(450, 1199, 628, 1224, 'State'), (636, 1199, 764, 1224, 'In Battle', C)], [(262, 751, 526, 751), (356, 964, 550, 1060), (356, 1098, 550, 1136), (356, 1230, 550, 1210), (646, 1095, 858, 1060), (646, 1174, 820, 1208)])
TER = [(422, 550, 458, 576, 'Spc'), (534, 550, 720, 576, 'Cold Fst Mtn Des Lnd', 'c'), (740, 550, 806, 576, 'Load')]
D(0x6D0, 0x60, 0, 0, [(44, 50, 290, 84, 'Weapon name'), (44, 134, 290, 168, 'Damage it can take'), (44, 218, 290, 252, 'Movement in an area'), (44, 304, 290, 372, 'Supplies used by attacks and so on'), (44, 426, 290, 494, 'Ability to capture defense points'), (44, 548, 290, 616, 'Higher aptitude, stronger attacks'),
    (922, 52, 1168, 190, 'Limit. The higher it is, the more of its ability can be used'), (922, 236, 1168, 268, 'Affects evasion'), (922, 314, 1168, 346, 'Supplies carried'), (922, 392, 1168, 424, 'Shield or no shield'), (922, 470, 1168, 538, 'Range, attack and accuracy of arms'), (922, 586, 1168, 616, 'Units it can carry')]
    + [(580, y, 744, y + 24, t, 'r') for y, t in zip((90, 126, 161, 197, 232, 267, 302, 338), ('Limit', 'Durability', 'Agility', 'Move', 'Supplies', 'Usage', 'Shield', 'Capture'))] + [(782, 302, 868, 326, 'None', 'r'), (782, 338, 868, 362, 'No', 'r'), (342, 375, 650, 402, 'Weapons'), (664, 375, 734, 402, 'Range', C), (742, 375, 816, 402, 'Attack', C), (822, 375, 874, 402, 'Hit', C), (340, 550, 406, 576, 'Attack')] + TER,
    [(300, 66, 480, 66), (300, 151, 626, 137), (300, 236, 626, 208), (300, 338, 630, 278), (300, 460, 626, 350), (300, 582, 406, 567), (756, 102, 912, 120), (766, 174, 912, 254), (770, 245, 912, 330), (770, 313, 912, 408), (640, 456, 912, 500), (818, 566, 912, 600)])
D(0x6D0, 0x2E360, 0, 668, [(44, 718, 290, 752, 'Improvement level'), (44, 806, 290, 876, 'Thrust level. Affects agility'), (44, 932, 290, 1000, 'Fuel level. Affects supplies'), (44, 1056, 290, 1156, "Affects avoiding detection and the corps' stealth"), (44, 1216, 290, 1284, 'Affects special commands and so on'),
    (922, 720, 1168, 788, 'Output level. Affects attack power'), (922, 834, 1168, 902, 'Armor level. Affects durability'), (922, 950, 1168, 1018, 'Sensors. Affects searching'), (922, 1066, 1168, 1168, "Movement on the Military Map. Affects corps mobility"), (922, 1216, 1168, 1284, 'Higher aptitude, better movement')]
    + [(580, y, 744, y + 24, t, 'r') for y, t in zip((758, 794, 829, 865, 900, 935, 971, 1007), ('Improve Lv.', 'Output Up', 'Thrust Up', 'Armor Up', 'Fuel Up', 'Sensor', 'Stealth', 'Strategic'))] + [(342, 1043, 560, 1070, 'Special'), (342, 1077, 860, 1104, 'Can leave the atmosphere'), (342, 1112, 860, 1138, 'Can enter the atmosphere'), (340, 1218, 406, 1244, 'Move')] + [(a, y + 668, c, z + 668) + tuple(r) for a, y, c, z, *r in TER],
    [(300, 734, 594, 770), (300, 840, 618, 842), (300, 968, 618, 912), (300, 1106, 618, 982), (300, 1250, 596, 1138), (750, 806, 912, 752), (750, 878, 912, 866), (750, 946, 912, 982), (750, 1018, 912, 1116), (646, 1232, 912, 1250)])
D(0x6D1, 0x40, 0, 0, [(52, 34, 256, 66, 'Corps'), (52, 88, 256, 120, 'Name'), (52, 146, 404, 220, 'As it rises, all abilities go up'), (52, 250, 394, 326, 'As it rises, it works in the same way as morale'), (52, 350, 282, 382, 'Affects command'), (52, 404, 282, 436, 'Affects command'), (52, 460, 338, 534, "Affects the corps' stratagem points"), (52, 558, 404, 632, 'Aptitude for each type of weapon'),
    (958, 34, 1160, 66, 'Military rank'), (836, 104, 1160, 216, 'Experience. As it rises, the rank letter goes up'), (806, 260, 1160, 372, 'Merit. As it rises, promotion becomes easier'), (858, 410, 1160, 442, 'Affects shooting'), (858, 474, 1160, 506, 'Affects melee fighting'), (838, 538, 1160, 570, 'Damage they can take'), (872, 602, 1160, 634, 'Affects evasion'),
    (460, 34, 580, 62, 'Corps 1'), (610, 34, 680, 62, 'Gen.', C), (464, 80, 750, 106, 'Player', C), (458, 366, 518, 390, 'Rank')] + [(464, y, 532, y + 25, t) for y, t in zip((404, 442, 480, 518), ('Loyal', 'Charm', 'Cmd.', 'Strat'))] + [(618, y, 688, y + 25, t) for y, t in zip((404, 442, 480, 518), ('Shoot', 'Melee', 'Dur.', 'React'))] + [(534, 557, 656, 584, 'Shp Air Veh', C), (464, 595, 528, 620, 'Apt.')],
    [(268, 48, 494, 48), (268, 104, 524, 93), (414, 186, 520, 374), (402, 290, 466, 412), (292, 366, 466, 452), (292, 420, 466, 490), (346, 496, 466, 526), (414, 598, 522, 578), (646, 47, 946, 47), (826, 156, 618, 376), (796, 308, 696, 374), (688, 414, 848, 426), (688, 454, 848, 490), (688, 491, 828, 554), (688, 530, 864, 618)])
D(0x6D2, 0x60, 0, 668, [(48, 704, 252, 736, 'Army name'), (48, 762, 252, 794, 'Corps name'), (48, 822, 280, 896, 'Units deployed'), (48, 926, 340, 1000, 'Officers in the corps'), (48, 1030, 352, 1104, 'Affects speed on the map and usable stratagems'), (48, 1132, 352, 1162, 'Affects stratagems'), (48, 1190, 352, 1220, 'State of the corps'),
    (858, 704, 1162, 736, "Commander's name and rank"), (858, 764, 1162, 796, 'Average loyalty'), (858, 830, 1162, 904, "Fatigue of the corps' units"), (858, 938, 1162, 1012, "Morale of the corps' units"), (858, 1046, 1162, 1120, "Supplies of the corps' units"), (858, 1154, 1162, 1260, 'Terrain the corps can cross. Usable routes are bright'),
    (396, 760, 800, 788, 'Player Army'), (396, 808, 506, 834, 'Corps 1'), (528, 808, 810, 834, 'Gen. Player')] + [(396, y, 492, y + 25, t) for y, t in zip((850, 888, 926, 964), ('Units', 'Officers', 'Mobility', 'Stealth'))] + [(608, y, 704, y + 25, t) for y, t in zip((850, 888, 926, 964), ('Loyalty', 'Fatigue', 'Morale', 'Supply'))]
    + [(402, 1006, 810, 1034, 'Terrain', C)] + [(402, y, 678, y + 25, t) for y, t in zip((1047, 1085, 1123, 1161), ('Land Route (Land/Air)', 'Sea Route (Sea/Air)', 'Air Route (Air only)', 'Space Route (Space only)'))] + [(398, 1208, 808, 1234, 'Moving to Madras')],
    [(264, 720, 428, 774), (264, 776, 432, 818), (288, 858, 414, 858), (348, 960, 402, 900), (360, 1060, 426, 938), (360, 1138, 458, 980), (360, 1206, 470, 1224), (850, 718, 684, 822), (850, 784, 706, 862), (850, 866, 706, 898), (850, 974, 706, 938), (850, 1080, 706, 976), (850, 1166, 606, 1118)])
D(0x6D2, 0x2E360, 0, 0, [(48, 122, 306, 196, 'Names and ranks of the corps members'), (836, 124, 1160, 272, 'State of the members: aboard a unit, not aboard, or wounded'), (362, 78, 700, 104, 'Player Army'), (362, 122, 780, 152, 'Corps 1: Gen. Player')]
    + [(392, y, 674, y + 25, t) for y, t in zip((167, 205, 243, 281, 318), ('Gen. Player', 'Gen. Gihren', 'LGen. Dozle', 'MGen. Kycilia', 'Col. Garma'))] + [(694, y, 782, y + 25, t) for y, t in zip((167, 205, 243, 281, 318), ('Aboard', 'Aboard', 'Waiting', 'Wounded', 'Aboard'))], [(320, 158, 482, 248), (826, 198, 738, 238)])
D(0x6D3, 0x40, 0, 668, [(50, 790, 346, 822, 'Corps name'), (50, 866, 346, 940, 'Weapon that makes up the unit'), (50, 986, 346, 1094, 'Durability. At 0 the unit is destroyed'), (50, 1140, 346, 1212, 'As it rises, the unit fights worse'), (864, 772, 1160, 804, 'Person aboard'), (864, 840, 1160, 872, 'Improvement level'), (864, 908, 1160, 940, 'Machines in the unit'), (864, 978, 1160, 1086, 'Supplies. At 0 the unit cannot attack'), (864, 1126, 1160, 1234, 'As it rises, fatigue has less effect'),
    (398, 828, 512, 854, 'Corps 1'), (530, 828, 762, 854, 'Gen. Player'), (396, 920, 460, 945, 'Dur.'), (396, 961, 460, 987, 'Sup.'), (404, 1008, 472, 1034, 'Fat.', C), (620, 1008, 690, 1034, 'Mor.', C)],
    [(358, 806, 430, 838), (358, 904, 428, 886), (358, 1038, 478, 932), (358, 1168, 476, 1022), (854, 788, 680, 832), (854, 855, 588, 884), (854, 923, 796, 926), (854, 1026, 688, 978), (854, 1174, 692, 1022)])
D(0x6D4, 0x40, 0, 0, [(184, 88, 450, 118, 'Plans completed', C), (500, 88, 740, 118, 'Total plans', C), (790, 88, 1030, 118, 'Plans in progress', C)] + [(x, 468, x + 308, 580, 'Shows the %s tech level and how much has been built up' % t) for x, t in ((96, 'basic'), (452, 'MS'), (808, 'MA'))]
    + [(306, 205, 440, 232, 'Status'), (656, 205, 758, 232, 'In dev.'), (308, 253, 442, 278, 'Basic'), (308, 297, 442, 322, 'MS Tech'), (308, 341, 442, 366, 'MA Tech')], [(316, 126, 500, 218), (622, 126, 596, 218), (912, 126, 766, 218), (246, 458, 372, 266), (602, 458, 601, 308), (954, 458, 826, 350)])
D(0x6D5, 0x40, 0, 668, [(106, 728, 496, 836, 'Balance in the Assembly. The higher the gauge, the stronger the war faction'), (716, 728, 1106, 836, "Public support for the military. The higher the gauge, the more support"), (106, 1182, 496, 1290, 'Control of occupied areas. The higher the gauge, the more they obey'), (652, 1142, 1106, 1290, 'Anti-war activity at home. The higher the gauge, the more active it is, and the more it harms military action'), (308, 881, 500, 908, 'Domestic')]
    + [o for y, (a, m, z) in zip((929, 973, 1017, 1061), DOM) for o in ((310, y, 442, y + 25, a), (468, y, 542, y + 25, m, C), (816, y, 890, y + 25, z, C))], [(384, 844, 458, 940), (828, 844, 792, 984), (382, 1170, 462, 1026), (828, 1132, 788, 1074)])
D(0x6D6, 0x40, 0, 0, [(106, 48, 532, 156, 'Relations with Side 6. Gives funds, passage and help with Info commands'), (684, 48, 1108, 156, 'Relations with the Lunar Cities. Gives funds, passage and help with Policy commands'), (106, 514, 532, 622, 'Relations with the Jupiter Group. Gives resources and help with Military commands'), (680, 474, 1108, 620, 'Relations with the arms industry. Gives military technology and help with Development and Production commands'), (358, 187, 560, 212, 'Diplomacy')]
    + dip(358, 192, (658, 728, 800), (224, 262, 299, 336, 373, 410), 25), [(414, 162, 488, 234), (788, 162, 722, 274), (414, 504, 492, 310), (790, 464, 720, 382)])
if __name__ == '__main__':
    os.makedirs(os.path.join(R, 'work', 'dia_en'), exist_ok=True); only = {int(a, 16) for a in sys.argv[1:]}
    for (f, b), (ops, lines) in SPEC.items():
        if only and f not in only: continue
        try: p, size = redraw(open(os.path.join(R, 'work', 'raw', '%04x.bin' % f), 'rb').read(), b, ops, lines)
        except ValueError as e: print('%04x' % f, e); continue
        im, _ = ptns.picture(p, 0, ptns.slots(p, 0)[0]); im = im.convert('RGB').crop((0, 0, im.width - 8, im.height)); im.save(os.path.join(R, 'work', 'dia_en', '%04x_%x.png' % (f, b)))
        if len(p) > size + 500: print('%04x %x larger: %d -> %d' % (f, b, size, len(p)))
