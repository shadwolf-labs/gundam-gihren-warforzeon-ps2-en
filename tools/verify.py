"""Reads test_j.iso back: every changed file unpacks to what was built, every other file is byte-identical to the original. python tools/verify.py"""
import os, pickle, struct, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import sd0
from game import ORIGINAL, TEST
SEC = 2048
def table(path):
    with open(path, 'rb') as f: f.seek(1000 * SEC); h = f.read(11 * SEC)
    out = {}; p = 0
    while True:
        a, b, lba, off = struct.unpack_from('<HHII', h, p); p += 12
        if a == 0xFFFF: return out
        t = [struct.unpack_from('<HH', h, off + 4 * i) for i in range(b - a + 2)]
        for i in range(b - a + 1): out[a + i] = ((lba + t[i][0]) * SEC, max(0, (t[i + 1][0] - t[i][0] - 1) * SEC + t[i][1]))
def get(path, e):
    with open(path, 'rb') as f: f.seek(e[0]); return f.read(e[1])
def one(a):
    n, e, want, e0 = a; d = get(TEST, e)
    if n == 0: return n, True   # the index itself
    if want is None: return n, d == get(ORIGINAL, e0)
    return n, (d if n == 1 else sd0.unpack(d)) == want
if __name__ == '__main__':
    F = pickle.load(open(os.path.join(HERE, '..', 'work', 'built.pkl'), 'rb')); A, B = table(ORIGINAL), table(TEST); assert A.keys() == B.keys()
    with Pool(6) as q: r = list(q.imap_unordered(one, [(n, B[n], F.get(n), A[n]) for n in B], 16))
    bad = [hex(n) for n, ok in r if not ok]; print(len(r), 'files checked,', len(F), 'changed,', len(bad), 'wrong', bad[:10])
