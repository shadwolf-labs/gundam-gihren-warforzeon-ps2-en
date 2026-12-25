"""ZZZZZZZ0-4.MKD index: one file table (inside file 0) for all five containers.
usage: mkd.py list | extract
Header: records (u16 first, u16 last, u32 LBA, u32 offset of the table), ended by first = 0xFFFF; table entry = u16 sector, u16 bytes used in the last sector."""
import os, struct, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DISC = os.path.join(ROOT, 'work', 'disc')
def index(head):
    """[(file number, container, sector, size)]"""
    out = []; p = 0; box = 0
    while True:
        a, b, lba, off = struct.unpack_from('<HHII', head, p)
        if a == 0xFFFF: break
        path = os.path.join(DISC, 'ZZZZZZZ%d.MKD' % box); end = os.path.getsize(path) // 2048
        t = [struct.unpack_from('<HH', head, off + 4 * i) for i in range(b - a + 1)]
        for i, (s, r) in enumerate(t):
            n = t[i + 1][0] if i + 1 < len(t) else end
            out.append((a + i, box, s, max(0, (n - s - (1 if r else 0)) * 2048 + r)))
        p += 12; box += 1
    return out
if __name__ == '__main__':
    head = open(os.path.join(DISC, 'ZZZZZZZ0.MKD'), 'rb').read(0x8000)
    ix = index(head); fs = [open(os.path.join(DISC, 'ZZZZZZZ%d.MKD' % i), 'rb') for i in range(5)]
    d = os.path.join(ROOT, 'work', 'mkd'); os.makedirs(d, exist_ok=True)
    for n, b, s, z in ix:
        fs[b].seek(s * 2048)
        if sys.argv[1] == 'extract': open(os.path.join(d, '%04x.bin' % n), 'wb').write(fs[b].read(z))
        else: print('%04x' % n, b, s, z, fs[b].read(min(z, 24)).hex(' '))
