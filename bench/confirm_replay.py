#!/usr/bin/env python3
"""Clean confirmation replay of frozen deliveries (review round 5, MAJOR 2; HELDOUT_PROTOCOL.md
amendment 2026-12-05). Evaluation only: no program is regenerated or changed.

Each delivered program is copied to a fresh folder (no cached record can be reused) and replayed
with the scoring tree's own score.cad_replay (same sandbox, 900 s limit, same retry rule). If the
rebuilt mesh is identical to the one the original pass judged (same bytes, or same vertex and face
arrays), the judge, a deterministic function of (target, mesh, seed), would return the same value,
so the original iou_cad is carried over and marked 'reused'; otherwise the mesh is judged again.

Evaluator controls: a preflight replay of a fixed box program before the first part and after
every PREFLIGHT_EVERY parts (the job stops, resumable, if it fails: a broken sandbox never
produces records); fixed worker count; one shuffled order over all arms (seed 0), sharded
round-robin so every shard interleaves arms; hardware recorded per shard.

  python bench/confirm_replay.py --src <frozen tree> --jobs-file J --shard k --nshards K \
      --workers 8 --out-dir bench/runs/confirm
"""
import argparse
import hashlib
import json
import os
import platform
import random
import shutil
import socket
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

PREFLIGHT_EVERY = 25
BOX = ('import cadquery as cq\nresult = cq.Workplane("XY").box(1, 2, 3)\n'
       'cq.exporters.export(result, "agent_model.stl")\n')


def _score(src):
    sys.path.insert(0, os.path.join(src, 'bench'))
    import score  # noqa: E402  (the frozen tree's scorer)
    return score


def _same_mesh(a, b):
    if not (os.path.exists(a) and os.path.exists(b)):
        return False
    h = [hashlib.sha256(open(p, 'rb').read()).hexdigest() for p in (a, b)]
    if h[0] == h[1]:
        return True
    import numpy as np
    import trimesh
    ma, mb = (trimesh.load(p, force='mesh', process=False) for p in (a, b))
    return (ma.vertices.shape == mb.vertices.shape and ma.faces.shape == mb.faces.shape
            and np.array_equal(ma.vertices, mb.vertices) and np.array_equal(ma.faces, mb.faces))


def _init(src):
    global SCORE
    for v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
        os.environ[v] = '1'
    SCORE = _score(src)


def run_one(job, out_dir):
    t0 = time.time()
    dst = os.path.join(out_dir, job['arm'].replace('/', '__'), job['part'])
    if os.path.exists(dst):
        shutil.rmtree(dst)
    os.makedirs(dst)
    stem = os.path.join(dst, os.path.splitext(os.path.basename(job['prog']))[0])
    if os.path.exists(job['prog']):
        shutil.copy2(job['prog'], stem + '.py')
    rec, stl = SCORE.cad_replay(stem + '.stl')
    r = {'arm': job['arm'], 'part': job['part'], 'cad_built': rec['built'], 'cad_valid': rec['valid'],
         'cad_error': rec.get('error'), 'env_failure': SCORE.env_failure(rec.get('error'))}
    if rec['built'] and os.path.exists(stl):
        if job.get('orig_iou_cad') is not None and _same_mesh(stl, job['orig_stl']):
            r['iou_cad'], r['judge'] = job['orig_iou_cad'], 'reused'
        else:
            r['iou_cad'], r['judge'] = SCORE.judge(job['gt'], stl)['iou'], 'judged'
    else:
        r['iou_cad'], r['judge'] = 0.0, None
    r['iou_cad_gated'] = r['iou_cad'] if rec['valid'] else 0.0
    r.update(host=socket.gethostname(), pid=os.getpid(), seconds=round(time.time() - t0, 1),
             finished=time.strftime('%Y-%m-%dT%H:%M:%S'))
    return r


def preflight(score, out_dir, n):
    d = os.path.join(out_dir, '_preflight', f'{socket.gethostname()}_{os.getpid()}_{n}')
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    open(os.path.join(d, 'agent_model.py'), 'w').write(BOX)
    rec, _ = score.cad_replay(os.path.join(d, 'agent_model.stl'))
    return bool(rec['built'] and rec['valid']), rec.get('error')


def hardware(args):
    def sh(c):
        try:
            return subprocess.run(c, shell=True, capture_output=True, text=True, timeout=30).stdout.strip()
        except Exception as e:  # noqa: BLE001
            return f'error: {e}'
    return {'host': socket.gethostname(), 'slurm_job': os.environ.get('SLURM_JOB_ID'),
            'cpu': sh("lscpu | grep 'Model name' | sed 's/.*: *//'"), 'nproc': os.cpu_count(),
            'mem': sh("grep MemTotal /proc/meminfo"), 'kernel': platform.release(),
            'python': sys.version.split()[0], 'workers': args.workers, 'src': args.src,
            'shard': args.shard, 'nshards': args.nshards, 'started': time.strftime('%Y-%m-%dT%H:%M:%S')}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--jobs-file', required=True)
    ap.add_argument('--shard', type=int, default=0)
    ap.add_argument('--nshards', type=int, default=1)
    ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--out-dir', required=True)
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    jobs = json.load(open(a.jobs_file))
    random.Random(0).shuffle(jobs)  # one interleaved order over all arms
    jobs = jobs[a.shard::a.nshards]
    out = os.path.join(a.out_dir, f'shard{a.shard}.jsonl')
    done = set()
    if os.path.exists(out):
        done = {(r['arm'], r['part']) for r in map(json.loads, open(out))}
    todo = [j for j in jobs if (j['arm'], j['part']) not in done]
    hw = hardware(a)
    json.dump(hw, open(os.path.join(a.out_dir, f'hw_shard{a.shard}_{hw["slurm_job"]}.json'), 'w'), indent=1)
    score = _score(a.src)
    print(f'shard {a.shard}/{a.nshards}: {len(todo)} to do, {len(done)} done, host {hw["host"]}', flush=True)
    log = open(os.path.join(a.out_dir, f'preflight_shard{a.shard}.jsonl'), 'a')
    n = 0
    for i in range(0, len(todo), PREFLIGHT_EVERY):
        ok, err = preflight(score, a.out_dir, n)
        log.write(json.dumps({'n': n, 'ok': ok, 'error': err, 'host': hw['host'],
                              'at': time.strftime('%Y-%m-%dT%H:%M:%S')}) + '\n')
        log.flush()
        if not ok:
            sys.exit(f'preflight failed on {hw["host"]}: {err}; stopping (resumable)')
        n += 1
        batch = todo[i:i + PREFLIGHT_EVERY]
        with ProcessPoolExecutor(a.workers, initializer=_init, initargs=(a.src,)) as ex, open(out, 'a') as f:
            for fut in as_completed([ex.submit(run_one, j, a.out_dir) for j in batch]):
                r = fut.result()
                f.write(json.dumps(r) + '\n')
                f.flush()
                print(f"{r['arm']:<22} {r['part'][:8]} built={r['cad_built']} valid={r['cad_valid']} "
                      f"g={r['iou_cad_gated']:.4f} {r['judge']} {r['seconds']}s", flush=True)
    print('shard complete', flush=True)


if __name__ == '__main__':
    main()
