"""Writes changed MKD files and program patches into test_j.iso, in place. Unchanged files keep their packed bytes; a file that outgrows its
sectors pushes the files after it back, using room other changed files gave up (each container keeps its place and size)."""
import os, shutil, struct, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import sd0, splice
from game import ORIGINAL, TEST
ELF_LBA, ELF_SIZE, SEC = 276716, 7142476, 2048
def _pack(a):
    n, raw, room = a; return n, splice.pack(n, raw)   # unchanged contents keep their original packed bytes (small, clean release patch)
def _tight(a):
    n, raw = a; return n, sd0.pack(raw)
def _over(a, b, info, size):
    """sectors too many at the end of the container, and the first file that is pushed back"""
    s = 0; first = None
    for n in range(a, b + 1):
        _, s0, c, _ = info[n]; w = size.get(n, c); w = max(w, c - (s - s0)) if n in size else c; s += w
        if s > s0 + c and first is None: first = n
    return s, first
def write(files, elf=(), plain=(), raw=()):
    """files {number: unpacked bytes}, elf [(address, bytes)], plain = numbers stored unpacked"""
    if not os.path.exists(TEST) or os.path.getsize(TEST) != os.path.getsize(ORIGINAL): shutil.copyfile(ORIGINAL, TEST)
    with open(ORIGINAL, 'rb') as src, open(TEST, 'r+b') as dst:
        src.seek(1000 * SEC); head = bytearray(src.read(11 * SEC)); boxes = []; p = 0
        while True:
            a, b, lba, off = struct.unpack_from('<HHII', head, p)
            if a == 0xFFFF: break
            boxes.append((a, b, lba, off)); p += 12
        info = {}
        for k, (a, b, lba, off) in enumerate(boxes):
            t = [struct.unpack_from('<HH', head, off + 4 * i) for i in range(b - a + 2)]
            for i in range(b - a + 1): info[a + i] = (k, t[i][0], t[i + 1][0] - t[i][0], t[i][1])
        jobs = [(n, r, info[n][2] * SEC) for n, r in files.items() if n not in plain]
        if len(jobs) > 8:
            with Pool(6) as q: packed = dict(q.map(_pack, sorted(jobs, key=lambda j: -len(j[1])), 4))
        else: packed = dict(map(_pack, jobs))
        packed.update({n: files[n] for n in plain if n in files})
        # room: where a container overflows, its smallest grown files are packed as tightly as possible instead
        sec = lambda x: (len(x) + SEC - 1) // SEC; grown = [n for n in packed if n not in plain and sec(packed[n]) > info[n][2]]
        with Pool(6) as q: tight = dict(q.imap_unordered(_tight, [(n, files[n]) for n in grown], 8))
        many = 0
        for k, (a, b, lba, off) in enumerate(boxes):
            end = struct.unpack_from('<H', head, off + 4 * (b - a + 1))[0]; size = {n: sec(packed[n]) for n in packed if a <= n <= b}
            L = sorted((n for n in grown if a <= n <= b and sec(tight[n]) < size[n]), key=lambda n: len(tight[n]))
            while _over(a, b, info, size)[0] > end:
                if not L: raise SystemExit('container %d is full' % k)
                n = L.pop(0); packed[n] = tight[n]; size[n] = sec(tight[n]); many += 1
        print('grown files %d, packed tightly to make room %d' % (len(grown), many))
        moved = 0; touched = {info[n][0] for n in packed}
        for k, (a, b, lba, off) in enumerate(boxes):
            src.seek(lba * SEC); end = struct.unpack_from('<H', head, off + 4 * (b - a + 1))[0]; old = src.read(end * SEC)
            need = {n: (len(packed[n]) + SEC - 1) // SEC if n in packed else info[n][2] for n in range(a, b + 1)}
            spare = sum(max(0, info[n][2] - need[n]) for n in packed if a <= n <= b); grow = sum(max(0, need[n] - info[n][2]) for n in packed if a <= n <= b)
            assert grow <= spare, 'container %d: %d sectors too many' % (k, grow - spare)
            new = bytearray(end * SEC); s = 0; debt = 0
            for n in range(a, b + 1):
                _, s0, c, rem = info[n]; assert s >= s0 or not packed, n
                w = need[n]
                if n in packed:
                    if w < c: back = min(c - w, s - s0); w = c - back   # give back only what earlier files took
                    d = packed[n]; rem = len(d) % SEC or SEC
                    # the stored length is (sectors - 1) * 2048 + rem: spare sectors stay as padding inside the file
                    if (len(d) + SEC - 1) // SEC != w: rem = SEC
                else: d = old[s0 * SEC:(s0 + c) * SEC]
                new[s * SEC:s * SEC + len(d)] = d; moved += s != s0
                struct.pack_into('<HH', head, off + 4 * (n - a), s, rem); s += w
            if s > end:   # late room: take the give-back from files further on failed; pull the whole tail tight instead
                raise SystemExit('container %d: %d sectors over (room lies before the files that grow)' % (k, s - end))
            dst.seek(lba * SEC); dst.write(new)
        dst.seek(1000 * SEC); dst.write(head)
        src.seek(ELF_LBA * SEC); e = bytearray(src.read(ELF_SIZE))
        for ad, by in elf: o = ad - 0x100000 + 0x180; assert 0x180 <= o < 0x5A600; e[o:o + len(by)] = by
        for o, by in raw: assert len(by) <= 32 and o < 0x180 or 0xCC000 <= o and o + len(by) < 0x5F0000; e[o:o + len(by)] = by   # program header; debug data
        dst.seek(ELF_LBA * SEC); dst.write(e)
    print('written: %d files, %d moved, %d program patches' % (len(packed), moved, len(elf)))
