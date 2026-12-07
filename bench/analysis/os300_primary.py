#!/usr/bin/env python3
"""Primary analysis of the open-weight 300-part study (review-stage/OPENSOURCE300_PROTOCOL.md).

  python3 bench/analysis/os300_primary.py results/os300/os300_scores_a.json results/os300/os300_scores_b.json \
      --out results/os300/os300_primary.json
  (the same with the .pre_recovery.json files -> the original-records analysis)

Per model: skills - code on validity-gated IoU (a missing delivery is 0 and stays in), paired
split-stratified bootstrap over parts (10,000 resamples, seed 0; bench/analysis/v2_dev.py's boot), exact
two-sided sign test with ties at +-1e-9, Holm over the six models. Wins/losses at +-0.005 are reported
descriptively, as in the held-out study.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v2_dev import boot, gated, sign_p, valid  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MODELS = ['devstral2-24b', 'gemma4-31b', 'gptoss-120b', 'gptoss-20b', 'qwen36-35b-a3b', 'qwen38-27b']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('scores', nargs='+')
    ap.add_argument('--complexity', default=os.path.join(ROOT, 'results', 'heldout', 'part_complexity.json'))
    ap.add_argument('--out')
    a = ap.parse_args()
    split = {p: r['split'] for p, r in json.load(open(a.complexity)).items()}
    parts = sorted(split)
    cond = {}
    for f in a.scores:
        cond.update(json.load(open(f))['conditions'])
    holes = {c: len([p for p in parts if p not in v]) for c, v in cond.items()}
    if any(holes.values()) or len(cond) != 2 * len(MODELS):
        sys.exit(f'incomplete: {len(cond)} conditions, missing records {holes}')
    out = {'n_parts': len(parts), 'cells': {}, 'models': {}}
    for c, v in sorted(cond.items()):
        g = [gated(v[p]) for p in parts]
        out['cells'][c] = {'mean': sum(g) / len(g), 'valid': sum(valid(v[p]) for p in parts),
                           'replay_failed': sum(bool(v[p].get('cad_error')) for p in parts),
                           'benchA': sum(gated(v[p]) for p in parts if split[p] == 'benchA') / 150,
                           'benchE': sum(gated(v[p]) for p in parts if split[p] == 'benchE') / 150}
    raw = []
    for m in MODELS:
        s, c = cond[f'{m}/skills'], cond[f'{m}/code']
        d = {p: gated(s[p]) - gated(c[p]) for p in parts}
        lo, hi = boot(d, split)
        w, l = sum(x > 1e-9 for x in d.values()), sum(x < -1e-9 for x in d.values())
        both = [p for p in parts if valid(s[p]) and valid(c[p])]
        out['models'][m] = {
            'skills': out['cells'][f'{m}/skills']['mean'], 'code': out['cells'][f'{m}/code']['mean'],
            'diff': sum(d.values()) / len(parts), 'ci95': [lo, hi], 'wins': w, 'losses': l, 'ties': len(parts) - w - l,
            'sign_p': sign_p(w, l),
            'wins_005': sum(x > 0.005 for x in d.values()), 'losses_005': sum(x < -0.005 for x in d.values()),
            'both_valid_n': len(both), 'both_valid_diff': sum(d[p] for p in both) / len(both) if both else None,
        }
        raw.append((m, out['models'][m]['sign_p']))
    running = 0.0
    for i, (m, p) in enumerate(sorted(raw, key=lambda t: t[1])):
        running = max(running, min(1.0, (len(raw) - i) * p))
        out['models'][m]['sign_p_holm'] = running
    for m, r in out['models'].items():
        print(f"{m:<16} code {r['code']:.3f}  skills {r['skills']:.3f}  diff {r['diff']:+.3f} "
              f"[{r['ci95'][0]:+.3f}, {r['ci95'][1]:+.3f}]  W/L {r['wins']}/{r['losses']} (ties {r['ties']})  "
              f"p_holm {r['sign_p_holm']:.2e}  both-valid {r['both_valid_n']}: {r['both_valid_diff'] if r['both_valid_diff'] is None else round(r['both_valid_diff'], 3)}")
    if a.out:
        json.dump(out, open(a.out, 'w'), indent=1)


if __name__ == '__main__':
    main()
