"""What drives the optimizer's time on the 300 held-out parts (Ghadi meeting 2026-11-19).
Plain-language figure from results/heldout/part_time_drivers.json (bench/analysis/part_time_drivers.py).

  .venv/bin/python bench/figures/parts_2026-11-19/make_time_drivers.py   # -> time_drivers.png

a  minutes per part against the input's complexity (B-rep faces): no relation
b  where the time goes: all parts vs the slowest 10%
c  minutes per part when a candidate had to be scored by sampling vs exactly
"""
import json
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import spearmanr

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
plt.rcParams.update({'font.family': 'sans-serif', 'font.size': 11})
BLUE, ORANGE, GREY = '#1f4e79', '#e8743b', '#999999'
STAGES = [('sketches', 'find sketches', '#9ecae1'), ('search', 'search', '#4292c6'),
          ('refine', 'refine', '#fdae6b'), ('check', 'final check', '#e6550d'), ('other', 'other', '#d9d9d9')]

d = json.load(open(os.path.join(ROOT, 'results', 'heldout', 'part_time_drivers.json')))
rows = [r for r in d.values() if r['time_s']]
T = np.array([r['time_s']['total'] / 60 for r in rows])
F = np.array([r['input'].get('faces') or 0 for r in rows])
S = np.array([bool(r['program'].get('sampled_judge')) for r in rows])

fig, ax = plt.subplots(1, 3, figsize=(15, 4.3), gridspec_kw={'width_ratios': [1.1, 1, 0.9]})
a = ax[0]
a.scatter(F, T, s=14, color=BLUE, alpha=0.6, edgecolor='none')
a.set_xscale('log'); a.set_yscale('log')
a.set_xlabel('input complexity (faces in the original CAD model)')
a.set_ylabel('minutes per part')
rho = spearmanr(F, T)[0]
a.set_title(f'Complex parts are not slower (rank correlation {rho:+.2f})', fontsize=11)

b = ax[1]
slow = np.argsort(-T)[:len(T) // 10]
groups = [('all 300 parts', range(len(rows))), (f'slowest 10%\n({len(slow)} parts)', slow)]
for i, (lab, idx) in enumerate(groups):
    tot = sum(rows[j]['time_s']['total'] for j in idx)
    left = 0
    for k, name, col in STAGES:
        w = sum(rows[j]['time_s'][k] for j in idx) / tot
        b.barh(i, w, left=left, color=col, label=name if i == 0 else None)
        if w > 0.07:
            b.text(left + w / 2, i, f'{w:.0%}', ha='center', va='center', fontsize=10)
        left += w
b.set_yticks([0, 1]); b.set_yticklabels([g[0] for g in groups]); b.invert_yaxis()
b.set_xlim(0, 1); b.set_xticks([])
share = T[slow].sum() / T.sum()
b.set_title(f'Where the time goes (slowest 10% use {share:.0%} of all time)', fontsize=11)
b.legend(ncol=3, fontsize=9, frameon=False, loc='upper center', bbox_to_anchor=(0.5, -0.02))

c = ax[2]
data = [T[~S], T[S]]
labs = [f'scored exactly\n({(~S).sum()} parts)', f'needed sampled scoring\n({S.sum()} parts)']
c.boxplot(data, widths=0.5, showfliers=False, medianprops={'color': 'black'})
for i, v in enumerate(data):
    x = np.random.default_rng(i).normal(i + 1, 0.06, len(v))
    c.scatter(x, v, s=8, alpha=0.4, color=[BLUE, ORANGE][i], edgecolor='none')
    c.text(i + 1.3, np.median(v), f'median\n{np.median(v):.1f} min', va='center', fontsize=9)
c.set_yscale('log'); c.set_xticks([1, 2]); c.set_xticklabels(labs, fontsize=10)
c.set_ylabel('minutes per part')
c.set_title(f'Parts needing sampled scoring: {T[S].sum() / T.sum():.0%} of all time', fontsize=11)
for x in ax:
    for s in ('top', 'right'):
        x.spines[s].set_visible(False)
fig.text(0.5, -0.04, 'Optimizer v3, seed 0, 300 held-out parts. "Sampled scoring": a candidate program\'s surface was '
         'not cleanly closed, so its overlap with the target was estimated by sampling points instead of computed exactly.',
         ha='center', fontsize=9, color='#555')
fig.tight_layout()
fig.savefig(os.path.join(HERE, 'time_drivers.png'), dpi=200, bbox_inches='tight')
print('saved', os.path.join(HERE, 'time_drivers.png'))
