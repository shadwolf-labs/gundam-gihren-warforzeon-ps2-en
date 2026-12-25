"""Every Shift-JIS string in work/raw + the program -> work/text.tsv (file, offset, bytes, text). usage: textscan.py"""
import os, re, sys
from multiprocessing import Pool
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CH = rb'(?:[\x81-\x84\x87-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]|[\x20-\x7e\xa1-\xdf]|\n)'
RUN = re.compile(CH + rb'{2,}')
KANA = re.compile('[ぁ-んァ-ヶー一-龠]')
def real(t):
    """Text and not picture data: mostly kana / common characters."""
    j = KANA.findall(t); k = len(re.findall('[ぁ-んァ-ヶー、。]', t)); odd = len(re.findall('[ｦ-ﾟ]', t))
    return len(j) >= 2 and len(j) * 3 >= len(t.strip()) and odd * 4 <= len(t) and (k * 6 >= len(j) or len(j) <= 12)
def one(n):
    d = open(os.path.join(R, 'work', 'raw', n), 'rb').read(); out = []
    if d[:4] in (b'FORM', b'VAGp', b'IECS'): return out
    for m in RUN.finditer(d):
        e = m.end(); z = d[e:e + 1] in (b'\0', b'')
        try: t = m.group().decode('cp932')
        except UnicodeDecodeError: continue
        if z and real(t): out.append((n[:4], m.start(), len(m.group()), t))
    return out
if __name__ == '__main__':
    with Pool(5) as p: r = [x for v in p.map(one, sorted(os.listdir(os.path.join(R, 'work', 'raw'))), 32) for x in v]
    with open(os.path.join(R, 'work', 'text.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        for a, b, c, t in r: f.write('%s\t%x\t%d\t%s\n' % (a, b, c, t.replace('\n', '\\n')))
    u = {x[3] for x in r}; print(len(r), 'strings', sum(len(x[3]) for x in r), 'chars; unique', len(u), sum(map(len, u)))
