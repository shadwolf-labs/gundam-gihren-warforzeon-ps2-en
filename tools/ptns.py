"""Pictures. PTNS file (or MRG member): +8 kind, patterns, groups, group counts..., (padded to 4) then u32 palette block, u32 table of single pictures,
u32 table of group pictures (offsets relative to the table); picture = TX "TX\\0\\0", u32 size, u16 ?, bits at +8, width +10, height +12, pixels at +16.
PL block: +8 colours per palette, +10 number of 32-bit palettes, +12 number of 16-bit ones, colours at +16 (256-colour ones in the PS2's swizzled order)."""
import os, struct, sys
import numpy as np
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, 'tools'))
def palettes(d, p):
    n, a, b = struct.unpack_from('<3H', d, p + 8); q = p + 16; out = []
    for i in range(a + b):
        if i < a: c = np.frombuffer(d, np.uint8, n * 4, q).reshape(n, 4).astype(int); q += n * 4; c = np.concatenate([c[:, :3], np.minimum(255, c[:, 3:] * 255 // 128)], 1)
        else: v = np.frombuffer(d, '<u2', n, q).astype(int); q += n * 2; c = np.stack([(v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3, (v >> 15) * 255], 1)
        if n == 256: c = c.reshape(8, 4, 8, 4)[:, [0, 2, 1, 3]].reshape(256, 4)
        out.append(c.astype(np.uint8))
    return out
def pictures(d, base=0):
    """[(offset of TX, bits, width, height)] of one PTNS at base"""
    k, npt, ng = d[base + 9 - 0], d[base + 9], d[base + 10]; out = []
    size = struct.unpack_from('<I', d, base + 4)[0]; i = d.find(b'TX\0\0', base, base + size)
    while i >= 0:
        s, bits, w, h = struct.unpack_from('<IHHH', d, i + 4)
        if bits in (4, 8, 16, 24, 32) and 0 < w <= 1024 and 0 < h <= 1024 and s >= w * h * bits // 8: out.append((i, bits, w, h)); i += max(16, s - 16)
        i = d.find(b'TX\0\0', i + 1, base + size)
    return out
def pixels(d, t):
    i, bits, w, h = t; b = np.frombuffer(d, np.uint8, w * h * bits // 8, i + 16)
    if bits == 4: return np.stack([b & 15, b >> 4], 1).reshape(h, w)
    if bits == 8: return b.reshape(h, w)
    if bits == 16: return b.view('<u2').reshape(h, w)
    return b.reshape(h, w, bits // 8)
def image(d, base, t, pal=0):
    px = pixels(d, t); po = struct.unpack_from('<I', d, base + 8 + ((d[base + 10] + 3 + (0 if d[base + 8] == 0 else sum(d[base + 11:base + 11 + d[base + 10]])) + 3) & ~3))[0]
    if t[1] <= 8:
        P = palettes(d, base + po) if po and d[base + po:base + po + 2] == b'PL' else []
        P = [p for p in P if len(p) >= (1 << t[1])] or [np.stack([np.arange(256) * (17 if t[1] == 4 else 1)] * 3 + [np.full(256, 255)], 1).astype(np.uint8)]
        return Image.fromarray(P[min(pal, len(P) - 1)][px], 'RGBA')
    if t[1] == 16: v = px.astype(int); return Image.fromarray(np.stack([(v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3, np.full(v.shape, 255)], 2).astype(np.uint8), 'RGBA')
    return Image.fromarray(px[:, :, :3], 'RGB').convert('RGBA')
def bases(d):
    import re
    return [m.start() for m in re.finditer(b'PTNS', d) if m.start() % 16 == 0 and struct.unpack_from('<I', d, m.start() + 4)[0] <= len(d) - m.start() + 16]
def dec0(d, p):
    """CMP0 (PS_DecZero 0x12C250): "CMP0", u32 packed size, u32 unpacked size, then pairs: u8 zeros, u8 count + that many bytes"""
    n = struct.unpack_from('<I', d, p + 8)[0]; q = p + 12; o = bytearray()
    while len(o) < n:
        o += bytes(d[q]); q += 1
        if len(o) >= n: break
        c = d[q]; q += 1; o += d[q:q + c]; q += c
    return bytes(o)
def enc0(x):
    """bytes -> CMP0"""
    o = bytearray(); i = 0; n = len(x)
    while i < n:
        z = 0
        while z < 255 and i + z < n and x[i + z] == 0: z += 1
        i += z; o.append(z)
        if i >= n: break
        j = i
        while j < n and j - i < 255 and not (x[j] == 0 and x[j:j + 3] == b'\0\0\0'[:max(1, min(3, n - j))]): j += 1
        o.append(j - i); o += x[i:j]; i = j
    while len(o) % 4: o.append(0)
    return b'CMP0' + struct.pack('<II', len(o) + 12, n) + bytes(o)
def slots(d, base):
    """[(place of the offset word, offset of the picture, packed?)] of the PTNS at base: singles then groups"""
    g = d[base + 10]; p = base + 8 + ((3 + g + (sum(d[base + 11:base + 11 + g]) if d[base + 8] else 0) + 3) & ~3); A, B, C = struct.unpack_from('<3I', d, p); out = []
    size = struct.unpack_from('<I', d, base + 4)[0]; tabs = sorted(x for x in (A, B, C, size) if x)
    for T in (B, C):
        if not T: continue
        first = None; i = 0
        while first is None or i * 4 < first:
            o = struct.unpack_from('<I', d, base + T + 4 * i)[0]
            if o == 0 or base + T + o >= base + size: break
            first = o if first is None else min(first, o); m = d[base + T + o:base + T + o + 4]
            if m not in (b'TX\0\0', b'CMP0'): break
            out.append((base + T + 4 * i, base + T + o, m == b'CMP0', T == C)); i += 1
    return out
def pal(d, base):
    g = d[base + 10]; p = base + 8 + ((3 + g + (sum(d[base + 11:base + 11 + g]) if d[base + 8] else 0) + 3) & ~3); A = struct.unpack_from('<I', d, p)[0]
    return palettes(d, base + A) if A and d[base + A:base + A + 2] == b'PL' else []
def picture(d, base, slot, palno=0):
    x = dec0(d, slot[1]) if slot[2] else d[slot[1]:]; bits, w, h = struct.unpack_from('<HHH', x, 8); px = pixels(x, (0, bits, w, h))
    if bits <= 8:
        P = [p for p in pal(d, base) if len(p) >= 1 << bits] or [np.stack([np.arange(256) * (17 if bits == 4 else 1)] * 3 + [np.full(256, 255)], 1).astype(np.uint8)]
        return Image.fromarray(P[min(palno, len(P) - 1)][px], 'RGBA'), bits
    return image(x, 0, (0, bits, w, h)) if bits == 16 else Image.fromarray(px[:, :, :3], 'RGB').convert('RGBA'), bits
