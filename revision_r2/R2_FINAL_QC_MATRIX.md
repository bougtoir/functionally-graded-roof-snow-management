# R2 Final QC Matrix

| Gate | Criterion | Result | Evidence |
|---|---|---|---|
| G1 | Verbatim Reviewer 1 (General + 12 comments) & Reviewer 2 ACCEPT covered | **PASS** | `R2_REVIEWER_RESPONSE_MATRIX.xlsx`, `response_to_reviewers_R2.docx` |
| G2 | Independent raw recomputation & denominator reconciliation (`132+185=317`, `68->65`, `26` pairs, `211` ND) | **PASS** | `R2_NUMERICAL_CONSISTENCY_AUDIT.md`, `results/r2/R2_SPATIAL_VARIABILITY_RAW_RESULTS.parquet` |
| G3 | Outcome B & frozen Branch B gate (`C1=F, C2=F, C3=T -> NOT TRIGGERED`) | **PASS** | `results/r2/branch_gate_and_outcome.json` |
| G4 | Numerical Exception Gate (`N=20` held-out paired `48c` & `0.25h`) | **PASS (WITH RESIDUAL POINT-WISE SENSITIVITY NOTED)** | `revision_r2/R2_NUMERICAL_EXCEPTION_AUDIT.md` |
| G5 | Zero contamination (`dispensing`, `authors declare`, `submitted`, `R1`, `legacy`) & zero Markdown artifacts | **PASS** | Automated scan: `0` hits in `manuscript_R2_clean_FINAL.docx` |
| G6 | Formatting QC (Times New Roman 12 pt body / 10 pt captions, black text, 6 native OMML Eqs, 4 tables, 9 figures, 35 Crossref-verified refs) | **PASS** | Rendered 28-page PDF visually inspected (`clean_p-01.png`, `clean_mid-18.png`, `clean_mid-19.png`) |
| G7 | Tracked DOCX red insertions / blue strikethrough deletions & accepted text == clean text | **PASS (BASELINE PENDING AUTHOR CONFIRMATION)** | `158` `<w:ins>`, `137` `<w:del>`, `0` accepted-text mismatches; diffed vs `manuscript_R1_author_year_citations_ONLY.docx` |
| G8 | Unit tests, spatial tests, C-kernel equivalence, Ruff lint | **PASS** | `pytest`: `50 passed`; `ruff check`: `All checks passed!` |
| G9 | Clean-clone candidate commit reproducibility & unchanged R1 hashes | **PASS (CANDIDATE COMMIT); PENDING MERGE ON PUBLIC MAIN** | Verified in `/tmp/r2_clean_clone`; post-merge command provided |
| G10 | Final submission ZIP (`01_submission/` + `02_internal_audit/`), CRC, manifest, SHA-256, zero confidential files in public Git | **PASS** | `private/r2_deliverables/CRST_R2_SUBMISSION_FINAL.zip` (`private/` gitignored) |

**Overall Verdict**: **CONDITIONAL READY** (pending author confirmation of exact Editorial Manager submitted R1 DOCX baseline, declarations review, and PR merge to `main`).
