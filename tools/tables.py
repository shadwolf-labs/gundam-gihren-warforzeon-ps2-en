"""Names of weapons, people, areas and arms in the fixed-record tables (scenario data, MRG files): replaced in place, sizes unchanged.
script/tables.tsv: kind <tab> Japanese (as stored, mostly half-width kana) <tab> English. The game widens half-width text before printing it
(CORD_HankakuToZenkaku 0x14ECD0); WIDE is the patch that makes it leave ASCII alone."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path[:0] = [HERE]
import script
WIDE = (0x14EECC, bytes(4))  # was: bne v1, a2 (mode is not 1) -> widen
# member size: (record size, [(kind, offset, field length with the ending zero)])
SHAPE = {24500: (100, [('unit', 25, 20), ('type', 45, 15)]), 12960: (40, [('arm', 10, 21)]), 10296: (66, [('man', 2, 15)]), 22932: (273, [('area', 0, 29)]), 11350: (50, [('plan', 0, 35)])}
FILES = [0x20B, 0x20D, 0x20E, 0x20F, 0x13FB] + list(range(0x13FE, 0x140A))
def build(raw):
    """-> {file: {(member, 'raw'): bytes}}, names without English"""
    T = {}; out = {}; miss = set()
    for l in open(os.path.join(ROOT, 'script', 'tables.tsv'), encoding='utf-8'): k, a, b = l.rstrip('\n').split('\t'); T[k, a.encode('cp932')] = b.encode('ascii')
    for n in FILES:
        for i, m in enumerate(script.members(raw(n))):
            x = bytearray(m[1])
            if len(x) not in SHAPE: continue
            size, F = SHAPE[len(x)]
            for q in range(0, len(x), size):
                for k, o, L in F:
                    s = bytes(x[q + o:q + size]).split(b'\0')[0]
                    if not s: continue
                    e = T.get((k, s))
                    if e is None:
                        if any(c > 127 for c in s): miss.add((k, s.decode('cp932', 'replace')))
                        continue
                    assert len(e) < L and not any(x[q + o + len(s):q + o + L]), (hex(n), i, q, k, s)
                    x[q + o:q + o + L] = e.ljust(L, b'\0')
            if x != m[1]: out.setdefault(n, {})[i, 'raw'] = bytes(x)
    return out, miss
