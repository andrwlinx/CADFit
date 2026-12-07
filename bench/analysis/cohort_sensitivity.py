#!/usr/bin/env python3
"""Sensitivity analyses added after review round 6 (not preregistered); the reported analyses are unchanged.

  .venv/bin/python bench/analysis/cohort_sensitivity.py   # -> results/heldout/cohort_sensitivity.json

1. Document-hash overlap. A CADBench file id is <model index>_<document hash>_step_<k>; cohorts exclude
   earlier model indices only. Counts fresh2 parts whose document hash also occurs in a development cohort
   (test, dev, smoke, beamfix5, fresh) and fresh2's distinct hashes.
2. Exclusion: the primary optimizer contrast (dx - d0) and the six open-weight CADFit - code contrasts
   without the fresh2 parts that share a document hash with development.
3. Document clusters: the same contrasts with a bootstrap that resamples document hashes (all parts of a
   document together) within split, 10,000 resamples, seed 0, instead of parts.
4. Stage attribution with the confirmation replay: v2 (three-seed mean, recovered records) minus dx from the
   confirmation replay, whose six setup failures replay as valid (bootstrap within split, sign test at
   +-0.005). A diagnostic across scoring passes, not a declared contrast.
"""
import glob
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from v2_dev import boot, gated, sign_p  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
CB = os.path.join(ROOT, 'bench', 'cadbench')
R = lambda *p: os.path.join(ROOT, 'results', *p)  # noqa: E731
DEV = ('test', 'dev', 'smoke', 'beamfix5', 'fresh')
MODELS = ('gemma4-31b', 'qwen36-35b-a3b', 'gptoss-120b', 'devstral2-24b', 'qwen38-27b', 'gptoss-20b')


def ids(cohort):
    m = os.path.join(CB, cohort, 'manifest.json')
    if os.path.exists(m):
        return [r['file_id'] for r in json.load(open(m))]
    return [os.path.splitext(os.path.basename(f))[0] for f in glob.glob(os.path.join(CB, cohort, '*.stl'))]


def doc(fid):
    return fid.split('_')[1]


def cluster_boot(d, split, n=10000, seed=0):
    groups = {}
    for p, x in d.items():
        groups.setdefault(split[p], {}).setdefault(doc(p), []).append(x)
    rnd = random.Random(seed)
    stats = []
    for _ in range(n):
        tot = cnt = 0
        for docs in groups.values():
            keys = list(docs)
            for _ in keys:
                v = docs[rnd.choice(keys)]
                tot += sum(v)
                cnt += len(v)
        stats.append(tot / cnt)
    stats.sort()
    return stats[int(0.025 * n)], stats[int(0.975 * n) - 1]


def contrast(d, split, tie, parts):
    d = {p: d[p] for p in parts}
    lo, hi = boot(d, split)
    clo, chi = cluster_boot(d, split)
    w, l = sum(v > tie for v in d.values()), sum(v < -tie for v in d.values())
    return {'n': len(d), 'diff': sum(d.values()) / len(d), 'ci95': [lo, hi], 'ci95_doc_cluster': [clo, chi],
            'wins': w, 'losses': l, 'sign_p': sign_p(w, l)}


def main():
    split = {p: r['split'] for p, r in json.load(open(R('heldout', 'part_complexity.json'))).items()}
    parts = sorted(split)
    dev_docs = {doc(f) for c in DEV for f in ids(c)}
    shared = [p for p in parts if doc(p) in dev_docs]
    out = {'fresh2_parts': len(parts), 'fresh2_docs': len({doc(p) for p in parts}),
           'fresh2_shared_with_dev_parts': len(shared), 'fresh2_shared_with_dev_docs': len({doc(p) for p in shared}),
           'fresh2_multi_part_docs': sum(1 for h in {doc(p) for p in parts}
                                         if sum(doc(q) == h for q in parts) > 1),
           'shared_parts': shared, 'contrasts': {}}
    kept = [p for p in parts if p not in shared]
    h2 = json.load(open(R('tools_v3', 'h2_scores.json')))
    os3 = json.load(open(R('os300', 'os300_scores_a.json')))['conditions']
    os3.update(json.load(open(R('os300', 'os300_scores_b.json')))['conditions'])
    dd = {p: gated(h2['h2s0_dx'][p]) - gated(h2['h2s0_d0'][p]) for p in parts}
    for tag, ps in (('all', parts), ('no_dev_doc', kept)):
        out['contrasts'][f'dx-d0/{tag}'] = contrast(dd, split, 0.005, ps)
        for m in MODELS:
            d = {p: gated(os3[f'{m}/skills'].get(p)) - gated(os3[f'{m}/code'].get(p)) for p in parts}
            out['contrasts'][f'{m}/{tag}'] = contrast(d, split, 1e-9, ps)
    conf = {}
    for f in glob.glob(R('heldout', 'confirm', 'h2', 'shard*.jsonl')):
        for line in open(f):
            r = json.loads(line)
            if r['arm'] == 'h2s0_dx':
                conf[r['part']] = r
    if set(conf) >= set(parts):
        v2 = {p: sum(gated(h2[f'h2s{s}_v2'][p]) for s in range(3)) / 3 for p in parts}
        out['contrasts']['v2-dx/reported'] = contrast({p: v2[p] - gated(h2['h2s0_dx'][p]) for p in parts},
                                                      split, 0.005, parts)
        out['contrasts']['v2-dx/confirmed_dx'] = contrast({p: v2[p] - gated(conf[p]) for p in parts},
                                                          split, 0.005, parts)
    json.dump(out, open(R('heldout', 'cohort_sensitivity.json'), 'w'), indent=1)
    print({k: v for k, v in out.items() if k not in ('contrasts', 'shared_parts')})
    for k, c in out['contrasts'].items():
        print(f"{k:<28} n={c['n']} {c['diff']:+.4f} part [{c['ci95'][0]:+.4f}, {c['ci95'][1]:+.4f}] "
              f"doc [{c['ci95_doc_cluster'][0]:+.4f}, {c['ci95_doc_cluster'][1]:+.4f}] "
              f"W/L {c['wins']}/{c['losses']} p {c['sign_p']:.1e}")


if __name__ == '__main__':
    main()
