"""Per-part gallery of the 300 held-out parts (Ghadi meeting 2026-11-19): input mesh next to the
optimizer's delivered CAD, minutes split by stage, score, and complexity, sortable and filterable.

  .venv/bin/python bench/figures/parts_2026-11-19/make_gallery.py   # -> parts_gallery.html

Needs input/ and cad_v3/ renders (render_parts.py), results/heldout/part_time_drivers.json and
time_drivers.png (make_time_drivers.py). Everything is embedded; the page is self-contained.
"""
import base64
import io
import json
import os
import statistics as st

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))


def thumb(path, size=200):
    if not os.path.exists(path):
        return ''
    b = io.BytesIO()
    Image.open(path).convert('RGB').resize((size, size)).save(b, 'WEBP', quality=72)
    return 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()


d = json.load(open(os.path.join(ROOT, 'results', 'heldout', 'part_time_drivers.json')))
rows, imgs = [], {}
for part, r in d.items():
    t = r['time_s'] or {}
    i, p = r['input'], r['program']
    rows.append({
        'id': part, 'short': part[:8], 'split': i.get('split'),
        'min': round(t.get('total', 0) / 60, 2) if t else None,
        'st': [round(t.get(k, 0) / 60, 2) for k in ('sketches', 'search', 'refine', 'check', 'other')] if t else None,
        'known': t.get('stages_known', False),
        'score': round(r['score'], 3), 'faces': i.get('faces'), 'curved': round(i.get('curved_frac') or 0, 2),
        'tri': i['triangles'], 'ops': p.get('ops'), 'segs': p.get('segments'), 'solids': p.get('solids'),
        'rsolids': p.get('refined_solids'), 'rvalid': p.get('refined_valid'), 'delivered': p.get('delivered'),
        'sampled': bool(p.get('sampled_judge')),
    })
    imgs[part] = [thumb(os.path.join(HERE, 'input', part + '.png')), thumb(os.path.join(HERE, 'cad_v3', part + '.png'))]
timed = [x for x in rows if x['min'] is not None]
T = sorted(x['min'] for x in timed)
slow = sorted(timed, key=lambda x: -x['min'])[:len(timed) // 10]
facts = {
    'n': len(rows), 'hours': round(sum(T) / 60, 1), 'median': round(st.median(T), 1),
    'slowshare': round(100 * sum(x['min'] for x in slow) / sum(T)),
    'sampled_n': sum(x['sampled'] for x in timed),
    'sampled_share': round(100 * sum(x['min'] for x in timed if x['sampled']) / sum(T)),
    'sampled_med': round(st.median(x['min'] for x in timed if x['sampled']), 1),
    'exact_med': round(st.median(x['min'] for x in timed if not x['sampled']), 1),
}
b = io.BytesIO()
Image.open(os.path.join(HERE, 'time_drivers.png')).convert('RGB').save(b, 'WEBP', quality=85)
chart = 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()

html = open(os.path.join(HERE, 'gallery_template.html')).read()
html = (html.replace('/*DATA*/null', json.dumps(rows, separators=(',', ':')))
            .replace('/*IMGS*/null', json.dumps(imgs, separators=(',', ':')))
            .replace('/*FACTS*/null', json.dumps(facts))
            .replace('__CHART__', chart))
for k, v in facts.items():
    html = html.replace('{{' + k + '}}', str(v))
out = os.path.join(HERE, 'parts_gallery.html')
open(out, 'w').write(html)
print(out, f'{os.path.getsize(out) / 1e6:.1f} MB', facts)
