"""Subtitles over the movies, printed by the game's own font routine while the untouched movie plays.
Our code + text = a program segment of its own at ORG (0x5B0000: unused between the overlay's end 0x5AAD18 and the graphics work area 0x680000), stored
in the ELF file over its debug data; the unused 6th program header (memory size 0) points to it.
Hooks (each a replaced jal in the overlay): 0x360088 PS2_MovieSetMovie -> open (which movie, frame 0); 0x463920 / 0x4639A8 GSYS_SetTransMovie -> count
(one more picture shown); 0x3600A0 PS2_MovieIsEnd -> tick (print the line of this frame).
reveal (0x4B0770, voiced messages): the first four lines are shown at once when the voice starts, longer ones scroll on in time with the voice.
Also: wide = strcat, then the whole text in double-width letters: the save titles (icon.sys) for the console's own memory card screen, 33 letters at most.
script/subs/movies.json: {"M00_M00": [[start s, end s, "English"], ...]}"""
import json, os, re, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path[:0] = [HERE, os.path.join(HERE, 'ps2')]
from mipsasm import assemble
ORG, LIMIT, FILE_OFF, PHDR = 0x5B0000, 0x680000, 0xCC000, 0x34 + 32 * 5
LIST = 0x4EDA00; FPS = 30000 / 1001
BOTTOM, MAXW, STEP = 404, 540, 24       # y of the lowest line (screen 640 x 448), widest line, line distance
ASM = """
open:   lw v0, 0(a0)
        lui v1, %hi(state)
        addiu v1, v1, %lo(state)
        sw v0, 0(v1)
        j 0x4602e0
        sw zero, 4(v1)
count:  addiu sp, sp, -16
        sd ra, 0(sp)
        jal 0x13ab30
        nop
        andi v1, v0, 0xff
        addiu a0, zero, 1
        bne v1, a0, cend
        nop
        lui a0, %hi(state)
        addiu a0, a0, %lo(state)
        lw v1, 4(a0)
        addiu v1, v1, 1
        sw v1, 4(a0)
cend:   ld ra, 0(sp)
        jr ra
        addiu sp, sp, 16
tick:   addiu sp, sp, -64
        sd ra, 0(sp)
        sd s0, 8(sp)
        sd s1, 16(sp)
        sd s2, 24(sp)
        sd s3, 32(sp)
        lui s0, %hi(state)
        addiu s0, s0, %lo(state)
        lw s1, 4(s0)
        lw v0, 0(s0)
        lui v1, %hi(0x4eda00)
        addiu v1, v1, %lo(0x4eda00)
        subu v0, v0, v1
        addiu v1, zero, 34
        divu v0, v1
        mflo v0
        sltiu v1, v0, 81
        beq v1, zero, tend
        sll v0, v0, 2
        lui v1, %hi(table)
        addiu v1, v1, %lo(table)
        addu v1, v1, v0
        lw s2, 0(v1)
        beq s2, zero, tend
        nop
next:   lhu v0, 0(s2)
        sltu v1, s1, v0
        bne v1, zero, tend
        lhu v0, 2(s2)
        sltu v1, s1, v0
        bne v1, zero, found
        nop
        b next
        addiu s2, s2, 16
found:  jal 0x132910
        nop
        jal 0x132a70
        addiu a0, zero, 2
        jal line
        addiu s0, s2, 4
        jal line
        addiu s0, s2, 10
tend:   ld ra, 0(sp)
        ld s0, 8(sp)
        ld s1, 16(sp)
        ld s2, 24(sp)
        ld s3, 32(sp)
        addiu sp, sp, 64
        j 0x460850
        nop
line:   addiu sp, sp, -32
        sd ra, 0(sp)
        sd s1, 8(sp)
        lhu v0, 0(s0)
        beq v0, zero, lend
        lui s1, %hi(pass)
        addiu s1, s1, %lo(pass)
lpass:  lbu a0, 2(s1)
        addu a1, a0, zero
        jal 0x132b90
        addu a2, a0, zero
        lb v0, 0(s1)
        lb v1, 1(s1)
        lhu a0, 0(s0)
        lhu a1, 2(s0)
        addu a0, a0, v0
        jal 0x132c40
        addu a1, a1, v1
        lhu a0, 4(s0)
        lui v0, %hi(texts)
        addiu v0, v0, %lo(texts)
        sll a0, a0, 1
        jal 0x133a80
        addu a0, a0, v0
        lbu v0, 3(s1)
        beq v0, zero, lpass
        addiu s1, s1, 4
lend:   ld ra, 0(sp)
        ld s1, 8(sp)
        jr ra
        addiu sp, sp, 32
wide:   addiu sp, sp, -112
        sd ra, 96(sp)
        sd s0, 104(sp)
        jal 0x1265f0
        addu s0, a0, zero
        addu a0, s0, zero
        addu a1, sp, zero
        addiu a2, sp, 66
        lui a3, %hi(widetab)
        addiu a3, a3, %lo(widetab)
wnext:  lbu v0, 0(a0)
        beq v0, zero, wback
        sltiu v1, v0, 0x80
        bne v1, zero, wone
        addiu v0, v0, -32
        lbu v0, 0(a0)
        lbu v1, 1(a0)
        b wput
        addiu a0, a0, 2
wone:   sll v0, v0, 1
        addu v0, v0, a3
        lbu v1, 1(v0)
        lbu v0, 0(v0)
        addiu a0, a0, 1
wput:   sb v0, 0(a1)
        sb v1, 1(a1)
        addiu a1, a1, 2
        bne a1, a2, wnext
        nop
wback:  sb zero, 0(a1)
        addu a0, s0, zero
        addu a1, sp, zero
wcopy:  lbu v0, 0(a1)
        sb v0, 0(a0)
        addiu a0, a0, 1
        bne v0, zero, wcopy
        addiu a1, a1, 1
        ld ra, 96(sp)
        ld s0, 104(sp)
        jr ra
        addiu sp, sp, 112
reveal: lui at, 0x200
        lbu v0, -0x7c81(at)
        beq v0, zero, rdone
        addu a0, a3, zero
        addiu t0, zero, 4
        addu t1, zero, zero
rnext:  lbu v0, 0(a0)
        beq v0, zero, rcmp
        addiu a0, a0, 1
        addiu at, zero, 10
        bne v0, at, rchar
        sltiu at, v0, 0x80
        addiu t0, t0, -1
        beq t0, zero, rcmp
        nop
rchar:  bne at, zero, rnext
        addiu t1, t1, 1
        b rnext
        addiu a0, a0, 1
rcmp:   slt at, v1, t1
        beq at, zero, rdone
        nop
        addu v1, t1, zero
rdone:  sh v1, 0x42(s0)
        jr ra
        addu a0, v1, zero
        .align 4
state:  .word 0x4eda00, 0
pass:   .byte -2, 0, 0, 0
        .byte 2, 0, 0, 0
        .byte 0, -2, 0, 0
        .byte 0, 2, 0, 0
        .byte -1, -1, 0, 0
        .byte 1, 1, 0, 0
        .byte 0, 0, 0xf0, 1
"""
WIDE = ''.join({"'": '\u2019', '"': '\u201d', '-': '\uff0d', '~': '\uff5e', '\\': '\uff3c', ' ': '\u3000'}.get(chr(c), chr(c + 0xFEE0)) for c in range(32, 127)).encode('cp932')
ASM += 'widetab:\n' + ''.join('        .byte ' + ', '.join(map(str, WIDE[i:i + 16])) + '\n' for i in range(0, 190, 16))
def width(s, tab): return sum(tab[ord(c) - 32][1] for c in s)
def two(t, tab):
    """best split into one or two lines"""
    if '\n' in t: return t.split('\n')
    if width(t, tab) <= MAXW: return [t]
    w = t.split(' '); c = [(' '.join(w[:i]), ' '.join(w[i:])) for i in range(1, len(w))]
    return list(min(c, key=lambda p: max(width(p[0], tab), width(p[1], tab)) + (0 if width(p[0], tab) <= width(p[1], tab) else 15)))
def build(tab):
    """-> (overlay patches [(address, word)], segment bytes, warnings)"""
    p = os.path.join(ROOT, 'script', 'subs', 'movies.json'); M = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    ov = open(os.path.join(ROOT, 'work', 'mkd', '0001.bin'), 'rb').read(); names = []; warn = []
    for i in range(81):
        n = ov[LIST - 0x280000 + 34 * i:][:34].split(b'\0')[0].decode(); q = n.split('\\'); names.append(q[-2] + '_' + q[-1].split('.')[0])
    texts = bytearray(b'\0\0'); at = {}; cues = bytearray(); table = [0] * 81
    def put(s):
        if s not in at:
            if len(texts) & 1: texts.append(0)
            at[s] = len(texts) // 2; texts.extend(s.replace('%', '%%').encode('ascii') + b'\0')
        return at[s]
    for i, n in enumerate(names):
        if not M.get(n): continue
        table[i] = len(cues) + 1; last = 0
        for a, b, t in M[n]:
            L = two(t, tab); fa, fb = max(last, round(a * FPS)), round(b * FPS); last = fb
            if len(L) > 2 or max(width(x, tab) for x in L) > MAXW + 30: warn.append(('subs', n, '%.1f' % a, 'too wide', t))
            if fb <= fa: warn.append(('subs', n, '%.1f' % a, 'no time', t)); continue
            y = [BOTTOM - STEP * (len(L) - 1 - k) for k in range(len(L))]; r = [(320 - width(x, tab) // 2, yy, put(x)) for x, yy in zip(L, y)] + [(0, 0, 0)]
            cues += struct.pack('<2H6H', fa, fb, *r[0], *r[1])
        cues += struct.pack('<8H', 0xFFFF, 0xFFFF, 0, 0, 0, 0, 0, 0)
    code, lab = assemble(ASM, origin=ORG, extern={'table': 0x5A0000, 'texts': 0x5A0000}, ee=True)
    T = (ORG + len(code) + 15) & ~15; C = T + 324 + 12; X = C + len(cues)
    code, lab = assemble(ASM, origin=ORG, extern={'table': T, 'texts': X}, ee=True)
    seg = code.ljust(T - ORG, b'\0') + struct.pack('<81I', *[v and C + v - 1 for v in table]) + bytes(12) + bytes(cues) + bytes(texts)
    assert ORG + len(seg) <= LIMIT and len(texts) < 131072
    J = lambda l: 0x0C000000 | lab[l] >> 2
    return [(0x360088, J('open')), (0x463920, J('count')), (0x4639A8, J('count')), (0x3600A0, J('tick')), (0x34DE08, J('wide')), (0x40565C, J('wide'))], [(0x4B0770, 0xA6030042, J('reveal')), (0x4B0774, 0x86040042, 0)], seg, warn
# The program's first loop clears 0x15A480-0x1FA0000: the same 11 instructions, but skipping 0x5B0000-0x680000 (ours)
CLEAR = """
        lui v0, 0x16
        lui v1, 0x1fa
        addiu v0, v0, -23424
        lui a0, 0x5b
clr:    sq zero, 0(v0)
        addiu v0, v0, 16
        bne v0, a0, skip
        nop
        lui v0, 0x68
skip:   bne v0, v1, clr
        nop
"""
def start(): return [(0x100008, assemble(CLEAR, origin=0x100008, ee=True)[0])]
# MESSAGE_chk_charsize 0x4B0620: size of the next letter. The original skipped all ASCII up to the next Japanese letter, so an English message counted as ONE
# letter and appeared only when the voice was over.
CHARSIZE = """
        lbu v1, 0(a0)
        beq v1, zero, czero
        addu v0, zero, zero
        srl v0, v1, 7
        addiu v0, v0, 1
czero:  jr ra
        nop
"""
def charsize(): return assemble(CHARSIZE, origin=0x4B0620, ee=True)[0]
def elf(seg): return [(FILE_OFF, seg), (PHDR, struct.pack('<8I', 1, FILE_OFF, ORG, ORG, len(seg), (len(seg) + 127) & ~127, 7, 0x10))]
