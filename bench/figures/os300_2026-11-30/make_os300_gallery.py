"""Per-part atlas of the open-weight agent study on the 300 held-out parts (Ghadi meeting 2026-11-19:
for every part, the input, what was generated, how complex it is and what drives the time).

  .venv/bin/python bench/figures/os300_2026-11-30/make_os300_gallery.py   # -> os300_gallery.html

Needs results/os300/os300_episodes.json (extract_episodes.py on ORCD), results/heldout/part_complexity.json,
results/heldout/part_time_drivers.json (optimizer v3 reference), ../parts_2026-11-19/input/ renders and
renders/<model>_<toolset>/ (render_agents.py). Renders are packed into one sprite sheet per condition so
the page stays a single self-contained file.
"""
import base64
import io
import json
import os
import statistics as st

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
COLS, TH = 20, 132
MODELS = [('gemma4-31b', 'Gemma 4 31B'), ('qwen36-35b-a3b', 'Qwen 3.6 35B-A3B'), ('gptoss-120b', 'gpt-oss-120b'),
          ('devstral2-24b', 'Devstral 2 24B'), ('qwen38-27b', 'Qwen 3.8 27B'), ('gptoss-20b', 'gpt-oss-20b')]
STOP = {'finish': 'finished', 'budget': 'call limit', 'time': '30-min limit', 'no tool call': 'no tool call'}


def stop_class(s):
    s = s or ''
    return 'server error' if s.startswith('api error') else STOP.get(s, s or 'unknown')


def sheet(paths):
    rows = (len(paths) + COLS - 1) // COLS
    im = Image.new('RGB', (COLS * TH, rows * TH), (255, 255, 255))
    for i, p in enumerate(paths):
        if p and os.path.exists(p):
            im.paste(Image.open(p).convert('RGB').resize((TH, TH), Image.LANCZOS), ((i % COLS) * TH, (i // COLS) * TH))
    b = io.BytesIO()
    im.save(b, 'WEBP', quality=70, method=6)
    return 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode(), rows


E = json.load(open(os.path.join(ROOT, 'results', 'os300', 'os300_episodes.json')))
C = json.load(open(os.path.join(ROOT, 'results', 'heldout', 'part_complexity.json')))
O = json.load(open(os.path.join(ROOT, 'results', 'heldout', 'part_time_drivers.json')))
parts = sorted(C)
idx = {p: i for i, p in enumerate(parts)}

sheets = {}
sheets['input'], nrows = sheet([os.path.join(HERE, '..', 'parts_2026-11-19', 'input', p + '.png') for p in parts])
for m, _ in MODELS:
    for ts in ('code', 'skills'):
        d = os.path.join(HERE, 'renders', f'{m}_{ts}')
        sheets[f'{m}_{ts}'], _ = sheet([os.path.join(d, p + '.png') if E[f'{m}/{ts}/{p}']['stl'] else None for p in parts])

rows = []
for p in parts:
    c, o = C[p], O.get(p, {})
    r = {'id': p, 'i': idx[p], 'split': c.get('split'), 'faces': c.get('faces'), 'curved': round(c.get('curved_frac') or 0, 2),
         'tri': c.get('triangles'), 'opt': round(o['score'], 3) if o.get('score') is not None else None,
         'optmin': round(o['time_s']['total'] / 60, 1) if o.get('time_s') else None, 'cells': {}}
    for m, _ in MODELS:
        for ts in ('code', 'skills'):
            e = E[f'{m}/{ts}/{p}']
            prog = e.get('program') or {}
            ts_sec = e.get('tool_seconds') or {}
            r['cells'][f'{m}_{ts}'] = {
                's': None if e['score'] is None else round(e['score'], 3), 'st': e['status'],
                'min': round((e['seconds'] or 0) / 60, 1), 'think': round((e['model_s'] or 0) / 60, 1),
                'tool': round((e['tools_s'] or 0) / 60, 1), 'calls': e['calls'], 'stop': stop_class(e['stop']),
                'ops': prog.get('n_ops'), 'lines': prog.get('lines'), 'solids': e.get('solids'),
                'top': max(ts_sec, key=ts_sec.get) if ts_sec else None,
            }
    rows.append(r)

summary = {}
for m, _ in MODELS:
    for ts in ('code', 'skills'):
        v = [E[f'{m}/{ts}/{p}'] for p in parts]
        sc = [e['score'] for e in v if e['score'] is not None]
        stops = {}
        for e in v:
            k = stop_class(e['stop'])
            stops[k] = stops.get(k, 0) + 1
        summary[f'{m}_{ts}'] = {
            'score': round(st.mean(sc), 3), 'scored': len(sc), 'pending': sum(e['status'] == 'pending' for e in v),
            'noout': sum(e['status'] == 'no output' for e in v),
            'min': round(st.mean(e['seconds'] for e in v) / 60, 1), 'med': round(st.median(e['seconds'] for e in v) / 60, 1),
            'think': round(st.mean(e['model_s'] or 0 for e in v) / 60, 1), 'tool': round(st.mean(e['tools_s'] or 0 for e in v) / 60, 1),
            'calls': round(st.mean(e['calls'] or 0 for e in v), 1), 'stops': stops,
        }
tool_tot = {'code': {}, 'skills': {}}
for e in E.values():
    for k, s in (e.get('tool_seconds') or {}).items():
        tool_tot[e['toolset']][k] = tool_tot[e['toolset']].get(k, 0) + s

meta = {'models': MODELS, 'cols': COLS, 'nrows': nrows, 'summary': summary,
        'tools': {ts: sorted(((k, round(v / 3600, 1)) for k, v in d.items()), key=lambda x: -x[1])[:6] for ts, d in tool_tot.items()},
        'pending': sum(e['status'] == 'pending' for e in E.values())}
css = '\n'.join(f'.sh-{k}{{background-image:url({v})}}' for k, v in sheets.items())
html = open(os.path.join(HERE, 'gallery_template.html')).read()
html = (html.replace('/*SHEETS*/', css)
            .replace('/*DATA*/null', json.dumps(rows, separators=(',', ':')))
            .replace('/*META*/null', json.dumps(meta, separators=(',', ':'))))
out = os.path.join(HERE, 'os300_gallery.html')
open(out, 'w').write(html)
print(out, f'{os.path.getsize(out) / 1e6:.1f} MB', 'pending', meta['pending'])
