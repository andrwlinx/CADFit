"""Thumbnail renders of many parts, one PNG each, all with the same camera and normalization
(Ghadi meeting 2026-11-19: show every part's input and generated geometry).

  .venv/bin/python bench/figures/parts_2026-11-19/render_parts.py <stl_dir> <out_dir> \
      [--color grey|blue] [--name-from-dir] [--jobs 8]

<stl_dir> holds <part>.stl files, or with --name-from-dir, <part>/<file> folders where <file>
is --file (default best_greedy_parallel_iterative.stl). Meshes are scaled so the largest
extent spans [-1, 1] (as the judge does) and decimated to at most 12k triangles for drawing.
"""
import argparse
import os
from concurrent.futures import ProcessPoolExecutor

COL = {'grey': (0.62, 0.62, 0.62), 'blue': (0.13, 0.32, 0.50), 'red': (0.80, 0.15, 0.12)}


def render(args):
    src, dst, color = args
    if os.path.exists(dst):
        return dst, 'cached'
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    import trimesh
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    try:
        m = trimesh.load(src, force='mesh')
        m.apply_translation(-m.bounds.mean(axis=0))
        m.apply_scale(2.0 / max(m.extents.max(), 1e-9))
        if len(m.faces) > 12000:
            try:
                m = m.simplify_quadric_decimation(face_count=12000)
            except Exception:  # noqa: BLE001  (decimation backend missing: subsample faces)
                idx = np.random.default_rng(0).choice(len(m.faces), 12000, replace=False)
                m = trimesh.Trimesh(m.vertices, m.faces[idx], process=False)
        tri = m.vertices[m.faces]
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        light = np.array([0.4, -0.5, 0.75]); light /= np.linalg.norm(light)
        with np.errstate(all='ignore'):
            shade = np.nan_to_num(0.45 + 0.55 * np.abs(n @ light), nan=0.7)
        fc = np.clip(np.outer(shade, COL[color]), 0, 1)
        fig = plt.figure(figsize=(2.4, 2.4))
        ax = fig.add_subplot(projection='3d')
        ax.add_collection3d(Poly3DCollection(tri, facecolors=fc, edgecolors='none'))
        ax.set_xlim(-1, 1); ax.set_ylim(-1, 1); ax.set_zlim(-1, 1)
        ax.set_box_aspect((1, 1, 1)); ax.view_init(24, -60); ax.axis('off')
        fig.subplots_adjust(0, 0, 1, 1)
        fig.savefig(dst, dpi=100)
        plt.close(fig)
        return dst, 'ok'
    except Exception as e:  # noqa: BLE001
        return dst, f'failed: {type(e).__name__}: {e}'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('stl_dir')
    ap.add_argument('out_dir')
    ap.add_argument('--color', default='grey', choices=sorted(COL))
    ap.add_argument('--name-from-dir', action='store_true')
    ap.add_argument('--file', default='best_greedy_parallel_iterative.stl')
    ap.add_argument('--jobs', type=int, default=8)
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    if a.name_from_dir:
        todo = [(os.path.join(a.stl_dir, p, a.file), os.path.join(a.out_dir, p + '.png'), a.color)
                for p in sorted(os.listdir(a.stl_dir)) if os.path.exists(os.path.join(a.stl_dir, p, a.file))]
    else:
        todo = [(os.path.join(a.stl_dir, f), os.path.join(a.out_dir, f[:-4] + '.png'), a.color)
                for f in sorted(os.listdir(a.stl_dir)) if f.endswith('.stl')]
    with ProcessPoolExecutor(a.jobs) as ex:
        res = list(ex.map(render, todo))
    bad = [r for r in res if r[1].startswith('failed')]
    print(f'{len(res)} renders, {len(bad)} failed')
    for r in bad[:10]:
        print(' ', r)


if __name__ == '__main__':
    main()
