"""Plain-language chart of the 300-part held-out test (meeting 2026-11-19).
Numbers from paper/numbers.tex (hDZero, hDX, hMeanVTwox, hMeanVThreex, hTrim) and the
invalid-delivery counts shown in paper/figures/hero.png (mean over 3 replays).

  .venv/bin/python bench/figures/meeting_2026-11-19/make_heldout_simple.py
"""
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
plt.rcParams.update({'font.family': 'sans-serif', 'font.size': 12})
BLUE, GREY = '#1f4e79', '#999999'
labels = ['Old', '+ check', 'v2', 'v3', 'v3 + trim']
score = [0.798, 0.901, 0.930, 0.936, 0.945]
broken = [41, 7, 1.7, 0.7, 0.7]
blabel = ['41', '7', '2', 'under 1', 'under 1']
cols = [GREY] + [BLUE] * 4
fig, (a, b) = plt.subplots(1, 2, figsize=(11, 3.8))
a.bar(labels, score, color=cols, width=0.6); a.set_ylim(0.7, 1.0)
for i, v in enumerate(score):
    a.text(i, v + 0.006, f'{v:.3f}', ha='center', weight='bold', fontsize=13)
a.set_title('Average score (higher is better)')
b.bar(labels, broken, color=cols, width=0.6); b.set_ylim(0, 48)
for i, v in enumerate(blabel):
    b.text(i, broken[i] + 1, v, ha='center', weight='bold', fontsize=13)
b.set_title('Broken outputs out of 300 (lower is better)')
for ax in (a, b):
    for s in ('top', 'right', 'left'):
        ax.spines[s].set_visible(False)
    ax.set_yticks([])
a.set_xlabel('score axis starts at 0.7', fontsize=9, color='#555')
fig.tight_layout()
fig.savefig(os.path.join(HERE, 'simple_heldout.png'), dpi=220)
