#!/usr/bin/env python3
"""Released-CADFit arms on fresh2 (review-stage/HELDOUT_PROTOCOL.md, amendment 2026-11-17).

  python3 bench/analysis/released_contrasts.py      # -> results/heldout/released/released_contrasts.json

Contrasts, paired over the 300 parts on validity-gated IoU (a missing delivery is 0): relx - rel
(the amendment's primary contrast) and rel - d0 (descriptive), plus relx - d0 and dx - relx for
reference. Bootstrap within split (10,000 resamples, seed 0; v2_dev.boot), exact two-sided sign
test with ties at +-0.005. Validity classes for rel, relx, d0 and dx: valid / built-invalid /
build error / missing / resource / setup (score.env_failure). d0 and dx are the recovered records.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
from v2_dev import boot, gated, sign_p  # noqa: E402
from score import env_failure  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
D = os.path.join(ROOT, 'results', 'heldout', 'released')


def vclass(rec):
    if not rec or rec.get('status') == 'no_model':
        return 'missing'
    if rec.get('cad_built'):
        return 'valid' if rec.get('cad_valid') else 'built-invalid'
    return env_failure(rec.get('cad_error')) or 'build error'


def main():
    runs = {}
    for f in ('h2_scores_h2s0_rel.json', 'h2_scores_h2s0_relx.json', 'h2_scores_d0_dx.json'):
        runs.update(json.load(open(os.path.join(D, f))))
    split = {p: r['split'] for p, r in json.load(open(os.path.join(ROOT, 'results', 'heldout',
                                                                    'part_complexity.json'))).items()}
    parts = sorted(split)
    names = {'h2s0_rel': 'rel', 'h2s0_relx': 'relx', 'h2s0_d0': 'd0', 'h2s0_dx': 'dx'}
    assert all(set(runs[r]) >= set(parts) for r in names), 'missing part records'
    out = {'arms': {}, 'contrasts': {}}
    for r, n in names.items():
        g = [gated(runs[r][p]) for p in parts]
        cls = {}
        for p in parts:
            c = vclass(runs[r][p])
            cls[c] = cls.get(c, 0) + 1
        out['arms'][n] = {'mean_gated': sum(g) / len(g), 'classes': cls,
                          'mean_gated_valid_only': (sum(x for x, p in zip(g, parts) if vclass(runs[r][p]) == 'valid')
                                                    / max(1, cls.get('valid', 0)))}
    for a, b in (('h2s0_relx', 'h2s0_rel'), ('h2s0_rel', 'h2s0_d0'), ('h2s0_relx', 'h2s0_d0'),
                 ('h2s0_dx', 'h2s0_relx')):
        d = {p: gated(runs[a][p]) - gated(runs[b][p]) for p in parts}
        lo, hi = boot(d, split)
        w, l = sum(x > 0.005 for x in d.values()), sum(x < -0.005 for x in d.values())
        out['contrasts'][f'{names[a]}-{names[b]}'] = {
            'diff': sum(d.values()) / len(parts), 'ci95': [lo, hi], 'wins': w, 'losses': l,
            'ties': len(parts) - w - l, 'sign_p': sign_p(w, l)}
    json.dump(out, open(os.path.join(D, 'released_contrasts.json'), 'w'), indent=1)
    for n, r in out['arms'].items():
        print(f"{n:<5} gated {r['mean_gated']:.4f}  {r['classes']}")
    for c, r in out['contrasts'].items():
        print(f"{c:<10} {r['diff']:+.4f} [{r['ci95'][0]:+.4f}, {r['ci95'][1]:+.4f}]  "
              f"W/L {r['wins']}/{r['losses']} ties {r['ties']}  p {r['sign_p']:.2e}")


if __name__ == '__main__':
    main()
