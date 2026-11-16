"""Additional analysis (not preregistered; added 2026-11-16 after review round 3): does the revised
package change the benefit of the CADFit tools over plain code? Package x toolset interaction per
model, paired over parts:

    [(skills, v3) - (code, v3)] - [(skills, v2) - (code, v2)]

Same inputs, endpoint (iou_cad_gated, missing delivery 0, repeats averaged within part), paired
split-stratified bootstrap and exact sign test as bench/analysis/tools_v3.py; no multiplicity
correction (it is outside the declared family).

  .venv/bin/python bench/analysis/tools_v3_interaction.py --scores results/tools_v3 \
      --out results/tools_v3/tools_v3_interaction.json
"""
import argparse
import json
import os
import statistics as st

from tools_v3 import MODELS, REPS, ROOT, boot, sign_p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scores', required=True)
    ap.add_argument('--out')
    a = ap.parse_args()
    sub = json.load(open(os.path.join(ROOT, 'bench', 'cadbench', 'fresh3_parts.json')))['parts']
    split = {p: k for k, v in sub.items() for p in v}
    parts = sorted(split)
    cells = {}
    for v in ('v2', 'v3'):
        reps = [json.load(open(os.path.join(a.scores, f'tv_{v}_{r}_scores.json')))['conditions'] for r in REPS]
        for m in MODELS:
            for t in ('code', 'skills'):
                cells[f'{m}/{t}/{v}'] = {p: st.mean(r[f'{m}/{t}'][p].get('iou_cad_gated', 0.0) for r in reps)
                                         for p in parts}
    out = {'note': 'additional analysis, not preregistered; no multiplicity correction', 'interaction': {}}
    for m in MODELS:
        c = lambda t, v: cells[f'{m}/{t}/{v}']
        dd = {p: (c('skills', 'v3')[p] - c('code', 'v3')[p]) - (c('skills', 'v2')[p] - c('code', 'v2')[p])
              for p in parts}
        r = {'mean': st.mean(dd.values()), 'ci95': boot(dd, split, parts), 'sign_p': sign_p(list(dd.values())),
             'wins': sum(x > 1e-9 for x in dd.values()), 'losses': sum(x < -1e-9 for x in dd.values()),
             'skills_minus_code_v2': st.mean(c('skills', 'v2')[p] - c('code', 'v2')[p] for p in parts),
             'skills_minus_code_v3': st.mean(c('skills', 'v3')[p] - c('code', 'v3')[p] for p in parts)}
        out['interaction'][m] = r
        print(f"{m:9s} interaction {r['mean']:+.4f} [{r['ci95'][0]:+.4f}, {r['ci95'][1]:+.4f}]  W/L {r['wins']}/{r['losses']}"
              f"  sign p {r['sign_p']:.3f}  (skills-code: v2 {r['skills_minus_code_v2']:+.4f}, v3 {r['skills_minus_code_v3']:+.4f})")
    if a.out:
        json.dump(out, open(a.out, 'w'), indent=1)


if __name__ == '__main__':
    main()
