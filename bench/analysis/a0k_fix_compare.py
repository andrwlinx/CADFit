"""Per-part comparison of the detail fixes on abc0000 against v3 (results/a0k_2026-12/fix_comparison.txt).
Parts a fix did not produce fall back to v3, which is what would be delivered.
  python bench/analysis/a0k_fix_compare.py"""
import json, glob, statistics as st
def load(p): return next(iter(json.load(open(p)).values()))
v3 = load('results/a0k_2026-12/a0k_scores.json')  # v3, all 300
dr, c2, cd = load('results/a0k_2026-12/a0k_scores_fix1_detail_recovery.json'), load('results/a0k_2026-12/a0k_scores_fix2_coverage.json'), load('results/a0k_2026-12/a0k_scores_fix2_plus_fix1_test16.json')
dr = {**dr, **load('results/a0k_2026-12/a0k_scores_fix1_14parts.json')}  # skipped by the main batch, run 2026-12-27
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

# 2026-12-26: fix 1 with sheet mode, and fix 2 with the outside-the-model test + valid-solid check
sh, c3 = load('results/a0k_2026-12/a0k_scores_fix1_sheet.json'), load('results/a0k_2026-12/a0k_scores_fix2v2_coverage.json')
f1s = {p: (sh[p] if ok(sh.get(p)) else dr.get(p)) for p in allp}  # parts not rerun, or failed, keep fix 1
print("\n== fix 1 + sheet mode, all scored parts")
summary('v3', v3, allp); summary('v3 + fix1', dr, allp)
w = summary('v3 + fix1 + sheet', f1s, allp)
print("IoU drops:", [(p, round(G(v3[p]),3), round(G(dr.get(p)),3), round(G(f1s[p]),3)) for p in w[1]], "(v3, fix1, fix1+sheet)")
print("p99 worse:", w[0], "| sheet rerun without a result:", sorted(set(dr) & set(sh) - {p for p in sh if ok(sh[p])}))
both = [p for p in c2p if ok(c3.get(p))]
print("\n== fix 2, second version: parts with a score for v3 and the new run")
summary('v3', v3, both); summary('fix2 first version', c2, both)
w3 = summary('fix2 second version', c3, both)
summary('better IoU of v3 / fix2 v2', {p: max(v3[p], c3[p], key=lambda r: (round(G(r), 2), -P(r))) for p in both}, both)
print("not scored:", [p for p in c2p if p not in both])
print("IoU drops:", [(p, round(G(v3[p]),3), round(G(c3[p]),3)) for p in w3[1]])
print("p99 worse:", [(p, round(P(v3[p]),3), round(P(c3[p]),3)) for p in w3[0]])
print("\nGroup B       p99: v3   fix1+sheet  fix2v2 | IoU: v3   fix1+sheet  fix2v2")
for p in B:
    rs = [v3.get(p), f1s.get(p), c3.get(p)]
    print(p, "    ", " ".join(f(r, 'hd_in_p99') for r in rs), "|", " ".join(f(r, 'iou_cad_gated') for r in rs))

# 2026-12-28: 70 parts rerun after the final_result fix (the added solids had not reached the delivered CAD)
fx = {p: r for p, r in load('results/a0k_2026-12/a0k_scores_fix1_final_result_fix.json').items() if ok(r)}
fin = {**f1s, **fx}
print("\n== fix 1 + sheet mode, affected parts rerun after the final_result fix (final)")
summary('v3', v3, allp); summary('before the rerun', f1s, allp); w = summary('final', fin, allp)
print("rerun with a score:", len(fx), "| IoU drops:", w[1], "| p99 worse:", w[0])
