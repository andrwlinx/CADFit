#!/usr/bin/env python3
"""
Detail recovery: put back the small features the delivered CAD misses.

The greedy selection keeps operations by IoU gain, so a pin, shaft, clip or thin
bar that holds <1% of the volume is never kept, while the one-sided Hausdorff
distance (input -> CAD, bench/score.py hausdorff_in) shows it plainly. This pass
runs after delivery, on the CadQuery program and the input mesh:

  1. sample the input surface; points farther than TAU from the CAD are "missed";
  2. group missed points into connected pieces (radius graph);
  3. per piece, fit a prism: the convex hull of the points projected along one of
     a few axes (the piece's principal axes and x/y/z), extruded over their span.
     A thin bent piece that no prism fits (a strip, a tab) is split into flat
     patches, each a thin slab along its own normal (sheet mode, fit_sheet).
     A piece outside the CAD solid is missing material (union the prism; its
     interior must be filled in the input). A piece inside the CAD solid is a
     missed hole or pocket (cut the prism; its interior must be empty in the
     input). Occupancy of the input is the generalized winding number, so soups
     work. A prism that spills is split in two along its long axis and refit;
  4. greedily keep a piece only if the rebuilt program is still a valid solid,
     hd_in p99 goes down and IoU does not drop by more than IOU_SLACK.

The output is the delivered program with `result = result.union(...)` /
`result = result.cut(...)` lines appended, in the same normalized frame.

  python detail_recovery.py <input.stl> <program.py> <out_program.py> [--json rec.json]
"""
import argparse
import json
import os
import sys
import tempfile
import time

import numpy as np
np.seterr(all="ignore")  # Accelerate matmul raises spurious overflow warnings on macOS
import trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import ConvexHull, cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import iou  # noqa: E402
from gwn_repair import _gwn_fast  # noqa: E402

TAU = 0.03          # an input point this far from the CAD is missed (frame: largest extent spans [-1, 1])
LINK = 0.025        # missed points closer than this belong to the same piece
MIN_POINTS = 60     # of N_SAMPLES; smaller pieces are specks
N_SAMPLES = 60000
MAX_SPILL = 0.30    # share of a prism's interior that may disagree with the input's occupancy
MAX_DEPTH = 3       # splits of a spilling piece
PAD = 0.004         # prism overrun at both ends so it fuses with the body it touches
MIN_THICK = 0.008   # thinner prisms are padded to this
IOU_SLACK = 0.003
MAX_PIECES = 12
# Sheet mode, for thin bent pieces (a strip or tab) that no single prism fits:
SHEET_THICK = 0.02       # a patch at most this thick along its own normal is a sheet patch
                         # (slabs are not padded: on 00000607 PAD cost 0.012 IoU, p99 the same)
SHEET_NEAR = 0.012       # slab points this close to the input surface lie on the sheet
SHEET_MAX_DEPTH = 6      # up to 64 patches
SHEET_MIN_POINTS = 30
SHEET_IOU_SLACK = 0.01   # the soup judge often reads a thin open sheet as empty, so a slab
                         # filling it costs IoU it cannot see; hd_in still has to drop


def _frame(a):
    a = a / np.linalg.norm(a)
    t = np.array([1.0, 0, 0]) if abs(a[0]) < 0.9 else np.array([0, 1.0, 0])
    u = np.cross(a, t); u /= np.linalg.norm(u)
    return u, np.cross(a, u)


def _prism(P, a, pad=None):
    """Convex-hull prism of points P along axis a: (origin, a, u, 2D polygon, height) or None."""
    u, v = _frame(a)
    s = P @ a
    q = np.c_[P @ u, P @ v]
    try:
        hull = ConvexHull(q)
    except Exception:  # noqa: BLE001 (collinear points: degenerate in this direction)
        return None
    poly = q[hull.vertices]
    if hull.volume < 1e-6:  # 2D hull area
        return None
    pad = PAD if pad is None else pad
    lo, hi = s.min() - pad, s.max() + pad
    if hi - lo < MIN_THICK:
        m = 0.5 * (lo + hi); lo, hi = m - MIN_THICK / 2, m + MIN_THICK / 2
    return dict(a=a, u=u, v=v, poly=poly, lo=float(lo), hi=float(hi), area=float(hull.volume))


def _prism_points(pr, n=600, seed=0):
    """Uniform points inside a prism (rejection in the polygon's bounding box)."""
    rng = np.random.default_rng(seed)
    poly = pr['poly']  # convex, counter-clockwise (ConvexHull vertex order in 2D)
    edge = np.roll(poly, -1, axis=0) - poly
    mn, mx = poly.min(0), poly.max(0)
    out = []
    for _ in range(20):
        q = rng.uniform(mn, mx, size=(4 * n, 2))
        rel = q[:, None, :] - poly[None, :, :]
        inside = (edge[None, :, 0] * rel[:, :, 1] - edge[None, :, 1] * rel[:, :, 0] >= 0).all(1)
        q = q[inside]
        out.append(q)
        if sum(len(x) for x in out) >= n:
            break
    q = np.concatenate(out)[:n]
    if not len(q):
        return np.zeros((0, 3))
    s = rng.uniform(pr['lo'], pr['hi'], size=len(q))
    return np.outer(q[:, 0], pr['u']) + np.outer(q[:, 1], pr['v']) + np.outer(s, pr['a'])


class Occupancy:
    """Inside test for the input (winding number, tolerant of soups) and the CAD."""

    def __init__(self, gt, cad):
        self.gt, self.cad = gt, cad
        self.cad_watertight = cad.is_watertight

    def gt_in(self, Q):
        return _gwn_fast(self.gt, Q) > 0.5

    def cad_in(self, Q):
        if self.cad_watertight:
            return self.cad.contains(Q)
        return _gwn_fast(self.cad, Q) > 0.5


def fit_piece(P, mode, occ, depth=0):
    """Prisms covering missed points P. mode 'add': interior must be filled in the
    input (and is outside the CAD); mode 'cut': interior must be empty in the input."""
    c = P.mean(0)
    _, _, Vt = np.linalg.svd(P - c, full_matrices=False)
    axes = list(Vt) + [np.eye(3)[i] for i in range(3)]
    best = None
    for a in axes:
        pr = _prism(P, a)
        if pr is None:
            continue
        Q = _prism_points(pr)
        if len(Q) < 50:
            continue
        g = occ.gt_in(Q)
        spill = float(1 - g.mean()) if mode == 'add' else float(g.mean())
        # tie-break: prefer the smaller prism (less to get wrong)
        key = (round(spill, 2), pr['area'] * (pr['hi'] - pr['lo']))
        if best is None or key < best[0]:
            best = (key, pr, spill)
    if best is not None and best[2] <= MAX_SPILL:
        best[1]['spill'] = best[2]
        return [best[1]]
    if depth >= MAX_DEPTH or len(P) < 2 * MIN_POINTS:
        return []
    side = (P - c) @ Vt[0] > 0  # split across the long axis, refit both halves
    return fit_piece(P[side], mode, occ, depth + 1) + fit_piece(P[~side], mode, occ, depth + 1)


def fit_sheet(P, gt, depth=0):
    """Thin slabs covering a thin, possibly bent piece: split it along its long axis
    until each patch is flat (at most SHEET_THICK across along its own normal), and
    fit each with a prism along that normal. Checked by distance to the input surface
    rather than by occupancy, since the winding number of a thin open sheet is near 0
    (on 00000607 every prism over the strip read 2-3% filled)."""
    c = P.mean(0)
    _, _, Vt = np.linalg.svd(P - c, full_matrices=False)
    pr = _prism(P, Vt[2], pad=0.0)
    if pr is not None and pr['hi'] - pr['lo'] <= SHEET_THICK:
        Q = _prism_points(pr)
        if len(Q) >= 50:
            dist = trimesh.proximity.closest_point(gt, Q)[1]
            spill = float((dist > max(SHEET_NEAR, 0.5 * (pr['hi'] - pr['lo']))).mean())
            if spill <= MAX_SPILL:
                pr['spill'] = spill
                return [pr]
    if depth >= SHEET_MAX_DEPTH or len(P) < 2 * SHEET_MIN_POINTS:
        return []
    side = (P - c) @ Vt[0] > 0
    return fit_sheet(P[side], gt, depth + 1) + fit_sheet(P[~side], gt, depth + 1)


def missed_pieces(gt, cad, occ, n=N_SAMPLES, seed=0):
    pts, _ = trimesh.sample.sample_surface(gt, n, seed=seed)
    d = trimesh.proximity.closest_point(cad, pts)[1]
    far = pts[d > TAU]
    if len(far) < MIN_POINTS:
        return pts, d, []
    pairs = cKDTree(far).query_pairs(LINK, output_type='ndarray')
    A = coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(far), len(far)))
    k, lab = connected_components(A, directed=False)
    pieces = []
    for i in range(k):
        P = far[lab == i]
        if len(P) < MIN_POINTS:
            continue
        inside = occ.cad_in(P).mean()
        pieces.append(dict(points=P, n=len(P), mode='cut' if inside > 0.5 else 'add',
                           dmax=float(d[d > TAU][lab == i].max())))
    pieces.sort(key=lambda p: -p['n'] * p['dmax'])
    return pts, d, pieces[:MAX_PIECES]


def prism_code(pr, name):
    o = pr['lo'] * pr['a']
    f = lambda x: '(' + ', '.join(f'{float(t):.6f}' for t in x) + ')'  # noqa: E731
    pts = ', '.join(f'({x:.5f}, {y:.5f})' for x, y in pr['poly'])
    return (f"{name} = cq.Workplane(cq.Plane(origin={f(o)}, xDir={f(pr['u'])}, normal={f(pr['a'])}))"
            f".polyline([{pts}]).close().extrude({pr['hi'] - pr['lo']:.6f})\n")


def build(code, out_stl):
    """Run a program in-process like bench/cad_replay.py: (built, valid, error)."""
    import cadquery as cq
    try:
        ns = {}
        exec(compile(code, '<detail_recovery>', 'exec'), ns)
        res = ns.get('final_result', ns.get('result'))
        shape = res.val() if isinstance(res, cq.Workplane) else res
        if isinstance(res, cq.Workplane) and len(res.vals()) > 1:
            shape = cq.Compound.makeCompound([v for v in res.vals() if isinstance(v, cq.Shape)])
        solids = shape.Solids()
        valid = bool(shape.isValid() and solids and all(s.isValid() for s in solids))
        cq.exporters.export(shape, out_stl, tolerance=1e-3, angularTolerance=0.1)
        if not os.path.exists(out_stl) or os.path.getsize(out_stl) <= 84:  # 84 bytes: an STL with no triangles
            return False, False, 'the export wrote no mesh'  # the exporter does not raise (00001576)
        return True, valid, None
    except Exception as e:  # noqa: BLE001
        return False, False, f'{type(e).__name__}: {str(e)[:200]}'


def evaluate(gt_path, gt, stl, iou_fn, n=N_SAMPLES):
    cad = trimesh.load(stl, force='mesh')
    pts, _ = trimesh.sample.sample_surface(gt, n, seed=1)  # seed differs from detection
    d = trimesh.proximity.closest_point(cad, pts)[1]
    return dict(iou=float(iou_fn(gt_path, stl)), hd=float(d.max()), p99=float(np.percentile(d, 99)))


def recover(gt_path, prog_path, out_path, iou_fn=None, log=print):
    t0 = time.time()
    if iou_fn is None:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bench'))
        import score
        iou_fn = lambda g, r: score.soup_iou(g, r)['iou']  # noqa: E731
    gt = iou.normalize_mesh(trimesh.load(gt_path, force='mesh'))
    code = open(prog_path).read()
    has_final = 'final_result' in code  # then final_result is what gets delivered, not result
    if has_final:
        code += '\nresult = final_result\n'
    tmp = tempfile.mkdtemp(prefix='dr_')
    base_stl = os.path.join(tmp, 'base.stl')
    built, valid, err = build(code, base_stl)
    rec = dict(part=os.path.basename(os.path.dirname(prog_path)), base_built=built, base_valid=valid, pieces=[])
    if not built:
        rec['error'] = err
        open(out_path, 'w').write(open(prog_path).read())
        return rec
    cad = trimesh.load(base_stl, force='mesh')
    occ = Occupancy(gt, cad)
    cur = evaluate(gt_path, gt, base_stl, iou_fn)
    rec['before'] = cur
    _, _, pieces = missed_pieces(gt, cad, occ)
    log(f"  base iou={cur['iou']:.4f} hd={cur['hd']:.3f} p99={cur['p99']:.3f}; {len(pieces)} missed pieces")
    k = 0
    for pc in pieces:
        prisms, sheet = fit_piece(pc['points'], pc['mode'], occ), False
        if not prisms and pc['mode'] == 'add':
            prisms, sheet = fit_sheet(pc['points'], gt), True
        entry = dict(n=pc['n'], mode=pc['mode'], sheet=sheet, dmax=round(pc['dmax'], 3), prisms=len(prisms), kept=False)
        if not prisms:
            entry['why'] = 'no prism within spill limit'
            rec['pieces'].append(entry); continue
        add = ''
        for pr in prisms:
            k += 1
            add += prism_code(pr, f'detail_{k}')
            add += f"result = result.{'union' if pc['mode'] == 'add' else 'cut'}(detail_{k})\n"
        if has_final:
            add += 'final_result = result\n'
        trial = code + '\n# detail recovery (detail_recovery.py)\n' + add if '# detail recovery' not in code else code + add
        stl = os.path.join(tmp, f'trial_{k}.stl')
        built, valid, err = build(trial, stl)
        if not (built and valid):
            entry['why'] = f'does not build valid ({err})'
            rec['pieces'].append(entry); continue
        new = evaluate(gt_path, gt, stl, iou_fn)
        entry.update(iou=round(new['iou'], 4), p99=round(new['p99'], 4), hd=round(new['hd'], 4))
        if new['p99'] < cur['p99'] - 1e-4 and new['iou'] >= cur['iou'] - (SHEET_IOU_SLACK if sheet else IOU_SLACK):
            code, cur, entry['kept'] = trial, new, True
        else:
            entry['why'] = 'no gain'
        rec['pieces'].append(entry)
        log(f"  piece n={pc['n']} {pc['mode']}{' sheet' if sheet else ''} prisms={len(prisms)}: "
            f"iou={new['iou']:.4f} p99={new['p99']:.3f} -> {'kept' if entry['kept'] else entry['why']}")
    rec['after'] = cur
    rec['seconds'] = round(time.time() - t0, 1)
    open(out_path, 'w').write(code)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('gt'); ap.add_argument('program'); ap.add_argument('out')
    ap.add_argument('--json')
    a = ap.parse_args()
    rec = recover(a.gt, a.program, a.out)
    print(json.dumps({k: v for k, v in rec.items() if k != 'pieces'}))
    if a.json:
        json.dump(rec, open(a.json, 'w'), indent=1)


if __name__ == '__main__':
    main()
