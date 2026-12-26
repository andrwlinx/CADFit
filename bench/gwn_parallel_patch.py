#!/usr/bin/env python3
"""Make a copy of the frozen scorer's score.py whose generalized-winding-number labels are computed
in parallel, with results bit-for-bit identical to the serial code (OPENSOURCE300_PROTOCOL.md,
amendment 2026-11-29). The serial loop evaluates fixed chunks of query points one after another;
each chunk's value depends only on that chunk, so the patched version hands whole chunks, with the
same boundaries and the same numpy expression, to forked workers when CADFIT_GWN_PROCS > 1 and the
mesh has more than 1e6 triangles (fresh2 00979463, 6.0M triangles: ~19 h per serial judge).

  python3 bench/gwn_parallel_patch.py <frozen score.py> <out score.py>
"""
import sys

OLD = '''    T = mesh.triangles
    chunk = max(1, max_elems // max(len(T), 1))
    out = np.zeros(len(Q))
    for s in range(0, len(Q), chunk):
        q = Q[s:s + chunk]
        a = T[None, :, 0, :] - q[:, None, :]
        b = T[None, :, 1, :] - q[:, None, :]
        c = T[None, :, 2, :] - q[:, None, :]
        la, lb, lc = (np.linalg.norm(x, axis=2) for x in (a, b, c))
        det = np.einsum('ijk,ijk->ij', a, np.cross(b, c))
        den = (la * lb * lc + np.einsum('ijk,ijk->ij', a, b) * lc
               + np.einsum('ijk,ijk->ij', b, c) * la + np.einsum('ijk,ijk->ij', c, a) * lb)
        out[s:s + chunk] = (2 * np.arctan2(det, den)).sum(1) / (4 * np.pi)
    return out
'''
NEW = '''    T = mesh.triangles
    chunk = max(1, max_elems // max(len(T), 1))
    out = np.zeros(len(Q))
    procs = int(os.environ.get('CADFIT_GWN_PROCS', '1'))
    if procs > 1 and len(T) > int(os.environ.get('CADFIT_GWN_MIN_TRI', '1000000')):
        # Same chunks, same expression, evaluated by forked workers: identical values.
        global _GWN_SHARED
        import multiprocessing as mp
        starts = list(range(0, len(Q), chunk))
        k = max(1, len(starts) // (procs * 16))
        spans = [(starts[i], starts[i + k] if i + k < len(starts) else len(Q)) for i in range(0, len(starts), k)]
        _GWN_SHARED = (T, Q, chunk)
        try:
            with mp.get_context('fork').Pool(procs) as pool:
                for (s0, s1), vals in zip(spans, pool.map(_gwn_span, spans)):
                    out[s0:s1] = vals
        finally:
            _GWN_SHARED = None
        return out
    for s in range(0, len(Q), chunk):
        out[s:s + chunk] = _gwn_rows(T, Q[s:s + chunk])
    return out


_GWN_SHARED = None


def _gwn_rows(T, q):
    import numpy as np
    a = T[None, :, 0, :] - q[:, None, :]
    b = T[None, :, 1, :] - q[:, None, :]
    c = T[None, :, 2, :] - q[:, None, :]
    la, lb, lc = (np.linalg.norm(x, axis=2) for x in (a, b, c))
    det = np.einsum('ijk,ijk->ij', a, np.cross(b, c))
    den = (la * lb * lc + np.einsum('ijk,ijk->ij', a, b) * lc
           + np.einsum('ijk,ijk->ij', b, c) * la + np.einsum('ijk,ijk->ij', c, a) * lb)
    return (2 * np.arctan2(det, den)).sum(1) / (4 * np.pi)


def _gwn_span(span):
    import numpy as np
    T, Q, chunk = _GWN_SHARED
    s0, s1 = span
    return np.concatenate([_gwn_rows(T, Q[s:min(s + chunk, s1)]) for s in range(s0, s1, chunk)])
'''
src = open(sys.argv[1]).read()
assert src.count(OLD) == 1, 'frozen _gwn not found verbatim'
open(sys.argv[2], 'w').write(src.replace(OLD, NEW))
print('patched', sys.argv[2])
