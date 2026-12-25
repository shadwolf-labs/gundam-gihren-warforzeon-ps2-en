"""script/subs/movies.txt + word times (work/asr/large-v3) -> script/subs/movies.json. python -X utf8 -I tools/subtime.py"""
import json, os, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); out = {}; name = None; bad = 0; fixed = set()
for l in open(os.path.join(R, 'script', 'subs', 'movies.txt'), encoding='utf-8'):
    l = l.rstrip('\n')
    if not l or l[0] == '#' and l[1] != '#': continue
    if l.startswith('## '):
        name = l[3:]; out[name] = []; at = 0; text = ''; T = []
        for s in json.load(open(os.path.join(R, 'work', 'asr', 'large-v3', name + '.json'), encoding='utf-8'))['segments']:
            for w in s['words']:
                k = w['word'].replace(' ', ''); text += k; T += [(w['start'], w['end'])] * len(k)
        continue
    a, e = l.split(' | ', 1); a = a.replace(' ', '')
    if a[0] == '=':
        if out[name] and len(out[name][-1]) == 2: out[name][-1].insert(1, None)
        s, z = map(float, a[1:].split('-')); out[name].append([s, z, e]); fixed.add((s, z)); continue
    i = text.find(a, at)
    if i < 0: print(name, 'not found:', a, '| rest:', text[at:at + 40]); bad += 1; continue
    if out[name] and len(out[name][-1]) == 2: out[name][-1].insert(1, T[i - 1][1])
    out[name].append([T[i][0], e]); at = i + 1
    out[name + '#'] = (T, text)
for n in [k for k in out if k[-1] == '#']:
    T, text = out.pop(n); L = out[n[:-1]]
    if L and len(L[-1]) == 2: L[-1].insert(1, None)
    for q in L:
        if q[1] is None:  # to the end of the segment the last line is in
            i = next(j for j, t in enumerate(T) if t[0] == q[0]); m = re.search('[。!?…]', text[i + 4:]); q[1] = T[min(len(T) - 1, i + 4 + m.start()) if m else -1][1]
for n, L in out.items():
    L.sort(key=lambda q: q[0])
    for i, q in enumerate(L):
        if tuple(q[:2]) in fixed: continue
        nx = L[i + 1][0] if i + 1 < len(L) else 1e9; need = max(1.2, len(q[2]) / 17)
        q[0] = round(max(0, q[0] - .1), 2); q[1] = round(min(max(q[1] + .3, q[0] + need), nx - .15), 2)
        c = len(q[2]) / max(.1, q[1] - q[0])
        if c > 24: print(n, q, 'fast: %.0f letters a second' % c)
json.dump(out, open(os.path.join(R, 'script', 'subs', 'movies.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0)
print(len(out), 'movies', sum(map(len, out.values())), 'lines', bad, 'not found')
