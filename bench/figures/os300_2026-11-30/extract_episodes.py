"""Per-episode facts for the open-weight 300-part study (Ghadi meeting 2026-11-19: per-part visuals of
complexity and of what drives the time), read from the run directory. Standard library only, so it runs
with any python3 on ORCD.

  python3 bench/figures/os300_2026-11-30/extract_episodes.py bench/runs/os300 out.json

For every <model>/<toolset>/<part>/: result.json (minutes, model vs tool seconds, calls, stop reason),
transcript.jsonl (seconds per tool name), agent_model.py (CadQuery operation counts), the scorer's cached
replay record and score (agent_model_cad.json, agent_model_score_robust_cad.json). Scores here are the
cached ones at extraction time: 'pending' means the recovery pass has not judged that program yet.
"""
import json
import os
import re
import sys

OPS = {
    'extrude': r'\.extrude\(', 'revolve': r'\.revolve\(', 'cut': r'\.cut(?:Blind|ThruAll)?\(',
    'union': r'\.union\(', 'intersect': r'\.intersect\(', 'fillet': r'\.fillet\(', 'chamfer': r'\.chamfer\(',
    'hole': r'\.(?:hole|cboreHole|cskHole)\(', 'loft': r'\.loft\(', 'sweep': r'\.sweep\(', 'shell': r'\.shell\(',
}
SKILL_CALL = re.compile(r'\b(add_\w+|cut_\w+|extrude_\w+|revolve_\w+)\(')


def load(p):
    try:
        return json.load(open(p))
    except Exception:  # noqa: BLE001
        return None


def tools_seconds(path):
    per, calls = {}, {}
    if not os.path.exists(path):
        return per, calls
    for line in open(path, errors='ignore'):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        if o.get('role') != 'tool':
            continue
        n = o.get('name') or '?'
        try:
            s = float(o.get('seconds') or 0)
        except ValueError:
            s = 0.0
        per[n] = per.get(n, 0.0) + s
        calls[n] = calls.get(n, 0) + 1
    return {k: round(v, 1) for k, v in per.items()}, calls


def program(path):
    if not os.path.exists(path):
        return None
    src = open(path, errors='ignore').read()
    ops = {k: len(re.findall(v, src)) for k, v in OPS.items()}
    ops = {k: v for k, v in ops.items() if v}
    lines = sum(1 for ln in src.splitlines() if ln.strip() and not ln.strip().startswith('#'))
    return {'lines': lines, 'ops': ops, 'n_ops': sum(ops.values())}


def main():
    run, out = sys.argv[1], sys.argv[2]
    eps = {}
    for model in sorted(os.listdir(run)):
        for ts in ('code', 'skills'):
            cd = os.path.join(run, model, ts)
            if not os.path.isdir(cd):
                continue
            for part in sorted(os.listdir(cd)):
                d = os.path.join(cd, part)
                r = load(os.path.join(d, 'result.json'))
                if not r:
                    continue
                sp = r.get('seconds_split') or {}
                sec, ncalls = tools_seconds(os.path.join(d, 'transcript.jsonl'))
                has_stl = os.path.exists(os.path.join(d, 'agent_model.stl'))
                sc = load(os.path.join(d, 'agent_model_score_robust_cad.json'))
                cad = load(os.path.join(d, 'agent_model_cad.json')) or {}
                if not has_stl:
                    score, status = 0.0, 'no output'
                elif sc is None:
                    score, status = None, 'pending'
                else:
                    score = sc.get('iou_cad_gated')
                    status = 'valid' if sc.get('cad_valid') else ('replay failed' if sc.get('cad_error') else 'invalid')
                eps[f'{model}/{ts}/{part}'] = {
                    'model': model, 'toolset': ts, 'part': part,
                    'seconds': r.get('seconds'), 'model_s': sp.get('model'), 'tools_s': sp.get('tools'),
                    'calls': r.get('tool_calls'), 'stop': r.get('stop'),
                    'tokens_out': (r.get('usage') or {}).get('completion_tokens'),
                    'tool_seconds': sec, 'tool_calls': ncalls,
                    'score': score, 'status': status,
                    'cad_error': (sc or {}).get('cad_error') and str(sc.get('cad_error'))[:160],
                    'solids': cad.get('n_solids'), 'program': program(os.path.join(d, 'agent_model.py')),
                    'stl': 'agent_model_cad.stl' if os.path.exists(os.path.join(d, 'agent_model_cad.stl'))
                           else ('agent_model.stl' if has_stl else None),
                }
    json.dump(eps, open(out, 'w'), separators=(',', ':'))
    print(len(eps), 'episodes ->', out)


if __name__ == '__main__':
    main()
