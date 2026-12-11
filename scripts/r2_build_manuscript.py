"""Build FINAL R2 submission DOCX files (clean, tracked, highlights, cover letter).

Addresses all 12 verbatim Reviewer 1 comments + Reviewer 2 ACCEPT acknowledgment,
applies CRST formatting (Times New Roman 12 pt body / 10 pt captions, clean black text,
proper red insertions and blue strikethrough deletions in tracked DOCX), verifies
accepted tracked text == clean text, and checks zero contamination / zero Markdown artifacts.
"""

from __future__ import annotations

import difflib
import json
import re
from pathlib import Path

import pandas as pd
from docx import Document
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

R1_DOCX = Path(
    "/home/ubuntu/attachments/978d969f-4c1a-48c6-9aa0-f244d220ce24/"
    "manuscript_R1_author_year_citations_ONLY.docx"
)
OUT_DIR = Path("private/r2_deliverables")
FIG_DIR = Path("figures/r2/png")
SUM_CSV = Path("revision_r2/R2_SPATIAL_VARIABILITY_SUMMARY.csv")
R2_DIR = Path("results/r2")
REF_CSV = Path("revision_r2/R2_REFERENCE_AUDIT.csv")


def _insert_para_before(ref_para, text: str, style: str = "Normal"):
    new_p = OxmlElement("w:p")
    ref_para._p.addprevious(new_p)
    p = ref_para._parent.paragraphs[0]
    for cand in ref_para._parent.paragraphs:
        if cand._p is new_p:
            p = cand
            break
    p.style = style
    if text:
        p.add_run(text)
    return p


def _insert_image_before(ref_para, img_path: Path, width_in: float = 6.2):
    p = _insert_para_before(ref_para, "", style="Normal")
    run = p.add_run()
    run.add_picture(str(img_path), width=Inches(width_in))
    return p


def _insert_table_before(
    doc,
    ref_para,
    headers: list[str],
    rows: list[list[str]],
    col_widths_in: list[float] | None = None,
):
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style = "Table Grid"
    tbl.autofit = False
    for j, h in enumerate(headers):
        cell = tbl.rows[0].cells[j]
        if col_widths_in:
            cell.width = Inches(col_widths_in[j])
        cell.text = h
        for run in cell.paragraphs[0].runs:
            run.bold = True
            run.font.name = "Times New Roman"
            run.font.size = Pt(8)
            run.font.color.rgb = RGBColor(0, 0, 0)
    for i, r in enumerate(rows, start=1):
        for j, val in enumerate(r):
            cell = tbl.rows[i].cells[j]
            if col_widths_in:
                cell.width = Inches(col_widths_in[j])
            cell.text = val
            for run in cell.paragraphs[0].runs:
                run.font.name = "Times New Roman"
                run.font.size = Pt(8)
                run.font.color.rgb = RGBColor(0, 0, 0)
    ref_para._p.addprevious(tbl._tbl)
    return tbl


def _replace_para_image(para, img_path: Path, width_in: float = 6.2) -> None:
    for child in list(para._p):
        if child.tag.endswith("}r"):
            para._p.remove(child)
    run = para.add_run()
    run.add_picture(str(img_path), width=Inches(width_in))


def _set_para_text(para, text: str) -> None:
    para.text = text


def _apply_crst_typography(doc: Document) -> None:
    """Enforce Times New Roman 12 pt body / 10 pt captions, clean black text."""
    for p in doc.paragraphs:
        txt = p.text.strip()
        is_caption = bool(re.match(r"^(Figure|Table)\s+\d+\.", txt))
        is_h1 = p.style.name == "Heading 1"
        is_h2 = p.style.name == "Heading 2"
        is_h3 = p.style.name == "Heading 3"
        for r in p.runs:
            # Skip pure drawing runs
            if not r.text:
                continue
            r.font.name = "Times New Roman"
            r.font.color.rgb = RGBColor(0, 0, 0)
            if is_caption:
                r.font.size = Pt(10)
            elif is_h1:
                r.font.size = Pt(13)
                r.bold = True
            elif is_h2:
                r.font.size = Pt(12)
                r.bold = True
            elif is_h3:
                r.font.size = Pt(10.5)
                r.bold = True
            else:
                r.font.size = Pt(12)
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    for r in p.runs:
                        if r.text:
                            r.font.name = "Times New Roman"
                            r.font.color.rgb = RGBColor(0, 0, 0)


def _format_verified_references() -> list[str]:
    df = pd.read_csv(REF_CSV).fillna("")
    entries: list[str] = []
    for _, r in df.iterrows():
        if r["status"] == "verified_crossref":
            authors = str(r["authors"]).strip()
            yr = str(r["year"]).split(".")[0].strip()
            title = str(r["title"]).strip().rstrip(".")
            journal = str(r["journal"]).strip()
            vol = str(r["volume"]).split(".")[0].strip()
            page = str(r["page"]).strip()
            doi = str(r["doi"]).strip()
            vp = f" {vol}, {page}" if (vol and page) else (f" {vol}" if vol else "")
            entry = f"{authors}, {yr}. {title}. {journal}{vp}. https://doi.org/{doi}."
            entries.append(entry)
        else:
            raw = str(r["raw_r1_entry"]).strip()
            if raw:
                entries.append(raw)
    entries.sort(key=lambda s: s.lower())
    return entries


def build_clean_manuscript() -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc = Document(str(R1_DOCX))
    summ = pd.read_csv(SUM_CSV)
    metric_audit = json.loads((R2_DIR / "metric_definition_audit.json").read_text())
    bb_sum = json.loads(
        (R2_DIR / "branch_b_sensitivity/branch_b_sensitivity_summary.json").read_text()
    )
    b1 = metric_audit["buffer_variants"]["buffer_1p0"]
    b0 = metric_audit["buffer_variants"]["buffer_0p0"]
    s5_row = summ[summ["scenario"] == "S5_combined_mid"].iloc[0]
    s5_hi = summ[summ["scenario"] == "S5_combined_high"].iloc[0]
    s8_row = summ[summ["scenario"] == "S8_spatial_plus_global"].iloc[0]
    bb_u = bb_sum["uniform_heldout"]
    bb_g = bb_sum["branch_b_graded_heldout"]

    # 1. Abstract (editorial target <= 250 words; not asserted as an official CRST rule)
    abs_text = (
        "In Japan's heavy-snowfall regions, roughly 90% of snow-related fatalities occur during "
        "snow removal, whereas shedding roofs pose eave-impact hazards. This numerical study "
        "tests whether passive spatial grading along a 1D 8 m roof strip (1 m width, 24 cells, "
        "slopes 2-45 degrees, three surface classes, <= 6 transitions, segments >= 1.0 m) "
        "creates intermediate retention-release options, and whether advantages persist under "
        "identical within-roof spatial variability. Using a reduced-order Coulomb-adhesion "
        "runout model with an event-based release metric (Sevent,max), 132 constructable "
        "uniform and 185 nondominated graded roofs were evaluated across three synthetic "
        "winters, 12 JMA station-winters and 4 m/12 m transfers. Under homogeneous forcing, "
        "47.0% of uniform roofs enter the intermediate load band (92.9-6,416.0 kg m-1) via "
        "large slides, but 0% reach the nondominated front with Sevent,max <= 91.9 kg m-1. "
        "Across 12 paired scenarios, 0/13,200 paired uniform entries in the primary combined "
        "scenario met strict joint control (Pint = 0.000). Fixed graded roofs retained strict "
        f"Pint up to {b1['best_graded_strict_joint']['p']:.3f}, pre-specified Pint,250 up to "
        f"{b1['best_graded_joint_250_prespecified']['p']:.3f} vs "
        f"{b1['best_uniform_joint_250_prespecified']['p']:.3f} uniform, and median release "
        f"{s5_row['g_des_lgap_min_s_med']:.1f} vs {s5_row['u_des_lgap_min_s_med']:.1f} kg m-1, "
        "though all 65 fixed nominal intermediate graded roofs exceeded 91.9 kg m-1 at Q95 and "
        "Q95 gains vanished under high variability. In a post-hoc bounded stochastic "
        "sensitivity under moderate variability (100 independent realizations), uniform roofs "
        f"stayed at {bb_u['pooled_strict_joint_count']}/{bb_u['pooled_entries']:,} while "
        f"{bb_g['n_with_q95_le_ceil_in_gap']} of {bb_g['n_with_med_in_gap']} intermediate-band "
        "constant-slope surface-graded designs achieved Q95 <= 91.9 kg m-1 (min "
        f"{bb_g['min_s_q95_in_gap']:.1f} kg m-1; Pint = "
        f"{int(round(bb_g['max_p_int_strict'] * 100))}/100). Given 1D geometry, exploratory "
        "fields and no full-scale validation, passive grading remains a conditional screening "
        "concept."
    )
    _set_para_text(doc.paragraphs[4], abs_text)

    # 2. Introduction: add spatial variability motivation cleanly & remove revision-history sentence
    intro_spatial = (
        "A central physical question is whether the absence of low-release intermediate "
        "retention-release options on spatially homogeneous uniform roofs reflects genuine "
        "sliding mechanics or an artefact of homogeneous material and snowfall assumptions. "
        "Real roofs experience naturally occurring spatial variability in snow accumulation, "
        "wind redistribution, interface friction and basal adhesion across metre-scale "
        "distances (Taylor, 1985; Schweizer et al., 2008; Gaume et al., 2014; Tominaga, 2018; "
        "Cao et al., 2024; Tominaga et al., 2025). If natural heterogeneity alone allows "
        "nominally uniform roofs to achieve reliable low-release intermediate states, or if "
        "the same heterogeneity destroys the performance of deliberately graded roofs, the "
        "case for engineered grading weakens substantially. This study tests that hypothesis "
        "directly by subjecting constructable uniform and graded roofs to identical paired "
        "within-roof spatial variability fields without presupposing that deliberate grading "
        "retains its advantage."
    )
    _insert_para_before(doc.paragraphs[14], intro_spatial, style="Normal")

    def find_para_idx(prefix: str) -> int:
        for i, p in enumerate(doc.paragraphs):
            if p.text.strip().startswith(prefix):
                return i
        raise KeyError(f"Paragraph not found: {prefix}")

    def find_para(prefix: str):
        return doc.paragraphs[find_para_idx(prefix)]

    # Clean internal revision-history sentences (Comment 3)
    p_intro_q = find_para("The question tested here was whether spatial grading")
    _set_para_text(
        p_intro_q,
        p_intro_q.text.split("Compared with the originally submitted analysis")[0].strip(),
    )

    p_u60 = find_para("For 60 of the 88 shedding uniform roofs")
    _set_para_text(
        p_u60,
        p_u60.text.replace(
            " The single uniform objective pair that dominated the submitted analysis "
            "was of the first kind.",
            "",
        ),
    )

    # 3. Figures 1, 2, 3 replacement & expanded captions (Comments 6 & 7)
    c1_i = find_para_idx("Figure 1.")
    cap1, img1_p = doc.paragraphs[c1_i], doc.paragraphs[c1_i - 1]
    _replace_para_image(img1_p, FIG_DIR / "figure_1_model_and_events.png", width_in=6.3)
    _set_para_text(
        cap1,
        "Figure 1. Model geometry, event metric and workflow. (a) Feasible multi-surface "
        "constructable graded roof profile (3x13d0;4x4d2;6x3d1;6x9d2;5x20d0) along the 8 m "
        "strip illustrating all three discrete surface classes (smooth metal, aged coated "
        "metal and rough retention) and segment boundaries (black dots). (b) Hourly eave "
        "outflow in the maritime warming winter showing discrete physical shedding events "
        "(shaded intervals defined by the 1-h separation criterion) and peak event mass "
        "Sevent,max. (c) End-to-end research workflow including paired within-roof spatial "
        "variability evaluation.",
    )

    c2_i = find_para_idx("Figure 2.")
    cap2, img2_p = doc.paragraphs[c2_i], doc.paragraphs[c2_i - 1]
    _replace_para_image(img2_p, FIG_DIR / "figure_2_synthetic_forcing.png", width_in=6.3)
    _set_para_text(
        cap2,
        "Figure 2. Weather forcing. Synthetic winters: (a) snowfall rate (kg m-2 h-1), "
        "(b) air temperature (°C) and (c) rainfall intensity (mm h-1). JMA station-winters "
        "(scenario forcing only): (d) daily mean temperature (°C), (e) daily precipitation "
        "(mm d-1) and (f) cumulative precipitation (mm).",
    )

    c3_i = find_para_idx("Figure 3.")
    cap3, img3_p = doc.paragraphs[c3_i], doc.paragraphs[c3_i - 1]
    _replace_para_image(img3_p, FIG_DIR / "figure_3_timestep_convergence.png", width_in=6.3)
    _set_para_text(
        cap3,
        "Figure 3. (a) Median ratio of release metrics (per-step Sstep,max, physical-event "
        "Sevent,max and fixed-window S1h,max) to the dt = 0.0625 h reference. (b) Fraction of "
        "design-winter pairs within the pre-specified convergence tolerance (dashed line: 0.95).",
    )

    # 4. Methods Sec. 2.1: Eq. 3 provenance + floor (C4) & Coulomb-adhesion scope (C5)
    p_eq3_txt = find_para("where μ0 is the surface-class value")
    _set_para_text(
        p_eq3_txt,
        "where μ0 is the surface-class value, α = 0.18, τa = 5 d, β = 0.22, Tc = -0.5 °C and "
        "w = 1.8 °C, with effective friction bounded below at 0.01 to preserve positive "
        "resistance. Equation (3) is a phenomenological parameterisation formulated in the "
        "present study to capture two well-documented empirical trends—snow-interface "
        "age-hardening under cold storage and lubrication near the melting point—motivated by "
        "roof-sliding observations (Taylor, 1985; Tomabechi et al., 1996; Ito et al., 1997) "
        "rather than derived from a single published empirical formula. A cell with mass m "
        "per unit area failed when the downslope weight exceeded the Coulomb-adhesion "
        "resistance:",
    )

    p_entrain = find_para("and it stops where the speed reaches zero")
    _set_para_text(
        p_entrain,
        "and it stops where the speed reaches zero or leaves at the eave. Resting snow in "
        "traversed downslope cells (mj > 0) is entrained inelastically via momentum-conserving "
        "collision (v2 scaled by [m_moving / (m_moving + mj)]^2). Cells that cannot hold any "
        "snow (sin θ > μs cos θ and c = 0) route incoming snowfall continuously to the eave or "
        "to the first retaining cell. This reduced-order Coulomb-adhesion and lumped-mass "
        "formulation captures discrete cell-wise partial failure and downslope entrainment "
        "while omitting tensile slab fracture, snow-block fragmentation and internal "
        "viscoplastic creep; it is therefore intended for comparative design screening rather "
        "than continuum fracture prediction (Section 4.2). Mass balance (input = eave release "
        "+ melt + residual) was checked in every run.",
    )

    p_model_note = find_para("The friction and adhesion values of the three surface classes")
    _set_para_text(
        p_model_note,
        p_model_note.text.replace(
            "Uneven snow distribution by wind, liquid-water retention in the snowpack and the "
            "structural response of the roof are not modelled; their consequences are discussed "
            "in Section 4.2.",
            "Within-roof spatial heterogeneity in snowfall accumulation, interface friction "
            "and adhesion is evaluated in Section 2.8; liquid-water retention in the snowpack, "
            "three-dimensional wind drift, slab fragmentation and structural roof response "
            "are not modelled and are discussed in Section 4.2.",
        ),
    )

    # Clean revision-history language in Section 2.2
    p_s22 = find_para("where mi are slab masses leaving the eave")
    _set_para_text(
        p_s22,
        p_s22.text.replace(
            "the submitted per-step metric", "a naive per-step outflow metric"
        ).replace("submitted", "per-step"),
    )

    # 5. Insert NEW Section 2.8 (Within-roof spatial variability) & replace old 2.8 -> 2.9
    idx28 = find_para_idx("2.8 Changes from the submitted analysis")
    p_old28_h = doc.paragraphs[idx28]
    p_old28_b = doc.paragraphs[idx28 + 1]

    _insert_para_before(
        p_old28_h, "2.8 Within-roof spatial variability analysis", style="Heading 2"
    )
    _insert_para_before(
        p_old28_h,
        "To test whether naturally occurring spatial heterogeneity alters the uniform "
        "retention-release gap or degrades deliberately graded designs, correlated "
        "one-dimensional spatial fields along physical roof coordinate x in [0, 8] m were "
        "applied identically to both uniform and graded roofs. Each spatial field was "
        "generated from a zero-mean unit-variance Gaussian process with exponential "
        "covariance Corr(Zi, Zj) = exp(-|xi - xj| / ell) evaluated at cell centres via "
        "Cholesky factorisation. Static and kinetic friction multipliers shared a single "
        "positive lognormal field (mean 1, coefficient of variation CV_mu) so that mu_k < "
        "mu_s and the nominal ratio mu_k / mu_s were preserved everywhere. Basal adhesion "
        "used an independent positive lognormal multiplier (CV_c) while keeping nominally "
        "zero adhesion (c = 0) strictly zero. Local snowfall was scaled by positive "
        "lognormal weights (CV_snow) normalized by cell area so total roof-wide snowfall "
        "mass remained strictly conserved in every realization. Spatial fields were held "
        "fixed within each simulated winter and paired via common random fields across all "
        "designs at identical physical coordinates.",
        style="Normal",
    )
    _insert_para_before(
        p_old28_h,
        "Because joint metre-scale covariance measurements of snowfall, friction and adhesion "
        "on full-scale roofs are not available in the literature, the spatial variability "
        "parameters were formulated as exploratory sensitivity scenarios motivated by "
        "published roof-drift and snowpack heterogeneity scales (Taylor, 1985; Schweizer "
        "et al., 2008; Gaume et al., 2014; Tominaga, 2018; Cao et al., 2024; Tominaga et al., "
        "2025). Twelve pre-specified scenarios (S0-S8) were evaluated across the complete "
        "catalog of 132 constructable uniform designs and 185 unique nondominated graded "
        "designs (317 designs total; 190,517 design-realization pairs; 571,551 winter "
        "simulations): homogeneous baseline (S0), single-factor snowfall (S1, CV_snow = "
        "0.20), friction (S2, CV_mu = 0.15), adhesion (S3, CV_c = 0.25), combined interface "
        "(S4), combined low/intermediate/high variability (S5_low, primary S5_combined_mid "
        "with N = 100 paired realizations and ell = 2.0 m, S5_high), short and long "
        "correlation lengths (S6_short ell = 0.5 m, S6_long ell = 6.0 m), positive "
        "friction-adhesion cross-correlation (S7, rho = +0.5), and combined within-roof "
        "spatial variability plus roof-wide parameter uncertainty (S8). "
        "Four distinct metric families were tracked across the three-winter worst-case "
        "outcomes of each design-realization: (a) Lmax-only intermediate band occupancy, "
        "defined operationally with a 1.0 kg m-1 interior boundary buffer as Lmax in "
        "(92.9, 6,416.0) kg m-1 with active shedding (total shed > 1.0 kg m-1; sensitivity "
        "with zero boundary buffer was also checked), (b) strict joint attainment Pint, "
        "requiring both Lmax-band occupancy and Sevent,max <= 91.9 kg m-1 (exact ceiling "
        "91.86 kg m-1), (c) relaxed joint attainment requiring both Lmax-band occupancy and "
        "Sevent,max <= 250 kg m-1 (Pint,250, pre-specified in the analysis plan) or "
        "Sevent,max <= 200 kg m-1 (Pint,200, supplemental stricter threshold), and "
        "(d) release-only probability of meeting the release cap without Lmax filtering "
        "(trivially 1.000 for full-retention roofs). Excluding three zero-shedding "
        "full-retention boundary ties "
        "gives 65 nominal shedding intermediate graded designs (26 unique objective pairs). "
        "Design-level medians, 95th percentiles (Q95) and per-design Wilson 95% confidence "
        "intervals (conditioned on the N independent realizations of each selected design, "
        "not catalog-wide simultaneous bounds) were computed. A prespecified numerical "
        "stability check re-evaluated 6 representative graded and uniform designs over 20 "
        "independent held-out paired realizations in two separate single-factor refinements "
        "(48 cells at dt = 1.0 h, and dt = 0.25 h at 24 cells) using exact continuous-field "
        "pairing. Finally, as a post-hoc bounded stochastic sensitivity scoped strictly to the "
        "primary moderate-variability scenario (S5_combined_mid; specification fixed prior to "
        "search in revision_r2/R2_BRANCH_B_SENSITIVITY_SPEC.yaml), equal-budget heuristic "
        "NSGA-II (24 population x 15 generations across geometry-only, surface-only and joint "
        "classes) minimized 95th-percentile (Q95, not a worst-case guarantee) Lmax and "
        "Sevent,max over 16 common random fields, and all discovered nondominated graded "
        "designs plus all 132 constructable uniform roofs were evaluated on 100 independent "
        "unseen paired realizations.",
        style="Normal",
    )

    _set_para_text(p_old28_h, "2.9 Reproducibility and code availability")
    _set_para_text(
        p_old28_b,
        "All model code, configuration files, pre-specified analysis plans, post-hoc "
        "sensitivity specifications, verification tests, figure-generation scripts, public "
        "raw-data snapshots and machine-readable result tables are maintained in the public "
        "repository https://github.com/bougtoir/functionally-graded-roof-snow-management "
        "(fixed Round 2 computation commit "
        "https://github.com/bougtoir/functionally-graded-roof-snow-management/tree/"
        "575debca912b07a956b815e5eef00aafb9741c76 on candidate branch "
        "devin/1796800107-crst-r2-revision, verified by clean-clone reproduction prior to "
        "author merge onto main; Section Declarations). The production spatial variability "
        "factorial uses an optional C-accelerated kernel verified against the pure-Python "
        "reference solver to < 1.82e-12 kg m-1 across uniform and graded designs under "
        "homogeneous and spatially heterogeneous inputs. All random seeds and outputs are "
        "fixed so every reported table and figure can be reproduced deterministically from the "
        "fixed commit.",
    )

    # Clean internal phrasing in 3.1 and qualify 3.2 uniform-front range/statement
    p_31 = find_para("For a smooth 40-degree uniform roof")
    _set_para_text(
        p_31,
        p_31.text.replace("the submitted per-step metric", "a naive per-step release metric"),
    )

    p_32 = find_para("The constructable uniform front had 26 unique objective pairs")
    _set_para_text(
        p_32,
        "The constructable uniform front had 26 unique objective pairs (Fig. 4). "
        "Smooth-metal roofs of 20-45 degrees traded Lmax from 33.0 to 91.9 kg m-1 against "
        "Sevent,max from 1,374 to 91.9 kg m-1; steep smooth roofs shed frequently, and closely "
        "spaced small releases merge into long events. The next nondominated uniform option "
        "was full retention (Lmax = 6,417 kg m-1, no release). On this homogeneous "
        "nondominated front, no constructable uniform roof lay between these regimes, although "
        "62 of the 132 feasible uniform designs (47.0%) entered the intermediate Lmax-only band "
        "(92.9-6,416.0 kg m-1) as dominated designs with large episodic releases exceeding "
        "91.9 kg m-1. The continuous uniform grid (6,300 designs spanning slopes 2-45 degrees, "
        "static friction 0.08-0.65 and adhesion 0-250 Pa) likewise had no nondominated design "
        "between 83.7 and 6,417 kg m-1 on its front.",
    )

    # Expand physical explanation in Section 3.4 (Comment 10)
    p_34 = doc.paragraphs[find_para_idx("3.4 Fine-resolution re-check") + 1]
    _set_para_text(
        p_34,
        p_34.text
        + " Physically, this low median sensitivity (0.03%) arises because exact threshold "
        "crossing removes discrete step-size triggering delay and physical-event grouping "
        "aggregates continuous sliding across adjacent steps, whereas the larger 95th-percentile "
        "shift (5.9%) occurs on threshold-sensitive profiles where small timing changes alter "
        "whether two consecutive slides merge into one event or remain separate.",
    )

    # Expand Section 3.8 Roof length (C9 & C10: transfer test + normalization/knee)
    p_38 = doc.paragraphs[find_para_idx("3.8 Roof length") + 1]
    _set_para_text(
        p_38,
        p_38.text + " Importantly, this 4 m and 12 m evaluation is a direct transfer check of the "
        "8 m optimized profiles rather than an independent re-optimization at those spans. "
        "It therefore demonstrates that the uniform gap scales geometrically with roof length "
        "and that transferred graded profiles retain intermediate behaviour, but it does not "
        "establish whether dedicated optimization at 4 m or 12 m would yield identical Pareto "
        "trade-offs or optimal segment ratios. Because Lmax and Sevent,max span different "
        "scales across roof lengths and design sets, selecting a single normalized 'knee' "
        "design is sensitive to the normalization bounds; accordingly, cross-front conclusions "
        "are based on scale-invariant gap coverage, hypervolume sensitivity across reference "
        "points and matched-objective comparisons rather than any single normalized knee point.",
    )

    # 6. Insert NEW Section 3.9 + Table 4 + Figure 9 before 4. Discussion (Comment 8 + Items 2-4)
    p_disc = find_para("4. Discussion")
    _insert_para_before(
        p_disc,
        "3.9 Within-roof spatial variability and uniform-gap persistence",
        style="Heading 2",
    )
    _insert_para_before(
        p_disc,
        "Across all 12 paired spatial scenarios (190,517 design-realization rows; 571,551 "
        "winter simulations; maximum mass-balance error 2.18e-11 kg m-1), the results "
        "sharply distinguish occupying the intermediate retained-load (Lmax-only) band from "
        "achieving joint low-release intermediate control (Table 4; Fig. 9). Even under "
        "spatially homogeneous conditions (S0), 62 of 132 feasible uniform designs (47.0%) "
        "already lie inside the Lmax-only band (92.9-6,416.0 kg m-1), but all 62 are "
        "dominated shedding designs with large episodic releases (Sevent,max > 91.9 kg m-1), "
        "leaving zero nondominated uniform pairs in the joint low-release gap. Under the "
        f"primary spatial variability scenario (S5_combined_mid, N = 100), a nearly identical "
        f"{b1['uniform_pooled_lgap']['fraction'] * 100:.1f}% "
        f"({b1['uniform_pooled_lgap']['numerator']:,} of "
        f"{b1['uniform_pooled_lgap']['denominator']:,}; "
        f"{b0['uniform_pooled_lgap']['fraction'] * 100:.1f}% with zero boundary buffer) of "
        "uniform design-realization entries fall in the Lmax-only band, yet "
        f"{b1['uniform_pooled_strict_joint']['numerator']} of "
        f"{b1['uniform_pooled_strict_joint']['denominator']:,} paired uniform "
        "design-realization entries (132 designs x 100 common-random-field realizations, "
        "which are paired across designs rather than 13,200 independent Bernoulli trials) "
        "satisfy the strict joint criterion Sevent,max <= 91.9 kg m-1 (maximum design-level "
        "Pint = 0.000 across every scenario S0-S8; per-design exact one-sided 95% Monte Carlo "
        "upper bound 0.030 conditioned on N = 100 independent realizations for a given "
        "design—zero observed successes indicates low probability rather than impossibility). "
        "Whenever uniform roofs enter the Lmax-only band under S5_combined_mid, sliding "
        "occurs as large episodic events: conditional realization-level Sevent,max has a "
        f"median of {s5_row['u_real_lgap_s_med']:.1f} kg m-1 and Q95 of "
        f"{s5_row['u_real_lgap_s_q95']:,.1f} kg m-1. Among the 62 uniform designs whose "
        "design-level median Lmax lies inside the gap, the lowest design-level median "
        f"Sevent,max is {s5_row['u_des_lgap_min_s_med']:.1f} kg m-1 (24x41d1; L_med = 98.4 kg "
        "m-1, Q95 = 991.6 kg m-1), the lowest design-level Q95 is "
        f"{s5_row['u_des_lgap_min_s_q95']:.1f} kg m-1 (24x32d1; L_med = 150.1 kg m-1, S_med "
        "= 230.6 kg m-1), the highest pre-specified relaxed joint attainment Pint,250 is "
        f"{b1['best_uniform_joint_250_prespecified']['p']:.3f} "
        f"({b1['best_uniform_joint_250_prespecified']['k']}/100; "
        f"{b1['best_uniform_joint_250_prespecified']['segments']}; Wilson 95% CI "
        f"{b1['best_uniform_joint_250_prespecified']['wilson_95_ci'][0]:.3f}-"
        f"{b1['best_uniform_joint_250_prespecified']['wilson_95_ci'][1]:.3f}), and the "
        "highest supplemental relaxed joint attainment Pint,200 is "
        f"{b1['best_uniform_joint_200_supplemental']['p']:.3f} "
        f"({b1['best_uniform_joint_200_supplemental']['k']}/100; "
        f"{b1['best_uniform_joint_200_supplemental']['segments']}; Wilson 95% CI "
        f"{b1['best_uniform_joint_200_supplemental']['wilson_95_ci'][0]:.3f}-"
        f"{b1['best_uniform_joint_200_supplemental']['wilson_95_ci'][1]:.3f}; "
        f"{b0['best_uniform_joint_200_supplemental']['p']:.3f} with zero boundary buffer) "
        "(Fig. 9a, c, d).",
        style="Normal",
    )
    _insert_para_before(
        p_disc,
        "Deliberately graded designs retain a substantial advantage in both joint "
        "intermediate reliability and median release containment under paired spatial "
        "variability, while showing pronounced upper-tail (Q95) sensitivity (Table 4; Fig. "
        "9b-d). Under S5_combined_mid, among the 58 graded designs with median Lmax inside "
        "the gap, the highest strict joint reliability and lowest median release are achieved "
        f"by {b1['best_graded_strict_joint']['segments']} "
        f"(Pint = {b1['best_graded_strict_joint']['p']:.3f}, "
        f"{b1['best_graded_strict_joint']['k']}/100, Wilson 95% CI "
        f"{b1['best_graded_strict_joint']['wilson_95_ci'][0]:.3f}-"
        f"{b1['best_graded_strict_joint']['wilson_95_ci'][1]:.3f}; "
        f"L_med = {b1['best_graded_strict_joint']['l_med']:,.1f} kg m-1, "
        f"S_med = {b1['best_graded_strict_joint']['s_med']:.1f} kg m-1, "
        f"Q95 = {b1['best_graded_strict_joint']['s_q95']:.1f} kg m-1), whereas the lowest "
        "design-level Q95 and highest relaxed joint reliability are achieved by a distinct "
        f"joint-graded design ({b1['best_graded_joint_250_prespecified']['segments']}; "
        f"Pint = 0.530, pre-specified Pint,250 = "
        f"{b1['best_graded_joint_250_prespecified']['p']:.3f} "
        f"[{b1['best_graded_joint_250_prespecified']['k']}/100, Wilson 95% CI "
        f"{b1['best_graded_joint_250_prespecified']['wilson_95_ci'][0]:.3f}-"
        f"{b1['best_graded_joint_250_prespecified']['wilson_95_ci'][1]:.3f}], supplemental "
        f"Pint,200 = {b1['best_graded_joint_200_supplemental']['p']:.3f} "
        f"[{b1['best_graded_joint_200_supplemental']['k']}/100, Wilson 95% CI "
        f"{b1['best_graded_joint_200_supplemental']['wilson_95_ci'][0]:.3f}-"
        f"{b1['best_graded_joint_200_supplemental']['wilson_95_ci'][1]:.3f}], "
        f"L_med = {b1['best_graded_joint_250_prespecified']['l_med']:,.1f} kg m-1, "
        f"S_med = {b1['best_graded_joint_250_prespecified']['s_med']:.1f} kg m-1, "
        f"Q95 = {b1['best_graded_joint_250_prespecified']['s_q95']:.1f} kg m-1). These "
        "per-design intervals quantify Monte Carlo uncertainty over the 100 exploratory "
        "realizations for each selected design rather than catalog-wide guarantees or "
        "empirical roof probabilities. Physically, these designs decouple an upslope "
        "high-resistance retention zone from a short smooth eave release zone, capping "
        "typical events to snow stored near the eave. Because catalog maxima are subject to "
        "selection bias, 6 representative designs (three graded, three uniform comparators) "
        "were re-tested on 20 independent held-out paired realizations in two separate "
        "single-factor refinement checks: dt = 0.25 h at 24 cells gave 100% strict and "
        "relaxed classification agreement (median relative dS <= 0.08%), and 48 cells at "
        "dt = 1.0 h gave 90-100% strict classification agreement with unchanged Pint for "
        "both top graded designs (0.65 and 0.60) versus 0.00 for all three uniform "
        "comparators, although point-wise realization differences of 5.6-12.3% (median) near "
        "discrete failure thresholds preclude claiming full point-wise spatial grid "
        "convergence. Nevertheless, 100% of the 65 nominal shedding intermediate graded "
        "designs exceed the strict 91.9 kg m-1 ceiling at the 95th percentile (Q95, which is "
        "neither a maximum nor a worst-case guarantee; median Q95 = "
        f"{s5_row['g_r1_int_med_s_q95']:.1f} kg m-1), and marginal geometry-only designs "
        "(e.g., 20x5d0;4x16d0) suffer large tail excursions (S_med = 49.5 kg m-1, Q95 = "
        "3,600.9 kg m-1) when local friction drops destabilize the upslope zone.",
        style="Normal",
    )
    _insert_para_before(
        p_disc,
        "Sensitivity across S1-S8 identifies the controlling factors (Table 4; Fig. 9b, d). "
        "Single-factor snowfall (S1), friction (S2) and adhesion (S3) variability preserve "
        "high graded Pint (0.900-1.000 vs 0.000 uniform), whereas combined interface "
        "variability (S4) lowers Pint to 0.680. Short spatial correlation length (S6_short, "
        "ell = 0.5 m) degrades graded Pint more strongly (0.380) than long correlation length "
        "(S6_long, ell = 6.0 m, 0.700) because metre-scale weak patches more readily trigger "
        "upslope release. Positive friction-adhesion correlation (S7, Pint = 0.580) closely "
        "resembles S5_mid, while combining within-roof heterogeneity with roof-wide "
        f"uncertainty (S8) lowers max Pint to {s8_row['g_des_max_p_int_strict']:.3f} "
        f"(uniform 0.000) while preserving median and Q95 containment advantages "
        f"({s8_row['g_des_lgap_min_s_med']:.1f} vs {s8_row['u_des_lgap_min_s_med']:.1f} kg "
        f"m-1 median; {s8_row['g_des_lgap_min_s_q95']:.1f} vs "
        f"{s8_row['u_des_lgap_min_s_q95']:.1f} kg m-1 Q95). Under severe combined variability "
        f"(S5_high), however, graded Q95 hypervolume gain collapses to "
        f"{s5_hi['hv_delta_q95']:+.4f} at reported precision and minimum graded Q95 "
        f"({s5_hi['g_des_lgap_min_s_q95']:.1f} kg m-1) slightly exceeds uniform Q95 "
        f"({s5_hi['u_des_lgap_min_s_q95']:.1f} kg m-1), defining an upper variability "
        "boundary beyond which upper-tail (Q95) release containment is lost.",
        style="Normal",
    )
    _insert_para_before(
        p_disc,
        "As a conservative post-hoc sensitivity test of whether the upper-tail Q95 fragility "
        "of the fixed deterministic catalog reflected zero-margin deterministic optimization "
        "rather than an inherent limit of spatial grading under moderate variability, the "
        "bounded stochastic NSGA-II re-optimization described in Section 2.8 (S5_combined_mid "
        "only; 16 search common random fields; evaluated on 100 independent unseen paired "
        "realizations alongside all 132 constructable uniform designs) was analyzed. On those "
        "100 held-out realizations, exhaustive uniform roofs remained at "
        f"{bb_u['pooled_strict_joint_count']} of {bb_u['pooled_entries']:,} paired "
        f"design-realization entries meeting strict joint attainment (max Pint = "
        f"{bb_u['max_p_int_strict']:.3f}; min design S_Q95 in gap = "
        f"{bb_u['min_s_q95_in_gap']:.1f} kg m-1 for {bb_u['min_s_q95_design']}). Among the "
        f"{bb_g['n_with_med_in_gap']} re-searched nondominated graded designs qualifying for "
        "the intermediate retained-load band by design-level median Lmax (selected from "
        f"{bb_g['n_nd_graded_evaluated']} unique nondominated candidates, not 35 independent "
        f"experiments), {bb_g['n_with_q95_le_ceil_in_gap']} achieved S_Q95 <= 91.9 kg m-1; "
        "all 3 are constant-slope (12-13 degrees) surface-only graded layouts, with the lowest "
        f"Q95 achieved by {bb_g['min_s_q95_design']} (S_Q95 = {bb_g['min_s_q95_in_gap']:.1f} "
        f"kg m-1, strict joint attainment in {int(round(bb_g['max_p_int_strict'] * 100))}/100 "
        f"realizations, Pint = {bb_g['max_p_int_strict']:.3f}; Q95 hypervolume gain "
        f"{bb_g['hv_delta_q95_vs_uniform']:+.4f}). This heuristic post-hoc sensitivity does not "
        "claim exhaustive coverage of the true stochastic Pareto front, cannot be extrapolated "
        "to high variability (S5_high), and represents a model outcome within one moderate "
        "exploratory scenario rather than a real-roof performance guarantee.",
        style="Normal",
    )

    _insert_para_before(
        p_disc,
        "Table 4. Paired within-roof spatial variability summary across scenarios S0-S8 "
        "(132 uniform and 185 unique nondominated graded designs; common random fields). "
        "Note: Pint is strict joint reliability (Lmax in (92.9, 6,416.0) kg m-1, total shed > "
        "1 kg m-1, and Sevent,max <= 91.9 kg m-1); Pint,250 is pre-specified relaxed joint "
        "reliability (same Lmax band and Sevent,max <= 250 kg m-1). Min S_med and min S_Q95 "
        "are reported over eligible designs with median Lmax in the gap and may correspond "
        "to different individual designs.",
        style="Heading 3",
    )
    t4_headers = [
        "Scenario",
        "N",
        "U frac L-gap",
        "U / G max Pint",
        "U / G max Pint,250",
        "U min S_med",
        "G min S_med",
        "U min S_Q95",
        "G min S_Q95",
        "HV delta (med / Q95)",
    ]
    t4_rows = []
    for _, r in summ.iterrows():
        t4_rows.append(
            [
                str(r["scenario"]),
                str(int(r["n_realizations"])),
                f"{r['u_real_frac_lgap']:.3f}",
                f"{r['u_des_max_p_int_strict']:.3f} / {r['g_des_max_p_int_strict']:.3f}",
                f"{r['u_des_max_p_int_250']:.3f} / {r['g_des_max_p_int_250']:.3f}",
                f"{r['u_des_lgap_min_s_med']:.1f}",
                f"{r['g_des_lgap_min_s_med']:.1f}",
                f"{r['u_des_lgap_min_s_q95']:.1f}",
                f"{r['g_des_lgap_min_s_q95']:.1f}",
                f"{r['hv_delta_med']:+.4f} / {r['hv_delta_q95']:+.4f}",
            ]
        )
    _insert_table_before(
        doc,
        p_disc,
        t4_headers,
        t4_rows,
        col_widths_in=[1.15, 0.30, 0.48, 0.72, 0.72, 0.54, 0.54, 0.54, 0.54, 0.97],
    )
    _insert_image_before(p_disc, FIG_DIR / "figure_9_spatial_variability.png", width_in=6.3)
    _insert_para_before(
        p_disc,
        "Figure 9. Paired within-roof spatial variability results. (a) Design-level median "
        "(Lmax, Sevent,max) under S5_combined_mid (N = 100) relative to the homogeneous "
        "uniform Lmax gap (shaded) and 91.9 kg m-1 release ceiling (dashed). (b) Maximum "
        "design-level strict joint intermediate reliability Pint (<= 91.9 kg m-1) and "
        "pre-specified relaxed joint reliability Pint,250 (Lmax in gap and Sevent,max <= 250 "
        "kg m-1) across all 12 scenarios S0-S8 (uniform strict Pint = 0.000 in all scenarios). "
        "(c) Empirical CDF of conditional realization-level Sevent,max whenever Lmax lies "
        "inside the intermediate gap under S5_combined_mid, with 91.9 (ceiling), 200 "
        "(supplemental) and 250 kg m-1 (pre-specified) markers. (d) Minimum design-level "
        "median and Q95 Sevent,max among eligible intermediate designs across variability "
        "intensity (S0, S5_low, S5_mid, S5_high, S8); distinct symbols may correspond to "
        "different individual designs.",
        style="Normal",
    )

    # 7. Discussion & Limitations (Comments 11 & 12 + clean metric wording & P097 qualifier)
    p_art = find_para("Whether the intermediate pairs are physical or artefacts")
    _set_para_text(
        p_art,
        "Within the reduced-order model, three findings indicate that the intermediate pairs "
        "reflect the model's threshold-and-runout mechanics rather than a single coarse-grid "
        "setting: they persisted across tested temporal refinement (down to 0.0625 h), spatial "
        "refinement (48 cells) and 4-12 m span transfer checks (Sections 3.4 and 3.8), and "
        "they arise from an identifiable mechanism in which an upslope retaining segment "
        "limits snow released downslope. Their small nominal releases, however, depend on "
        "segments operating close to failure thresholds and did not survive roof-wide or "
        "spatial uncertainty at the 95th percentile (Sections 3.6 and 3.9). These states are "
        "therefore model-derived, threshold-sensitive numerical solutions rather than "
        "experimentally validated roof behaviours.",
    )
    p_rev_metric = find_para("The revised metric changes the interpretation")
    _set_para_text(
        p_rev_metric,
        p_rev_metric.text.replace(
            "The revised metric changes", "The physical-event release metric changes"
        ),
    )

    p_impl = find_para("4.1 Implications for design practice")
    _insert_para_before(
        p_impl,
        "The paired spatial variability analysis resolves a central physical question "
        "concerning homogeneous roof-snow optimization: naturally occurring variability does "
        "not newly generate low-release intermediate control on uniform roofs. Although "
        "nearly half of feasible uniform designs enter the Lmax-only band under both "
        "homogeneous (47.0%) and heterogeneous (46.7%) conditions, they do so via large "
        "episodic slides (median Sevent,max = 437.5 kg m-1, Q95 = 2,646.4 kg m-1; Pint = "
        "0.000 across all 12 scenarios). Deliberate spatial grading retains a clear, "
        "mechanistically explainable advantage in median release containment and intermediate "
        "reliability—especially when surface and geometry grading combine an upslope "
        "high-resistance retention zone with a short smooth eave zone—even under identical "
        "natural heterogeneity. From a practical standpoint, why do these intermediate options "
        "matter despite modest overall hypervolume gains (+0.0047 to +0.0057)? Hypervolume is "
        "dominated by the two extreme endpoints (near-zero load full shedding and zero-release "
        "full retention), which uniform roofs already cover. In engineering practice, however, "
        "designers rarely face an unconstrained choice between those extremes: full retention "
        "imposes maximum structural snow load, whereas uncontrolled shedding creates severe "
        "eave-zone falling-snow hazards. Providing controllable, bounded-release intermediate "
        "options therefore expands the actionable design space in a region where uniform roofs "
        "offer none, while remaining a risk-reduction screening concept rather than a "
        "guarantee of small releases under severe heterogeneity (where strict Q95 compliance "
        "is lost for all nominal intermediate graded designs and Q95 advantages vanish in "
        "S5_high).",
        style="Normal",
    )

    p_lim_b = doc.paragraphs[find_para_idx("4.2 Limitations") + 1]
    _set_para_text(
        p_lim_b,
        p_lim_b.text
        + " Finally, the within-roof spatial variability distributions (Section 2.8) are "
        "exploratory sensitivity assumptions rather than empirically calibrated joint "
        "roof-scale covariance models; spatial fields are held stationary within each winter "
        "without storm-to-storm drift evolution, slab fragmentation or meltwater routing; "
        "point-wise release magnitudes under spatial heterogeneity exhibit discretization "
        "sensitivity near cell-failure thresholds (5.6-12.3% median relative difference "
        "between 24 and 48 cells); and no full-scale roof experiments have yet validated the "
        "predicted intermediate regimes.",
    )

    # 8. Conclusions (C12: existence vs feasibility/reliability + explicit conditions)
    p_conc_b = doc.paragraphs[find_para_idx("5. Conclusions") + 1]
    conc_clean = p_conc_b.text.replace(
        "With a timestep-independent event metric and constructability enforced inside the "
        "search, constructable uniform roofs in this model either shed nearly all snow or "
        "retained all of it.",
        "With an event-based physical release metric (defined without direct dependence on "
        "timestep width) and constructability enforced inside the search, the homogeneous "
        "nondominated front of constructable uniform roofs in this model split into "
        "high-release shedding roofs and full-retention roofs.",
    ).replace(
        "The timestep sensitivity of the submitted version arose mainly from the per-step "
        "release metric and largely disappeared with the event metric; the loss of "
        "intermediate trade-offs after post hoc mapping arose from applying constructability "
        "after a continuous search and did not occur when the rules were enforced during "
        "the search. ",
        "Using an event-based physical release metric avoids the step-width dependence of "
        "per-step release definitions, and enforcing constructability inside the optimisation "
        "search avoids the loss of intermediate trade-offs caused by post hoc discretisation. ",
    )
    _set_para_text(
        p_conc_b,
        conc_clean
        + " Crucially, demonstrating the existence of intermediate retention-release solutions "
        "in a reduced-order model must be distinguished from establishing their physical "
        "feasibility and practical reliability. When identical within-roof spatial variability "
        "in snowfall, friction and adhesion is applied to both uniform and graded roofs (12 "
        "paired scenarios, S0-S8), no uniform design-realization entry met the strict joint "
        "low-release intermediate criterion (0 of 13,200 paired entries in S5_combined_mid; max "
        "Pint = 0.000 across all scenarios; conditional median Sevent,max = 437.5 kg m-1). "
        "Deliberate spatial grading retains meaningful benefits specifically under three "
        "conditions: (i) spatial heterogeneity remains low to moderate (S1-S4, S5_low, "
        "S5_mid, S6-S8), (ii) the roof profile structurally decouples an upslope "
        "high-resistance retention zone from a short smooth eave zone (achieving strict joint "
        f"Pint up to {b1['best_graded_strict_joint']['p']:.3f}, pre-specified relaxed joint "
        f"Pint,250 up to {b1['best_graded_joint_250_prespecified']['p']:.3f} vs "
        f"{b1['best_uniform_joint_250_prespecified']['p']:.3f} uniform, supplemental Pint,200 "
        f"up to {b1['best_graded_joint_200_supplemental']['p']:.3f} vs "
        f"{b1['best_uniform_joint_200_supplemental']['p']:.3f} uniform, and median release "
        f"down to {s5_row['g_des_lgap_min_s_med']:.1f} vs {s5_row['u_des_lgap_min_s_med']:.1f} "
        "kg m-1 for uniform across distinct designs), and (iii) design targets accept median "
        "or relaxed-tail risk reduction rather than strict upper-tail (95th-percentile, Q95) "
        "containment for deterministically optimized designs—which is exceeded across all 65 "
        "nominal shedding intermediate graded designs under moderate-to-high spatial "
        "variability (although a post-hoc bounded stochastic Q95 sensitivity indicates that "
        "margin-buffered graded designs can partially recover Q95 containment under moderate "
        "variability on unseen realizations). Passive spatial grading is "
        "therefore a partially robust, conditional screening concept whose practical "
        "deployment requires experimental measurement of snow-roof interface properties and "
        "full-scale validation.",
    )

    # 9. Single-author Declarations (zero dispensing contamination)
    p_comp = find_para("Competing Interests:")
    _set_para_text(p_comp, "Competing Interests: The author declares no competing interests.")
    p_cpart = find_para("Consent to participate:")
    _set_para_text(
        p_cpart,
        "Consent to participate: Not applicable (numerical modelling study involving no human "
        "participants).",
    )
    p_cpub = find_para("Consent to publish:")
    _set_para_text(p_cpub, "Consent to publish: Not applicable.")
    p_data = find_para("Data and code availability:")
    _set_para_text(
        p_data,
        "Data and code availability: Model code, configuration files, frozen analysis plans, "
        "raw public-data snapshots, acquisition ledger with SHA-256 checksums, verification "
        "tests and machine-readable result tables are available in the public repository "
        "https://github.com/bougtoir/functionally-graded-roof-snow-management at fixed "
        "Round 2 computation commit "
        "https://github.com/bougtoir/functionally-graded-roof-snow-management/tree/"
        "575debca912b07a956b815e5eef00aafb9741c76 (candidate revision branch "
        "devin/1796800107-crst-r2-revision, pending merge onto main; no external archive DOI "
        "has been minted).",
    )

    # 10. References (35 Crossref-verified sorted entries)
    ref_idx = find_para_idx("References")
    for p in list(doc.paragraphs[ref_idx + 1 :]):
        p._p.getparent().remove(p._p)
    for entry in _format_verified_references():
        p = doc.add_paragraph(entry)
        p.style = "Normal"

    _apply_crst_typography(doc)
    clean_path = OUT_DIR / "manuscript_R2_clean_FINAL.docx"
    doc.save(str(clean_path))
    return clean_path


def _add_tracked_run(p_el, tag: str, text: str, author: str, date_iso: str, rev_id: int) -> None:
    if tag == "eq":
        r = parse_xml(
            f'<w:r {nsdecls("w")}><w:rPr>'
            f'<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/>'
            f'<w:color w:val="000000"/></w:rPr>'
            f'<w:t xml:space="preserve"></w:t></w:r>'
        )
        r.find(qn("w:t")).text = text
        p_el.append(r)
    elif tag == "ins":
        ins = parse_xml(
            f'<w:ins {nsdecls("w")} w:id="{rev_id}" w:author="{author}" w:date="{date_iso}">'
            f"<w:r><w:rPr>"
            f'<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/>'
            f'<w:color w:val="B00020"/></w:rPr>'
            f'<w:t xml:space="preserve"></w:t></w:r></w:ins>'
        )
        ins.find(f".//{qn('w:t')}").text = text
        p_el.append(ins)
    elif tag == "del":
        dl = parse_xml(
            f'<w:del {nsdecls("w")} w:id="{rev_id}" w:author="{author}" w:date="{date_iso}">'
            f"<w:r><w:rPr>"
            f'<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/>'
            f'<w:color w:val="0050A0"/><w:strike/></w:rPr>'
            f'<w:delText xml:space="preserve"></w:delText></w:r></w:del>'
        )
        dl.find(f".//{qn('w:delText')}").text = text
        p_el.append(dl)


def build_tracked_manuscript(clean_path: Path) -> Path:
    r1 = Document(str(R1_DOCX))
    r2 = Document(str(clean_path))
    r1_texts = [p.text for p in r1.paragraphs]
    r2_texts = [p.text for p in r2.paragraphs]

    sm = difflib.SequenceMatcher(None, r1_texts, r2_texts)
    out = Document(str(clean_path))
    author = "Tatsuki Onishi"
    date_iso = "2026-12-10T00:00:00Z"
    rev_id = 1

    def rewrite_para_diff(para, old_t: str, new_t: str) -> None:
        nonlocal rev_id
        if para._p.xpath(".//*[local-name()='drawing']"):
            return
        for child in list(para._p):
            if child.tag.endswith(("}r", "}ins", "}del")):
                para._p.remove(child)
        wsm = difflib.SequenceMatcher(None, old_t.split(" "), new_t.split(" "))
        for op, i1, i2, j1, j2 in wsm.get_opcodes():
            old_seg = " ".join(old_t.split(" ")[i1:i2])
            new_seg = " ".join(new_t.split(" ")[j1:j2])
            if op == "equal" and new_seg:
                _add_tracked_run(para._p, "eq", new_seg + " ", author, date_iso, rev_id)
            elif op == "insert" and new_seg:
                _add_tracked_run(para._p, "ins", new_seg + " ", author, date_iso, rev_id)
                rev_id += 1
            elif op == "delete" and old_seg:
                _add_tracked_run(para._p, "del", old_seg + " ", author, date_iso, rev_id)
                rev_id += 1
            elif op == "replace":
                if old_seg:
                    _add_tracked_run(para._p, "del", old_seg + " ", author, date_iso, rev_id)
                    rev_id += 1
                if new_seg:
                    _add_tracked_run(para._p, "ins", new_seg + " ", author, date_iso, rev_id)
                    rev_id += 1

    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        elif tag == "insert":
            for j in range(j1, j2):
                p = out.paragraphs[j]
                if p.text.strip():
                    rewrite_para_diff(p, "", p.text)
        elif tag == "replace":
            n_pair = min(i2 - i1, j2 - j1)
            for k in range(n_pair):
                rewrite_para_diff(out.paragraphs[j1 + k], r1_texts[i1 + k], r2_texts[j1 + k])
            for j in range(j1 + n_pair, j2):
                p = out.paragraphs[j]
                if p.text.strip():
                    rewrite_para_diff(p, "", p.text)

    tracked_path = OUT_DIR / "manuscript_R2_tracked_FINAL.docx"
    out.save(str(tracked_path))
    return tracked_path


def build_highlights() -> Path:
    doc = Document()
    h = doc.add_heading("Highlights", level=1)
    for r in h.runs:
        r.font.name = "Times New Roman"
        r.font.color.rgb = RGBColor(0, 0, 0)
    bullets = [
        "Paired within-roof spatial variability tested across 317 roofs and 12 scenarios.",
        "0/13,200 paired uniform entries met strict joint low-release control (Pint=0.00).",
        "Graded roofs reach joint Pint=0.59, Pint,250=0.97 vs 0.69 uniform, S_med=28.7.",
        "Fixed nominal graded roofs exceed 91.9 kg/m at Q95; 3 post-hoc surface roofs hold.",
        "Passive grading is a conditional screening concept needing roof-scale validation.",
    ]
    for b in bullets:
        assert len(b) <= 85, f"Highlight exceeds 85 chars ({len(b)}): {b}"
        p = doc.add_paragraph(b, style="List Bullet")
        for r in p.runs:
            r.font.name = "Times New Roman"
            r.font.size = Pt(12)
            r.font.color.rgb = RGBColor(0, 0, 0)
    out = OUT_DIR / "highlights_R2_FINAL.docx"
    doc.save(str(out))
    return out


def build_cover_letter() -> Path:
    bb_sum = json.loads(
        (R2_DIR / "branch_b_sensitivity/branch_b_sensitivity_summary.json").read_text()
    )
    bb_u = bb_sum["uniform_heldout"]
    bb_g = bb_sum["branch_b_graded_heldout"]
    doc = Document()
    paras = [
        "[Submission Date — December 2026]",
        "Editor-in-Chief\nCold Regions Science and Technology",
        "Subject: Revised Manuscript Submission (Round 2) — CRST-D-26-01129",
        "Dear Editor,",
        (
            "I am pleased to submit the second-round revision of my manuscript "
            '"Spatially graded roofs for passive snow management in heavy-snowfall regions: '
            "constructable intermediate retention-release trade-offs under a physical event "
            'metric" (Manuscript ID: CRST-D-26-01129) for consideration in Cold Regions '
            "Science and Technology."
        ),
        (
            "I thank Reviewer 2 for the constructive evaluation and Reviewer 1 for a detailed "
            "technical review that directly strengthened the physical scope of this work. "
            "Reviewer 1 raised the central physical question of whether the uniform "
            "retention-release gap reflects genuine sliding mechanics or homogeneous material "
            "assumptions, alongside 11 targeted points on scope, model provenance, figure "
            "clarity, roof-length transfer interpretation and practical significance."
        ),
        (
            "To test Reviewer 1's core hypothesis without presupposing a favourable outcome, "
            "I added a paired common-random-field within-roof spatial variability analysis "
            "across all 132 constructable uniform designs and 185 unique nondominated graded "
            "designs over 12 scenarios (S0-S8; 190,517 design-realization pairs; 571,551 winter "
            "simulations), together with two separate single-factor held-out stability checks "
            "(48 cells at dt = 1.0 h, and dt = 0.25 h at 24 cells). In the primary fixed-design "
            "comparison under moderate combined variability (S5_combined_mid), although nearly "
            "half of feasible uniform roofs occupy the intermediate retained-load band via "
            "large episodic slides, 0 of 13,200 paired uniform design-realization entries met "
            "the strict joint low-release intermediate criterion (Sevent,max <= 91.9 kg m-1; "
            "Pint = 0.000 across all 12 scenarios). Fixed graded designs retain a substantial "
            "advantage in joint intermediate reliability (strict Pint up to 0.590; "
            "pre-specified relaxed joint Pint,250 up to 0.970 vs 0.690 uniform; supplemental "
            "Pint,200 up to 0.940 vs 0.480 uniform) and median release containment (down to "
            "28.7 vs 185.0 kg m-1 for uniform across distinct designs), while all 65 fixed "
            "nominal shedding intermediate graded designs exceed 91.9 kg m-1 at the 95th "
            "percentile (Q95) and Q95 gains vanish under high variability. In a post-hoc "
            "bounded stochastic sensitivity limited to moderate variability (100 independent "
            "realizations), uniform roofs remained at "
            f"{bb_u['pooled_strict_joint_count']}/{bb_u['pooled_entries']:,} strict joint "
            f"attainment, whereas {bb_g['n_with_q95_le_ceil_in_gap']} of "
            f"{bb_g['n_with_med_in_gap']} intermediate-band re-searched constant-slope "
            "surface-graded designs achieved Q95 <= 91.9 kg m-1 (minimum "
            f"{bb_g['min_s_q95_in_gap']:.1f} kg m-1; strict Pint = "
            f"{int(round(bb_g['max_p_int_strict'] * 100))}/100), a single-scenario model "
            "result that is not extrapolated to high variability or real-roof guarantees. "
            "The manuscript has been revised throughout to reflect this conditional "
            "interpretation, remove internal revision-history prose, clarify Eq. (3) "
            "provenance, revise Figures 1-3 and add Table 4 and Figure 9."
        ),
        (
            "I confirm that this manuscript is original, has not been published elsewhere, "
            "is not under consideration by another journal, and that I have no competing "
            "interests to declare. All public model code, frozen protocols, public raw-data "
            "snapshots and machine-readable outputs are archived at the fixed commit cited "
            "in the manuscript for deterministic reproduction."
        ),
        "Thank you for your time and consideration of this revised manuscript.",
        "Sincerely,\nTatsuki Onishi",
    ]
    for text in paras:
        p = doc.add_paragraph(text)
        for r in p.runs:
            r.font.name = "Times New Roman"
            r.font.size = Pt(12)
            r.font.color.rgb = RGBColor(0, 0, 0)
    out = OUT_DIR / "cover_letter_CRST_R2_FINAL.docx"
    doc.save(str(out))
    return out


def main() -> None:
    clean = build_clean_manuscript()
    tracked = build_tracked_manuscript(clean)
    hl = build_highlights()
    cl = build_cover_letter()

    # Programmatic QC: verify clean text == accepted tracked text + zero contamination
    cdoc = Document(str(clean))
    tdoc = Document(str(tracked))
    pat = re.compile(r"\b(submitted|dispensing|authors declare|legacy|R1)\b", re.I)
    hits = [i for i, p in enumerate(cdoc.paragraphs) if pat.search(p.text)]
    md_hits = [
        i
        for i, p in enumerate(cdoc.paragraphs)
        if ("**" in p.text or "`" in p.text or "##" in p.text)
    ]
    ins_n = len(tdoc.element.xpath(".//*[local-name()='ins']"))
    del_n = len(tdoc.element.xpath(".//*[local-name()='del']"))

    # Verify accepted text of tracked == clean text (normalized whitespace)
    def accepted_text(p_el) -> str:
        parts = []
        for node in p_el.iter():
            tag = node.tag.split("}")[-1]
            if tag == "t":
                # exclude anything inside w:del
                anc = [a.tag.split("}")[-1] for a in node.iterancestors()]
                if "del" not in anc and node.text:
                    parts.append(node.text)
        return re.sub(r"\s+", " ", "".join(parts)).strip()

    mismatches = 0
    for cp, tp in zip(cdoc.paragraphs, tdoc.paragraphs, strict=True):
        c_norm = accepted_text(cp._p)
        t_norm = accepted_text(tp._p)
        if c_norm != t_norm:
            mismatches += 1

    print("Built FINAL DOCX deliverables:")
    for p in (clean, tracked, hl, cl):
        print(f"  {p} ({p.stat().st_size:,} bytes)")
    print(
        f"QC: paras={len(cdoc.paragraphs)}, tables={len(cdoc.tables)}, "
        f"images={len(cdoc.inline_shapes)}, contamination_hits={len(hits)}, "
        f"markdown_hits={len(md_hits)}, ins={ins_n}, del={del_n}, "
        f"tracked_accepted_mismatches={mismatches}"
    )
    assert len(hits) == 0, f"Contamination hits at paragraphs {hits}"
    assert len(md_hits) == 0, f"Markdown artifacts at paragraphs {md_hits}"
    assert mismatches == 0, f"Tracked accepted != clean on {mismatches} paragraphs"


if __name__ == "__main__":
    main()
