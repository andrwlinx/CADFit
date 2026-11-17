"""Sensitivity analysis (not preregistered; added 2026-11-16 after review round 4) for Study 3's
smallest headline contrast, Opus CADFit tools - code under the revised package.

Monte-Carlo judgments carry sampling error while exact (Boolean-volume) judgments do not, and the
declared better/worse threshold is 1e-9. Reported here, beside the primary analysis:
  (a) judge-path usage per cell (exact / gwn-mc / no judgment);
  (b) the contrast on the parts whose six revised-package Opus deliveries (3 CADFit + 3 code) were
      all judged exactly (or failed, scored 0 without sampling), so no sampling error enters;
  (c) the contrast on all parts with the optimizer study's +-0.005 better/worse threshold.
Same endpoint, within-part averaging, split-stratified bootstrap and sign test as tools_v3.py.

  .venv/bin/python bench/analysis/tools_v3_judge_sensitivity.py --scores results/tools_v3 \
      --out results/tools_v3/tools_v3_judge_sensitivity.json
"""
import argparse
import json
import os
import statistics as st

from tools_v3 import REPS, ROOT, boot, sign_p


def method(x):
    j = x.get('cad_judge')
    return j.get('method') if isinstance(j, dict) else None


def summary(dd, split, parts, thr):
    vals = [dd[p] for p in parts]
    pos, neg = sum(v > thr for v in vals), sum(v < -thr for v in vals)
    return {'n_parts': len(parts), 'mean': st.mean(vals), 'ci95': boot(dd, split, parts), 'wins': pos, 'losses': neg,
            'sign_p': sign_p([v if abs(v) > thr else 0.0 for v in vals]), 'threshold': thr}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scores', required=True)
    ap.add_argument('--out')
    a = ap.parse_args()
    sub = json.load(open(os.path.join(ROOT, 'bench', 'cadbench', 'fresh3_parts.json')))['parts']
    split = {p: k for k, v in sub.items() for p in v}
    parts = sorted(split)
    reps = {v: [json.load(open(os.path.join(a.scores, f'tv_{v}_{r}_scores.json')))['conditions'] for r in REPS]
            for v in ('v2', 'v3')}
    usage = {}
    for v in ('v2', 'v3'):
        for c in ('opus55/code', 'opus55/skills', 'sonnet55/code', 'sonnet55/skills'):
            ms = [method(r[c][p]) if r[c][p].get('cad_valid') else 'failed' for r in reps[v] for p in parts]
            usage[f'{c}/{v}'] = {m: ms.count(m) for m in sorted(set(map(str, ms)))}
    cell = lambda c: {p: st.mean(r[c][p].get('iou_cad_gated', 0.0) for r in reps['v3']) for p in parts}
    sk, cd = cell('opus55/skills'), cell('opus55/code')
    dd = {p: sk[p] - cd[p] for p in parts}
    exact = [p for p in parts if all((not r[c][p].get('cad_valid')) or method(r[c][p]) == 'exact'
                                     for r in reps['v3'] for c in ('opus55/skills', 'opus55/code'))]
    out = {'note': 'sensitivity analysis, not preregistered; the primary analysis is tools_v3.json',
           'judge_usage': usage,
           'primary_threshold_all_parts': summary(dd, split, parts, 1e-9),
           'exact_only_parts': summary(dd, split, exact, 1e-9),
           'threshold_0005_all_parts': summary(dd, split, parts, 0.005)}
    for k in ('primary_threshold_all_parts', 'exact_only_parts', 'threshold_0005_all_parts'):
        r = out[k]
        print(f"{k:28s} n={r['n_parts']:2d} {r['mean']:+.4f} [{r['ci95'][0]:+.4f}, {r['ci95'][1]:+.4f}] "
              f"W/L {r['wins']}/{r['losses']} sign p {r['sign_p']:.3f}")
    print(json.dumps(usage))
    if a.out:
        json.dump(out, open(a.out, 'w'), indent=1)


if __name__ == '__main__':
    main()
