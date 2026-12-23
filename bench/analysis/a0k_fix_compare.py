"""Per-part comparison of the two detail fixes on abc0000 against v3 (results/a0k_2026-12/fix_comparison.txt).
Parts a fix did not produce fall back to v3, which is what would be delivered.
  python bench/analysis/a0k_fix_compare.py"""
import json, glob, statistics as st
def load(p): return next(iter(json.load(open(p)).values()))
v3 = load('results/a0k_2026-12/a0k_scores.json')  # v3, all 300
dr, c2, cd = load('results/a0k_2026-12/a0k_scores_fix1_detail_recovery.json'), load('results/a0k_2026-12/a0k_scores_fix2_coverage.json'), load('results/a0k_2026-12/a0k_scores_fix2_plus_fix1_test16.json')
G = lambda r: (r or {}).get('iou_cad_gated') or 0.0
P = lambda r: (r or {}).get('hd_in_p99')
H = lambda r: (r or {}).get('hd_in')
def ok(r): return r is not None and r.get('hd_in_p99') is not None
def summary(name, arm, parts, base=v3):
    # parts missing from the arm fall back to v3 (that is what would be delivered)
    rs = {p: (arm[p] if ok(arm.get(p)) else base[p]) for p in parts}
    fb = sum(1 for p in parts if not ok(arm.get(p)))
    iou = st.mean(G(rs[p]) for p in parts)
    p99 = st.median(P(rs[p]) for p in parts if P(rs[p]) is not None)
    hd = st.median(H(rs[p]) for p in parts if H(rs[p]) is not None)
    better = sum(1 for p in parts if P(rs[p]) is not None and P(base[p]) is not None and P(rs[p]) < P(base[p]) - 0.02)
    worse_p = [p for p in parts if P(rs[p]) is not None and P(base[p]) is not None and P(rs[p]) > P(base[p]) + 0.02]
    worse_i = [p for p in parts if G(rs[p]) < G(base[p]) - 0.01]
    print(f"{name:28s} n={len(parts):3d} fallback={fb:3d} meanIoU(gated)={iou:.4f} median hd_in={hd:.3f} median p99={p99:.3f} "
          f"p99 better={better} worse={len(worse_p)} IoU drop>0.01={len(worse_i)}")
    return worse_p, worse_i
allp = sorted(p for p in v3 if ok(v3[p]))
c2p = sorted(open('results/a0k_2026-12/fix2_rerun_parts.txt').read().split())
c2p = [p for p in c2p if ok(v3.get(p))]
print("== all scored parts")
summary('v3', v3, allp)
w = summary('v3 + fix1', dr, allp)
print("== fix #2 rerun set (p99>0.1 + test parts)")
summary('v3', v3, c2p)
summary('v3 + fix1', dr, c2p)
w2 = summary('fix2 (v3cov, new ranking)', c2, c2p)
print("\nfix1 IoU drops:", w[1]); print("fix1 p99 worse:", w[0])
print("fix2 IoU drops:", [(p, round(G(v3[p]),3), round(G(c2[p]),3)) for p in w2[1]])
print("fix2 p99 worse:", [(p, round(P(v3[p]),3), round(P(c2[p]),3)) for p in w2[0]])
B = "00000433 00000607 00000756 00001152 00001950 00002046 00002322 00002361".split()
f = lambda r, k: f"{r[k]:.3f}" if ok(r) and r.get(k) is not None else "  -  "
print("\nGroup B       p99: v3   fix1  fix2  f2+f1 | IoU: v3   fix1  fix2  f2+f1")
for p in B:
    rs = [v3.get(p), dr.get(p), c2.get(p), cd.get(p)]
    print(p, "    ", " ".join(f(r, 'hd_in_p99') for r in rs), "|", " ".join(f(r, 'iou_cad_gated') for r in rs))
