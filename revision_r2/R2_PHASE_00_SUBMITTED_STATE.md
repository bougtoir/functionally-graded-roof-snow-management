# R2 Phase 00: Submitted State, Input Hashes, and Baseline Verification

## 1. Repository & Candidate Commit State
- **Repository**: `bougtoir/functionally-graded-roof-snow-management` (public mirror; no journal name in repo address)
- **R1 Base Branch / Commit**: `devin/1794200841-crst-major-revision` (`9f6bb5a`)
- **R2 Candidate Branch**: `devin/1796800107-crst-r2-revision` (branched from `9f6bb5a`; `main` untouched)
- **Existing Pre-R2 Archive**: `private/r2_deliverables/CRST_R2_SUBMISSION_LATEST.zip` (`60` files, `45.87 MB`, CRC verified)

## 2. Authoritative Input Hashes (SHA-256)

| File | Size (bytes) | SHA-256 | Provenance / Verification Status |
|---|---:|---|---|
| `reviewers20comments20new.docx` | `19,892` | `0e9f45e8667212c6...` | **VERIFIED** verbatim Reviewer 1 report (2026-12-04) supplied by author |
| `manuscript_R1_author_year_citations_ONLY.docx` | `7,665,376` | `6262bd7917dac79b...` | **UNCONFIRMED BASELINE** — prior-session R1 DOCX; exact match to Editorial Manager submitted R1 file not yet confirmed by author |
| `revision_r2/R2_SPATIAL_VARIABILITY_FREEZE.yaml` | `6,097` | `4ecd236dc06de9e5...` | Frozen R2 spatial protocol & Outcome A–D / Branch B rules |
| `results/r2/R2_SPATIAL_VARIABILITY_RAW_RESULTS.parquet` | `15,788,639` | `c7199e02a93f6151...` | Production R2 raw factorial (`190,517` rows, `571,551` winters) |
| `results/r1/pareto/uniform_gap_coverage.csv` | `2,482` | `70e2cd34fd153bea...` | Frozen R1 uniform gap bounds `(91.860041, 6416.968010) kg m-1` |
| `results/r1/optimization/uniform_constructable_evaluated.csv` | `37,887` | `d43fc0e88d884a45...` | Frozen R1 constructable uniform catalog (`132` designs) |

## 3. Baseline Discrepancy Detected (R1 Section Numbering)
Cross-checking `reviewers20comments20new.docx` against `manuscript_R1_author_year_citations_ONLY.docx` reveals:
- Reviewer 1 cites **Section 3.5** for alternative roof lengths (`4 m` and `12 m`), whereas in `manuscript_R1_author_year_citations_ONLY.docx` Roof length is **Section 3.8** (and Event-definition sensitivity is Section 3.5).
- Reviewer 1 quotes `"The normalization dependence precludes a cross-front percentage headline."` and mentions a `"joint-knee solution"` in **Section 3.8**, neither of which appears in `manuscript_R1_author_year_citations_ONLY.docx`.
- **Action**:
  1. Never silently substitute a generated draft as the confirmed Editorial Manager R1 file.
  2. Mark `manuscript_R2_tracked_FINAL.docx` baseline comparison as **PENDING AUTHOR CONFIRMATION OF EXACT SUBMITTED R1 DOCX** (diffed cleanly against `manuscript_R1_author_year_citations_ONLY.docx` in the interim).
  3. Address Reviewer 1's Section 3.5 and Section 3.8 comments respectfully and substantively without restoring obsolete knee-point/normalization-headline phrasing.
- **Reviewer 2**: Recommended **ACCEPT** as confirmed by the author (verbatim text not in `reviewers20comments20new.docx`; acknowledged separately without inventing exact wording and never used to dismiss Reviewer 1).
