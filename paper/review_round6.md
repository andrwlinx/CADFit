# Round 6 review (GPT-6-Astra xhigh, fresh thread 01a24ee7-8b69-7411-a5c7-07b55946ee4d), 2026-12-07

Reviewed the restructured paper (three questions; studies renumbered by order of appearance).

**1. Overall score: 6/10 — Weak accept**

The paper contains a useful, unusually well-documented empirical audit. Its strongest conclusions survive scrutiny, but several attribution and presentation issues should be corrected before submission.

I read the LaTeX source and visually inspected all 17 PDF pages. I also checked protocols, analysis code, and result files; all **671 numeric macros** regenerated in memory match `paper/numbers.tex`. Reviewed PDF: :codex-file-citation{path="/Users/Andrewlin/CADFit/paper/main.pdf" purpose="source"}.

**2. Summary**

The paper audits mesh-to-CAD reconstruction by executing delivered programs, requiring valid solids, and counting failed deliveries as zero. It demonstrates substantial gains from execution-verified delivery and from exposing geometric tools to six open-weight agents, then studies a revised tool package for Claude agents. The delivery and open-weight results are convincing within the evaluated setting; the explanation connecting tool speed to quality benefits is less firmly established.

**3. Strengths, ranked**

- **A consequential failure mode with a substantial measured remedy.** The distinction between scoring search geometry and evaluating the delivered program matters operationally. The primary gain of **+0.1037 [0.0709, 0.1376]** is substantial, and the later clean replay strengthens the delivery result.

- **Strong paired evidence for the open-weight tool benefit.** Six models, 300 parts, 3,600 episodes, common within-model budgets, and correction across the six comparisons support the reported **+0.192 to +0.479** gains. Improvements on the common-valid subsets show that this finding is not explained solely by fewer missing outputs.

- **Excellent auditability.** Frozen source trees, dated amendments, original and recovered analyses, explicit failure classes, and confirmation replays make the work inspectable. Preserving unfavorable records and separating setup failures from invalid geometry are particular strengths.

- **Generally sound statistical reporting.** Repeated episodes are averaged within part before inference. The paper correctly distinguishes bootstrap intervals for mean differences from sign tests for the frequency of improvements, and it includes useful judge-sensitivity analyses.

- **Appropriately scoped core contribution.** The paper identifies itself as an audit-and-repair study of one optimizer. It does not need to establish a new state of the art across all CAD reconstruction methods to make that contribution valuable.

**4. Weaknesses, ranked**

I found **no CRITICAL flaw that overturns the central delivery or open-weight findings**.

- **MAJOR W1 — The confirmation replay has not been propagated into the interpretation of later-stage gains.**  
  Table 1 reports dx at **0.901** and attributes **+0.0284** to v2’s geometry fixes. However, the confirmation replay raises dx to **0.918**, because six previous sandbox-setup failures execute successfully. Comparing the existing v2 records with these confirmed dx records gives **+0.0113 [0.0021, 0.0214]**, with 54/21 parts better/worse at the declared threshold. This is a diagnostic comparison across scoring passes, but it shows that much of the original incremental estimate reflects scoring failures in dx. The positive v2 result survives; its attributed magnitude changes materially. The abstract’s phrase that the confirmation replay “reproduces” the amended result also blurs support for the conclusion with reproduction of the numerical estimate. See [optimizer results](/Users/Andrewlin/CADFit/paper/sections/4_optimizer.tex:38).

- **MAJOR W2 — The summary language implies a causal speed-to-quality explanation that the experiment does not establish.**  
  The introduction and discussion say tool execution time constrained or limited the tools’ benefit. Profiling establishes expensive computations, and the revised package has lower observed episode times. But the package combines computational rewrites with a behavioral check cap; reruns change concurrency unevenly; and the Opus package-by-toolset interaction is **+0.0259 [−0.0011, +0.0683]**, with sign-test \(p=0.871\). These results support separate observations about execution cost and tool quality, without isolating speed as the cause of the quality benefit. The careful explanation in §6 is stronger than the causal compression in the abstract and discussion. See [tool study](/Users/Andrewlin/CADFit/paper/sections/6_tools.tex:22).

- **MAJOR W3 — Document-family overlap is incompletely disclosed.**  
  Appendix B discusses two fresh3 parts sharing document hashes with fresh2. The manifests additionally show **12 fresh2 parts sharing nine document hashes with development cohorts**, and fresh2 contains **289 distinct document hashes among 300 parts**. Shared hashes do not prove duplicate geometry, but they matter to family-level separation and dependence between sampled parts. A simple exclusion sensitivity using the existing records retains a delivery gain of **+0.1066 [0.0730, 0.1416]** and positive, strongly significant gains for all six open-weight models. Thus, this is a reporting and robustness-analysis deficiency, not evidence that the main findings disappear. See [cohort description](/Users/Andrewlin/CADFit/paper/sections/A_appendix.tex:25).

- **MAJOR W4 — Repeated procedural qualifications obscure the paper’s scientific argument.**  
  The three-question organization is useful, but the abstract, introduction, Study 3 ending, Study 4 results, and discussion repeatedly recount the same comparisons and qualifications. The abstract devotes substantial space to amendment mechanics and ends on the nonsignificant sign test. Figure 1 emphasizes the original Claude package, while the strongest open-weight result is visualized only in Appendix Figure 5. The paper consequently reads partly as an experimental record rather than a concise account of what the experiments establish. This is a writing and organization problem; it does not justify recasting unfavorable findings as successes.

- **MINOR — “Matches” overstates an equivalence conclusion.**  
  “relx matches d0’s mean” accompanies **−0.002 [−0.047, +0.044]**. The observed means are close; that interval does not establish equivalence. Say that the observed means differ by −0.002 and retain the interval.

- **MINOR — The in-episode checking budget is insufficiently distinguished from offline replay.**  
  The harness says it checks programs “as in §3,” where the limit is 900 seconds. The protocol specifies an original in-episode replay limit of 180 seconds with an unbounded judge, and a revised 120-second combined check cap. State these separately at the harness definition.

- **MINOR — The prior-work comparison table needs correction.**  
  Table 5 marks CADFather’s final replay as “n.r.”, although its §4.5 explicitly reports evaluating final programs with CADBench’s evaluator. Describe that reported evaluation directly; distinguish it from fresh-process isolation if that is the intended distinction. [CADFather, §4.5](https://arxiv.org/html/2610.09127v1)

**5. Actionable fixes and experiment requirements**

| Weakness | Specific fix | New experiments? |
|---|---|---|
| **W1: Stage attribution** | Preserve the amended primary table. Add the confirmation-based dx result and the resulting v2 sensitivity beside the stage interpretation; distinguish scoring-pass effects from geometric improvements. Say the confirmation **supports the delivery conclusion**. | **Existing-data reanalysis and writing.** A common clean replay of dx and v2 would strengthen exact attribution, but no new reconstruction runs are necessary. |
| **W2: Speed and quality** | State the measured findings separately: execution dominated the observed Claude episodes; pooled mean time was 8.9 versus 4.2 minutes; revised CADFit tools exceeded revised code by +0.0032. Keep the concurrency and component-attribution limitations together. | **Writing only** for this empirical framing. A causal explanation requires matched execution conditions and separation of rewrites from the check cap. |
| **W3: Cohort overlap** | Report document-hash overlap across every development/evaluation cohort. Add exclusion sensitivity and a document-cluster sensitivity for fresh2, preserving the original analyses. | **Existing-data reanalysis and writing; no new episodes required.** |
| **W4: Narrative** | Shorten the abstract around the delivery gap, intervention, and strongest results. Remove repeated result summaries and procedural narration. Bring the open-weight result into the main visual story, and end the discussion’s synthesis on a supported finding. | **Writing/layout only.** |

Claim calibration should move in **both directions**:

- **Keep the supported results declarative.** The delivery improvement, six open-weight gains, and revised-package Opus advantage of **+0.0032 [0.0004, 0.0064], Holm \(p=0.028\)** do not need additional “may,” “suggests,” or “potentially” language.
- **Do not turn a nonsignificant sign test into “no quality improvement.”** Study 4’s primary mean difference is **+0.0367**, with a positive nominal mean interval; its declared sign test is nonsignificant. The paper correctly distinguishes these estimands, and that distinction should remain.
- **Do not infer equivalence or broad superiority.** The Opus–trim comparison remains unresolved; the observed relx–d0 similarity is not an equivalence result.
- **Treat causal corrections as substantive claim edits, not tone edits.** Removing the unsupported speed-to-quality implication changes the claim being made and should be handled explicitly.

The requested narrative audit yields a mixed assessment:

- The **abstract already opens on a concrete delivery problem**, so it does not need a wholesale replacement of its opening.
- The introduction’s first sentence is generic background; starting directly with the search-score/delivered-program mismatch would sharpen it.
- The overall structure is **question-driven**, rather than a simple “we tried A, then B” chronology. Preserve that structure while cutting procedural repetition.
- The paper is **not built around a metric it loses**: gated executed IoU supports its central contribution. Open-weight agents remaining below the optimizer is useful context and should remain visible.
- Original-package no-output episodes are a genuine weakness. They should not be relabeled a tradeoff without evidence of a compensating benefit.
- The face-count/time correlation paragraph needs a clearer argumentative purpose or belongs in the appendix.
- I found no literal “we do not claim” or “we do not address” confessions. The principal writing defect is repeated defensive qualification, especially the introduction’s stacked parenthetical and the discussion’s closing negative clause. Keep genuine limitations in Limitations, and preserve necessary provenance with the relevant results.

**Retain all unfavorable numbers and table rows.** Reframing should change emphasis and explanation, not the evidence.

**6. Missing references**

The bibliography covers the central antecedents well. For the current December revision, two recent concurrent papers merit brief positioning:

- **ABRA-CAD: Geometry-Guided Reconstruction of CAD Solids and Construction Programs** — particularly relevant because it reports kernel replay of returned programs and zero-scored failures. Explain how this paper’s controlled repair audit differs. [ABRA-CAD](https://arxiv.org/html/2611.37420v1)
- **ICAD: Search-based Algorithm for CAD Reconstruction** — relevant to optimization-based mesh-to-program reconstruction and computational cost. [ICAD](https://arxiv.org/abs/2611.37246)

Both appeared on November 27, 2026. Their absence should not be treated as an omission from an earlier submission, and citing them does not automatically require new benchmark experiments.

**7. Visual review**

- **Page limit: passes.** The main text ends on page 9. The reproducibility statement starts on page 10, but ICLR explicitly excludes it from the main-text limit. [ICLR 2027 author guidelines](https://iclr.cc/Conferences/2027/AuthorGuidelines)

- **Figures are generally sharp and consistent.** Figures 1, 3, and 4 use readable markers, error bars, and consistent orange/green toolset encoding. Captions generally identify cohorts and aggregation correctly. No obvious clipping, overlapping text, or unresolved references appeared.

- **Figure 1, page 2:** The optimizer progression is effective. Panel (b) should explicitly identify the **original tool package** and explain its intervals. Consider replacing or supplementing that panel with the six-model tool gains, while retaining the original Claude results in their study.

- **Figure 2, page 4:** The reconstruction renders are useful, but the small annotations are difficult at normal size, and the distance visualization lacks a conventional color bar. Replace “Broken CAD (old)” / “Fixed CAD (new)” with labels describing the actual artifacts and intervention. Add a substantive reference from §4; its current textual reference arrives only in the reproducibility statement.

- **Figure 3, page 7:** Clear, but substantially duplicates Table 3. Keeping one compact quantitative display and moving redundant detail would free space for the stronger open-weight visual.

- **Figure 4, page 9:** Original/revised encodings are clear. It displays absolute scores well, but the tiny within-revised Opus difference is hard to inspect. A paired-difference inset would better communicate that result.

- **Figure 5, page 16:** The score panel communicates the open-weight benefit immediately and deserves main-text placement. Model labels are small and heavily angled.

- **Tables:** Table 2 on page 6 is too compressed. Table 5 on page 12 is exceptionally small and needs reflowing; there is no main-text space pressure in the appendix that justifies this scaling. Use wrapped headings and shorter cell text instead of shrinking the entire table. Give blank entries explicit meanings such as “not measured.”

- **Float placement disrupts reading.** The first introduction contribution is split across pages 1–2 around Figure 1. The Study 3 sentence beginning on page 6 resumes only after Figure 3 and Table 3 on page 7. The open-weight timing paragraph similarly resumes after the large page-9 floats. Table 6 appears before its Appendix C heading. These are avoidable interruptions.

- **Notation and visual terminology:** Define OCC at first use, prefer one consistent name for the primary metric, and make the distinction between optimizer v2/v3 and tool-package original/revised visible wherever both appear. I found no major mathematical notation inconsistency.

**8. Verdict: Almost**

The paper has enough evidence for a credible submission after targeted revision. Prioritize the confirmation-based stage sensitivity, complete overlap reporting, and removal of unsupported causal framing; then simplify the narrative and repair the dense tables and disruptive floats. Additional large-scale agent experiments are not necessary for the strongest claims already supported.

- :codex-followup[Revise the narrative]{prompt="Draft a shorter abstract, introduction contribution list, and discussion synthesis that preserve all facts, numbers, comparison directions, and supported claim strength identified in this review."}
- :codex-followup[Specify sensitivity analyses]{prompt="Specify reproducible analyses for the confirmed-dx stage comparison, development document-hash exclusion, and document-cluster robustness checks, preserving the original primary analyses."}
- :codex-followup[Plan layout corrections]{prompt="Provide a concrete LaTeX layout revision plan addressing the table legibility, figure selection, caption clarity, and float interruptions identified in this review."}
