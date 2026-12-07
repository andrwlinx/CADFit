#!/usr/bin/env python3
"""Guard for OPENSOURCE300 amendment 2026-11-29: the parallel _gwn of tv_v3_src_p must give values
bit-identical to the frozen tv_v3_src _gwn on the real heavy part; exits 1 otherwise.

  python bench/gwn_parallel_check.py <frozen tree> <patched tree> <gt.stl> [n_points]
"""
import importlib.util
import os
import sys
import time

import numpy as np
import trimesh


def load(tree, name):
    sys.path.insert(0, os.path.join(tree, 'bench'))
    spec = importlib.util.spec_from_file_location(name, os.path.join(tree, 'bench', 'score.py'))
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    sys.path.pop(0)
    return m


if __name__ == '__main__':
    frozen, patched, gt = sys.argv[1:4]
    n = int(sys.argv[4]) if len(sys.argv) > 4 else 48
    old, new = load(frozen, 'score_frozen'), load(patched, 'score_patched')
    mesh = trimesh.load(gt, force='mesh')
    lo, hi = mesh.bounds
    Q = np.random.default_rng(0).uniform(lo, hi, (n, 3))
    t = time.time(); a = old._gwn(mesh, Q); t1 = time.time() - t
    t = time.time(); b = new._gwn(mesh, Q); t2 = time.time() - t
    same = np.array_equal(a, b)
    print(f'{len(mesh.faces)} triangles, {n} points: identical={same} serial {t1:.0f}s '
          f'parallel {t2:.0f}s ({os.environ.get("CADFIT_GWN_PROCS")} procs)', flush=True)
    sys.exit(0 if same else 1)
