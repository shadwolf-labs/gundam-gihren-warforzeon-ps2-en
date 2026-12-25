"""Menu and system strings of the overlay (MKD file 0001, loaded at 0x280000). The ELF's symbol table gives every string's exact size, its relocation table
every pointer to it: strings with a symbol of their own may move (into the room of other moved strings), strings inside tables stay (size = table element).
python tools/ovl.py: script/ovl_addr.tsv (address, room, references) -> script/jp/ovl.tsv (the same + the Japanese); addresses are the ids."""
import bisect, os, struct, functools
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); BASE = 0x280000; DATA, END = 0x4C6AC0, 0x532B40
@functools.lru_cache(1)
def info():
    """(data, sorted [(address, size, name)] of data symbols, {address: [('w', where) | ('hl', lui, lo)]})"""
    e = open(os.path.join(R, 'work', 'disc', 'SLPS_251.20'), 'rb').read(); d = open(os.path.join(R, 'work', 'mkd', '0001.bin'), 'rb').read()
    W = lambda a: struct.unpack_from('<I', d, a - BASE)[0]; sh = struct.unpack_from('<I', e, 32)[0]; n = struct.unpack_from('<H', e, 48)[0]
    S = [struct.unpack_from('<10I', e, sh + 40 * i) for i in range(n)]; s = [x for x in S if x[1] == 2][0]; st = S[s[6]][4]; D = []
    for i in range(s[5] // 16):
        nm, v, z = struct.unpack_from('<III', e, s[4] + 16 * i)
        if DATA <= v < END and z: D.append((v, z, e[st + nm:e.index(b'\0', st + nm)].decode('latin1')))
    ref = {}; hist = {}
    for i in range(777576 // 8):
        a, inf = struct.unpack_from('<II', e, 0x611BD0 + 8 * i); t = inf & 255; k = inf >> 8
        if t == 2: ref.setdefault(W(a), []).append(('w', a))
        elif t == 5: hist.setdefault(k, []).append((a, W(a)))
        elif t == 6:
            w = W(a); h, x = [q for q in hist[k] if q[1] >> 16 & 31 == w >> 21 & 31][-1]; lo = w & 0xFFFF
            ref.setdefault(((x & 0xFFFF) << 16) + (lo - 65536 if lo & 0x8000 else lo), []).append(('hl', h, a))
    return d, sorted(D), ref
def room(a, ids=None):
    """(bytes available in place, may it move, end of its symbol)"""
    d, D, ref = info(); i = bisect.bisect_right(D, (a, 1 << 40, '')) - 1; v, z, _ = D[i]; o = a - BASE; L = d.index(b'\0', o) - o + 1
    if v == a and z <= L + 3:
        nxt = D[i + 1][0] if i + 1 < len(D) else END
        return max(z, min(nxt - a, z + 7)), a in ref and not any(a < q < a + z for q in ref if a < q < a + 512), nxt
    end = v + z if a < v + z else a + L; p = o + L
    while p + BASE < end and d[p] == 0 and (p + BASE) not in ref: p += 1
    if ids: p = min([p] + [q - BASE for q in ids if a < q])
    return p - o, False, end
def pair(a):
    """a string inside a unit of several ("title NUL description NUL", one symbol, one pointer): (address, size) of the unit, else None"""
    d, D, ref = info(); i = bisect.bisect_right(D, (a, 1 << 40, '')) - 1; v, z, n = D[i]; x = d[v - BASE:v - BASE + z].rstrip(b'\0')
    return (v, z) if n[0] == '@' and v in ref and a < v + z and 0 < x.count(b'\0') < 6 and b'\0\0' not in x and not any(q in ref for q in range(v + 1, v + z)) else None
def apply(new, spare=()):
    """{address: bytes without NUL} -> (new file 0001, report). spare = [(address, size)] extra free room."""
    d, D, ref = info(); out = bytearray(d); hold = []; free = [list(x) for x in spare]; bad = []; ids = sorted(new); units = {}
    def move(a, x, r): hold.append((a, x)); free.append([a, r])
    for a in ids:
        u = pair(a)
        if u: units.setdefault(u, {})[a] = new[a]; continue
        x = new[a] + b'\0'; j = bisect.bisect_right(ids, a); r, mv, _ = room(a, ids[j:j + 1])
        if len(x) <= r: out[a - BASE:a - BASE + r] = x.ljust(r, b'\0')
        elif mv: move(a, x, r)
        else: bad.append((a, len(x), r, new[a]))
    for (v, z), m in units.items():
        p = v; x = b''
        S = d[v - BASE:v - BASE + z].rstrip(b'\0').split(b'\0')
        for k, s in enumerate(S):  # the program finds the second text at a fixed distance: keep each one's length, except the last
            e = m.get(p, s)
            if k < len(S) - 1:
                if len(e) > len(s): bad.append((p, len(e), len(s), e))
                e = e.ljust(len(s))
            x += e + b'\0'; p += len(s) + 1
        if len(x) <= z: out[v - BASE:v - BASE + z] = x.ljust(z, b'\0')
        else: move(v, x, z)
    # neighbouring strings that fit may move too: when room runs out, put the shortest-filled ones in the pool as well
    need = sum(len(x) + 3 for _, x in hold) * 2; held = {a for a, _ in hold}
    for a in ids:
        if sum(f[1] for f in free) > need: break
        if a in held or pair(a) or not room(a)[1]: continue
        r = room(a)[0]; x = new[a] + b'\0'
        if r >= 32 and r - len(x) >= 12: move(a, x, r); out[a - BASE:a - BASE + r] = bytes(r)
    free.sort(); m = []
    for f in free:
        if m and m[-1][0] + m[-1][1] >= f[0]: m[-1][1] = f[0] + f[1] - m[-1][0]
        else: m.append(f)
    free = m
    pool = {}
    for a, x in sorted(hold, key=lambda q: -len(q[1])):
        if x not in pool:
            f = min((f for f in free if f[1] - (-f[0] % 4) >= len(x)), key=lambda f: f[1], default=None)
            if not f: bad.append((a, len(x), 0, new[a])); continue
            p = -f[0] % 4; pool[x] = f[0] + p; out[f[0] + p - BASE:f[0] + p - BASE + len(x)] = x; f[1] -= p + len(x); f[0] += p + len(x)
        t = pool[x]
        for q in ref[a]:
            if q[0] == 'w': struct.pack_into('<I', out, q[1] - BASE, t)
            else: struct.pack_into('<H', out, q[1] - BASE, (t + 0x8000) >> 16); struct.pack_into('<H', out, q[2] - BASE, t & 0xFFFF)
    return bytes(out), bad, len(hold), sum(f[1] for f in free)
if __name__ == '__main__':
    d = info()[0]; os.makedirs(os.path.join(R, 'script', 'jp'), exist_ok=True)
    with open(os.path.join(R, 'script', 'jp', 'ovl.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        for l in open(os.path.join(R, 'script', 'ovl_addr.tsv'), encoding='utf-8'):
            p = int(l.split('\t')[0], 16) - BASE; t = d[p:d.index(b'\0', p)].decode('cp932', 'replace')
            f.write(l.rstrip('\n') + '\t' + t.replace('\\', '\\\\').replace('\n', '\\n').replace('\r', '\\r').replace('\t', '\\t') + '\n')
