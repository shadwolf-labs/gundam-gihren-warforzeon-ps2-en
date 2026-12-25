"""MRG archives: "MRG\\0", u32 size (whole file), u32 count, u32 offsets[count] (the first member starts at offsets[0])."""
import struct
def split(d):
    if d[:4] != b'MRG\0': return None
    size, n = struct.unpack_from('<II', d, 4)
    if not 0 < n < 5000 or 12 + 4 * n > len(d): return None
    o = list(struct.unpack_from('<%dI' % n, d, 12))
    return size, o
