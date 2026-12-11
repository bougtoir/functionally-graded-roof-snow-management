# R2 Final QC Matrix (Targeted Corrections Synchronized)

| Gate | Criterion | Result | Evidence |
|---|---|---|---|
| G1 | Verbatim Reviewer 1 (General + 12 comments) & Reviewer 2 ACCEPT covered | **PASS** | `R2_REVIEWER_RESPONSE_MATRIX.xlsx`, `response_to_reviewers_R2.docx` |
| G2 | Verified design ranges (`2–45°`, 3 classes, `<=6` transitions / `<=7` segments `>=1.0 m`) & compact Abstract (`249` words) | **PASS** | `config/production.yaml`, `src/graded_roof/optimization_v2.py`, `manuscript_R2_clean_FINAL.docx` |
| G3 | Independent raw recomputation of all 4 metric families (`L_max`-only, strict joint, pre-specified `P_int,250`, supplemental `P_int,200`, release-only marginal) + zero-buffer sensitivity + invalid pooled `0.00023` removed | **PASS** | `results/r2/metric_definition_audit.json`, `R2_NUMERICAL_CONSISTENCY_AUDIT.md`, `analysis_deviations.md` (#20–#21) |
| G4 | C2 provenance audit (`INDETERMINATE_FROM_PRE_RESULT_RECORDS`), dual 25/26 vs 88 gate evaluation, C3 direct unobserved / eave proxy disclosure, and conservative post-hoc bounded Branch B sensitivity on 100 unseen CRFs | **PASS** | `revision_r2/C2_PROVENANCE_AND_DECISION.md`, `results/r2/C2_REFERENCE_SET_COMPARISON.csv`, `results/r2/branch_gate_and_outcome.json`, `revision_r2/R2_BRANCH_B_SENSITIVITY_REPORT.md` |
| G5 | Numerical Exception Gate (`N=20` held-out paired; two separate single-factor checks: `48c @ dt=1.0h` and `dt=0.25h @ 24c`) | **PASS (WITH RESIDUAL POINT-WISE SENSITIVITY NOTED)** | `revision_r2/R2_NUMERICAL_EXCEPTION_AUDIT.md` |
| G6 | Zero contamination (`dispensing`, `authors declare`, `submitted`, `R1`, `legacy`, `0.00023`, `0-20°`, `shingle`, un-qualified `P(<=200)`) & zero Markdown artifacts | **PASS** | Automated scan: `0` hits in `manuscript_R2_clean_FINAL.docx`, `highlights_R2_FINAL.docx`, `cover_letter_CRST_R2_FINAL.docx` |
| G7 | Formatting QC (Times New Roman 12 pt body / 10 pt captions, black text, 6 native OMML Eqs, 4 tables incl. `P_int,250`, 9 figures incl. updated Fig. 9, 35 Crossref-verified refs) | **PASS** | Rendered 28-page PDF visually inspected (`page-01.png`, `page-19.png`, `page-20.png`, `page-23.png`) |
| G8 | Tracked DOCX baseline & local diff workflow | **PASS (AUTHOR CONFIRMED PREVIOUS R1; LOCAL DIFF)** | Author confirmed previous R1 DOCX (`manuscript_R1_author_year_citations_ONLY.docx`, `SHA-256: 6262bd7917dac79bfc8eb04afca8450453de7c42e31eabe618f5ad9a94767441`) and will create tracked diff locally; optional reference tracked DOCX (`196` `<w:ins>`, `163` `<w:del>`, `0` accepted-text mismatches) stored under `02_internal_audit/reference_tracked/` |
| G9 | Unit tests (incl. 11 new metric & gate tests), spatial tests, C-kernel equivalence, Ruff lint | **PASS** | `pytest`: `61 passed`; `ruff check`: `All checks passed!` |
| G10 | Final submission ZIP (`CRST_R2_SUBMISSION_READY.zip`, preserving all 4 prior ZIPs untouched), CRC, manifest, per-file SHA-256, zero R2 confidential files in public Git | **PASS** | `private/r2_deliverables/CRST_R2_SUBMISSION_READY.zip` (`private/` gitignored) |

**Separated Final Status (`READY FOR AUTHOR SUBMISSION`)**:
- **Scientific open points (C2 provenance & Branch B sensitivity)**: **PASS**
- **Public reproducibility (fresh clean-clone verified at `2f9c932` / fixed commit `575debc`)**: **PASS (CANDIDATE BRANCH; NOT YET MERGED TO `main`)**
- **Tracked-change DOCX baseline**: **CONFIRMED BY AUTHOR (LOCAL DIFF WORKFLOW)**
- **Author declarations & cover-letter date**: **AUTHOR FINAL CHECK**
