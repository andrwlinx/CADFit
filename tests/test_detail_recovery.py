"""detail_recovery sheet mode: a thin bent strip that no single prism fits."""
import os
import sys

import numpy as np
import trimesh

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import detail_recovery as dr  # noqa: E402


def _bent_strip(t=0.01):
    a = trimesh.creation.box((1.0, 0.1, t))
    b = trimesh.creation.box((1.0, 0.1, t))
    b.apply_translation((0.5, 0, 0))
    b.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 3, (0, 1, 0)))
    b.apply_translation((0.5, 0, 0))
    return trimesh.util.concatenate([a, b])


def test_sheet_covers_bent_strip_without_padding():
    m = _bent_strip()
    P, _ = trimesh.sample.sample_surface(m, 4000, seed=0)
    slabs = dr.fit_sheet(P, m)
    assert slabs
    # Thin: no slab is thicker than a sheet patch may be, i.e. PAD was not added.
    assert all(s['hi'] - s['lo'] <= dr.SHEET_THICK for s in slabs)
    # And together they lie over nearly the whole strip.
    Q = np.concatenate([dr._prism_points(s, n=3000) for s in slabs])
    from scipy.spatial import cKDTree
    assert np.percentile(cKDTree(Q).query(P)[0], 95) < 0.05


def test_sheet_rejects_a_solid_block():
    m = trimesh.creation.box((1.0, 0.8, 0.6))
    P, _ = trimesh.sample.sample_surface(m, 3000, seed=0)
    for s in dr.fit_sheet(P, m):  # only faces of the block may be covered, never its inside
        assert s['hi'] - s['lo'] <= dr.SHEET_THICK


def test_prism_padding_unchanged():
    P = np.random.default_rng(0).uniform(-0.5, 0.5, (500, 3))
    p, q = dr._prism(P, np.array([0, 0, 1.0])), dr._prism(P, np.array([0, 0, 1.0]), pad=0.0)
    assert np.isclose((p['hi'] - p['lo']) - (q['hi'] - q['lo']), 2 * dr.PAD)


def _recover_pin(tmp_path, tail):
    """A block with a missed pin: does the pin reach the CAD that the program delivers?"""
    block = trimesh.creation.box((2.0, 1.0, 0.5))
    pin = trimesh.creation.box((0.2, 0.2, 0.5)); pin.apply_translation((0, 0, 0.5))
    gt = str(tmp_path / 'part.stl')
    trimesh.boolean.union([block, pin], engine='manifold').export(gt)
    m = trimesh.load(gt)  # the program is written in the normalized frame, centred on the bounding box
    z = -m.bounds.mean(0)[2]
    prog = tmp_path / 'prog.py'
    prog.write_text(f"import cadquery as cq\nresult = cq.Workplane('XY').box(2, 1, 0.5).translate((0, 0, {z}))\n" + tail)
    out = str(tmp_path / 'out.py')
    rec = dr.recover(str(gt), str(prog), out, iou_fn=lambda g, r: 1.0, log=lambda *a: None)
    stl = str(tmp_path / 'out.stl')
    assert dr.build(open(out).read(), stl)[:2] == (True, True)
    return rec, trimesh.load(stl).volume


def test_added_piece_reaches_the_delivered_cad(tmp_path):
    rec, vol = _recover_pin(tmp_path, '')
    assert rec['after']['hd'] < 0.1 < rec['before']['hd'] and vol > 1.015


def test_added_piece_reaches_final_result(tmp_path):
    # build() and bench/cad_replay.py deliver final_result when a program defines it
    rec, vol = _recover_pin(tmp_path, 'final_result = result\n')
    assert rec['after']['hd'] < 0.1 < rec['before']['hd'] and vol > 1.015


def test_trial_that_writes_no_mesh_is_rejected(tmp_path, monkeypatch):
    # CadQuery's STL export can write nothing without raising; that trial must be skipped, not crash the part
    import cadquery as cq
    real = cq.exporters.export

    def export(shape, fname, *a, **k):
        if not os.path.basename(fname).startswith('trial_'):
            real(shape, fname, *a, **k)

    monkeypatch.setattr(cq.exporters, 'export', export)
    rec, vol = _recover_pin(tmp_path, '')
    assert [p['kept'] for p in rec['pieces']] == [False] and 'no mesh' in rec['pieces'][0]['why']
    assert rec['after'] == rec['before'] and np.isclose(vol, 1.0)  # the original CAD is delivered
