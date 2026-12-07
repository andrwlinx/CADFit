# Paper Improvement Log — Execute the Program

## Score Progression

| Round | Score | Verdict | Key Changes |
|-------|-------|---------|-------------|
| Round 0 (after claim-audit fixes) | 4/10 | No | Baseline for the loop |
| Round 1 | 5/10 | No | d0 correctly identified as our pre-repair beam-search configuration (not released CADFit); pending analyses described accurately (re-judging is geometric re-scoring, no common trim replay); package-level tool claims; judge/arm/rewrite methods appendix; Holm citation; positioning table by evaluation design; defensive phrasing removed; dot-and-interval figures with grayscale-safe markers; hidelinks; shorter title; 4-decimal contrasts |
| Round 2 | 5/10 (round 3 fresh review of 934c2bb) | No | Amendment in abstract, trim common replay, timing confound quantified, positioning criteria, floating-point claim corrected, full Study 3 table; rejudge + trim common filled |
| Round 3 | 5/10 (round 4 fresh review of dd53675) | No | Study 3 claim narrowed to within-package + interaction (not established); 'output-preserving' → algebraic equality + dev tests; abstract names v3; concrete judge wording; intro opens on the problem; CADFather row corrected; cadrille/CADEvolve cited; d0-not-released limitation; figure fixes |
| Round 4 | 5/10 (round 5 fresh review, with new Study 4) | No | Median caption error fixed; intro claim limited to the audited implementation; timing stated as observed everywhere; Study 3 judge-path usage + exact-only and ±0.005 sensitivity; shared-hash sensitivity; interaction moved to Limitations; pending sentence neutral; CADSmith/RA-CAD URLs |
| Round 5 | not yet reviewed | — | Study 4 (open-weight, 300 parts) added; time/capability claims restated as measured; CADBench positioning and prospective column qualified; StepCAD/ToolCAD/CADMAGEDDON cited; CADFit ICML metadata; gpt-oss bib fixed; Fig. 4 placement |

## Round 1 Review (GPT-6-Astra xhigh, fresh thread 01a1b90e-bd8a-7113-92c4-9f0e0e0da828)
<details><summary>Verbatim review (round 1)</summary>

**1. Overall score: 4/10 — reject in its current form**

I read the listed LaTeX sources and result macros, visually inspected all 11 pages of the compiled PDF, and checked relevant protocol and implementation files. Red pending outputs are treated as known gaps, not formatting errors. PDF reviewed: :codex-file-citation{path="/Users/Andrewlin/CADFit/paper/main.pdf" purpose="source"}

The main reason for this score is a consequential baseline attribution error, followed by inconsistencies in the evaluation description. The numerical findings remain potentially valuable.

**2. Summary**

The paper audits mesh-to-CAD systems through executed, validity-gated outputs and studies how optimizer components behave as tools for language-model agents. Its strongest findings are the +0.104 improvement from execution-verified delivery on 300 parts and the revised tool package’s combination of lower observed runtime and a small, Holm-significant advantage over code-only tooling; however, the manuscript misidentifies its baseline and overstates what the experiments establish about the mechanism behind the tool gains.

**3. Strengths, ranked**

- **A consequential evaluation target.** Scoring the delivered program, retaining failed deliveries in the denominator, and checking individual solids addresses a practical failure mode that mesh similarity can conceal.

- **A substantial primary empirical effect.** The amended dx–d0 contrast is +0.104, with interval [+0.071, +0.138]. The much smaller +0.0035 difference on jointly valid outputs helps distinguish delivery reliability from geometric fidelity.

- **Strong experimental bookkeeping.** Frozen source trees, prospective comparisons, part-level pairing, within-part averaging, and explicit amendment records are valuable. Reporting the original, dramatically worse replay results alongside recovered results is particularly good practice.

- **Useful separation of delivery and verification.** The paper distinguishes offline validity from checks completed during an agent episode. This matters when evaluating systems with deadlines.

- **The paper preserves inconvenient findings.** It reports the unsuccessful primary sign test in Study 3, the negative Sonnet code-version contrast, deadline failures, and incomplete runtime accounting. These should remain visible.

**4. Weaknesses, ranked, with actionable fixes**

- **CRITICAL — The tested d0 baseline is incorrectly described as released CADFit.**

  Section 4 calls d0 the released pipeline with two common fixes. The committed [held-out protocol](/Users/Andrewlin/CADFit/review-stage/HELDOUT_PROTOCOL.md:30), however, identifies d0 as the **pre-v2 `beamsec` pipeline**. The [runner](/Users/Andrewlin/CADFit/bench/run_parallel_arms.sh:35) enables exact-union scoring, a cut phase, event slices, direction detection, beam width four, and section-extrusion proposals. The frozen `e260397` snapshot also describes default-on branch modifications beyond the released code.

  Consequently, “the released optimizer fails on 41/300 parts” is not established by this experiment as documented. This affects the abstract, introduction, Figure 1, Table 2, and interpretation of the primary contrast.

  **Fix:** Identify d0 consistently as the tested modified baseline and provide its upstream commit, branch commit, patches, and full configuration. Preserve the +0.104 result as an improvement over that baseline. If the paper retains a claim specifically about released CADFit, evaluate the actual release under explicitly documented common infrastructure changes. This is a factual correction, not a tone edit.

- **MAJOR — The promised common-protocol re-evaluation does not match the available rejudge implementation.**

  Section 4 says the pending independent rejudging will apply the common protocol to trim outputs, which currently use a 600-second replay limit instead of 900 seconds. But [bench/rejudge.py](/Users/Andrewlin/CADFit/bench/rejudge.py:9) reads saved executed tessellations, retains existing validity decisions, and recomputes IoU with another seed and more samples. It does **not** replay delivered programs or reconcile replay limits.

  The recovery amendment is transparently disclosed and is not inherently invalid. Nevertheless, setup failures and resource-limit failures have different interpretations, and the resulting endpoint needs one precise operational definition.

  **Fix:** Separate **program replay validation** from **higher-precision geometric rescoring**. Replay frozen delivered programs under the common sandbox, memory, timeout, and retry rules; independently rescore their resulting geometry. Keep original and amended outcomes. Retain the pending markers while these analyses run, but accurately identify what each pending analysis will establish.

- **MAJOR — The causal explanation for the tool gains exceeds the experimental identification.**

  Q3 asks whether the cause is geometry or computational cost. The introduction answers that the cost “was overhead,” and the discussion implies that removing it changed the conclusion about the tools. Yet tools v3 combines computational rewrites with a **behaviour-changing 120-second check cap**. The experiment identifies the effect of that package, not the contribution of either component.

  Profiling four development parts establishes a concrete bottleneck in sketch extraction. It does not establish that overhead alone caused the agent-quality difference. Furthermore, a sign reversal between Studies 2 and 3 is not itself an interaction test, because the cohorts differ.

  **Fix:** Describe the demonstrated result as a package-level finding. Keep the observed 8.9→4.2-minute reduction and the +0.003 tool-versus-code advantage without additional hedges. If mechanism attribution remains central, add rewrites-only and cap-only conditions under comparable execution conditions, and estimate the toolset-by-version interaction on the same cohort. Disclose timing sensitivity to the documented concurrency changes during reruns.

- **MAJOR — The judge and algorithmic changes are insufficiently self-contained.**

  The manuscript omits the Monte Carlo sample count, stopping rule, sampling domain, winding threshold, tessellation tolerance, and handling of overlapping solids. These details matter when a highlighted difference is approximately 0.003. “Computed exactly” also needs to identify the object: the tessellated polyhedral volumes, rather than the underlying analytic CAD solids.

  Likewise, “geometry fixes” does not explain v2 sufficiently. Calling four changes “exact rewrites” is stronger than demonstrating agreement on finite development tests, particularly for running-sum computations replacing SVD-based calculations.

  **Fix:** Add a compact methods appendix containing the metric definition, numerical settings, union semantics, arm-by-arm changes, and selection/repair pseudocode. Include the running-sum derivation and conditions for equivalence, or restrict the equivalence statement to the tested inputs while preserving the exact agreement counts. Include the actual prompts and tool schemas in the submitted supplement. This empirical paper does not need an unrelated theorem; it needs precise definitions and support for its exactness claims.

- **MAJOR — Positioning obscures the contribution relative to execution-aware prior work.**

  The introduction groups CAD agents under tools that return geometry rather than necessarily executable programs, citing CADFather. Yet CADFather explicitly executes proposed programs and preserves the best valid result, as the paper’s own related-work section acknowledges. [CADFather’s description](https://arxiv.org/abs/2610.09127) confirms this.

  Table 1 also compares “search scored on meshes” against “executed in evaluation,” mixing search objectives with final evaluation procedures. Its “Held-out, frozen” column bundles distinct properties and gives an ambiguous dash to prior work.

  **Fix:** Frame the contribution around the demonstrated audit findings, controlled repairs, and tool-package evaluation. Distinguish search scoring, final-program replay, validity gating, and prospective analysis in the positioning table. Use “not reported” where appropriate and specify which study satisfies which prospective-design criterion. A broader empirical claim would benefit from another system under the common judge; a clearly scoped audit does not require a wholesale leaderboard expansion.

- **MINOR — Statistical presentation sometimes conflates different questions.**

  The bootstrap intervals estimate mean differences; the sign tests assess the balance of positive and negative part differences. Thus +0.037 with interval [+0.002, +0.096] and primary sign-test \(p=0.121\) are not contradictory. Explain this once.

  Complete the declared four-test Holm family rather than displaying Holm over three available tests. This need not weaken the existing significance statements: from the reported counts, the largest raw \(p\) among those three is approximately 0.00353, which remains below 0.05 even under a conservative four-test Bonferroni adjustment.

- **MINOR — Terminology and scope could be clearer.**

  Optimizer v2/v3 and tool-package v2/v3 are different objects with easily confused names. Define benchA and benchE beyond their identifiers. The two fresh3 document-hash overlaps disclosed in Appendix A belong in the generalization limitations; they are not, by themselves, proof of leakage.

**5. Claim calibration and narrative review**

Several findings warrant direct language. The +0.104 tested contrast, the observed runtime reduction, and the +0.003 Holm-significant Opus comparison should not be buried under additional generic qualifications.

| Passage or pattern | Assessment and specific revision |
|---|---|
| “A frontier model with plain code matches the improved optimizer.” | “Matches” suggests equivalence, which was not tested, while understating the positive exploratory contrast against v3. State the two comparisons separately: +0.024 against v3, with nominal interval excluding zero; +0.017 against trim, with interval including zero. |
| “The difference is a failure tail, not worse programs.” | All delivered programs being valid does not establish equal geometric quality. Report the eight deadline/no-output failures directly. Support any stronger decomposition with paired fidelity results on common-success cases, explicitly labelled diagnostic. |
| “The largest … improvement … came from no new geometry at all.” | The dx procedure fuses, repairs, and can drop solids. “No new geometry” is too broad. Attribute the gain to the documented delivery-and-repair procedure; distinguish this from adding new proposal families. |
| “The optimizer’s stages first looked useless…” | This is defeat language and a progress-report narrative. Replace it with the measured Study 2 quality, delivery, runtime, and API-cost results. “Useless” is unsupported. |
| “We do not propose a new reconstructor…” | Self-defensive positioning. State the positive contribution—an audit and repair study of an existing reconstruction pipeline—while preserving that scope. |
| “We do not read it as evidence of no effect either.” | Generic statistical self-defence. Remove it from the results narrative; explain the mean-versus-sign-test distinction once. Keep the unsuccessful declared primary test explicit. |
| “No claim here depends on [pending outputs].” | Too sweeping. The promised common-protocol trim comparison and precision assurance for small effects do depend on relevant checks. Replace this with an exact statement of which results are current and what each pending analysis validates. |
| Discussion ending: “which part of the package matters was not isolated.” | The substantive conclusion ends with self-negation already covered in Limitations. Move that limitation there and end the discussion with the supported package-level finding. |

I do **not** see pervasive stacked hedges or literal “we do not address X” confessions. The dominant writing problems are defensive asides, causal overreach, and the retrospective “tools disappointed us, then we repaired them” storyline.

The abstract opens with the evaluation procedure rather than the concrete failure it addresses. The introduction is more problem-oriented, but delays the strongest result through protocol details and Q1–Q3. A better ordering is:

1. The gap between search geometry and a valid delivered program.
2. The execution-based audit and delivery intervention.
3. The strongest correctly attributed result.
4. Agent-tool findings, with the package comparison’s primary-test outcome stated neutrally.

Every main experiment has a plausible argumentative role. Make those roles explicit: the section-only control tests the value beyond a simple geometric reference; surface agreement tests whether volumetric gains preserve boundary fidelity; independent rescoring tests measurement stability. Figure 1(b) substantially duplicates Figure 3 and Table 3, so some presentation can be cut without removing evidence.

The Study 3 primary non-rejection must remain a result. It should neither become the paper’s organizing “defeat” nor be relabelled as a tradeoff. Preserve all unfavorable table entries.

**6. Missing references**

- Add **Holm (1979), “A Simple Sequentially Rejective Multiple Test Procedure,”** because the correction is central to the confirmatory claims. [Original paper](https://www.ime.usp.br/~abe/lista/pdf4R8xPVzCnX.pdf).
- The closest execution-aware CAD work is already cited. The more pressing issue is accurate positioning against those references, rather than adding a long citation list.

**7. Visual review**

| Aspect | Findings from the compiled PDF |
|---|---|
| **Figure 1, p. 2** | Clean and readable when enlarged, but category labels and invalid-count annotations are small at normal page size. The caption explains fractional counts and the truncated axes. Replace ambiguous “inv.” with a label covering all unsuccessful replay classes. Correct the “released” baseline label. Dot-and-interval plots would avoid exaggerating differences through truncated bars. |
| **Figure 2, p. 4** | The four-panel sequence supports the delivery-failure example. However, the almost uniformly red rendering does little to distinguish 34 invalid solids from the remaining solids. The distance panel lacks a conventional colorbar and a close-up that makes the detail claim inspectable. “Detail recovered” is less precise than a distance-map label. The caption correctly identifies a development example. |
| **Figure 3, p. 6** | Panels and caption align: score, runtime with hatched model time, and API cost. The optimizer reference is useful. In grayscale, orange and green become very similar shades; ordering helps, but is insufficient as the sole redundant encoding. Add direct labels or distinct outlines/patterns without confusing the existing runtime hatching. |
| **Figure 4, p. 7** | Readable and aligned with its caption. Purple and green retain somewhat better grayscale separation. The most important +0.003 paired comparison is difficult to see in marginal bars; annotate its paired estimate and test, or use a paired-difference panel. |
| **Color consistency** | Figures 1 and 3 consistently use orange for code and green for CADFit tools. Figure 4 reuses green for the new tool version, including code-only conditions. Legends explain this locally, but the semantic change is avoidable. |
| **Title and page flow** | The title occupies four lines, with “Use” alone on the last line. Figure 1 separates Q3 on p. 2 from Q1–Q2 on p. 1. Table 2 appears before Section 4 introduces its arms. Figure 4 and Table 4 precede the package and design definitions on p. 7. Reposition floats and shorten or reflow the title. |
| **Other layout** | No major clipping, overlapping objects, or orphaned section headers were evident. Figures remain reasonably close to the relevant sections. Several result paragraphs cross page boundaries around large float blocks, interrupting the argument. |
| **Tables** | Rules and columns are generally clean. Table 2 is considerably smaller than body text; long contrast rows compound the density. Separate outcome summaries from contrasts if needed. Decimal precision is mostly consistent, but endpoints such as `+0.000` and `−0.000` conceal meaningful signs; use four decimals for small-effect intervals. |
| **Best-result emphasis** | Best values are not bolded. That is acceptable for an audit rather than a leaderboard. If bold is introduced, define whether it marks numerical best or statistical support, and use it consistently. |
| **PDF styling** | Green citation boxes, red cross-reference boxes, and cyan URL boxes add visual clutter. Hide link borders while preserving clickable links. Keep the red pending outputs until their results are available. |

**8. Verdict: No**

The paper has a credible empirical core, but it is not ready for submission. Correct the baseline provenance first, reconcile replay versus rescoring, and align the tool-mechanism claims with the package-level evidence. Completing the known pending analyses and tightening the narrative could then make the contribution substantially more convincing.

- :codex-followup[Build a revision plan]{prompt="Turn this review into a prioritized revision checklist, separating factual corrections, analyses, writing changes, and visual fixes."}
- :codex-followup[Draft calibrated framing]{prompt="Draft a revised abstract, contribution list, and conclusion using the supported findings and corrected baseline attribution; preserve all numbers and statistical distinctions."}
- :codex-followup[Specify evaluation repairs]{prompt="Specify the concrete changes needed to separate uniform program replay from independent geometric rescoring, including the outputs needed for the paper."}

</details>

### Fixes implemented
1. CRITICAL d0 provenance: d0 = pre-repair CADFit configuration (exact union, cut phase, event slices, direction detection, beam 4, section proposals; commit e260397 + two infra patches); abstract, intro, Sec. 4, Fig. 1, tables, appendix (app:arms flags).
2. MAJOR replay vs rescoring: removed the claim that re-judging applies the common protocol to trim; stated that no common-protocol replay of trim programs was run; pending paragraph names what each pending analysis tests.
3. MAJOR causal scope: Q3/answers/discussion describe a package-level result; "overhead" causal phrasing removed; rerun concurrency noted.
4. MAJOR self-containedness: app:judge (normalization, exact path, MC sampling 40k batches to 10k union / 5 batches, winding threshold 0.5, tessellation tolerances), app:arms (flags, delivery procedure), app:rewrites (running-sum derivation, decision band); "exact rewrites" → "output-preserving rewrites" with test counts.
5. MAJOR positioning: Table 1 split into search scoring / final replay / validity gating / prospective design with n.r.; intro no longer lumps CADFather with geometry-only tools.
6. MINOR stats: interval vs sign test explained once (Sec. 3); Holm (1979) cited; contrasts at 4 decimals.
7. MINOR terminology: tool packages renamed original/revised (optimizer keeps d0/dx/v2/v3).
8. Narrative: "matches" replaced by the two comparisons; "failure tail" claim replaced by direct counts; "no new geometry" → delivery step; "first looked useless" removed; "we do not propose" and "we do not read it as evidence of no effect" removed; discussion ends on the supported finding, the unisolated-component caveat moved to Limitations; fresh3 hash overlap added to Limitations.
9. Visual: dot-and-interval plots (Fig. 1, 3, 4), marker shapes and outlines for grayscale, Fig. 4 colours by toolset with open/filled by package, "no valid replay" counts in tick labels, hidelinks, two-line title, wide tables scaled.

| Round 2 | (final; no third review by design) | — | trim common replay launched (placeholder); timing confound quantified (reruns per cell, first-launch-only contrast); abstract states amendment; positioning table criteria defined + CADSmith/RA-CAD; floating-point claim corrected; delivery procedure consistent; full Study 3 table; tool listing; narrative fixes |

## Round 2 Review (GPT-6-Astra xhigh, fresh thread 01a1b91a-75d0-7090-8e68-2a9c69dad5e9) — 5/10, No

<details><summary>Verbatim review (round 2)</summary>

**Overall score: 5/10 — weak reject.**  
**Verdict: No, not yet ready for submission.**

I reviewed the current LaTeX, result macros, and all 12 pages of the compiled PDF. The red pending outputs are treated as declared, unfinished analyses—not errors to remove. :codex-file-citation{path="/Users/Andrewlin/CADFit/paper/main.pdf" purpose="source"}

**Summary.** The paper presents an empirical audit of CAD reconstruction using execution, solid validity, and geometric fidelity as a joint endpoint. Its strongest result is the optimizer’s improvement from 0.798 to 0.901 gated IoU through verified delivery; the agent studies also establish a small advantage for revised CADFit tools over code. Acceptance is currently limited by evaluation inconsistencies, confounded timing attribution, an unsupported numerical guarantee, and insufficiently precise positioning against prior execution-based CAD systems.

**Strengths, ranked**

- **A substantial, practically meaningful primary result.** The +0.1037 improvement on 300 parts addresses whether the delivered artifact actually works. Reporting the +0.0035 difference among mutually valid deliveries helps explain where the improvement comes from.
- **Thoughtful statistical design and unusually transparent reporting.** Pairing by part, averaging episodes before inference, stratified bootstrap intervals, declared comparison families, and original-versus-recovered results are valuable. The distinction between a mean-effect interval and a sign test is correctly explained.
- **A useful controlled toolset comparison.** Study 3 compares both packages and both toolsets on the same fresh cohort. The revised-package Opus tools-versus-code result, +0.0032 with Holm \(p=0.028\), supports the stated within-package advantage.
- **Concrete diagnosis rather than unexplained benchmark gains.** Failure classes, profiling, equivalence checks, and delivery logic give the experiments identifiable argumentative roles.
- **Generally clear quantitative presentation.** The principal figures expose uncertainty and unfavorable outcomes rather than hiding them.

**Weaknesses, ranked, with actionable fixes**

I found no clearly fatal **CRITICAL** defect. The following are **MAJOR**.

- **MAJOR — The strongest claims do not consistently identify the evaluation procedure that produced them.**  
  Study 1’s headline result uses a post-outcome recovery amendment affecting 531 records. The amendment is disclosed well in §4 and Appendix C, but the abstract emphasizes prospective specification without identifying the amended measurement. Separately, trim uses its own 600-second replay rather than the common 900-second offline replay. Thus, the optimizer ladder does not yet represent one fully uniform delivery evaluation. The pending geometric rejudge does not, by itself, resolve different execution procedures.

  **Fix:** Identify the primary result as measured after the recovery amendment in the abstract. Replay the saved trim programs under the common offline protocol and report all arms’ execution outcomes, including trim, together. Clearly distinguish sandbox setup failures from program resource failures: the statement that the original failures “were not evaluations” is too broad for the timeout category. Preserve the original and recovered numbers.

- **MAJOR — The headline speedup has an unresolved execution-environment confound.**  
  The observed reduction from 8.9 to 4.2 minutes is substantial. However, §6 states that reruns used three rather than eight episodes per node; the paper does not show how these reruns are distributed across conditions. Because latency also determines deadline failures and opportunities for revision, this can affect quality as well as time.

  **Fix:** Report hardware, concurrency, and rerun counts by experimental cell. Establish the timing contrast with matched concurrency, using a controlled rerun or an adequately populated matched subset. Until then, retain the exact observed timing result but distinguish that observation from attribution of the entire reduction to the package. No additional rewrite-versus-cap ablation is necessary if the claim remains explicitly about the combined package.

- **MAJOR — The opening and positioning blur several different notions of execution-based evaluation.**  
  The abstract’s general statement about how “mesh-to-CAD reconstructors are scored” exceeds the demonstrated scope and conflicts with the paper’s own discussion of systems that evaluate executed programs. The cited CADFit paper also describes kernel validation and reports an invalid-output metric. That does not establish independent replay of the final exported artifact, but it requires a more precise distinction than execution versus no execution. [CADFit paper](https://arxiv.org/html/2605.01171v3)

  **Fix:** Distinguish proposal validation, final exported-program replay, every-solid validity checking, and zero-inclusive fidelity aggregation. Make Table 1’s criteria explicit and substantiate its “n.r.” entries. Center the contribution on the artifact-level audit and measured repairs. The existing quantitative wording about **a beam-search configuration of CADFit** is appropriately scoped and should remain direct; it does not need additional hedges.

- **MAJOR — Appendix H asserts a floating-point guarantee that the derivation does not establish.**  
  The exact-arithmetic identity is sound, but \(Q-SS^\top/m\) and the subsequent eigenvalue subtraction can suffer cancellation. Checking whether the computed result lies within \(10^{-6}\) of a decision boundary does not prove that its error is smaller than that band. Consequently, “floating-point differences cannot flip a decision outside that band” is unsupported. The parenthetical identification of RMS distance with “the smallest singular value squared” also conflates quantities.

  **Fix:** State the relationships explicitly:
  \[
  \lambda_{\min}(C)=\sigma_{\min}^{2},
  \qquad
  \mathrm{RMS}=\sigma_{\min}/\sqrt m.
  \]
  Either provide an error bound and a fallback triggered by that bound, or limit the equivalence claim to the exact-arithmetic identity and the reported empirical checks. Include degenerate and nearly collinear inputs in numerical validation. This is a technical correction, not a tone edit.

- **MAJOR — Some central procedures remain ambiguous or absent from the submission.**  
  “Each candidate program is executed” in the main text sounds broader than Appendix G’s search program plus fused/cut rewrite. Appendix E describes delivery as always selecting a verified valid program, omitting §5’s unverified fallback. Exact agent prompts and tool schemas are absent, and the PDF lacks a complete eight-cell Study 3 results table.

  **Fix:** Add concise pseudocode defining the candidate set, repair order, scoring, timeout handling, and fallback. Make the appendix consistent with §5. Include prompts/tool schemas and an appendix table containing every Study 3 cell’s score, interval, validity, no-output count, and runtime. These are documentation and presentation fixes; they do not require new experimental arms.

**Claim calibration and narrative**

- **Keep the supported positive claims.** The +0.1037 delivery improvement, exploratory +0.024 Opus-versus-v3 result, and revised-tools +0.0032 advantage do not need “may,” “potentially,” or additional defensive qualifications.
- **Do not interpret the Study 3 statistics as contradictory.** Its positive mean interval and nonsignificant sign test concern different estimands. Preserve both. Conversely, neither establishes a significant primary sign-test result.
- **The pending fourth optimizer comparison does not justify weakening every existing increment.** Even a conservative four-test Bonferroni adjustment leaves the weakest available optimizer sign test below 0.05. Final adjusted values still need updating.
- **The abstract begins with the problem, but becomes a compressed experiment log.** It lists three incremental gains, then follows unsuccessful tools into profiling and revision, ending on the nonsignificant primary test. Retain that primary outcome, but shorten the intermediate ladder and organize around the two substantive findings: reliable delivery and tool utility under execution costs.
- **The introduction starts with workflow background.** Move the program-versus-scored-geometry discrepancy ahead of the designer/program/kernel description.
- **The discussion’s “cost more time than they returned in score until…” sentence should be replaced.** It compares unlike quantities and overgeneralizes across models: original Sonnet tools were faster than Sonnet code, whereas original Opus tools were slower. Report the model-specific outcomes neutrally. Do not manufacture a tradeoff to explain the Opus weakness.
- **Remove duplicated defensive clauses outside Limitations.** Examples include “so it is not an unaided language-model baseline” and the repeated statement that the package does not separate rewrites from the cap. The positive toolset definition and package description already establish those facts; keep the attribution limitation once in Limitations.
- **Other requested defects are largely absent.** I found no pervasive stacked hedges, no literal “we do not claim” refrain, and no conclusion introducing new self-negation. The experiments have recognizable argumentative duties; the problem is repetition and development chronology, not purposeless experimentation.
- **Minor consistency issues:** fix Limitations numbering, which places (viii) before (vii), and distinguish optimizer v2/v3 from tool-package v2/v3 wherever both could be read.

**Missing references**

The closest mesh-to-CAD systems are already cited. Two relevant additions to the agentic-CAD paragraph are:

- [CADSmith](https://arxiv.org/abs/2603.26512): programmatic OpenCASCADE measurements and nested execution/geometric correction loops.
- [RA-CAD](https://arxiv.org/abs/2608.05714): learned post-execution critique in an iterative CAD-generation loop.

These warrant brief positioning, not mandatory new baselines. The more consequential reference issue is accurately distinguishing the evaluation practices of the works already cited.

**Visual review**

| Aspect | Assessment and fix |
|---|---|
| **Figure quality** | Figures 1, 3, and 4 are readable, with clear intervals and useful marker distinctions. Figure 2’s fine geometry and annotations are too small to inspect confidently; enlarge a detail inset. |
| **Grayscale** | Circle/square markers and open/filled markers preserve the statistical plots’ meaning. Orange and green bars become similar gray tones. Figure 2’s invalid-solid highlighting and pale distance map lose substantial information; add direct annotations and a luminance-readable colorbar. |
| **Caption alignment** | Captions generally match their figures and clearly identify cohorts and aggregation. Figure 2 correctly labels its example as development data and its IoU as pipeline-recorded. Figure 1 covers Studies 1–2, although the introduction references it while announcing three findings. |
| **Layout** | No orphaned section headings or obvious clipping. However, Figure 2 and Table 2 interrupt the arms paragraph between “dx adds” and its continuation across pp. 3–4. Figure 4 and Table 4 similarly interrupt the package-description sentence across pp. 6–7. Reposition floats after complete paragraphs. |
| **Tables** | Columns and decimal precision are generally consistent. Table 1 is excessively reduced; Table 3 compresses two optimizer rows and intervals into slash-separated cells. Split those rows and shorten headers instead of shrinking the table. Best values are not bolded; modest emphasis would help, provided it does not imply significance. |
| **Consistency** | The blue optimizer, orange code, and green CADFit-tool scheme is consistent across the quantitative figures. Figure 2 uses a separate status/error palette that needs an explicit scale. Standardize IoU tick precision where practical. |

**Submission verdict: No.** The paper has a credible empirical contribution, but needs a common replay endpoint, defensible timing attribution, corrected numerical claims, and a more self-contained method description. Filling the declared pending analyses alone will not resolve those issues.

- :codex-followup[Create a revision checklist]{prompt="Turn this review into a prioritized revision checklist, separating manuscript fixes, analyses using existing records, and new controlled measurements."}
- :codex-followup[Revise the narrative]{prompt="Propose revised abstract, introduction, and discussion text addressing this review while preserving all facts, numbers, comparison directions, and statistical outcomes."}
- :codex-followup[Specify the validation plan]{prompt="Specify the minimum common-replay, matched-concurrency, and numerical-equivalence checks needed to resolve the major technical weaknesses in this review."}

</details>

### Fixes implemented
1. Abstract: primary result labelled as measured under the dated recovery amendment, shown beside the original; opening narrowed to optimization-based reconstructors; ladder shortened.
2. Trim on the common protocol: bench/trim_common_replay.py launched on ORCD for all three seeds (placeholder \hTrimCommon until it finishes).
3. Recovery wording: setup failures (no evaluation) distinguished from resource failures (machine or program).
4. Timing confound: reruns per cell (Table tab:tools-cells; 75 of 120 for Opus CADFit original vs 23 revised) and the Opus CADFit timing on first-launch episodes only (-3.9 min [-7.0, -1.0], 14/20 faster, p 0.12) reported in Sec. 6; Limitations note concurrency.
5. Positioning: Table 1 criteria defined in caption (search signal, final replay, zero-inclusive, prospective); CADFit row notes kernel validity reported; CADSmith and RA-CAD added (verified on arXiv).
6. Appendix H: floating-point guarantee removed; sigma_min relations stated; equivalence rests on the exact identity plus tests.
7. Procedures: dx candidate set stated (search program + fuse/cut rewrite); delivery fallback consistent between Sec. 5 and the appendix; full Study 3 table; tool listing with pointer to prompts/schemas in the supplement.
8. Narrative: intro opens on the gap; model-specific statement replaces the unlike-quantities sentence; duplicate defensive clauses removed; limitations numbering fixed.
9. Layout: optimizer rows in Table 3 split; floats [tb].


## Round 3 Review (GPT-6-Astra xhigh, fresh thread 01a1e639-2ea8-7980-a431-d57ccf89994a) — 5/10, No

<details>
<summary>Full review (verbatim; also in review_round3.md)</summary>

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

</details>

### Fixes implemented (2026-11-16)
1. Study 3 interpretation: new additional analysis bench/analysis/tools_v3_interaction.py -> results/tools_v3/tools_v3_interaction.json (not preregistered, labelled so). Opus package x toolset interaction +0.0259 [-0.0011, +0.0683], 20/18, sign p 0.871; Sonnet +0.0352 [+0.0016, +0.0880], p 1.000. Intro finding 3 retitled to the within-package claim; Sec. 6 reports the interaction; Discussion no longer says the revision "changed the conclusion".
2. Timing: "halves" removed from abstract and intro (stated as 8.9 -> 4.2 min observed); Sec. 6 says pooled means are observed, not a matched speed-up estimate.
3. Calibration: abstract "above the improved optimizer" -> "above the optimizer's v3 configuration"; "output-preserving rewrites" -> rewrites algebraically equal and identical on development tests (abstract, intro, appendix title, limitations); intro judge sentence describes Boolean-volume IoU with the winding-number fallback instead of claiming tessellation independence.
4. Narrative: intro opens on the delivered-program requirement before CADFit; abstract procedural clauses compressed.
5. Positioning: Table 1 CADFather zero-inclusive cell "ablation score only" -> "CADBench medians; ablation"; caption defines mean vs median. NOTE: the CADBench-medians detail comes from the reviewer and a model summary of a truncated fetch of arXiv 2610.09127v1 (Table 4), not a verbatim quote; verify against the paper before submission.
6. References: cadrille (ICLR 2026, arXiv 2505.22914v3) and CADEvolve (arXiv 2602.16317v1) added and cited; metadata checked on arXiv abstract pages.
7. Limitations (iii): d0 is our configuration, not released CADFit; the released method's delivery failures are not tested.
8. Self-containedness: cohorts defined by CADBench's own `hard` label and dataset files (bench1B/bench1A); optimizer compute (48 CPUs, 180 GB, 12x25-part chunks, 3 parts at a time) in the appendix; tool-package tv_v2/tv_v3 labels disambiguated from optimizer v2/v3.
9. Writing: Appendix H confession neutralised; duplicate best-valid-delivery sentence removed.
10. Figures: Fig. 1(b) x-axis no longer clips d0's interval; Fig. 3 CADFit bars dotted for grayscale with caption key; Fig. 4 caption explains outlined vs filled bars.

### Not addressed in this round (need experiments or the user's decision)
- Released CADFit under the same replay judge (MAJOR 1): needs a new run; stated as a limitation instead.
- Surface agreement still pending (ORCD job 29360556); held-out qualitative examples not added.
- Figure 2 close-up and colour bar; float placement; table emphasis; extent-sweep settings and agent-node CPU/memory.

### PDFs
- main_round3_start.pdf: before round 3 (commit 934c2bb)
- main_round3.pdf: after round 3 fixes (13 pages; main text ends p. 9; 0 overfull, 0 undefined)


## Round 4 Review (GPT-6-Astra xhigh, fresh thread 01a1e6d7-9b74-7d93-954f-90dfc2487c06) — 5/10, No

<details>
<summary>Full review (verbatim; also in review_round4.md)</summary>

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

</details>

### Fixes implemented (2026-11-16)
1. Table 1 caption: removed the incorrect median statement introduced in round 3 (one failure replacing the maximum can move a median); caption now just says this work reports the mean.
2. Intro: "Search-based reconstructors are scored on something else" -> limited to the reconstructor we audit.
3. Timing: abstract and intro give observed mean episode times (4.2 vs 8.9 min) with the concurrency caveat instead of "lowers/falls"; Limitations (vi) records the observational timing and the interaction result; the defensive closing sentence of the Discussion's first paragraph was removed.
4. Study 3 robustness (bench/analysis/tools_v3_judge_sensitivity.py -> results/tools_v3/tools_v3_judge_sensitivity.json; not preregistered): Monte-Carlo judgments 12/120 (CADFit) and 13/120 (code) for revised-package Opus; on the 35 parts judged exactly throughout the contrast is +0.0030 [-0.0000, +0.0065], 25/9, p 0.009; with a +-0.005 threshold on all parts 9/6, p 0.607. Reported in Sec. 6: not produced by sampling error, but small on most parts.
5. Shared-hash sensitivity (bench/analysis/tools_v3_no_shared_hash.py -> results/tools_v3/tools_v3_no_shared_hash.json; not preregistered): without 00078986 and 00894209, primary +0.0386 (Holm 0.326), CADFit - code revised +0.0036 (Holm 0.023); same conclusions; one sentence in Appendix A.
6. Surface sentence no longer says "still running" (the \hSurface placeholder stays until the ORCD job finishes).
7. CADSmith and RA-CAD bib entries get arXiv URLs.

### Not addressed (need experiments or the user's decision)
- Released CADFit (and released + delivery repair) under the same judge: MAJOR in rounds 3 and 4; needs a new ORCD run.
- A controlled timing rerun (matched concurrency) if a causal speed-up claim is wanted; the paper now makes no causal claim.
- Full Monte-Carlo rejudge of Study 3 outputs (the exact-only sensitivity covers sign robustness without it).
- Configuration table / anonymous supplement; Figure 2 inset and colour bar; float placement; table emphasis; bibliography acronym protection audit.

### PDFs
- main_round4_start.pdf: before round 4 fixes (commit dd53675)
- main_round4.pdf: after round 4 fixes (14 pages; main text ends p. 9; 0 overfull, 0 undefined)


## Round 5 Review (GPT-6-Astra xhigh, fresh thread 01a22f0f-b4ca-7651-b9cd-32f57d57533b) — 5/10, No

Reviewed main_round5_start.pdf (paper with the new Study 4, open-weight agents on 300 parts). Full review text: review_round5.md.
- MAJOR 1: released-CADFit control missing (needs experiment; arms h2s0_rel/relx running, job 31130356).
- MAJOR 2: evaluator repeatability after large recovery amendments; asks for a clean confirmation replay of frozen deliveries (evaluation-only experiment).
- MAJOR 3: "episode time tracks the model, not the part's complexity" and "stages worth most to an agent that cannot write geometry" exceed evidence (writing).
- MAJOR 4: chronological Study 1–4 narrative; Study 3 over-weighted; open-weight result under-weighted (writing, restructure).
- MAJOR 5: positioning vs CADBench; "prospective" column too broad for Study 4 (writing).
- MINOR: abstract equivalence wording; name the sign test; v2/v3 package naming; benchA/benchE meaning; hardware/software versions; "exact" vs Boolean path; malformed gpt-oss bib author; missing refs StepCAD, ToolCAD, CADMAGEDDON; CADFit ICML metadata.
- Visual: Figure 4 before its section; Table 3 timing block layout; small resized appendix tables; Figure 2 colour scale/inset; Figure 3 hatching.

### Fixes implemented (2026-11-30)
1. MAJOR 3: abstract, intro, Study 4 and discussion restated as measured: little rank association of episode minutes with face count (censoring and single complexity measure noted); much of the time is model generation; Opus near ceiling and protocols differ, no capability mechanism claimed.
2. Defeat transitions removed ("yet", "Even so", "at most a small").
3. MAJOR 5: CADBench's evaluation (executes, valid solid, medians with failures as zero; verified on arXiv 2605.10873v2) stated in related work and as a row in the positioning table; "prospective" qualified (Studies 1–3; Study 4 reuses fresh2); "zero-inclusive" for this work says means.
4. Abstract: revised package described as exact-arithmetic-equal rewrites identical on development tests; "not significant by its declared sign test".
5. Appendix: Boolean path instead of "exactly"; original/revised package instead of tools v2/v3.
6. References: StepCAD, ToolCAD, CADMAGEDDON added and cited (verified on arXiv/ACL Anthology); CADFit updated to ICML 2026 (PMLR 306); gpt-oss author field fixed; title casing protected.
7. Intro: judge mechanics left to Section 3.
8. Figure 4 moved after Study 3's design paragraph.

### Not addressed (need experiments or the user's decision)
- MAJOR 1 released-CADFit control: running; to be added when scored.
- MAJOR 2 clean confirmation replay: a new evaluation-only job; not started.
- MAJOR 4 narrative restructure around three questions: large rewrite, not done.
- benchA/benchE description, hardware/software version table, Figure 2 colour scale/inset, Figure 3 hatching, Table 3 timing layout, wider appendix tables.

### PDFs
- main_round5_start.pdf: with Study 4, before round-5 fixes
- main_round5.pdf: after round-5 fixes (16 pages; main text ends p. 9; 0 overfull, 0 undefined)

### Fixes implemented (2026-12-06)
- MAJOR 2 (clean confirmation replay): done. 1,800 frozen deliveries (d0, dx; Devstral and gpt-oss-20b, both
  toolsets) replayed from fresh folders with preflight sandbox checks, fixed workers, interleaved order,
  hardware recorded (bench/confirm_replay.py; amendment 2026-12-05). Outcome class agrees with the recovered
  records on 300/300 d0, 294/300 dx (the 6 terminal setup failures now valid; dx - d0 +0.121), 1,200/1,200
  open-weight. Reported in Sec. 4 (Recovery amendment), Study 4 design, App. recovery ("Confirmation replay").
- Failure causes: released code's 14 missing deliveries (10 own step timeouts, 2 crashes on non-watertight
  targets, 2 no valid operation; d0 valid on 13) and OCC causes of all 41 built-invalid rel/d0 deliveries
  (App. failures; one clause in Sec. 4).
- Main text still ends on p. 9 (limitations and Study 4 sentences tightened); 17 pages total.
- Remaining: MAJOR 4 narrative restructure.

## Round 6 (2026-12-07)

### Restructure (MAJOR 4, round 5), before the round-6 review
- Main text organized around three questions: Sec. 4 "Does search success survive program delivery?"
  (optimizer), Sec. 5 "How much do geometric tools help agents?" (open-weight study first, then the Claude
  study), Sec. 6 "Which implementation costs limit the tools?" (where agent time goes, measured bottleneck,
  revised package, package study, time). Studies renumbered by order of appearance: 1 optimizer,
  2 open-weight, 3 frontier agents, 4 revised package. 6b_opensource.tex merged into 5_agents.tex.
- Abstract and introduction rewritten around the three questions, open-weight gains promoted to Q2.
- Low-level profiling and equivalence-test detail moved to App. "Rewrites intended to preserve outputs";
  measured bottleneck and tested changes kept in Sec. 6. Appendix sections reordered to follow the paper.
- Pre-restructure sources backed up to the session scratchpad (pre_restructure/).

### Round 6 review (GPT-6-Astra xhigh, fresh thread 01a24ee7-8b69-7411-a5c7-07b55946ee4d) — 6/10, Almost
Full text: review_round6.md. No critical flaw. MAJOR: W1 confirmation replay not propagated to the v2 stage
attribution; W2 speed-to-quality causal compression in abstract/intro/discussion; W3 document-hash overlap
incompletely disclosed; W4 repeated procedural qualifications. MINOR: "matches" for relx-d0; in-episode check
limits; CADFather final replay marked n.r.; define OCC; Fig. 1(b) package; Fig. 2 unreferenced; Table 5 tiny;
floats; new concurrent refs ABRA-CAD and ICAD.

### Fixes implemented (2026-12-07)
1. W1: bench/analysis/cohort_sensitivity.py; v2 - dx against the confirmation-replay dx is +0.011
   [+0.002, +0.021] (54/21) vs reported +0.028; stated beside the stage result (Sec. 4) and in the intro.
   Abstract: the confirmation replay "supports" (not "reproduces") the amended result.
2. W2: intro Q3 heading "Executed checks dominate tool time"; abstract and discussion state time and quality
   separately; Limitations (vi) adds that speed is not isolated as the cause of any quality change.
3. W3: App. Cohorts reports 12 fresh2 parts sharing 9 document hashes with development cohorts and 289
   documents among 300 parts; exclusion sensitivity (dx - d0 +0.107 [+0.072, +0.142]; open-weight +0.183 to
   +0.480) and document-cluster bootstrap (dx - d0 [+0.072, +0.136]; open-weight lower bounds >= +0.136).
   Limitations (iii) notes cohorts exclude model indices, not documents.
4. W4: abstract no longer ends on the non-significant test; discussion synthesis ends on supported findings;
   intro stacked parenthetical removed; procedural detail (Study 2 original-record contrasts, unverified
   counts, trim decomposition, rerun causes) moved to the appendix.
5. Minors: relx-d0 stated as a mean difference with interval; harness states in-episode limits (original
   180 s replay, judge unbounded; revised 120 s per check); CADFather row corrected from v3 Sec. 4.5 (verified
   verbatim: CADBench evaluator, 30 s limit incl. execution, failures as zero), bib to v3; ABRA-CAD and ICAD
   cited and ABRA-CAD added to Table 5 (verified on arXiv, 2026-11-27); OCC defined in the abstract; Fig. 1(b)
   caption names the original package; Fig. 2 referenced in Sec. 4; Table 5 reflowed without scaling.
- Not done: Fig. 1(b) replacement by the open-weight panel; Fig. 2 label text; paired-difference inset in
  Fig. 4; Table 2 compression.
- Build: 684 macros, 0 pending; main text ends p. 9; 18 pages; 0 overfull, 0 undefined. PDF: main_round6.pdf.
