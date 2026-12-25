"""Whole build: script/en/*.json -> test_j.iso (rebuilt in place). python -X utf8 tools/build.py [check]   (check = no disc)"""
import glob, json, os, re, sys, unicodedata
from multiprocessing import Pool
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.join(R, 'tools')]
import latin, ovl, pics, script, struct, subs, tables
RAW = lambda n: open(os.path.join(R, 'work', 'raw', '%04x.bin' % n), 'rb').read()
CODE = re.compile(r'%[0-9*]*(?:\.\d+)?[a-zA-Z]|\*\d?[a-zA-Z]')
# kind: (font type, line width in pixels, most lines)
FIT = {'ev': (2, 550, 9), 'dev': (2, 368, 10), 'help': (2, 560, 14), 'cmd': (2, 560, 14), 'enc': (2, 264, 12), 'end': (2, 480, 60)}
def width(s, tab): return sum(tab[ord(c) - 32][1] if c < '\x7f' else 22 for c in s)  # full-width signs (％) keep the game's own glyph
def wrap(t, tab, w):
    """w = width in pixels, or a function line number -> width"""
    out = []; W = w if callable(w) else lambda i: w
    for para in t.split('\n'):
        ind = re.match(r'(- |\d+\. )?', para).group(0); cur = ''
        for word in para.split(' '):
            if cur and width(cur + ' ' + word, tab) > W(len(out)): out.append(cur); cur = (' ' * (2 if ind == '- ' else 0)) + word
            else: cur = cur + ' ' + word if cur else word
        out.append(cur)
    return out
def page(f, a, w, ml, cache={}):
    """help and mission pages: (width per line, most lines). Member 0 has 8 numbers per page: picture?, 0, place (1 = top right, 0 = bottom), 0, width, height"""
    if f not in cache: d = RAW(f); m = list(script.members(d)) if d[:3] == b'MRG' else []; cache[f] = m[0][1] if m and any(x[1][:4] == b'PTNS' for x in m) else b''
    h = cache[f][(a - 1) // 3 * 16:(a - 1) // 3 * 16 + 16]
    if len(h) < 16: return w, ml
    on, _, right, _, pw, ph, _, _ = struct.unpack('<8h', h)
    if on != 1 or right not in (0, 1) or not 0 < pw < 600: return w, ml
    if right: n = -(-(ph + 6) // 22); return (lambda i: 553 - pw if i < n else w), ml
    return w, (308 - ph - 16) // 22 + 1
def bare(k, t):
    """a Japanese text as the key for its English: without the game's own line breaks"""
    if k == 'enc': return re.match(r'(.*,)"([^"]*)"?$', t)[2].replace('\\\\n', '')
    return t.replace('\\n', '') if k == 'ev' else t.replace('\\r', '') if k == 'end' else t
def english():
    """{kind: {Japanese: English}} from script/en/KINDn.json (id: English); each different Japanese text is translated once"""
    en = {}; names = dict(l.rstrip('\n').split('\t') for l in open(os.path.join(R, 'script', 'names.tsv'), encoding='utf-8')); J = {}
    for f in sorted(glob.glob(os.path.join(R, 'script', 'en', '*.json'))):
        b = os.path.basename(f)[:-5]; k = re.sub(r'\d', '', b)
        if k not in ('ev', 'dev', 'help', 'cmd', 'enc', 'end', 'ovl') or b == 'ovl4': continue
        if k not in J: J[k] = {r[0]: r[-1] for r in jp(k)}
        for i, e in json.load(open(f, encoding='utf-8')).items():
            if e: en.setdefault(k, {})[bare(k, J[k][i])] = e
    en.setdefault('ovl', {}).update(names); return en
def jp(k): return [l.rstrip('\n').split('\t') for l in open(os.path.join(R, 'script', 'jp', k + '.tsv'), encoding='utf-8')]
def one(a):
    n, new = a; return n, script.apply(RAW(n), new)
def main(check):
    en = english(); warn = []; files = {}
    fonts, tabs = latin.build([RAW(2), RAW(0x13FD)])
    fp = os.path.join(R, 'script', 'en', 'encfields.json'); fields = json.load(open(fp, encoding='utf-8')) if os.path.exists(fp) else {}
    for k, (ft, w, ml) in FIT.items():
        T = en.get(k, {}); miss = 0; tab = tabs[ft]
        for i, _, t in jp(k):
            key = t.replace('\\n', '') if k == 'ev' else t.replace('\\r', '') if k == 'end' else t; head = ''
            if k == 'enc':
                m = re.match(r'(.*,)"([^"]*)"?$', t); head = re.sub(r'"([^"]*)"', lambda q: '"%s"' % fields.get(q[1], q[1]), m[1]); key = m[2].replace('\\\\n', '')
            e = T.get(key)
            if e is None: miss += 1; continue
            f, a, b = i.split(':'); w2, ml2 = page(int(f, 16), int(a), w, ml) if k in ('help', 'cmd') else (w, ml); L = wrap(e, tab, w2)
            if len(L) > ml2: warn.append((k, i, '%d lines (most %d)' % (len(L), ml2), e))
            if k == 'ev' and len('\n'.join(L)) > 490: warn.append((k, i, 'over 490 bytes', e[:50]))
            if k == 'end': L = [' ' * max(0, (w - width(x, tab)) // 2 // tab[0][1]) + x if re.fullmatch(r'-.*-', x) else x for x in L]
            s = ('\\n' if k == 'enc' else '\r\n' if k == 'end' else '\n').join(L)
            if k == 'enc': s = head + '"' + s + '"'
            files.setdefault(int(f, 16), {})[int(a), int(b)] = s
        print(k, 'untranslated pieces', miss)
    whole = {}
    for n, v in pics.build().items():
        d = RAW(n)
        if d[:4] == b'PTNS': whole[n] = v[0][0]; continue
        off = [a for a, *_ in script.members(d)]
        for b, (p, _) in v.items(): files.setdefault(n, {})[off.index(b), 'raw'] = p
    T, m = tables.build(RAW); warn += [('table', *x) for x in m]
    for n, v in T.items(): files.setdefault(n, {}).update(v)
    print('pictures', len(whole), 'whole files')
    new = {}; short = {}; miss = []; un = lambda s: s.replace('\\n', '\n').replace('\\\\', '\\')
    for a, _, _, t in jp('ovl'):
        e = en['ovl'].get(t)
        if e is None and re.fullmatch('[Ａ-Ｚ０-９：－　 ]+', t): e = unicodedata.normalize('NFKC', t)
        if e is None: miss.append(t); continue
        if sorted(CODE.findall(t)) != sorted(CODE.findall(e)): warn.append(('ovl', a, 'codes differ', t[:40] + ' | ' + e[:40]))
        new[int(a, 16)] = e.encode('cp932' if '％' in e else 'ascii')
    # short words the extraction skipped, or texts that need another English at one address: script/en/addr.json (at most 7 letters)
    for a, e in json.load(open(os.path.join(R, 'script', 'en', 'addr.json'), encoding='utf-8')).items():
        if len(e) > 7: assert int(a, 16) in new, a; new[int(a, 16)] = e.encode('ascii')  # longer ones: only where the extraction knows the string
        else: short[int(a, 16)] = e; new.pop(int(a, 16), None)
    o, bad, moved, left = ovl.apply(new); print('ovl', len(new), 'strings, moved', moved, 'free bytes left', left, 'untranslated', len(miss))
    warn += [('ovl', '%x' % a, 'too long: %d of %d' % (n, r), x.decode()) for a, n, r, x in bad]
    P, more, seg, w = subs.build(tabs[2]); warn += w; o = bytearray(o)
    org = open(os.path.join(R, 'work', 'mkd', '0001.bin'), 'rb').read()
    for a, e in short.items():
        i = a - 0x280000; k = org.index(b'\0', i) - i; assert a % 8 == 0 and k < 8 and not any(org[i + k:i + 8]), hex(a)
        o[i:i + 8] = e.encode('ascii').ljust(8, b'\0')
    # program changes in the overlay: address, was, now
    for a, was, now in ((0x34DE10, 0x24020020, 0x24020022), (0x405664, 0x24020020, 0x24020022),   # save title: line break after 17 letters
        (0x3507D4, 0x91420001, 0x24020000), (0x3507E0, 0x254A0002, 0x254A0001),   # name entry: one byte a letter; no accent marks (their cells are plain letters now); letters nearer the middle of their cells
        (0x350A38, 0x24040001, 0x24040000), (0x350A68, 0x24040002, 0x24040000), (0x350A88, 0x24040003, 0x24040000), (0x350AC8, 0x24040004, 0x24040000), (0x3513BC, 0x24440004, 0x24440008), (0x351DD8, 0x2445D452, 0x2445D491), (0x351DF0, 0x2445D455, 0x2445D491),
        (0x3F5210, 0x3C030050, 0x08000000 | 0x3F46F0 >> 2), (0x3F5214, 0x2463B3E0, 0),   # development proposals: putting ranks into the text hangs on ASCII; a plain copy instead
                        (0x3F70D0, 0x27BDFFF0, 0x08000000 | 0x3F6FE0 >> 2), (0x3F70D4, 0x7FBF0000, 0),   # the same in the plan names of the confirmation boxes
                        (0x3FB98C, 0x2402000D, 0x28620080), (0x3FB990, 0x10620005, 0x14400005)):         # confirmation texts are copied two bytes at a time: one for ASCII, so that *h etc. are found anywhere
        assert struct.unpack_from('<I', o, a - 0x280000)[0] == was, hex(a); struct.pack_into('<I', o, a - 0x280000, now)
    # voiced messages (subs.reveal, subs.CHARSIZE); skipping types 4 letters a frame; voice off: time per letter for English text, which has over twice the letters
    for a, was, now in more + [(0x4B080C, 0x24630001, 0x24630004), (0x4B049C, 0x00041843, 0x00041883), (0x4B04B4, 0x00031840, 0), (0x4B04C4, 0x00041880, 0x00041840), (0x4B04C8, 0x00641821, 0),
                               (0x4B04D8, 0x00041880, 0x00041840), (0x4B04DC, 0x00641821, 0), (0x4B04F0, 0x00041880, 0x00041840), (0x4B04F4, 0x00641821, 0)]:
        v = struct.unpack_from('<I', o, a - 0x280000)[0]; assert v == was, (hex(a), hex(v)); struct.pack_into('<I', o, a - 0x280000, now)
    x = subs.charsize(); assert len(x) <= 0x38; o[0x4B0620 - 0x280000:0x4B0620 - 0x280000 + len(x)] = x
    for i, c in enumerate("ABCDEabcdeFGHIJfghijKLMNOklmnoPQRSTpqrstUVWXYuvwxyZ.-'!z?&, "): o[0x4ED3E0 - 0x280000 + 3 * i:0x4ED3E3 - 0x280000 + 3 * i] = c.encode() + b'\0\0'   # name entry letters; the last one = Square (space), its cell shows END
    print('movie subtitles', len(seg), 'bytes')
    for a, x in P: assert o[a - 0x280000 + 3] == 0x0C; struct.pack_into('<I', o, a - 0x280000, x)
    with open(os.path.join(R, 'work', 'warn.txt'), 'w', encoding='utf-8') as f: f.write(''.join('\t'.join(map(str, x)) + '\n' for x in warn))
    print(len(warn), 'warnings in work/warn.txt'); assert not check or True
    if check: return
    import disc
    with Pool(5) as p: F = dict(p.imap_unordered(one, files.items(), 32))
    open(os.path.join(R, 'work', 'ovl_built.bin'), 'wb').write(o); F.update(whole); F[2], F[0x13FD] = fonts; F[1] = bytes(o)
    import pickle; pickle.dump(F, open(os.path.join(R, 'work', 'built.pkl'), 'wb'))
    disc.write(files=F, elf=latin.patches(tabs) + [tables.WIDE] + subs.start(), plain=(1,), raw=subs.elf(seg)); print('test_j.iso written,', len(F), 'files')
if __name__ == '__main__': main('check' in sys.argv)
