"""Appendix figure (paper/figures/os300_examples.pdf): delivered shapes of the six open-weight models on
four held-out fresh2 parts, with code and with the CADFit tools. Parts are drawn by a fixed seed (two per
split), not selected by outcome. Each cell is the episode's delivered mesh as rendered for the per-part
gallery (bench/figures/os300_2026-11-30/, renders/<model>_<toolset>/), recoloured from the gallery's blue to
the paper's CADFit green; the number is the episode's validity-gated IoU (results/os300).

  .venv/bin/python paper/figures/make_os300_examples.py
"""
import colorsys
import json
import os
import random

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
GAL = os.path.join(ROOT, 'bench', 'figures', 'os300_2026-11-30', 'renders')
INP = os.path.join(ROOT, 'bench', 'figures', 'parts_2026-11-19', 'input')
plt.rcParams.update({'font.family': 'serif', 'font.size': 7.5, 'pdf.fonttype': 42})
MUTED = '#52514e'
GREEN_H = colorsys.rgb_to_hsv(0x1b / 255, 0xaf / 255, 0x7a / 255)[0]
MODELS = [('gemma4-31b', 'Gemma 4 31B'), ('qwen36-35b-a3b', 'Qwen 3.6 35B-A3B'), ('gptoss-120b', 'gpt-oss-120b'),
          ('devstral2-24b', 'Devstral 2 24B'), ('qwen38-27b', 'Qwen 3.8 27B'), ('gptoss-20b', 'gpt-oss-20b')]


def load(path, recolour):
    im = np.asarray(Image.open(path).convert('RGB')).astype(float) / 255
    if recolour:
        import matplotlib.colors as mc
        hsv = mc.rgb_to_hsv(im)
        blue = (hsv[..., 0] > 0.5) & (hsv[..., 0] < 0.72) & (hsv[..., 1] > 0.25)
        hsv[..., 0] = np.where(blue, GREEN_H, hsv[..., 0])
        im = mc.hsv_to_rgb(hsv)
    return im


def crop(im, pad=6):
    # trim the renders' white margin so the score sits under the shape
    m = (im < 0.97).any(axis=2)
    ys, xs = np.where(m)
    if not len(ys):
        return im
    c = ((ys.min() + ys.max()) // 2, (xs.min() + xs.max()) // 2)
    h = max(ys.max() - ys.min(), xs.max() - xs.min()) // 2 + pad
    y0, x0 = max(0, c[0] - h), max(0, c[1] - h)
    return im[y0:c[0] + h, x0:c[1] + h]


def main():
    split = {p: r['split'] for p, r in json.load(open(os.path.join(ROOT, 'results', 'heldout',
                                                                    'part_complexity.json'))).items()}
    rnd = random.Random(0)
    parts = []
    for s in sorted(set(split.values())):
        parts += sorted(rnd.sample(sorted(p for p in split if split[p] == s), 2))
    sc = {}
    for f in ('os300_scores_a.json', 'os300_scores_b.json'):
        sc.update(json.load(open(os.path.join(ROOT, 'results', 'os300', f)))['conditions'])
    cols = [(p, ts) for p in parts for ts in ('code', 'skills')]
    fig, axs = plt.subplots(len(MODELS) + 1, len(cols), figsize=(7.0, 6.4),
                            gridspec_kw={'hspace': 0.28, 'wspace': 0.08})
    for j, (p, ts) in enumerate(cols):
        ax = axs[0, j]
        if ts == 'code':
            ax.imshow(crop(load(os.path.join(INP, p + '.png'), False)))
            ax.set_title(f'{p[:8]} ({split[p]})', fontsize=7, loc='left', x=0.0, color=MUTED)
        else:
            ax.text(0.0, 0.5, '\u2190 input', transform=ax.transAxes, ha='left', va='center', fontsize=6.5,
                    color=MUTED)
        for i, (m, name) in enumerate(MODELS, start=1):
            ax = axs[i, j]
            png = os.path.join(GAL, f'{m}_{ts}', p + '.png')
            r = sc[f'{m}/{ts}'].get(p) or {}
            g = float(r.get('iou_cad_gated') or 0.0)
            if os.path.exists(png):
                ax.imshow(crop(load(png, ts == 'skills')))
                lab = f'{g:.2f}' if r.get('cad_valid') else ('invalid, 0' if r.get('cad_built') else 'no build, 0')
            else:
                ax.text(0.5, 0.5, 'nothing\ndelivered', transform=ax.transAxes, ha='center', va='center',
                        fontsize=6.5, color=MUTED)
                lab = '0'
            ax.text(0.5, -0.02, lab, transform=ax.transAxes, ha='center', va='top', fontsize=6.5, color='#0b0b0b')
            if j == 0:
                ax.set_ylabel(name, fontsize=7, rotation=0, ha='right', va='center', labelpad=4)
    for ax in axs.flat:
        ax.set_xticks([])
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)
    for j, (p, ts) in enumerate(cols):
        axs[1, j].set_title('code' if ts == 'code' else 'CADFit tools', fontsize=6.5,
                            color='#eb6834' if ts == 'code' else '#1baf7a', pad=1)
    fig.subplots_adjust(left=0.155, right=0.995, top=0.965, bottom=0.03)
    fig.savefig(os.path.join(HERE, 'os300_examples.pdf'))
    fig.savefig(os.path.join(HERE, 'os300_examples.png'), dpi=160)
    print('parts:', parts)


if __name__ == '__main__':
    main()
