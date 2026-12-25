"""Whole script -> script/GihrenPS2_script.xlsx (where used, Japanese, English). python -X utf8 tools/workbook.py. Not for git (game text)."""
import json, os, re, sys, collections
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, 'tools'))
import build
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
P = lambda *a: os.path.join(R, 'script', *a); W = Workbook(); W.remove(W.active)
def sheet(name, head, widths, rows):
    s = W.create_sheet(name); s.append(head); n = 0; none = 0
    for r in rows:
        s.append([re.sub(r'[\x00-\x08\x0b-\x1f]', '', str(x)) for x in r]); n += 1; none += not str(r[-1]).strip()
    for c in s[1]: c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='404060')
    for i, w in enumerate(widths): s.column_dimensions['ABCDEFG'[i]].width = w
    for row in s.iter_rows(min_row=2):
        for c in row: c.alignment = Alignment(wrap_text=True, vertical='top'); c.data_type = 's'
    s.freeze_panes = 'A2'; s.auto_filter.ref = s.dimensions; print('%-22s %5d rows, %d without English' % (name, n, none))
EN = build.english()
TITLE = dict(ev='Event dialogue', end='Endings', dev='Development plans', help='Help', cmd='Commands', enc='Encyclopedia')
for k, t in TITLE.items():
    D = collections.OrderedDict()
    for i, _, j in build.jp(k): D.setdefault(j, []).append(i)
    def rows():
        for j, u in D.items():
            key = j.replace('\\r', '') if k == 'end' else j.replace('\\n', '') if k == 'ev' else j
            if k == 'enc': j = re.match(r'(.*,)"([^"]*)"?$', j)[2]; key = j.replace('\\\\n', ''); j = j.replace('\\\\n', '\\n')
            yield ', '.join(u[:8]) + (' ... (%d places)' % len(u) if len(u) > 8 else ''), j.replace('\\r', '').replace('\\n', '\n'), str(EN[k].get(key, '')).replace('\\n', '\n')
    sheet(t, ['Where (file:part)', 'Japanese', 'English'], [24, 60, 80], rows())
O = {}
for f in ('ovl1', 'ovl2', 'ovl3', 'ovl4', 'addr'): O.update(json.load(open(P('en', f + '.json'), encoding='utf-8')))
J = {l.split('\t')[0]: l.rstrip('\n').split('\t')[-1] for l in open(P('jp', 'ovl.tsv'), encoding='utf-8')}
B = {l.split('\t')[0]: l.rstrip('\n').split('\t')[-1] for n in ('ovl1', 'ovl2', 'ovl3') for l in open(P('batches', n + '.tsv'), encoding='utf-8')}
sheet('Program text', ['Address', 'Japanese', 'English'], [12, 60, 80], ((a, (B.get(a) or J.get(a, '')).replace('\\n', '\n'), e) for a, e in sorted(O.items()) if e.strip()))
sheet('Names', ['Japanese', 'English'], [40, 50], (l.rstrip('\n').split('\t')[:2] for l in open(P('names.tsv'), encoding='utf-8') if l.count('\t')))
sheet('Movie subtitles', ['Movie', 'From (s)', 'To (s)', 'English'], [12, 10, 10, 90], ((n, *q) for n, L in json.load(open(P('subs', 'movies.json'), encoding='utf-8')).items() for q in L))
sheet('Staff roll', ['Role or character', 'Name'], [40, 40], ((l.rstrip('\n').split('|') + [' '])[:2] for l in open(P('en', 'roll.txt'), encoding='utf-8') if l.strip()))
W.save(P('GihrenPS2_script.xlsx'))
