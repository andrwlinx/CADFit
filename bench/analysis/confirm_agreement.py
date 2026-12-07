#!/usr/bin/env python3
"""Agreement of the clean confirmation replay with the original and recovered records
(HELDOUT_PROTOCOL.md amendment 2026-12-05; review round 5, MAJOR 2).

  .venv/bin/python bench/analysis/confirm_agreement.py   # -> results/heldout/confirm/confirm_agreement.json

Inputs: results/heldout/confirm/{h2,os}/shard*.jsonl (bench/confirm_replay.py), the recovered records
(results/heldout/released/h2_scores_d0_dx.json, results/os300/os300_scores_a.json) and the original
ones (results/heldout/h2_scores_pre_recovery_merged.json, results/os300/os300_scores_a.pre_recovery.json).
Per arm: agreement of the outcome class (valid / built-invalid / no shape / setup / resource) with both, parts whose gated IoU differs by more than 0.005, the
confirmation pass's persistent failures by class, and the primary contrasts recomputed on the
confirmation records with each study's declared test (dx - d0: ties at +-0.005; CADFit - code: ties at
+-1e-9; bootstrap within split, 10,000 resamples, seed 0).
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
from v2_dev import boot, gated, sign_p  # noqa: E402
from score import env_failure  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
R = lambda *p: os.path.join(ROOT, 'results', *p)  # noqa: E731


def vclass(rec):
    if not rec or rec.get('status') == 'no_model' or rec.get('cad_error') == 'no program':
        return 'missing'
    if rec.get('cad_built'):
        return 'valid' if rec.get('cad_valid') else 'built-invalid'
    return env_failure(rec.get('cad_error')) or ('missing' if rec.get('cad_error') is None else 'build error')


def coarse(rec):
    # Agreement is on what the replay produced: the open-weight scorer records an episode that wrote no
    # mesh as nothing delivered without replaying it, so 'missing' and 'build error' are one class here.
    k = vclass(rec)
    return 'no shape' if k in ('missing', 'build error') else k


def main():
    conf = {}
    for f in glob.glob(R('heldout', 'confirm', '*', 'shard*.jsonl')):
        for line in open(f):
            r = json.loads(line)
            conf.setdefault(r['arm'], {})[r['part']] = r
    split = {p: r['split'] for p, r in json.load(open(R('heldout', 'part_complexity.json'))).items()}
    parts = sorted(split)
    rec_h2 = json.load(open(R('heldout', 'released', 'h2_scores_d0_dx.json')))
    pre_h2 = json.load(open(R('heldout', 'h2_scores_pre_recovery_merged.json')))
    rec_os = json.load(open(R('os300', 'os300_scores_a.json')))['conditions']
    pre_os = json.load(open(R('os300', 'os300_scores_a.pre_recovery.json')))['conditions']
    refs = {a: (rec_h2[a], pre_h2[a]) for a in ('h2s0_d0', 'h2s0_dx')}
    refs.update({c: (rec_os[c], pre_os[c]) for c in ('devstral2-24b/code', 'devstral2-24b/skills',
                                                     'gptoss-20b/code', 'gptoss-20b/skills')})
    out = {'arms': {}, 'contrasts': {}, 'complete': True}
    for arm, (rec, pre) in refs.items():
        c = conf.get(arm, {})
        if set(c) < set(parts):
            out['complete'] = False
        have = [p for p in parts if p in c]
        cls = {}
        for p in have:
            k = vclass(c[p])
            cls[k] = cls.get(k, 0) + 1
        a = {'n': len(have), 'classes': cls,
             'mean_gated': sum(gated(c[p]) for p in have) / max(1, len(have)),
             'judged': sum(c[p].get('judge') == 'judged' for p in have),
             'reused': sum(c[p].get('judge') == 'reused' for p in have)}
        for name, ref in (('recovered', rec), ('original', pre)):
            agree = [p for p in have if coarse(c[p]) == coarse(ref.get(p))]
            diff = [p for p in have if abs(gated(c[p]) - gated(ref.get(p))) > 0.005]
            a[f'class_agree_{name}'] = len(agree)
            a[f'gated_diff_{name}'] = len(diff)
            a[f'mean_gated_{name}'] = sum(gated(ref.get(p)) for p in parts) / len(parts)
            a[f'disagree_{name}'] = {p: [vclass(ref.get(p)), vclass(c[p]), round(gated(ref.get(p)), 4),
                                         round(gated(c[p]), 4)] for p in have
                                     if coarse(c[p]) != coarse(ref.get(p)) or p in diff}
        a['hosts'] = sorted({c[p]['host'] for p in have})
        out['arms'][arm] = a
    for x, y, tie, key in (('h2s0_dx', 'h2s0_d0', 0.005, 'dx-d0'),
                           ('devstral2-24b/skills', 'devstral2-24b/code', 1e-9, 'devstral'),
                           ('gptoss-20b/skills', 'gptoss-20b/code', 1e-9, 'gptoss20b')):
        cx, cy = conf.get(x, {}), conf.get(y, {})
        common = [p for p in parts if p in cx and p in cy]
        if not common:
            continue
        d = {p: gated(cx[p]) - gated(cy[p]) for p in common}
        lo, hi = boot(d, split)
        w, l = sum(v > tie for v in d.values()), sum(v < -tie for v in d.values())
        out['contrasts'][key] = {'n': len(common), 'diff': sum(d.values()) / len(common), 'ci95': [lo, hi],
                                 'wins': w, 'losses': l, 'sign_p': sign_p(w, l)}
    os.makedirs(R('heldout', 'confirm'), exist_ok=True)
    json.dump(out, open(R('heldout', 'confirm', 'confirm_agreement.json'), 'w'), indent=1)
    for arm, a in out['arms'].items():
        print(f"{arm:<22} n={a['n']} gated={a['mean_gated']:.4f} (rec {a['mean_gated_recovered']:.4f}, "
              f"orig {a['mean_gated_original']:.4f}) class agree rec {a['class_agree_recovered']} "
              f"orig {a['class_agree_original']}; |dg|>.005 rec {a['gated_diff_recovered']} "
              f"judged {a['judged']} {a['classes']}")
    for k, c in out['contrasts'].items():
        print(f"{k:<10} n={c['n']} {c['diff']:+.4f} [{c['ci95'][0]:+.4f}, {c['ci95'][1]:+.4f}] "
              f"W/L {c['wins']}/{c['losses']} p {c['sign_p']:.2e}")


if __name__ == '__main__':
    main()
