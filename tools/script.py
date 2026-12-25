"""All game text: extract from work/raw to script/jp/KIND.tsv (id, info, Japanese with \\n), and put English back.
kinds: ev = voiced event lines (SRF), dev = development plans, help = help pages, cmd = command messages, enc = encyclopedia CSV, end = endings.
id = FILE:MEMBER or FILE:MEMBER:NUMBER. apply(d, {(member, number): text}) rebuilds an MRG with members of any length."""
import os, re, struct, sys
from multiprocessing import Pool
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, 'tools'))
import mrg
JA = re.compile('[ぁ-んァ-ヶ一-龠]')
def kind(n):
    return 'ev' if 0x9DF <= n <= 0x13A2 else 'dev' if 0x229 <= n <= 0x328 else 'help' if 0x380 <= n <= 0x3C1 else 'enc' if 0x418 <= n <= 0x59C else 'cmd' if 0x5F5 <= n <= 0x6DD else 'end' if n >= 0x13A5 and not 0x13FD <= n <= 0x1413 else None
def parts(d):
    m = mrg.split(d)
    if not m: return None
    o = m[1] + [len(d)]; return [(a, b) for a, b in zip(o, o[1:])]
def texts(d, k):
    """[(member, number, info, start, end)] of the text pieces, end = its NUL"""
    out = []
    for i, (a, b) in enumerate(parts(d) or ()):
        if k == 'ev':
            if d[a:a + 4] == b'SRF\0':
                l, r, v = struct.unpack_from('<HHH', d, a + 8); out.append((i, 0, 'L%x R%x V%x' % (l, r, v), a + 14, d.index(b'\0', a + 14)))
            continue
        if d[a:a + 4] in (b'PTNS', b'dmmy', b'TX\0\0', b'DMY\0', b'FORM') or b - a > 6000: continue
        p = a; j = 0
        while p < b and d[p] and j < (2 if k == 'help' else 1):
            e = d.find(b'\0', p, b)
            if e < 0: e = b
            try: t = d[p:e].decode('cp932')
            except UnicodeDecodeError: break
            if JA.search(t) and len(t) > 1: out.append((i, j, '', p, e))
            p = e + 1; j += 1
    return out
def one(n):
    k = kind(int(n[:4], 16))
    if not k: return []
    d = open(os.path.join(R, 'work', 'raw', n), 'rb').read(); r = []
    for i, j, info, a, e in texts(d, k):
        t = d[a:e].decode('cp932', 'replace'); z = struct.unpack_from('<I', d, parts(d)[i][0] - 4)[0] if parts(d)[i][0] > 16 else -1
        r.append((k, '%s:%d:%d' % (n[:4], i, j), info, t, z, e - parts(d)[i][0] + 1))
    return r
def members(d):
    """[(offset, data)]: the word before a member is its exact length (padding follows); where it is not, the member runs to the next one"""
    out = []
    for i, (a, b) in enumerate(parts(d)):
        w = struct.unpack_from('<I', d, a - 4)[0]; out.append((a, d[a:a + w] if i and b - a - 24 < w <= b - a or not i and 0 < w <= b - a else d[a:b], 0 < w <= b - a and b - a - 24 < w))
    return out
def apply(d, new):
    """new {(member, number): ASCII text}: rebuild with members of any length. Each member keeps its place modulo 16 and its length word."""
    M = members(d); out = bytearray(d[:M[0][0]]); off = []; end = len(out)
    for i, (a, x, word) in enumerate(M):
        mine = {j: v for q, j, v in ((q, j, v) for (q, j), v in new.items()) if q == i}
        if mine:
            if 'raw' in mine: x = mine['raw']
            elif x[:4] == b'SRF\0': x = bytearray(x[:14] + mine[0].encode('cp932') + b'\0'); struct.pack_into('<I', x, 4, len(x)); x = bytes(x)
            else:
                s = x.split(b'\0')
                for j, v in mine.items(): s[j] = v.encode('cp932')
                x = b'\0'.join(s)
        if i:
            pos = max(end + (4 if word else 0), a if not any(q < i for q, _ in new) else 0)
            while pos % 16 != a % 16: pos += 1
            out += bytes(pos - len(out))
            if word: struct.pack_into('<I', out, pos - 4, len(x))
        else: pos = a; struct.pack_into('<I', out, a - 4, len(x)) if word else None
        off.append(pos); out += x; end = len(out)
    while len(out) % 4: out.append(0)
    struct.pack_into('<I', out, 4, len(out)); struct.pack_into('<%dI' % len(off), out, 12, *off)
    return bytes(out)
if __name__ == '__main__':
    os.makedirs(os.path.join(R, 'script', 'jp'), exist_ok=True)
    with Pool(5) as p: r = [x for v in p.map(one, sorted(os.listdir(os.path.join(R, 'work', 'raw'))), 64) for x in v]
    for k in ('ev', 'dev', 'help', 'cmd', 'enc', 'end'):
        v = [x for x in r if x[0] == k]; open(os.path.join(R, 'script', 'jp', k + '.tsv'), 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%s\t%s\n' % (x[1], x[2], x[3].replace('\\', '\\\\').replace('\r', '\\r').replace('\n', '\\n')) for x in v))
        L = [max(map(len, x[3].replace('\r', '').split('\n'))) for x in v]; N = [x[3].count('\n') + 1 for x in v]
        print(k, len(v), 'pieces', sum(len(x[3]) for x in v), 'chars, unique', len({x[3] for x in v}), sum(map(len, {x[3] for x in v})), '| longest line', max(L), 'most lines', max(N), '| length word = size:', sum(x[4] == x[5] for x in v))
