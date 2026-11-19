"""Input-side complexity of every part in a cohort (Ghadi meeting 2026-11-19: what makes a part
slow or hard). Descriptive only; no outcome is used here.

Per part, from the CADBench STEP (the ground-truth B-rep) and the STL the systems receive:
  faces, edges, solids       B-rep counts (CADBench's `hard` label is a face-count rule)
  surf_<type>                faces per surface type (plane, cylinder, cone, sphere, torus, bspline, other)
  curved_frac                share of faces that are not planar
  triangles, vertices        size of the input mesh
  extent_ratio               longest / shortest bounding-box side
  split                      benchA (bench1B) or benchE (bench1A)

  .venv/bin/python bench/analysis/part_complexity.py bench/cadbench/fresh2 \
      --out results/heldout/part_complexity.json --jobs 8
"""
import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SURF = {0: 'plane', 1: 'cylinder', 2: 'cone', 3: 'sphere', 4: 'torus', 5: 'bezier', 6: 'bspline'}


def one(args):
    stl_dir, part = args
    import trimesh
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.STEPControl import STEPControl_Reader
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    rec = {'part': part}
    r = STEPControl_Reader()
    if r.ReadFile(os.path.join(stl_dir, part + '.step')) == IFSelect_RetDone:
        r.TransferRoots()
        shape = r.OneShape()

        def count(kind):
            e, n = TopExp_Explorer(shape, kind), 0
            while e.More():
                n += 1
                e.Next()
            return n
        surf = {}
        e = TopExp_Explorer(shape, TopAbs_FACE)
        while e.More():
            t = SURF.get(int(BRepAdaptor_Surface(TopoDS.Face_s(e.Current())).GetType()), 'other')
            surf[t] = surf.get(t, 0) + 1
            e.Next()
        nf = sum(surf.values())
        rec.update({'faces': nf, 'edges': count(TopAbs_EDGE), 'solids': count(TopAbs_SOLID),
                    **{f'surf_{k}': v for k, v in surf.items()},
                    'curved_frac': (nf - surf.get('plane', 0)) / nf if nf else None})
    m = trimesh.load(os.path.join(stl_dir, part + '.stl'), force='mesh')
    ext = sorted(m.extents)
    rec.update({'triangles': int(len(m.faces)), 'vertices': int(len(m.vertices)),
                'extent_ratio': float(ext[2] / max(ext[0], 1e-9))})
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('stl_dir')
    ap.add_argument('--out', required=True)
    ap.add_argument('--jobs', type=int, default=8)
    a = ap.parse_args()
    split = {}
    for sp, rows in json.load(open(os.path.join(ROOT, 'bench', 'cadbench', 'index.json'))).items():
        for r in rows:
            split[r['file_id']] = sp
    parts = sorted(f[:-4] for f in os.listdir(a.stl_dir) if f.endswith('.stl'))
    with ProcessPoolExecutor(a.jobs) as ex:
        recs = list(ex.map(one, [(a.stl_dir, p) for p in parts]))
    for r in recs:
        r['split'] = split.get(r['part'])
    json.dump({r['part']: r for r in recs}, open(a.out, 'w'), indent=1)
    fs = sorted(r.get('faces') or 0 for r in recs)
    print(f'{len(recs)} parts; B-rep faces median {fs[len(fs) // 2]}, max {fs[-1]}')


if __name__ == '__main__':
    main()
