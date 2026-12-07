"""Figure for the open-weight study (paper/figures/opensource.pdf): six open-weight models on the 300
held-out fresh2 parts, one episode per part and toolset.

(a) validity-gated IoU of the delivered program per model and toolset, the optimizer's v3 (three-seed
    mean) dashed; (b) mean minutes per episode, hatched part waiting on the model; (c) episodes that
    ended with nothing delivered.
Sources: results/os300/os300_primary.json, os300_summary.json, results/heldout/h2_secondary_local.json.

  .venv/bin/python paper/figures/make_opensource.py
"""
import json
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
plt.rcParams.update({'font.family': 'serif', 'font.size': 8.5, 'pdf.fonttype': 42})
CODE, SKILLS, INK, MUTED = '#eb6834', '#1baf7a', '#0b0b0b', '#52514e'
MODELS = [('gemma4-31b', 'Gemma 4 31B'), ('qwen36-35b-a3b', 'Qwen 3.6 35B-A3B'), ('gptoss-120b', 'gpt-oss-120b'),
          ('devstral2-24b', 'Devstral 2 24B'), ('qwen38-27b', 'Qwen 3.8 27B'), ('gptoss-20b', 'gpt-oss-20b')]


def tidy(ax, title):
    ax.set_title(title, fontsize=9)
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    ax.tick_params(colors=MUTED)
    ax.set_xticks(range(len(MODELS)), [m[1] for m in MODELS], fontsize=6.5, rotation=35, ha='right',
                  rotation_mode='anchor')


def main():
    P = json.load(open(os.path.join(ROOT, 'results', 'os300', 'os300_primary.json')))
    S = json.load(open(os.path.join(ROOT, 'results', 'os300', 'os300_summary.json')))
    v3 = json.load(open(os.path.join(ROOT, 'results', 'heldout', 'h2_secondary_local.json')))['runs']['v3x3']['mean_gated']
    fig, axs = plt.subplots(1, 3, figsize=(7.0, 2.7), gridspec_kw={'width_ratios': [1.25, 1, 1]})
    w = 0.38
    for i, (m, _) in enumerate(MODELS):
        c, s = P['cells'][f'{m}/code']['mean'], P['cells'][f'{m}/skills']['mean']
        axs[0].plot([i - 0.12, i + 0.12], [c, s], color=MUTED, lw=0.8, zorder=1)
        axs[0].plot(i - 0.12, c, 'o', color=CODE, ms=5, zorder=2)
        axs[0].plot(i + 0.12, s, 's', color=SKILLS, ms=5, zorder=2)
        for j, ts in enumerate(('code', 'skills')):
            x = i + (j - 0.5) * (w + 0.04)
            col = CODE if ts == 'code' else SKILLS
            d = S['cells'][f'{m}/{ts}']
            axs[1].bar(x, d['mean_min'], w, color=col, edgecolor=INK if ts == 'skills' else col, lw=0.5,
                       hatch='..' if ts == 'skills' else None)
            axs[1].bar(x, d['mean_min'] * d['model_share'], w, fill=False, hatch='////', edgecolor='white', lw=0)
            axs[2].bar(x, d['no_output'], w, color=col, edgecolor=INK if ts == 'skills' else col, lw=0.5,
                       hatch='..' if ts == 'skills' else None)
    axs[0].axhline(v3, color=MUTED, ls='--', lw=0.8)
    axs[0].text(5.4, v3 - 0.012, 'optimizer v3', va='top', ha='right', fontsize=7, color=MUTED)
    axs[0].set_ylim(0, 1)
    axs[0].set_ylabel('gated IoU (delivered)')
    axs[1].axhline(30, color=MUTED, ls=':', lw=0.8)
    axs[1].set_ylabel('minutes per episode')
    axs[1].text(0.98, 0.97, 'hatched: model time', transform=axs[1].transAxes, va='top', ha='right', fontsize=7,
                color=MUTED)
    axs[2].set_ylabel('episodes (of 300)')
    for ax, t in zip(axs, ('(a) Score', '(b) Time', '(c) Nothing delivered')):
        tidy(ax, t)
    handles = [Line2D([], [], marker='o', ls='', color=CODE, label='code toolset'),
               Line2D([], [], marker='s', ls='', color=SKILLS, label='CADFit toolset (revised package; dotted bars)')]
    fig.legend(handles=handles, frameon=False, fontsize=7.5, loc='upper center', ncol=2)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(os.path.join(HERE, 'opensource.pdf'))
    fig.savefig(os.path.join(HERE, 'opensource.png'), dpi=200)


if __name__ == '__main__':
    main()
