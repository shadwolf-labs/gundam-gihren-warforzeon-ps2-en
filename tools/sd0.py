"""SD0 packing (PS_DecSlide 0x12C690): "SD0\\0", u32 packed size (whole file), u32 unpacked size, then flag bytes (low bit first):
0 = a plain byte; 1 = two bytes b0 b1, code b0 & 15: 2 = plain run of (b0>>4 | b1<<4) + 18, 1 = byte b1 x (b0>>4) + 3,
0 = copy from (b0>>4 | b1<<4) back, length next byte + 16, 3-15 = copy of that length."""
import struct
def unpack(d):
    assert d[:4] == b'SD0\0'
    n = struct.unpack_from('<I', d, 8)[0]; o = bytearray(); p = 12
    while len(o) < n:
        f = d[p]; p += 1
        for _ in range(8):
            if len(o) >= n: break
            if not f & 1: o.append(d[p]); p += 1
            else:
                a, b = d[p], d[p + 1]; p += 2; c = a & 15; v = a >> 4 | b << 4
                if c == 2: o += d[p:p + v + 18]; p += v + 18
                elif c == 1: o += bytes([b]) * ((a >> 4) + 3)
                else:
                    if c == 0: c = d[p] + 16; p += 1
                    s = len(o) - v
                    if v >= c: o += o[s:s + c]
                    else:
                        for i in range(c): o.append(o[s + i])
            f >>= 1
    assert len(o) == n, (len(o), n)
    return bytes(o)
_dll = None
def pack(d, depth=0):
    """smallest packing (sd0pack.c, built with clang/gcc)"""
    global _dll
    import ctypes, os
    if not _dll: _dll = ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sd0pack.dll'))
    o = ctypes.create_string_buffer(len(d) + len(d) // 8 + 64); n = _dll.sd0_pack(bytes(d), len(d), o)
    return b'SD0\0' + struct.pack('<II', n, len(d)) + o.raw[12:n]
def pack_py(d, depth=48):
    """Lazy LZ; never larger windows or lengths than the game's own code allows."""
    n = len(d); last = {}; prev = [-1] * n; toks = []; i = 0
    def add(k):
        if k + 3 <= n: q = d[k:k + 3]; prev[k] = last.get(q, -1); last[q] = k
    def find(k):
        best = 0; at = 0; q = last.get(d[k:k + 3], -1) if k + 3 <= n else -1; m = min(271, n - k); t = depth
        while q >= 0 and k - q <= 4095 and t:
            if d[q + best] == d[k + best] if best < m else False:
                l = 3
                while l < m and d[q + l] == d[k + l]: l += 1
                if l > best: best, at = l, k - q
                if best == m: break
            q = prev[q]; t -= 1
        r = 1; c = d[k]
        while r < 18 and k + r < n and d[k + r] == c: r += 1
        if r >= 3 and r >= best: return r, 0
        return best, at
    nxt = None
    while i < n:
        l, a = nxt or find(i); add(i); nxt = None
        if l >= 3:
            if l < 32 and i + 1 < n:
                nxt = find(i + 1)
                if nxt[0] > l + 1: toks.append(d[i:i + 1]); i += 1; continue
                nxt = None
            if a == 0: t = bytes([(l - 3) << 4 | 1, d[i]])
            elif l < 16: t = bytes([(a & 15) << 4 | l, a >> 4])
            else: t = bytes([(a & 15) << 4, a >> 4, l - 16])
            toks.append(t)
            for k in range(i + 1, i + l): add(k)
            i += l
        else: toks.append(d[i:i + 1]); i += 1
    out = bytearray()
    for g in range(0, len(toks), 8):
        h = toks[g:g + 8]; out.append(sum(1 << j for j, t in enumerate(h) if len(t) > 1)); out += b''.join(h)
    size = (12 + len(out) + 3) & ~3
    return b'SD0\0' + struct.pack('<II', size, n) + bytes(out) + bytes(size - 12 - len(out))
