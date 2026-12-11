# Functionally graded roofs for passive snow management

This repository is a reproducible computational proof-of-concept study of
whether spatial variation in roof geometry and snow-surface interaction changes
the trade-off between maximum retained roof snow mass and maximum single-event
snow shedding compared with optimized spatially uniform roofs.

The target journal is *Cold Regions Science and Technology*. The analysis does
not assume that graded roofs are superior. Snow-retention, conventional
shedding, uniform intermediate, and heterogeneous designs are evaluated under
identical modeled weather conditions.

## Reproduce

The supported environment is Python 3.11.

```bash
conda env create -f environment.yml
conda activate graded-roof-snow
make all
```

For an existing environment:

```bash
python -m pip install -r requirements.txt
make test
make all
```

### Round 2 spatial variability reproduction (fixed commit `575debca`)

The Round 2 spatial variability analysis, C2 provenance audit, post-hoc Branch B
sensitivity outputs, and Figures 1–9 are pinned to fixed computational commit
`575debca912b07a956b815e5eef00aafb9741c76` (merged into `main` via PR #3).
Parquet snapshots (`results/r2/R2_SPATIAL_VARIABILITY_RAW_RESULTS.parquet` and
`results/r2/branch_b_sensitivity/branch_b_heldout_raw.parquet`) require
`pyarrow==19.0.1` alongside the pinned `requirements.txt` dependencies under
Python 3.11 (verified with Python 3.11.18, `numpy==2.1.3`, `pandas==2.2.3`,
`pyarrow==19.0.1`). If checking out `575debca912b07a956b815e5eef00aafb9741c76`
directly, install `pyarrow==19.0.1` in addition to `requirements.txt`.

Zero-recomputation reproduction of tests, summary tables, C2 provenance audit,
and Figures 1–9 from the committed frozen Parquet snapshots (without rerunning
NSGA-II or full Monte Carlo simulations):

```bash
python3.11 -m venv .venv && .venv/bin/pip install -r requirements.txt
PYTHONPATH=src .venv/bin/python -m pytest -q
PYTHONPATH=src .venv/bin/python scripts/r2_analyze_spatial.py
PYTHONPATH=src .venv/bin/python scripts/r2_c2_provenance_audit.py
PYTHONPATH=src .venv/bin/python scripts/r2_figures.py
```

Full from-scratch simulation reruns (`scripts/r2_run_spatial_variability.py`,
`scripts/r2_branch_b_sensitivity.py`) are separate and not required to reproduce
the summary tables and figures from the committed Parquet snapshots.

The Makefile exposes the repository's `src/` tree through `PYTHONPATH`, so an
editable package install is not required for these targets.

`make all` is the exact canonical reproduction command. It regenerates the
0.5-h production analysis, final-revision comparisons, targeted 0.25-h
numerical sensitivity, figures, tables, manuscript, audits, and CRST submission
package. It fails if a critical validation gate fails.

Production optimization evaluates 6,300 uniform designs and three independent
NSGA-II seeds for each heterogeneous mode at 0.5 h. Heterogeneous runs checkpoint
under `checkpoints/dt_0p5h/`, validate configuration/source/weather hashes and
checksums, and resume after interruption.

## Main targets

```text
make data
make baseline
make convergence
make uniform
make optimize
make jma
make sensitivity
make robustness
make figures
make tables
make manuscript
make validate
make all
```

The production configuration is `config/production.yaml`. The locked primary
outcomes are maximum roof snow mass over time (`L_max`) and maximum
single-timestep shed mass (`S_max`). The Snow Shedding Concentration Index
(`SSCI`) is secondary and study-specific.

Submission-ready aliases are written under `manuscript/`, separate PNG, TIFF,
SVG, PDF, and EPS figures under `figures/`, machine-readable tables under
`tables/generated/`, and the curated archive at
`submission/CRST_submission_package_FINAL.zip`. Author affiliation, declarations,
CRediT roles, originality, and approval remain explicit placeholders for local
completion before submission.

## Data and provenance

Original public-data responses used as analysis inputs or authoritative
evidence are stored under `data/raw/` and are never overwritten.
`data/metadata/acquisition_ledger.csv` records source URLs, identifiers,
retrieval times, request parameters, file sizes, checksums, and reuse terms.
Historical child-worker scratch captures that could not be recovered remain
explicitly marked and are not treated as analysis inputs or archived evidence.
Third-party institutional documents kept locally but excluded from repository
redistribution remain recoverable from the source URLs recorded with their
sizes, checksums, and usage terms in the ledger.
Derived UTF-8 and analysis-ready files are stored separately.

Japanese weather observations are scenario inputs, not physical validation of
roof load or safety. JMA ground snowfall and snow-depth observations are not
treated as direct measurements of roof snow mass.

The retained JMA snapshot uses monthly daily tables from the official
Historical Weather Data Search for Kutchan, Aomori, Shinjo, and Takada over
three winters. Original HTML, request parameters, response headers, and
checksums are preserved. Daily aggregation limits event-timing interpretation;
the primary optimization therefore remains based on the frozen synthetic
0.5-h scenarios. The deviation from the initially planned JMA bulk-hourly
route is documented in `analysis_deviations.md`.

To create a new immutable JMA snapshot without overwriting the retained one:

```bash
python scripts/acquire_jma_daily.py --snapshot-id YYYYMMDDTHHMMSSZ
python scripts/build_acquisition_ledger.py
```

## Scope

The model is intentionally parsimonious. It supports force-balance initiation,
kinetic-friction transport, adhesion, simple snow aging, melting, and optional
rain-on-snow effects. It does not establish structural code compliance,
pedestrian safety, injury reduction, or universal real-world superiority.

## License and citation

Code is released under the MIT License. Third-party data retain their original
terms. See `CITATION.cff` and the acquisition ledger for attribution.
