"""English letters for the game's 22x22 (type 2) and 16x16 (type 1) fonts: glyphs drawn over the least-used kanji of the sheets in file 0002,
plus a new FONT_Putc (natural letter widths) in the space of PS_DecRunlen (a packing kind no file uses; PS_DecZero is NOT free: GSYS_TenkaiMain unpacks pictures with it)."""
import json, os, struct, sys
from collections import Counter
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(HERE, 'ps2')]
import mrg
from mipsasm import assemble
CAVE, CAVE_END = 0x12C3D0, 0x12C684
FONTFILE = os.path.join(HERE, 'fonts', 'DejaVuSans-Bold.ttf')
CHARS = [chr(c) for c in range(0x20, 0x7F)]
SETS = {2: dict(tx=0, codes=1, w=1024, cell=22, size=17, base=17, squeeze=.86), 1: dict(tx=2, codes=3, w=256, cell=16, size=13, base=13, squeeze=.84)}

def usage():
    c = Counter()
    for n in ('text.tsv', 'ovl.tsv'):
        for l in open(os.path.join(ROOT, 'work', n), encoding='utf-8'): c.update(l.rstrip('\n').split('\t')[-1])
    return c

def glyph(ch, s):
    """(cell image, advance width)"""
    f = ImageFont.truetype(FONTFILE, s['size'] * 4); n = s['cell'] * 4
    im = Image.new('L', (n * 2, n), 0); ImageDraw.Draw(im).text((8, s['base'] * 4), ch, font=f, fill=255, anchor='ls')
    adv = f.getlength(ch) * s['squeeze'] / 4
    im = im.crop((8, 0, 8 + int(n / s['squeeze']), n)).resize((s['cell'], s['cell']), Image.LANCZOS)
    return im, min(s['cell'], max(3, round(adv)))

def build(raws):
    """raws = the unpacked files 0002 (menus) and 13FD (memory card screens, title); both get the letters in the same slots.
    -> [new contents], {type: [(slot, width)]}"""
    sf = os.path.join(ROOT, 'script', 'letter_slots.json'); fixed = json.load(open(sf)) if os.path.exists(sf) else None   # the choice made once from usage()
    use = None if fixed else usage(); out = [bytearray(r) for r in raws]; tabs = {}
    for t, s in SETS.items():
        rank = None; n0 = s['cell']; per = s['w'] // n0
        for r in raws:
            _, o = mrg.split(r); c0 = o[s['codes']]; n = (o[s['codes'] + 1] - c0) // 2; here = {}
            for i in range(n):
                k = r[c0 + 2 * i:c0 + 2 * i + 2]
                if k[0] >= 0x88: here[i] = 0 if fixed else use[k.decode('cp932')]
            rank = here if rank is None else {i: rank[i] + here[i] for i in rank if i in here}
        slots = fixed[str(t)] if fixed else sorted(sorted(rank, key=lambda i: (rank[i], -i))[:len(CHARS)]); assert len(slots) == len(CHARS); tab = []
        for ch, g in zip(CHARS, slots):
            im, adv = glyph(ch, s); tab.append((g, adv)); X = g % per * n0; Y = g // per * n0; px = [min(15, (v + 8) // 17) for v in im.getdata()]
            for d, r in zip(out, raws):
                img = mrg.split(r)[1][s['tx']] + 16
                for i, v in enumerate(px):
                    x = X + i % n0; p = img + ((Y + i // n0) * s['w'] + x) // 2
                    d[p] = d[p] & 0x0F | v << 4 if x & 1 else d[p] & 0xF0 | v
        tabs[t] = tab
    return [bytes(d) for d in out], tabs

# FONT_Print keeps values in scratch registers that FONT_Putc's space path leaves alone: only at, v1, a1, a2 may change before drawing.
ASM = """
putc:   andi a1, a0, 0xffff
        lui v1, 0x19
        lw v1, -0x7ad8(v1)
        lh a2, 4(v1)
        blez a2, orig
        sltiu a2, a1, 0x7f
        beq a2, zero, orig
        addiu a2, a1, -0x20
        bltz a2, orig
        lh a1, 4(v1)
        addiu sp, sp, -32
        sq ra, 0(sp)
        addiu a1, a1, -1
        sll a1, a1, 5
        addu a2, a2, a1
        sll a1, a1, 1
        addu a2, a2, a1
        sll a2, a2, 1
        lui a1, %hi(table)
        addiu a1, a1, %lo(table)
        addu a1, a1, a2
        lhu a1, 0(a1)
        srl a2, a1, 11
        sw a2, 16(sp)
        andi a1, a1, 0x7ff
        andi a0, a0, 0xffff
        addiu a0, a0, -0x20
        beq a0, zero, skip
        sh a1, 2(v1)
        jal FONT_uv
        move a0, v1
        lui a0, 0x19
        jal FONT_pos
        lw a0, -0x7ad8(a0)
        lui a0, 0x19
        jal FONT_addPrim
        lw a0, -0x7ad8(a0)
skip:   lui v1, 0x19
        lw v1, -0x7ad8(v1)
        lw a1, 16(sp)
        lhu a2, 0x1c(v1)
        addu a1, a1, a2
        sh a1, 0x1c(v1)
        lq ra, 0(sp)
        jr ra
        addiu sp, sp, 32
orig:   addiu sp, sp, -16
        ori v1, zero, 0x8140
        j ORIG2
        nop
table:
"""
EXT = dict(FONT_uv=0x130DA0, FONT_pos=0x130E10, FONT_addPrim=0x131380, ORIG2=0x1339F8)

def patches(tabs):
    """[(address, bytes)] for the main program"""
    code, lab = assemble(ASM, origin=CAVE, extern=EXT, ee=True); code = bytes(code)
    for t in (1, 2):
        tab = b''.join(struct.pack('<H', g | w << 11) for g, w in tabs[t]); code += tab.ljust(192, b'\0')
    assert CAVE + len(code) <= CAVE_END, len(code)
    hook, _ = assemble('j putc\nnop', origin=0x1339F0, extern=dict(putc=CAVE), ee=True)
    return [(CAVE, code), (0x1339F0, bytes(hook))]

if __name__ == '__main__':
    d, tabs = build([open(os.path.join(ROOT, 'work', 'raw', n + '.bin'), 'rb').read() for n in ('0002', '13fd')])
    print({t: ''.join('%s%d ' % (c, w) for c, (g, w) in zip(CHARS, v)) for t, v in tabs.items()}); print([(hex(a), len(b)) for a, b in patches(tabs)])
    sh = Image.new('L', (700, 200))
    for r, (t, s) in enumerate(SETS.items()):
        for k, line in enumerate(('The Principality of Zeon declares war, "Gihren".', 'RX-78-2 Gundam; quick brown fox jumps (0123456789)?!')):
            x = 4
            for ch in line: im, a = glyph(ch, s); sh.paste(im, (x, 4 + r * 90 + k * 26), im); x += a
    sh.resize((1400, 400)).save(os.path.join(ROOT, 'work', 'latin.png'))
