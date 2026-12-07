#!/usr/bin/env python3
"""Descriptive summary of the open-weight 300-part study (review-stage/OPENSOURCE300_PROTOCOL.md,
secondary and descriptive analyses), from the per-episode records and the primary analysis.

  python3 bench/analysis/os300_summary.py     # -> results/os300/os300_summary.json

Per cell: mean/median minutes, model vs tool time, calls, how episodes end, deliveries; per cell the
Spearman correlation of episode minutes with B-rep faces; gpt-oss-20b episodes that ended on a model
server error (vLLM HTTP 500) and the primary contrast without the parts where either episode did.
"""
import json
import os
import statistics as st
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v2_dev import boot, sign_p  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
R = os.path.join(ROOT, 'results')
MODELS = ['devstral2-24b', 'gemma4-31b', 'gptoss-120b', 'gptoss-20b', 'qwen36-35b-a3b', 'qwen38-27b']
STOP = {'finish': 'finished', 'budget': 'call limit', 'time': 'time limit', 'no tool call': 'no tool call'}


def stop_class(s):
    s = s or ''
    return 'server error' if s.startswith('api error') else STOP.get(s, s or 'unknown')


def ranks(x):
    o = sorted(range(len(x)), key=lambda i: x[i])
    r = [0.0] * len(x)
    i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and x[o[j + 1]] == x[o[i]]:
            j += 1
        for k in range(i, j + 1):
            r[o[k]] = (i + j) / 2
        i = j + 1
    return r


def spearman(a, b):
    ra, rb = ranks(a), ranks(b)
    ma, mb = st.mean(ra), st.mean(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    return num / (sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb)) ** 0.5


def main():
    E = json.load(open(os.path.join(R, 'os300', 'os300_episodes.json')))
    C = json.load(open(os.path.join(R, 'heldout', 'part_complexity.json')))
    prim = json.load(open(os.path.join(R, 'os300', 'os300_primary.json')))
    parts = sorted(C)
    split = {p: C[p]['split'] for p in parts}
    out = {'cells': {}, 'models': {}}
    for m in MODELS:
        for ts in ('code', 'skills'):
            v = [E[f'{m}/{ts}/{p}'] for p in parts]
            assert all(e['status'] != 'pending' for e in v), (m, ts)
            stops = {}
            for e in v:
                stops[stop_class(e['stop'])] = stops.get(stop_class(e['stop']), 0) + 1
            sec = [e['seconds'] or 0 for e in v]
            out['cells'][f'{m}/{ts}'] = {
                'mean_min': st.mean(sec) / 60, 'median_min': st.median(sec) / 60,
                'model_share': sum(e['model_s'] or 0 for e in v) / sum(sec),
                'calls': st.mean(e['calls'] or 0 for e in v), 'stops': stops,
                'no_output': sum(e['status'] == 'no output' for e in v),
                'spearman_min_faces': spearman(sec, [C[p]['faces'] for p in parts]),
            }
    # gpt-oss-20b: episodes that ended on a model-server error, and the contrast without those parts
    m = 'gptoss-20b'
    hit = {p for p in parts for ts in ('code', 'skills') if stop_class(E[f'{m}/{ts}/{p}']['stop']) == 'server error'}
    keep = [p for p in parts if p not in hit]
    d = {p: (E[f'{m}/skills/{p}']['score'] or 0) - (E[f'{m}/code/{p}']['score'] or 0) for p in keep}
    lo, hi = boot(d, {p: split[p] for p in keep})
    w, l = sum(x > 1e-9 for x in d.values()), sum(x < -1e-9 for x in d.values())
    out['gptoss20b_server_error'] = {
        'episodes': {ts: out['cells'][f'{m}/{ts}']['stops'].get('server error', 0) for ts in ('code', 'skills')},
        'parts_either': len(hit), 'parts_kept': len(keep),
        'diff_kept': sum(d.values()) / len(keep), 'ci95_kept': [lo, hi], 'wins': w, 'losses': l,
        'sign_p_kept': sign_p(w, l),
    }
    # check: records' scores agree with the primary analysis' cell means
    for c, r in prim['cells'].items():
        mm = st.mean(E[f'{c}/{p}']['score'] or 0 for p in parts)
        assert abs(mm - r['mean']) < 1e-9, (c, mm, r['mean'])
    allc = list(out['cells'].values())
    out['spearman_range'] = [min(c['spearman_min_faces'] for c in allc), max(c['spearman_min_faces'] for c in allc)]
    out['time_limit_total'] = sum(c['stops'].get('time limit', 0) for c in allc)
    out['episodes'] = 300 * len(allc)
    json.dump(out, open(os.path.join(R, 'os300', 'os300_summary.json'), 'w'), indent=1)
    for c, r in out['cells'].items():
        print(f"{c:<24} {r['mean_min']:5.1f} min  model {r['model_share']:.0%}  noout {r['no_output']:3d}  "
              f"rho {r['spearman_min_faces']:+.2f}  {r['stops']}")
    print(json.dumps(out['gptoss20b_server_error']), out['spearman_range'], out['time_limit_total'])


if __name__ == '__main__':
    main()
