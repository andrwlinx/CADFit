"""Thumbnails of every open-weight agent's delivered mesh (same camera, normalization and decimation as
the optimizer atlas, ../parts_2026-11-19/render_parts.py), one PNG per episode, orange for code and
blue for skills (the gallery's colors).

  .venv/bin/python bench/figures/os300_2026-11-30/render_agents.py <stl_root> [--jobs 8]

<stl_root>/<model>/<toolset>/<part>.stl (copied from the run dir: the scorer's replay mesh when it
exists, otherwise the episode's own mesh) -> renders/<model>_<toolset>/<part>.png
"""
import argparse
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'parts_2026-11-19'))
import render_parts as rp  # noqa: E402  (a real module, so worker processes can pickle rp.render)
rp.COL['code'] = (0.92, 0.41, 0.20)    # #eb6834, the gallery's code color
rp.COL['skills'] = (0.16, 0.47, 0.84)  # #2a78d6, the gallery's skills color


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('stl_root')
    ap.add_argument('--jobs', type=int, default=8)
    a = ap.parse_args()
    todo = []
    for model in sorted(os.listdir(a.stl_root)):
        for ts in ('code', 'skills'):
            src = os.path.join(a.stl_root, model, ts)
            if not os.path.isdir(src):
                continue
            dst = os.path.join(HERE, 'renders', f'{model}_{ts}')
            os.makedirs(dst, exist_ok=True)
            todo += [(os.path.join(src, f), os.path.join(dst, f[:-4] + '.png'), ts)
                     for f in sorted(os.listdir(src)) if f.endswith('.stl')]
    with ProcessPoolExecutor(a.jobs) as ex:
        res = list(ex.map(rp.render, todo, chunksize=4))
    bad = [r for r in res if r[1].startswith('failed')]
    print(f'{len(res)} renders, {len(bad)} failed')
    for r in bad[:10]:
        print(' ', r)


if __name__ == '__main__':
    main()
