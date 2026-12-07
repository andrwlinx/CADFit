# Round 5 review (GPT-6-Astra xhigh, fresh thread 01a22f0f-b4ca-7651-b9cd-32f57d57533b)

**1. Overall score: 5/10 — borderline reject**

The paper contains useful, substantial empirical results and unusually transparent reporting. My reservations concern the scientific attribution of the optimizer’s failures, the stability of measurements after extensive infrastructure recovery, and several conclusions that extend beyond the comparisons performed.

I read the listed LaTeX files, resolved the result macros through `numbers.tex`, and visually inspected the compiled PDF, including the updated build produced during this review. The latest PDF has 16 pages; **the main text ends on page 9 and meets the stated limit**. :codex-file-citation{path="/Users/Andrewlin/CADFit/paper/main.pdf" purpose="source"}

**2. Summary**

This paper audits mesh-to-CAD reconstruction by executing delivered programs, checking CAD-kernel validity, and assigning failed deliveries zero fidelity. Execution-verified delivery substantially improves a modified CADFit optimizer, while exposing its geometric stages as agent tools produces large gains for six open-weight models and a small, statistically supported gain for Opus under the revised package. The evidence supports these configuration-specific findings more strongly than it supports explanations based on intrinsic model capability or independence from geometric complexity.

**3. Strengths, ranked**

1. **A consequential endpoint with substantial improvements.** Evaluating the delivered program addresses a real failure mode that geometric search scores can miss. The optimizer’s increase from **0.798 to 0.901**, with a paired difference of **+0.1037 [0.0709, 0.1376]**, is practically meaningful.

2. **Strong evidence that the CADFit toolset benefits the six tested open-weight systems.** Improvements of **+0.192 to +0.479**, all surviving correction across models, deserve prominent treatment. The positive differences among parts with valid deliveries in both conditions further show that this is not solely a reduction in empty outputs.

3. **Good statistical discipline.** Pairing by part, averaging repeated episodes within part, stratifying bootstrap resampling, and declaring comparison families are appropriate. The distinction between a confidence interval for the mean and a sign test for improvement frequency is particularly valuable.

4. **Transparent treatment of unfavorable evidence.** The paper retains original failed measurements, nonsignificant comparisons, incomplete timing, and the optimizer’s advantage over the open-weight agents. This substantially improves its credibility.

5. **Useful diagnostic work.** Failure classes, independent judge re-scoring, surface-fidelity checks, overlap sensitivity, profiling, and output-equivalence tests each address identifiable concerns.

**4. Weaknesses, ranked, with actionable fixes**

**CRITICAL: None identified.** I found no demonstrated fatal contradiction in the central numerical findings.

**MAJOR 1 — The optimizer audit lacks the reference needed to attribute its central failure mode.**

Section 4 establishes that `d0` substantially modifies released CADFit: exact mesh union, a cut phase, event slicing, direction detection, beam search, and whole-part section proposals. Consequently, the 41 failed replays establish a problem in this configuration; they do not reveal whether the problem already existed in released CADFit or arose from these extensions.

The paper generally scopes this honestly. **More hedging is unnecessary.** The unresolved issue is scientific attribution: an ICLR reader needs to understand whether this is a generalizable delivery failure, a repair of the authors’ extensions, or some combination.

**Fix:** Evaluate the released configuration under the same judge, ideally both before and after the delivery repair. Add a compact analysis connecting internal search scores to delivered-program scores and separating transitions among invalid, resource-failed, and valid outcomes. This would directly substantiate the opening mismatch.

**Needs new experiments?** **Yes:** at least the released-configuration control. The score-gap and transition analyses may use existing records. A large leaderboard against every CAD method is not necessary for the paper’s stated audit scope.

**MAJOR 2 — Extensive recovery establishes a revised measurement, but evaluator repeatability remains insufficiently demonstrated.**

The recovery policy has several reassuring properties: it applies across arms, preserves generated programs, and gives eligible failures a terminal retry. Nevertheless, its scale matters:

- Study 1 changes **531 records**.
- The original primary contrast changes from **−0.7951 to +0.1037**.
- Study 4 changes gpt-oss-20b’s contrast from **−0.293 to +0.412**, while Devstral’s changes from **+0.008 to +0.479**.
- Six `dx` cases still fail sandbox setup after recovery.

The original broken-sandbox scores are evidence of evaluator failure and should not be interpreted as unfavorable reconstruction evidence. However, “resource failure” combines machine effects with genuine program costs. A zero-inclusive endpoint becomes sensitive to this distinction when timeouts and process kills are frequent.

**Fix:** Perform a clean confirmation replay of the frozen deliveries for the primary optimizer comparison and affected open-weight cells, with evaluator preflight checks, fixed concurrency, recorded hardware, and interleaved arm order. Report agreement in validity and score across passes, including persistent failures. Retain both existing analyses.

**Needs new experiments?** **Yes, evaluation-only validation.** No regeneration or new agent sampling is required.

**MAJOR 3 — Two headline interpretations exceed the measured evidence.**

First, “episode time tracks the model, not the part’s complexity,” repeated in the abstract and introduction, is stronger than the analysis. The evidence is a weak rank correlation with **B-rep face count within the hard tier**, under substantial censoring at 30 minutes. This does not exclude effects of topology, thin features, sketch complexity, or nonlinear relationships.

Second, “the stages are worth most to an agent that cannot write the geometry itself” assigns a mechanism to cross-study differences. Opus and open-weight systems differ in cohort, context retention, output-token budget, serving stack, and repetitions. There is also a ceiling effect: revised-package Opus code already scores **0.984**, leaving only **0.016** possible absolute improvement.

**Fix:** State the measured relationships directly:

- Episode time has little monotonic association with B-rep face count in this cohort; model waiting accounts for much of the time in the specified systems.
- The tested open-weight systems show larger absolute tool gains than Opus under their respective protocols.

These are **substantive scope corrections, not tone edits**. Keep the strong within-model tool comparisons unchanged.

**Needs new experiments?** **Writing only** for those conclusions. A causal claim about model capability would require a common cohort and matched harness settings; a broad complexity claim would require additional complexity measures and treatment of censoring.

**MAJOR 4 — The narrative gives too much weight to implementation chronology and the least decisive comparison.**

The numbered “Study 1–4” structure follows development history: repair optimizer, test agents, profile tools, revise tools, test more models. This is understandable, but the central argument becomes harder to recover as the reader moves through version labels, amendments, and profiling details.

Study 3 receives substantial narrative space even though its declared primary sign test is nonsignificant and its package-by-toolset interaction is inconclusive. Meanwhile, the strongest agent finding—the large benefits across six open-weight models—arrives late and is repeatedly followed by defeat-oriented transitions such as “yet” and “Even so.”

**Fix:** Organize the argument around three questions:

1. Does geometric search success survive program delivery?
2. How much do geometric tools improve agents under the delivery endpoint?
3. Which implementation costs constrain that benefit?

Keep the original/revised comparison and all unfavorable numbers, but give them an explanatory role. Move low-level profiling detail to the appendix while retaining the measured bottleneck and tested changes in the main text. Give the large open-weight effects greater prominence in the abstract and introduction.

**Needs new experiments?** **Writing only.**

**MAJOR 5 — The claimed evaluation distinction needs more precise positioning against prior work.**

Table 5 emphasizes separate final replay, zero-inclusive statistics, and prospective design, but omits CADBench itself. CADBench already reports execution validity and includes failed executions as zero in its median fidelity statistics. The latest CADFather version also evaluates final programs through CADBench’s evaluator. The important distinctions therefore require more precision than a largely `n.r.` comparison matrix provides. [CADBench evaluation protocol](https://arxiv.org/html/2605.10873v2), [CADFather evaluation](https://arxiv.org/html/2610.09127v3)

There is also an internal issue: Table 5 defines “prospective” as fixing arms and analysis before drawing the cohort, then marks “This work” simply “yes.” Study 4 reuses a cohort whose optimizer outcomes were already known.

**Fix:** Add CADBench to the positioning discussion; distinguish program execution, independent replay, kernel-validity criteria, aggregation, and cohort timing. Cite exact versions and supporting sections for consequential `n.r.` entries. Qualify the prospective-design column by study. Present the contribution as the controlled audit and repair evidence, with the precise evaluation differences stated explicitly.

**Needs new experiments?** **Writing and reference verification only.**

**MINOR weaknesses**

- **Abstract/body mismatch on equivalence.** The abstract says “output-preserving rewrites,” whereas the body establishes exact-arithmetic equivalence plus empirical checks, and explicitly lacks a floating-point guarantee. Make the abstract describe the tested guarantee accurately; the body already has sufficient qualification.
- **Ambiguous “not significant” in the abstract.** Study 3’s mean interval excludes zero, while its declared sign test is nonsignificant. Name the test there, as the introduction already does. Do not recast the result as “no improvement.”
- **Overloaded version names.** Optimizer `v2/v3` and tool-package `v2/v3` are unrelated. Use “original/revised package” consistently, including Appendix C.
- **Unexplained benchmark aliases.** Explain what benchA and benchE represent, rather than only mapping them to filenames.
- **Incomplete execution specifications.** Add CPU/GPU models, relevant software versions, parser identifiers, and checkpoint revisions. “One GPU” is insufficient for interpreting model-dependent timing.
- **Terminology around exactness.** Appendix J calls Boolean-path evaluations “exact,” although the main text correctly describes finite-precision operations on tessellations. “Boolean-path” would be more precise.
- **Bibliography defect.** The gpt-oss entry renders an author named “:” and occupies a large fraction of page 11. Correct the malformed author field.

**5. Claim calibration and writing assessment**

Several claims are already appropriately strong and should **not** acquire additional hedges:

| Claim | Assessment |
|---|---|
| Execution-verified delivery improves the tested optimizer configuration | Supported under the reported amended evaluation |
| All six tested open-weight models improve with the CADFit toolset | Strongly supported |
| Revised-package Opus gains **+0.0032**, Holm **p = 0.028**, over code | Supported; small magnitude does not invalidate the result |
| Opus exceeds optimizer `v3` on the reserved cohort | Supported as the reported exploratory comparison |
| Opus superiority over the trim configuration | Not established; current distinction is appropriate |
| Revision increases the toolset’s advantage over code | Not established by the reported interaction |
| Tool revisions preserve outputs for all inputs | Not established by the development tests |

The paper’s openings are **not generic background openings**: the abstract immediately identifies the search/delivery mismatch, and the introduction reaches it quickly. Preserve that strength. The introduction’s second paragraph becomes too implementation-heavy before the findings; the Boolean/winding-number mechanics belong primarily in Section 3.

I found **no literal “we do not claim” or “we do not address” confession pattern**. Nor does the conclusion introduce a new self-negation. Its final limitation concerns cohort overlap already disclosed elsewhere.

The writing problems are subtler:

- “At most a small, consistent edge” adds an unnecessary defensive wrapper around a quantified result. Prefer reporting the estimate and its scope directly.
- Remove defeat-oriented transitions such as **“yet”** before “none reaches the optimizer” and **“Even so”** before the optimizer comparison. Preserve the negative comparison and every number.
- Consolidate repeated procedural qualifications. Keep “exploratory,” correction status, and the recovery amendment where needed to interpret results; avoid repeatedly narrating the authors’ compliance process.
- Preserve concrete qualifications about concurrency and floating-point equivalence. These are technically necessary distinctions, not generic caveats.

The paper is **not fundamentally built around a metric it loses**: its toolset wins the declared within-model endpoint. The narrative problem is allowing the separate optimizer comparison to overshadow that result.

Most experiments have a clear argumentative duty. The weakest use of main-text space is the detailed optimization chronology, not the existence of the experiments themselves.

**6. Missing references**

The most relevant additions are:

1. **StepCAD: Mesh-to-CAD Code Generation via LLM Policy and Geometry-Guided Search.** Directly relevant to combining a CAD policy with geometry-guided search; distinguish this trained approach from the frozen-agent audit. [StepCAD](https://arxiv.org/abs/2610.03799)
2. **ToolCAD: Exploring Tool-Using Large Language Models in Text-to-CAD Generation with Reinforcement Learning.** Relevant to the code-versus-tools framing, while differing in modality and training. [ToolCAD](https://aclanthology.org/2026.findings-acl.1160/)
3. **CADMAGEDDON: High-Fidelity CAD Reconstruction with Local Inference.** Particularly relevant to open-weight agents using fitted geometric tools. It appeared in November 2026, so acknowledge it as recent concurrent work rather than treating a new comparison as mandatory. [CADMAGEDDON](https://arxiv.org/abs/2611.22563)
4. **Robust Text-to-SQL Generation with Execution-Guided Decoding.** Optional foundational context for execution-conditioned program selection and repair. [Wang et al.](https://arxiv.org/abs/1807.03100)

Also update CADFit’s bibliographic metadata to its published ICML version where appropriate. [CADFit proceedings entry](https://proceedings.mlr.press/v306/nehme26a.html)

**7. Visual review of the compiled PDF**

| Element | Assessment and fix |
|---|---|
| **Page limit** | Pass: main text, including Discussion and Limitations, ends on page 9. |
| **Figure 1, page 2** | Clear uncertainty bars and useful matched-cohort comparison. Labels are somewhat small. The top float splits the first contribution across pages, interrupting the introduction. |
| **Figure 2, page 4** | The qualitative example makes validity failure concrete. Small lower annotations and the distance-colored rendering are difficult to interpret at normal size. Add a visible color scale and a close-up of the relevant detail. Preserve its development-example designation. |
| **Figure 3, page 6** | Readable, with consistent toolset colors. The diagonal model-time hatching competes with dotted toolset encoding. A simpler encoding would help. |
| **Figure 4, page 7** | Legible, but appears before Section 6 begins and interrupts the preceding study. Place it after the Study 3 design paragraph. |
| **Figure 5, page 16** | The large tool gains are visually clear. Rotated model labels are small. A horizontal layout would improve readability. Consider bringing its score panel into the main text if another redundant plot is reduced. |
| **Tables 1–3** | Generally clean booktabs formatting. Table 3’s timing block places model names inside the difference column; use explicit model/toolset columns. |
| **Table 4, page 9** | Important but compressed. Separate quality and operational outcomes, or move secondary operational columns to the appendix, while retaining all results. |
| **Tables 5 and 8** | Noticeably small text from resizing wide tables. Appendix space permits wrapping columns or splitting panels instead of shrinking everything. |
| **Caption alignment** | Captions align with the text block and remain associated with their objects. Several are excessively long, particularly Figure 2 and Table 1; move implementation provenance to the surrounding methods text or appendix. |
| **Float placement** | The largest defect is page 6: Figure 3 and Table 2 intervene before the harness paragraph from page 5 resumes. The reproducibility statement also begins at the bottom of page 9 and continues on page 10. |
| **Consistency** | Orange/code and green/CADFit are used consistently; uncertainty and averaging are generally explained well. I saw no obvious clipping, overlapping text, or broken mathematical glyphs. |

**8. Verdict: Ready for submission? No.**

The numerical core is promising, and the paper needs fewer defensive qualifications rather than more. Before submission, prioritize the released-CADFit control, clean confirmation of the infrastructure-sensitive measurements, and correction of the capability and complexity interpretations. The narrative and layout revisions are then straightforward, with **all unfavorable numbers retained**.

- :codex-followup[Revise the narrative]{prompt="Revise the abstract, introduction, and discussion using this review. Preserve every fact, number, negation, modality, and comparison direction in tone edits; identify substantive claim corrections separately."}
- :codex-followup[Specify the controls]{prompt="Write a minimal experimental protocol for the released-CADFit control and clean replay validation recommended in this review, with explicit estimands, fixed conditions, and reporting requirements."}
- :codex-followup[Repair the layout]{prompt="Fix the PDF float placement, compressed tables, and bibliography defects identified in this review while keeping the main text within nine pages and retaining every reported result."}