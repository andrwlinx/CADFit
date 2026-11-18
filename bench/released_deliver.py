#!/usr/bin/env python3
"""Execution-verified delivery applied after the released CADFit search (arm `relx`).

Amendment 2026-11-17 (review-stage/HELDOUT_PROTOCOL.md): the released code (upstream fb31f63)
runs unchanged except the two infrastructure patches d0 also carries (arm `rel`, run with
--keep-history so the intermediate programs survive). This script then applies the same
delivery step as arm dx, mirroring run_pipeline.py's --exec-verify block:

  alternatives = the search program (best_greedy_parallel.py) + the three best single
  non-cut candidates from evaluated_operations.json (+ the best section extrusion, which the
  released search never proposes); exec_verify.verify() executes the final program, its fused
  rewrite and every alternative in fresh processes, judges each against the input STL and
  delivers the best OCC-valid one (repairing invalid solids when none is valid).

Outputs land in <out_root>/<part>/ with the names score.py reads (best_greedy_parallel_iterative.py/.stl,
final_iou.json with the exec_verify record). The `rel` part folder is then pruned to the files an
audit needs. Nothing here changes the released search or its output in <rel_root>.

  python bench/released_deliver.py <rel_root> <out_root> <stl_dir> <part> [--prune] [--ev-root bench/runs/h2s0_dx_code]
"""
import argparse
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# --ev-root: take exec_verify (and the replay/judge code it imports) from arm dx's frozen tree,
# so relx runs the delivery step dx ran. Parsed before the import.
_ev = sys.argv[sys.argv.index('--ev-root') + 1] if '--ev-root' in sys.argv else HERE
sys.path.insert(0, os.path.abspath(_ev))
import exec_verify  # noqa: E402

KEEP = ('best_greedy_parallel', 'final_iou.json', 'greedy_final_iou.json', 'evaluated_operations.json',
        'sketch_', 'generic_')


def strip_copy(src, dst):  # run_pipeline._copy_script_stripped
    lines = open(src).readlines()
    open(dst, 'w').writelines(ln for ln in lines
                              if 'cq.exporters.export' not in ln and not ln.lstrip().startswith('print('))


def alternatives(part_dir):
    alts = [('search', os.path.join(part_dir, 'best_greedy_parallel.py'))]
    eval_path = os.path.join(part_dir, 'evaluated_operations.json')
    evaluated = json.load(open(eval_path)) if os.path.exists(eval_path) else []
    ops = [op for op in evaluated if op.get('script_path') and op.get('op', 'add') != 'cut']
    ops.sort(key=lambda o: -o.get('iou', 0.0))
    for k, op in enumerate(ops[:3]):
        alts.append(('single' if k == 0 else f'single{k + 1}', op['script_path']))
    sec = [op for op in ops if '_section_' in os.path.basename(op['script_path'])]
    if sec and sec[0] not in ops[:3]:
        alts.append(('section', sec[0]['script_path']))
    return alts


def deliver(rel_root, out_root, stl_dir, part):
    src = os.path.join(rel_root, part)
    out = os.path.join(out_root, part)
    final_py = os.path.join(src, 'best_greedy_parallel_iterative.py')
    target = os.path.abspath(os.path.join(stl_dir, part + '.stl'))
    os.makedirs(out, exist_ok=True)
    rec = {'released_dir': os.path.abspath(src)}
    if not os.path.exists(final_py):
        rec.update({'chosen': None, 'error': 'released run wrote no final program', 'chosen_valid': False,
                    'validity_gated_iou': 0.0, 'delivered_unverified': True})
    else:
        try:
            rec.update(exec_verify.verify(os.path.abspath(final_py), target,
                                          os.path.abspath(os.path.join(out, 'exec_verify')), alternatives(src)))
        except Exception as e:  # noqa: BLE001  (as run_pipeline.py)
            rec.update({'chosen': None, 'error': f'{type(e).__name__}: {e}'})
        if rec.get('chosen'):
            strip_copy(rec['program'], os.path.join(out, 'best_greedy_parallel_iterative.py'))
            shutil.copy2(rec['stl'], os.path.join(out, 'best_greedy_parallel_iterative.stl'))
        else:  # nothing built: deliver the released output unverified (gated 0), as dx does
            rec.update({'chosen_valid': False, 'validity_gated_iou': 0.0, 'delivered_unverified': True})
            strip_copy(final_py, os.path.join(out, 'best_greedy_parallel_iterative.py'))
            stl = os.path.join(src, 'best_greedy_parallel_iterative.stl')
            if os.path.exists(stl):
                shutil.copy2(stl, os.path.join(out, 'best_greedy_parallel_iterative.stl'))
    final = rec['variants'][rec['chosen']]['iou_exec'] if rec.get('chosen') else None
    json.dump({'final_iou': final, 'stl_id': part, 'ground_truth': target, 'exec_verify': rec},
              open(os.path.join(out, 'final_iou.json'), 'w'), indent=2)
    return rec


def prune(part_dir):
    """Keep what the delivery and an audit read (as the beamkh arm's pruning); history is ~1 GB a part."""
    for name in os.listdir(part_dir):
        p = os.path.join(part_dir, name)
        if not name.startswith(KEEP):
            shutil.rmtree(p) if os.path.isdir(p) else os.unlink(p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('rel_root')
    ap.add_argument('out_root')
    ap.add_argument('stl_dir')
    ap.add_argument('part')
    ap.add_argument('--prune', action='store_true')
    ap.add_argument('--ev-root', default=None, help='tree to import exec_verify from (arm dx frozen code)')
    a = ap.parse_args()
    if os.path.exists(os.path.join(a.out_root, a.part, 'final_iou.json')):
        return
    rec = deliver(a.rel_root, a.out_root, a.stl_dir, a.part)
    rec['exec_verify_from'] = os.path.abspath(exec_verify.__file__)
    json.dump({**json.load(open(os.path.join(a.out_root, a.part, 'final_iou.json'))), 'exec_verify_from': rec['exec_verify_from']},
              open(os.path.join(a.out_root, a.part, 'final_iou.json'), 'w'), indent=2)
    print(f"{a.part} chosen={rec.get('chosen')} valid={rec.get('chosen_valid')} {rec.get('error') or ''}")
    if a.prune:
        prune(os.path.join(a.rel_root, a.part))


if __name__ == '__main__':
    main()
