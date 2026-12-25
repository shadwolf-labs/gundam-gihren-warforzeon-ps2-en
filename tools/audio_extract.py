"""Sound of the movies -> work/audio/movies/DIR_NAME.wav (16 kHz mono, for speech tools)."""
import os, sys, wave, hashlib
from concurrent.futures import ProcessPoolExecutor
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, "ps2")]
import pss, ps2disc
from game import ORIGINAL, ROOT
A = os.path.join(ROOT, "work", "audio", "movies")
def job(j):
    name, off, size = j
    with open(ORIGINAL, "rb") as f: f.seek(off); d = f.read(size)
    v, s, _ = pss.split(d)
    if not s: return name, 0, size, hashlib.md5(v).hexdigest()[:8], '-', None
    i, p = pss.parse_sound_header(s)
    x = np.frombuffer(pss.deinterleave_pcm16(s[p:p + i["data_size"]], i["channels"], i["interleave"]).tobytes(), "<i2").reshape(-1, i["channels"]).mean(1)
    k = np.hanning(9); k /= k.sum(); y = np.convolve(x, k, "same")[::3]
    with wave.open(os.path.join(A, name + ".wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(np.clip(y, -32768, 32767).astype("<i2").tobytes())
    return name, round(len(y) / 16000, 1), size, hashlib.md5(v).hexdigest()[:8], hashlib.md5(s).hexdigest()[:8], i
if __name__ == "__main__":
    os.makedirs(A, exist_ok=True); J = []
    with ps2disc.DiscImage(ORIGINAL) as D:
        for e in D.walk():
            if e.path.upper().endswith(".PSS"): p = e.path.strip("/").split("/"); J.append((p[-2] + "_" + p[-1][:-4], e.lba * 2048, e.size))
    J.sort(key=lambda j: -j[2])
    with ProcessPoolExecutor(5) as ex: R = sorted(ex.map(job, J))
    open(os.path.join(ROOT, "work", "movies.tsv"), "w").write("".join("\t".join(map(str, r)) + "\n" for r in R))
    print(len(R), "movies", round(sum(r[1] for r in R) / 60, 1), "min")
