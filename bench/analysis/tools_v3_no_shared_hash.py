"""Sensitivity analysis (not preregistered; added 2026-11-16 after review round 4): Study 3's Opus
family on fresh3 without the two parts that share a document hash with a fresh2 part (00078986,
00894209). Same endpoint, bootstrap, sign test and Holm as tools_v3.py.

  cd bench/analysis && ../../.venv/bin/python tools_v3_no_shared_hash.py   # -> results/tools_v3/tools_v3_no_shared_hash.json
"""
import json
import os
import statistics as st

from tools_v3 import REPS, ROOT, boot, holm, sign_p

R = os.path.join(ROOT, 'results', 'tools_v3')


def main():
    sub = json.load(open(os.path.join(ROOT, 'bench', 'cadbench', 'fresh3_parts.json')))['parts']
    split = {p: k for k, v in sub.items() for p in v}
    drop = sorted(p for p in split if p.startswith(('00078986', '00894209')))
    parts = sorted(p for p in split if p not in drop)
    cells = {}
    for v in ('v2', 'v3'):
        reps = [json.load(open(os.path.join(R, f'tv_{v}_{r}_scores.json')))['conditions'] for r in REPS]
        for t in ('code', 'skills'):
            cells[f'opus55/{t}/{v}'] = {p: st.mean(r[f'opus55/{t}'][p].get('iou_cad_gated', 0.0) for r in reps) for p in parts}
    out = {'note': 'sensitivity analysis, not preregistered: fresh3 without the two parts sharing a document hash with fresh2',
           'excluded': drop, 'comparisons': {}}
    comps = [('opus55/skills/v3', 'opus55/skills/v2'), ('opus55/skills/v3', 'opus55/code/v3'), ('opus55/code/v3', 'opus55/code/v2')]
    for x, y in comps:
        dd = {p: cells[x][p] - cells[y][p] for p in parts}
        out['comparisons'][f'{x} - {y}'] = {'mean': st.mean(dd.values()), 'ci95': boot(dd, split, parts),
                                            'sign_p': sign_p(list(dd.values())),
                                            'wins': sum(v > 1e-9 for v in dd.values()), 'losses': sum(v < -1e-9 for v in dd.values())}
    cs = list(out['comparisons'].values())
    for c, h in zip(cs, holm([c['sign_p'] for c in cs])):
        c['holm_p'] = h
    for k, c in out['comparisons'].items():
        print(f"{k:40s} {c['mean']:+.4f} [{c['ci95'][0]:+.4f}, {c['ci95'][1]:+.4f}] {c['wins']}/{c['losses']} "
              f"p {c['sign_p']:.3f} Holm {c['holm_p']:.3f}")
    json.dump(out, open(os.path.join(R, 'tools_v3_no_shared_hash.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
