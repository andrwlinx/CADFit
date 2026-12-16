"""Where does the delivered CAD miss the input? One PNG per part:
input coloured by distance to the CAD (two views) + the CAD (same two views).
Frame and distances as in bench/score.py hausdorff_in (input normalized by iou.normalize_mesh).
  .venv/bin/python bench/analysis/a0k_detail_diag.py bench/drive/abc0000 <dir>
<dir>/<part>/ holds best_greedy_parallel_iterative_cad.stl and .py copied from bench/runs/a0k_v3/<part>.
"""
import json, os, re, sys
import numpy as np
import trimesh
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

sys.path.insert(0, os.path.expanduser('~/CADFit'))
import iou  # noqa: E402

ABC, GB = sys.argv[1], sys.argv[2]
VIEWS = [(24, -60), (-28, 120)]
LIGHT = np.array([0.4, -0.5, 0.75]) / np.linalg.norm([0.4, -0.5, 0.75])


def dec(m, n=15000):
    if len(m.faces) <= n:
        return m
    try:
        return m.simplify_quadric_decimation(face_count=n)
    except Exception:
        idx = np.random.default_rng(0).choice(len(m.faces), n, replace=False)
        return trimesh.Trimesh(m.vertices, m.faces[idx], process=False)


def shade(tri):
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    return np.nan_to_num(0.45 + 0.55 * np.abs(n @ LIGHT), nan=0.7)


def draw(ax, tri, fc, view, star=None):
    ax.add_collection3d(Poly3DCollection(tri, facecolors=fc, edgecolors='none'))
    if star is not None:
        ax.scatter(*star, marker='*', s=220, c='lime', edgecolors='k', depthshade=False, zorder=10)
    ax.set_xlim(-1, 1); ax.set_ylim(-1, 1); ax.set_zlim(-1, 1)
    ax.set_box_aspect((1, 1, 1)); ax.view_init(*view); ax.axis('off')


summary = {}
for p in sorted(os.listdir(GB)):
    cadp = os.path.join(GB, p, 'best_greedy_parallel_iterative_cad.stl')
    if not os.path.exists(cadp):
        continue
    gt = iou.normalize_mesh(trimesh.load(os.path.join(ABC, p + '.stl'), force='mesh'))
    cad = trimesh.load(cadp, force='mesh')
    # stats on 50k area-uniform samples (as the metric)
    pts, _ = trimesh.sample.sample_surface(gt, 50000, seed=0)
    d = trimesh.proximity.closest_point(cad, pts)[1]
    far = pts[d > 0.1]
    i = int(np.argmax(d))
    # GT extents vs CAD extents (is the CAD missing a whole span?)
    ops = re.findall(r'\.(extrude|revolve|cutBlind|cutThruAll|hole|cboreHole|loft|sweep|shell|fillet|chamfer|union|cut|intersect)\(',
                     open(os.path.join(GB, p, 'best_greedy_parallel_iterative.py')).read())
    summary[p] = dict(hd=float(d[i]), p99=float(np.percentile(d, 99)), at=np.round(pts[i], 3).tolist(),
                      area_gt005=float((d > 0.05).mean()), area_gt01=float((d > 0.1).mean()),
                      far_bbox=None if not len(far) else [np.round(far.min(0), 2).tolist(), np.round(far.max(0), 2).tolist()],
                      gt_bounds=np.round(gt.bounds, 2).tolist(), cad_bounds=np.round(cad.bounds, 2).tolist(),
                      gt_faces=len(gt.faces), gt_watertight=bool(gt.is_watertight), gt_bodies=len(gt.split(only_watertight=False)) if len(gt.faces) < 200000 else None,
                      ops={o: ops.count(o) for o in sorted(set(ops))})
    # drawing
    g = dec(gt); c = dec(cad)
    tg = g.vertices[g.faces]; tc = c.vertices[c.faces]
    dg = trimesh.proximity.closest_point(cad, tg.mean(1))[1]
    cmap = plt.get_cmap('inferno_r')
    fg = cmap(np.clip(dg / 0.3, 0, 1))[:, :3] * shade(tg)[:, None]
    fcad = np.outer(shade(tc), (0.13, 0.32, 0.50))
    fig = plt.figure(figsize=(10, 5.4))
    for k, v in enumerate(VIEWS):
        draw(fig.add_subplot(2, 2, 1 + k, projection='3d'), tg, np.clip(fg, 0, 1), v, pts[i])
        draw(fig.add_subplot(2, 2, 3 + k, projection='3d'), tc, np.clip(fcad, 0, 1), v, pts[i])
    s = summary[p]
    fig.suptitle(f"{p}  hd_in={s['hd']:.3f}  p99={s['p99']:.3f}  input area >0.05 away: {100*s['area_gt005']:.1f}%  "
                 f">0.1: {100*s['area_gt01']:.1f}%\ntop: input coloured by distance to CAD (dark = missed, scale 0-0.3); "
                 f"bottom: delivered CAD; star = worst point", fontsize=9)
    fig.subplots_adjust(0, 0, 1, 0.9, 0, 0)
    fig.savefig(os.path.join(GB, f'{p}_diag.png'), dpi=110)
    plt.close(fig)
    print(p, json.dumps(s), flush=True)
json.dump(summary, open(os.path.join(GB, 'summary.json'), 'w'), indent=1)
