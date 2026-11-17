# Round 4 Review (GPT-6-Astra xhigh, fresh thread 01a1e6d7-9b74-7d93-954f-90dfc2487c06), 2026-11-16

Reviewed paper state: commit dd53675. Verbatim reviewer output follows.

---

**Overall score: 5/10 — weak reject.**

**Summary.** This paper audits mesh-to-CAD reconstruction using independently executed, validity-gated program outputs, then studies an optimizer's repairs and its use as agent tools. The optimizer's delivery improvement is convincing within the evaluated configuration; the main concerns are its connection to released CADFit, causal interpretation of the timing results, and numerical robustness of the smallest agent-tool advantage.

I reviewed the specified LaTeX sources, result macros, bibliography, and all 13 pages of main.pdf, excluding the prohibited review artifacts.

**Strengths, ranked**

- **A substantial, well-supported central result.** Execution-verified delivery with fuse-and-repair raises mean gated IoU by **0.1037 [0.0709, 0.1376]**. The much smaller **0.0035** difference on jointly valid deliveries supports the explanation that recovered validity drives the improvement.
- **Careful experimental accounting.** Pairing over parts, averaging repeated episodes within parts, explicit failure denominators, declared comparison families, and reporting both original and recovery-amended scores make the evidence unusually inspectable.
- **Useful agent findings with appropriately bounded comparisons.** Opus's exploratory advantage over v3 and the revised-package tools' **+0.0032** advantage over code are supported by the reported analyses. Neither needs additional rhetorical hedging.
- **Sound distinction between statistical questions.** The paper correctly explains why a positive bootstrap interval for the mean can coexist with a nonsignificant sign test. Appendix H's scatter-matrix/SVD identity is also correct in exact arithmetic; this empirical paper does not require an unrelated convergence theorem.
- **Generally effective quantitative presentation.** The charts expose uncertainty, failures remain visible, and shapes, hatching, and fill styles largely preserve interpretability in grayscale.

**Weaknesses and actionable fixes, ranked**

- **MAJOR — The central audit lacks a released-method anchor.**
  d0 changes released CADFit through beam search, exact-union scoring, a cut phase, direction detection, event-driven slicing, and section proposals. Consequently, the demonstrated delivery failures could arise partly from this modified configuration. The paper acknowledges this, so the local result is not invalid; the unresolved issue is its broader scientific significance. The introductory statement "Search-based reconstructors are scored on something else" exceeds what this experiment establishes. See [the arm definitions](sections/4_optimizer.tex:4).

  **Fix:** Evaluate released CADFit and released CADFit plus the delivery repair under the same judge on the existing cohort. Report validity classes and paired gated IoU. Independently of that experiment, make the introduction's class-wide statement specific to the evaluated implementation. Preserve the strong d0→dx result without adding hedges to it.

- **MAJOR — The introduction attributes a timing reduction more strongly than the execution design supports.**
  The statement that the revised package "lowers" mean time from **8.9 to 4.2 minutes** reads causally. However, **75/120** original-package episodes versus **23/120** revised-package episodes were rerun at a different concurrency. The first-launch analysis supports a descriptive mean reduction, but it uses only 20 overlapping parts and does not establish the same per-part result. Section 6 explains this accurately; the headline wording should agree with it. See [the timing analysis](sections/6_tools.tex:45).

  **Fix:** Describe the existing numbers as observed episode times, retaining the concurrency explanation. To claim a controlled package speed-up, rerun paired conditions with matched hardware and concurrency, interleaved scheduling, and consistent accounting for failed attempts. A separate rewrite-versus-cap ablation is necessary only if attributing the effect to either component.

- **MAJOR — Numerical robustness is not demonstrated for the smallest headline contrast.**
  Study 1 has an independent, higher-sample rejudging check. The paper does not report an equivalent check for Study 3, whose Opus advantage is **+0.0032 [0.0004, 0.0064]**, with better/worse decisions at **±10⁻⁹**. For outputs using the Monte-Carlo path, that threshold is much smaller than plausible sampling variation. This does **not** establish that the result is wrong; it leaves its sign-count robustness unresolved.

  **Fix:** Report Boolean-versus-Monte-Carlo judge usage for the agent outputs. Rejudge the Monte-Carlo cases with independent seeds and increased samples, then report changes in the paired mean, better/worse counts, and Holm-adjusted result. Keep the original prespecified analysis primary and label this as a sensitivity analysis.

- **MINOR — The manuscript visibly contains unfinished work.**
  Page 5 contains the red **"[pending: surface agreement (running)]"** marker. "Is still running" is progress-report language, not a finished scientific statement. See [the pending analysis](sections/4_optimizer.tex:42).

  **Fix:** Complete and report the analysis, or remove the progress update and state the volume-only endpoint neutrally in Limitations. Missing surface evidence does not invalidate the supported volumetric result, but it cannot support a broader boundary-fidelity claim.

- **MINOR — Table 1 makes an incorrect statement about medians.**
  "A median moves only when failures reach the middle of the distribution" is false. Replacing the maximum of `{0.2, 0.4, 0.6, 0.8, 1.0}` with zero changes the median from 0.6 to 0.4 with only one failure. See [the caption](sections/2_related_work.tex:13).

  **Fix:** Delete that explanation. State simply that the mean includes every failed delivery as zero, while a median summarizes a different aspect of the distribution.

- **MINOR — Repeated procedural qualifications obscure the contribution.**
  The abstract opens on the actual problem and gap, which is good. It then becomes crowded with amendment history, equivalence qualifications, and test-status commentary. The discussion ends its substantive paragraph with "so the supported statement is the within-package comparison," a defensive restatement of Section 6. See [the discussion](sections/7_discussion.tex:4).

  **Fix:** Keep essential amended/exploratory labels beside their results, but consolidate repeated qualifications. Move the interaction limitation into Limitations and end the substantive discussion on the measured delivery improvement. Reorder the abstract so its final emphasis is a supported finding while retaining the unsuccessful primary sign test.

- **MINOR — Some reproducibility details remain pointers rather than specifications.**
  Exact agent prompts, dependency versions, complete frozen-tree identifiers, and agent-node hardware are not provided in the manuscript. They matter particularly for kernel validity and timing.

  **Fix:** Add a compact configuration table and an anonymous, immutable supplement containing the promised prompts, protocols, trees, and records. Also report a sensitivity analysis excluding the two fresh3 parts sharing document hashes with fresh2; do not silently remove them from the primary analysis.

**Claim calibration and narrative**

The following statements should remain direct:

- Delivery repair substantially improves the evaluated optimizer.
- Opus exceeds **v3** on the reserved cohort under the exploratory mean-difference analysis.
- Revised-package CADFit tools exceed code under that same package.

The unsupported extensions are superiority over **trim**, a demonstrated change in the tools' advantage caused by the revision, and a controlled end-to-end speed-up from the pooled timing data.

The three studies have identifiable argumentative duties; their numbering alone is not a progress-report defect. I found no literal "we do not claim"/"we do not address" confessions or pervasive defeat language. The original tools' lower observed mean is a genuine unfavorable result, not an established tradeoff, and should remain neutrally reported. Preserve all unfavorable table entries and distinguish factual claim corrections from tone-only edits.

**Missing references**

No clearly essential omission is apparent from the supplied related-work coverage. However, **CADSmith** and **RA-CAD** lack usable identifiers or links in the rendered bibliography even though their arXiv identifiers are present in references.bib. Make those references directly retrievable.

**Visual review**

- **Figure quality:** Figures 1, 3, and 4 are sharp and readable, though Figure 1's annotations are small at page size. Figure 2's footer labels are substantially smaller than body text; its pale distance rendering makes fine differences difficult to inspect.
- **Grayscale:** Quantitative figures remain interpretable through marker shapes, hatching, and open/filled encodings. Figure 2's red-invalid and blue-repaired distinction becomes weak in grayscale, and its distance map needs a labeled continuous colorbar and preferably a detail inset.
- **Caption alignment:** The quantitative captions match their plots. Figure 2 correctly identifies a development example and the pipeline-recorded IoU. Its "Detail recovered" heading is stronger visually than the uncropped rendering demonstrates; show the relevant detail explicitly.
- **Layout:** No clipping or overlapping elements stood out. Several floats interrupt sentences: the introduction's first contribution across pages 1–2, the statistics paragraph across pages 3–4, and Study 3 results across pages 7–8. Figure 3 and Table 3 also precede the Study 2 heading. Appendix G begins with only two lines before the page break.
- **Tables:** Columns align, and precision is generally consistent within each quantity. Tables 1 and 7 are small; Table 4's timing block is cramped. No best values are bolded. Selective bolding could aid scanning, provided it denotes a clearly specified comparison and does not imply significance.
- **Consistency:** Orange for code and green for CADFit tools are consistent across the agent plots; blue consistently denotes optimizer results in Figure 1. Figure 2 uses a separate semantic palette, which is reasonable with an explicit legend.
- **Submission polish:** Remove the red pending marker and protect acronym capitalization in bibliography titles.

**Verdict: No — not ready for submission in its current form.** The central optimizer result is credible, but the released-baseline connection and robustness of the smallest headline effect need attention, alongside the timing attribution and unfinished manuscript content.
