"""Unpacks every SD0 file of work/mkd into work/raw (several processes at once)."""
import glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sd0
from multiprocessing import Pool
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def one(p):
    d = open(p, 'rb').read()
    try:
        if d[:4] != b'SD0\0': return p, 'plain', 0
        o = sd0.unpack(d)
        while o[:4] == b'SD0\0': o = sd0.unpack(o)   # 88 event files are packed twice on the disc
        open(os.path.join(R, 'work', 'raw', os.path.basename(p)), 'wb').write(o); return p, 'ok', len(o)
    except Exception as e: return p, repr(e), 0
if __name__ == '__main__':
    os.makedirs(os.path.join(R, 'work', 'raw'), exist_ok=True)
    with Pool(6) as q: r = q.map(one, sorted(glob.glob(os.path.join(R, 'work', 'mkd', '*.bin')), key=os.path.getsize, reverse=True), 8)
    print(len(r), 'files,', sum(x[1] == 'ok' for x in r), 'unpacked,', sum(x[2] for x in r), 'bytes'); print([x for x in r if x[1] != 'ok'][:10])
