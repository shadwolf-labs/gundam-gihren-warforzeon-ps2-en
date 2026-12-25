"""Packs a changed file so that everything unchanged keeps its original packed bytes (sd0_splice in sd0pack.c): keeps the release patch free of game data."""
import ctypes, os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import sd0, script
MKD = os.path.join(os.path.dirname(HERE), 'work', 'mkd')
def same(o, a, a2, n, b, b2, M):
    """o[a:a2] became n[b:b2]: mark equal bytes"""
    x, y = o[a:a2], n[b:b2]
    if len(x) == len(y): i = np.nonzero(x == y)[0]; M[b + i] = a + i; return
    k = min(len(x), len(y)); d = np.nonzero(x[:k] != y[:k])[0]; p = int(d[0]) if len(d) else k
    d = np.nonzero(x[len(x) - k:][::-1] != y[len(y) - k:][::-1])[0]; s = min(int(d[0]) if len(d) else k, k - p)
    M[b:b + p] = np.arange(a, a + p)
    if s: M[b2 - s:b2] = np.arange(a2 - s, a2)
def where(o, n):
    M = np.full(len(n) + 1, -1, np.int32); x, y = np.frombuffer(o, np.uint8), np.frombuffer(n, np.uint8)
    try: P, Q = script.parts(o), script.parts(n)
    except Exception: P = Q = []
    if len(o) != len(n) and P and len(P) == len(Q) and P[0][0] == Q[0][0]:
        P = [0] + [a for a, _ in P] + [len(o)]; Q = [0] + [a for a, _ in Q] + [len(n)]
        for a, a2, b, b2 in zip(P, P[1:], Q, Q[1:]): same(x, a, a2, y, b, b2, M)
    else: same(x, 0, len(o), y, 0, len(n), M)
    return M
def pack(num, new):
    p = open(os.path.join(MKD, '%04x.bin' % num), 'rb').read(); o = sd0.unpack(p)
    if o[:4] == b'SD0\0': p, o = o, sd0.unpack(o)   # the files that were packed twice
    M = where(o, new); sd0.pack(b'abcd'); out = ctypes.create_string_buffer(len(new) + len(new) // 7 + 256)
    k = sd0._dll.sd0_splice(bytes(new), len(new), p, len(o), M.ctypes.data_as(ctypes.POINTER(ctypes.c_int)), out)
    return b'SD0\0' + struct.pack('<II', k, len(new)) + out.raw[12:k]
