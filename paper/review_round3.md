# Round 3 Review (GPT-6-Astra xhigh, fresh thread 01a1e639-2ea8-7980-a431-d57ccf89994a), 2026-11-16

Reviewed paper state: commit 934c2bb. Verbatim reviewer output follows.

---

**Overall score: 5/10 — borderline reject.**

The paper presents an execution-based audit of mesh-to-CAD reconstruction, showing that delivery verification and repair substantially improve an evaluated CADFit configuration. It also finds a small, supported advantage for revised CADFit tools inside an agent harness, but the contribution's positioning, causal interpretation of that revision, and unfinished validation need attention.

I reviewed the current LaTeX and all 13 pages of main.pdf. Prior review artifacts were excluded.

**Strengths, ranked**

- **The endpoint measures the delivered product.** Fresh program execution, per-solid OCC validity, and zero-inclusive aggregation expose failures that geometric search scores can conceal.
- **The strongest result is substantial and well supported.** The amended dx−d0 gain is **+0.1037 [0.0709, 0.1376]**. The much smaller **+0.0035** difference among jointly valid deliveries supports the explanation that validity recovery drives most of this gain.
- **The statistical reporting is unusually careful.** Pairing over parts, averaging episodes within parts, declared comparison families, and distinguishing mean-difference intervals from sign tests are appropriate. Reporting the original recovery-affected records is valuable transparency.
- **Study 3 contains a useful controlled comparison.** Under the revised package, Opus with CADFit tools exceeds code by **+0.0032 [0.0004, 0.0064], Holm p=0.028**. Its small magnitude does not make it unsupported.
- **The mathematical identity in Appendix H is correct in exact arithmetic.** The development equivalence checks and independent re-scoring also provide useful implementation evidence.

**Weaknesses, ranked, with actionable fixes**

- **MAJOR — The contribution's comparative significance remains under-established.**
  Section 4's d0 includes beam search, exact mesh union, a cut phase, direction detection, and additional proposals beyond released CADFit. The paper identifies this configuration honestly, but its audit therefore leaves unresolved whether the observed failure pattern belongs to the released method or this modified system.

  Table 1 also understates existing evaluation practice: CADFather's "zero-inclusive: ablation score only" omits its main CADBench evaluation, which computes fidelity medians with failures counted as zero. Mean versus median is a legitimate distinction that the table should express explicitly. [CADFather, §4.5](https://arxiv.org/html/2610.09127v1#S4.SS5)

  **Fix:** Add released CADFit under the same replay judge, with its configuration and failure classes identified. Correct Table 1 and explain the specific additional knowledge supplied by this audit. The existing dx−d0 result needs no weakening; the missing comparison concerns its broader significance.

- **MAJOR — Study 3's "makes the tools pay off" interpretation exceeds the reported contrasts.**
  The revised-package tools-versus-code advantage is established. Whether the revision *changed the benefit of adding tools* is an interaction question, distinct from that comparison and from revised-versus-original tools.

  Runtime attribution also needs separation from observed timing: 75 original-tool episodes versus 23 revised-tool episodes were rerun at lower concurrency. The first-launch sensitivity analysis still supports a mean saving, **−3.9 [−7.0, −1.0] minutes**, so dismissing the speedup would be unwarranted. However, the pooled 8.9→4.2 ratio is not a clean estimate under identical execution conditions.

  **Fix:** Report the paired package×toolset interaction using the existing factorial data, labeled as an additional analysis. State the observed within-package advantage and timing reductions directly. If retaining a causal "revision made tools beneficial" or precise acceleration claim, support it with that interaction and matched execution conditions. Component ablations are necessary only if attributing the effect specifically to rewrites or the cap.

- **MAJOR — The promised boundary-fidelity validation is unfinished.**
  Page 5 contains a red pending marker. The only geometric example, Figure 2, is a development part; it cannot establish that held-out volumetric improvements preserve fine boundaries.

  **Fix:** Finish the announced surface analysis, specify its sampling and aggregation, and report favorable and unfavorable outcomes. Add representative held-out examples tied to the quantitative findings. If surface validation is deliberately removed from scope, remove the live progress statement and record the resulting limitation once. The completed volumetric results remain valid either way.

- **MAJOR — Several headline formulations are broader than the evidence or method description.**
  Three specific corrections are needed:

  1. The abstract's **"above the improved optimizer"** refers numerically to v3, while trim is the full package and its comparison is inconclusive. Name **v3** explicitly.
  2. The introduction's judge **"does not depend on how clean its tessellation is"** implies excessive invariance. The described fallback addresses particular tessellation defects; independent Monte Carlo re-scoring does not establish invariance to tessellation quality.
  3. **"Output-preserving rewrites"** is unconditional in the abstract and introduction, whereas Appendix H establishes exact-arithmetic equivalence and reports finite development tests, without a floating-point guarantee.

  **Fix:** Match each statement to its demonstrated scope: identify the comparator, describe the winding-number fallback concretely, and distinguish algebraic equivalence from observed output agreement. These are substantive calibration corrections, not reasons to add generic hedges elsewhere.

**Minor weaknesses and writing defects**

- **The introduction opens on implementation.** Its first sentence introduces CADFit's machinery before establishing the delivery problem. Reorder to: delivered-program requirement → mismatch with intermediate scores → execution-based evaluation → +0.1037 result.
- **The abstract already opens on the problem, which is good.** Its later sentences become overloaded with chronology and protocol bookkeeping. Keep the amendment and primary-test outcome, but compress the procedural clauses.
- **Version names encourage a progress-report structure.** "d0/dx/v2/v3" are useful identifiers, but the exposition should foreground execution validity, geometric refinement, and tool utility under a time budget. The experiments generally have clear argumentative duties; they do not need wholesale removal.
- **Appendix H contains a self-defensive confession:** "We do not have an error bound…". Preserve that fact in neutral language—for example, "The analysis provides no error bound guaranteeing that differences remain inside the fallback band"—and consolidate its limitation rather than repeating defensive qualifications.
- **Do not manufacture a tradeoff from the original tools' lower score.** Five Opus episodes delivered nothing within the deadline; that is a delivery weakness under the stated budget. Report the mechanism and numbers neutrally.
- **Self-containedness needs improvement.** Define benchA/benchE and the hard-tier thresholds, identify CPU and memory configurations, and specify essential extent-sweep settings. Tool-package "v2/v3" in the appendix also risks confusion with optimizer v2/v3.
- Appendix E repeats the best-valid-delivery sentence.

There is **no need for extra hedging** around the optimizer gain, the stated exploratory v3 comparison, or the revised tools' +0.0032 advantage. Conversely, the non-significant primary sign test does not erase its positive mean-difference interval: those analyses address different questions. I found no new self-negation in the closing discussion that requires removal.

**Missing references**

Two relevant additions to the reconstruction landscape are:

- [cadrille: Multi-modal CAD Reconstruction with Reinforcement Learning](https://arxiv.org/abs/2505.22914), particularly for programmatic feedback and multimodal CAD reconstruction.
- [CADEvolve: Creating Realistic CAD via Program Evolution](https://arxiv.org/abs/2602.16317), for validated CadQuery program generation and editing.

Neither automatically requires another experiment. Correcting the characterization of already-cited CADFather is more consequential than expanding the bibliography.

**Visual review**

| Aspect | Assessment and fix |
|---|---|
| **Figure quality** | Figures 1, 3, and 4 are sharp and generally legible. Figure 1(b) **clips d0's lower confidence limit**: the axis begins at 0.7, while Table 3 reports 0.675. Extend the axis. |
| **Figure 2** | The four-panel layout communicates the example, but fine geometry and the distance coloring are difficult to inspect at print size. Add a close-up and a labeled continuous color bar. |
| **Grayscale** | Marker shapes and open/filled encoding preserve the score plots well. Orange and green become similar gray tones in Figure 3's bars; add direct labels or distinct outlines/patterns. Figure 2's error coloring loses much of its meaning. |
| **Caption alignment** | The four included figures generally match their captions and reported numbers. Figure 2 correctly identifies its development provenance and pipeline-recorded score. Figure 4's caption should also explain outlined versus filled **bars**. |
| **Layout** | No serious orphaned headings or overlapping content. Floats interrupt paragraphs repeatedly: Figure 2 separates the preregistration paragraph across pages 3–4; Figure 3 and Table 3 split the harness description; Table 4 appears before Study 3's heading. Reposition these near complete explanatory units. |
| **Tables** | Columns and within-table precision are mostly consistent. Tables 1 and 7 are cramped. Use explicit dashes for unavailable entries and clearer row grouping. Best values are not bolded; a restrained, consistently defined emphasis scheme would improve scanning. |
| **Consistency** | The blue optimizer and orange/green toolset scheme is consistent across the quantitative figures. Figure 2 uses a separate semantic palette appropriately. |
| **Submission polish** | Remove the visible pending marker. `mesh_vs_cad.pdf` is not included in the compiled manuscript and therefore contributes no evidence to its current presentation. |

**Verdict: No — not ready for submission.** The strongest empirical finding is credible. Readiness requires corrected positioning, tighter interpretation of Study 3, resolution of the pending analysis, and the identified figure and layout fixes.
