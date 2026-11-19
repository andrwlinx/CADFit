"""Per-part time breakdown and complexity of the optimizer's held-out run (Ghadi meeting
2026-11-19: what drives time up). Descriptive; not part of any preregistered test.

Inputs (one arm, default h2s0_v3 = optimizer v3, seed 0):
  <run>/profile.jsonl        CADFIT_PROFILE events of every part (run_parallel_arms.sh)
  <run>/<part>/final_iou.json and best_greedy_parallel_iterative.py   the delivery
  results/heldout/pipe/h2_scores_<arm>.json   validity-gated IoU (score.py --cad)
  results/heldout/part_complexity.json        input complexity (part_complexity.py)

Stages per part (main pipeline process; the last start of a part counts when it was restarted):
  prepare    stl_start -> first analysis step (input checks, decimation, alpha-wrap)
  sketches   the eight analysis steps (contours, loops, directions, translation, axis loops,
             revolve, section extrusion, axis-aligned sketches)
  search     "Greedy CAD reconstruction" (candidate evaluation + beam search)
  refine     end of search -> exec_verify start (iterative over/under refinement)
  check      the execution check (exec_verify: build, validate, judge every variant)

  .venv/bin/python bench/analysis/part_time_drivers.py bench/runs_local/h2s0_v3 \
      --scores results/heldout/pipe/h2_scores_h2s0_v3.json --out results/heldout/part_time_drivers.json
"""
import argparse
import json
import os
import re
import statistics as st

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SEARCH = 'Greedy CAD reconstruction'
OPS = ('extrude', 'revolve', 'cut', 'sweep', 'loft', 'union', 'intersect')
SEGS = ('lineTo', 'threePointArc', 'spline', 'circle', 'rect', 'polyline', 'ellipse')


def events(path):
    out = []
    for line in open(path):
        try:
            out.append(json.loads(line))
        except ValueError:  # concurrent appends occasionally interleave two lines
            pass
    return out


def stages(evs):
    by_pid, start = {}, {}
    for r in evs:
        if r['kind'] == 'stl_start':
            part = os.path.basename(r['stl'])[:-4]
            start[part] = (r['pid'], r['t'])  # last start wins
    for r in evs:
        by_pid.setdefault(r['pid'], []).append(r)
    out = {}
    for part, (pid, t0) in start.items():
        rs = sorted((r for r in by_pid[pid] if r['t'] >= t0), key=lambda r: r['t'])
        steps = [r for r in rs if r['kind'] == 'step']
        done = next((r for r in rs if r['kind'] == 'stl_done'), None)
        ev = next((r for r in rs if r['kind'] == 'exec_verify'), None)
        if not steps or not done:
            continue
        first = steps[0]['t'] - steps[0]['duration']
        srch = next((r for r in steps if r['step'] == SEARCH), None)
        sk = sum(r['duration'] for r in steps if r['step'] != SEARCH)
        s_end = srch['t'] if srch else steps[-1]['t']
        chk = done.get('final_check_duration') or 0.0
        ev_t = ev['t'] if ev else done['t']
        rec = {'total': done['t'] - t0, 'prepare': first - t0, 'sketches': sk,
               'search': srch['duration'] if srch else 0.0,
               'refine': max(0.0, ev_t - s_end - chk), 'check': chk}
        rec['other'] = max(0.0, rec['total'] - sum(rec[k] for k in ('prepare', 'sketches', 'search', 'refine', 'check')))
        rec['stages_known'] = True
        out[part] = rec
    return out


def program(part_dir):
    py = os.path.join(part_dir, 'best_greedy_parallel_iterative.py')
    if not os.path.exists(py):
        py = os.path.join(part_dir, 'best_greedy_parallel.py')
    rec = {}
    if os.path.exists(py):
        s = open(py).read()
        rec['ops'] = sum(len(re.findall(rf'\.{o}\(', s)) for o in OPS)
        rec['segments'] = sum(len(re.findall(rf'\.{o}\(', s)) for o in SEGS)
        rec['lines'] = s.count('\n')
    fj = os.path.join(part_dir, 'final_iou.json')
    if os.path.exists(fj):
        ev = json.load(open(fj)).get('exec_verify') or {}
        var = ev.get('variants') or {}
        rec['delivered'] = ev.get('chosen')
        rec['solids'] = (var.get(ev.get('chosen')) or {}).get('n_solids')
        rec['refined_solids'] = (var.get('original') or {}).get('n_solids')
        rec['refined_valid'] = (var.get('original') or {}).get('valid')
        rec['n_variants'] = len(var)
        rec['sampled_judge'] = any(((v or {}).get('judge') or {}).get('method') == 'gwn-mc' for v in var.values())
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('run')
    ap.add_argument('--scores', required=True)
    ap.add_argument('--complexity', default=os.path.join(ROOT, 'results', 'heldout', 'part_complexity.json'))
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    tim = stages(events(os.path.join(a.run, 'profile.jsonl')))
    sc = next(iter(json.load(open(a.scores)).values()))
    cx = json.load(open(a.complexity))
    out = {}
    for part in sorted(cx):
        r = {'input': cx[part], 'time_s': tim.get(part), 'program': program(os.path.join(a.run, part))}
        fj = os.path.join(a.run, part, 'final_iou.json')
        if r['time_s'] is None and os.path.exists(fj) and json.load(open(fj)).get('duration'):
            # no complete event trail (early section delivery, or interleaved log lines):
            # the pipeline's own recorded duration, stages unknown
            r['time_s'] = {'total': json.load(open(fj))['duration'], 'prepare': 0.0, 'sketches': 0.0, 'search': 0.0,
                           'refine': 0.0, 'check': 0.0, 'other': json.load(open(fj))['duration'],
                           'n_candidates': 0, 'stages_known': False}
        s = sc.get(part) or {}
        r['score'] = s.get('iou_cad_gated', 0.0)
        out[part] = r
    json.dump(out, open(a.out, 'w'), indent=1)
    have = [r for r in out.values() if r['time_s']]
    tot = sum(r['time_s']['total'] for r in have)
    print(f'{len(out)} parts, {len(have)} with timing; total {tot / 3600:.1f} h, '
          f'median {st.median(r["time_s"]["total"] for r in have) / 60:.1f} min')
    for k in ('prepare', 'sketches', 'search', 'refine', 'check', 'other'):
        print(f'  {k:9s} {sum(r["time_s"][k] for r in have) / tot:6.1%} of all time')


if __name__ == '__main__':
    main()
