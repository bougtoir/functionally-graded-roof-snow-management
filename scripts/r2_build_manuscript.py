"""Build R2 manuscript DOCX (clean + tracked), Highlights DOCX, and Cover Letter DOCX.

Reads the R1 baseline DOCX and canonical R2 results
(`revision_r2/R2_SPATIAL_VARIABILITY_SUMMARY.csv`, `revision_r2/R2_REFERENCE_AUDIT.csv`,
`figures/r2/png/*.png`) and writes deliverables to `private/r2_deliverables/`
(gitignored because this repository is public).
"""

from __future__ import annotations

import difflib
from pathlib import Path

import pandas as pd
from docx import Document
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt

R1_DOCX = Path(
    "/home/ubuntu/attachments/978d969f-4c1a-48c6-9aa0-f244d220ce24/"
    "manuscript_R1_author_year_citations_ONLY.docx"
)
OUT_DIR = Path("private/r2_deliverables")
FIG_DIR = Path("figures/r2/png")
SUM_CSV = Path("revision_r2/R2_SPATIAL_VARIABILITY_SUMMARY.csv")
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


def _insert_table_before(doc, ref_para, headers: list[str], rows: list[list[str]]):
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style = "Table Grid"
    for j, h in enumerate(headers):
        cell = tbl.rows[0].cells[j]
        cell.text = h
        for run in cell.paragraphs[0].runs:
            run.bold = True
            run.font.size = Pt(8)
    for i, r in enumerate(rows, start=1):
        for j, val in enumerate(r):
            cell = tbl.rows[i].cells[j]
            cell.text = val
            for run in cell.paragraphs[0].runs:
                run.font.size = Pt(8)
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
            # Clean formatting in CRST author-year style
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

    # 1. Abstract (para 4)
    abs_text = (
        "In Japan's heavy-snowfall areas, about 90% of snow-related deaths occur during snow "
        "removal, while roofs that shed snow create falling-snow hazards below the eave. This "
        "study tests whether passive spatial grading of roof slope and surface properties along "
        "an 8 m strip can produce constructable intermediate retention-release options between "
        "full retention and full shedding, and whether any such advantage persists when nominally "
        "uniform and graded roofs are equally exposed to natural within-roof spatial variability. "
        "Using a reduced-order roof-snow model with exact threshold crossing, work-energy runout "
        "and a timestep-independent physical-event release metric (Sevent,max), constructable "
        "uniform roofs (132 designs) and multi-segment graded roofs (NSGA-II across geometry-only, "
        "surface-only and joint modes, 5 seeds each) were evaluated over three synthetic winters "
        "and supplementary JMA station-winters. Under spatially homogeneous conditions, uniform "
        "roofs exhibit a wide intermediate gap (Lmax between 91.9 and 6,417.0 kg m-1 with "
        "Sevent,max <= 91.9 kg m-1), whereas graded roofs populate this gap with 26 nondominated "
        "intermediate pairs. To test whether natural heterogeneity closes this gap, all 132 "
        "uniform and 185 unique nondominated graded designs were re-evaluated under 12 paired "
        "common-random-field scenarios (S0-S8; 190,517 design-realization pairs; 571,551 winter "
        "simulations) spanning snowfall redistribution, friction, adhesion, correlation length "
        "(0.5-6.0 m), friction-adhesion cross-correlation and roof-wide uncertainty. Under the "
        "primary combined spatial variability scenario (S5_combined_mid, N = 100), 46.7% of "
        "uniform realizations enter the intermediate Lmax band, but 0% satisfy the low-release "
        "criterion (Sevent,max <= 91.9 kg m-1; realization median Sevent,max = 437.5 kg m-1, "
        "95th percentile Q95 = 2,646.4 kg m-1; max design-level reliability Pint = 0.000 across "
        "all 12 scenarios). Deliberate grading retains a substantial advantage in intermediate "
        "reliability (Pint up to 0.590; P(Sevent,max <= 200 kg m-1) up to 0.940) and release "
        "containment (minimum design-level median Sevent,max = 28.7 kg m-1, Q95 = 202.2 kg m-1 "
        "versus 185.0 and 393.4 kg m-1 for uniform), because upslope retention decouples roof "
        "storage from a bounded eave-release zone. However, grading is not immune to spatial "
        "variability: 100% of nominal intermediate graded designs exceed the strict 91.9 kg m-1 "
        "ceiling at Q95 (median Q95 = 877.7 kg m-1), and worst-case Q95 advantages vanish under "
        "severe variability (S5_combined_high). Passive spatial grading therefore offers a "
        "partially robust, controllable release-containment advantage rather than guaranteed "
        "worst-case performance, and requires roof-scale experimental validation."
    )
    _set_para_text(doc.paragraphs[4], abs_text)

    # 2. Introduction: insert spatial variability motivation paragraph right before Fig. 1 (para 14)
    intro_spatial = (
        "A critical open question for any spatially homogeneous roof-snow model is whether "
        "naturally occurring spatial variability on a nominally uniform roof produces the same "
        "intermediate retention-release states as deliberate spatial grading. Real snowpacks "
        "exhibit substantial meter-scale spatial variability in depth, snow water equivalent and "
        "weak-layer shear strength (Schweizer et al., 2008; Gaume et al., 2014), roof snow loads "
        "are redistributed by wind and micro-topography (Taylor, 1985; Tominaga, 2018; Tominaga "
        "et al., 2025), and roof-snow interface friction and adhesion vary across nominally "
        "identical panels due to local roughness, moisture and thermal conditions (Tomabechi et "
        "al., 1996; Ito et al., 1997; Cao et al., 2024; Fasani et al., 2026). Distinguishing "
        "accidental realization-level partial sliding on a nominally uniform roof from "
        "deliberately selectable, reliable intermediate behaviour requires applying identical "
        "natural spatial variability fields to both uniform and graded roofs and evaluating both "
        "realization-level outcomes and design-level reliability. This study tests that question "
        "explicitly without presupposing that deliberate grading retains its advantage."
    )
    _insert_para_before(doc.paragraphs[14], intro_spatial, style="Normal")

    # Find dynamic paragraph anchors by prefix (since we inserted 1 paragraph above)
    def find_para_idx(prefix: str) -> int:
        for i, p in enumerate(doc.paragraphs):
            if p.text.strip().startswith(prefix):
                return i
        raise KeyError(f"Paragraph not found: {prefix}")

    def find_para(prefix: str):
        return doc.paragraphs[find_para_idx(prefix)]

    # Clean internal revision-history sentences in Introduction [13], Results 3.2 [63], Conclusions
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

    # 3. Replace Figures 1, 2, 3 and update captions
    c1_i = find_para_idx("Figure 1.")
    cap1, img1_p = doc.paragraphs[c1_i], doc.paragraphs[c1_i - 1]
    _replace_para_image(img1_p, FIG_DIR / "figure_1_model_and_events.png", width_in=6.3)
    _set_para_text(
        cap1,
        "Figure 1. (a) Feasible multi-surface constructable graded profile "
        "(3x13d0;4x4d2;6x3d1;6x9d2;5x20d0) showing all three surface classes and segment "
        "boundaries (black dots). (b) Eave outflow per 1-h step in the maritime warming winter "
        "with physical shedding events (shaded, 1-h separation criterion) and peak event mass "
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

    # 4. Fix Section 2.1 semantic mismatch + Eq (3) floor clarification
    p_eq3_txt = find_para("where μ0 is the surface-class value")
    _set_para_text(
        p_eq3_txt,
        "where μ0 is the surface-class value, α = 0.18, τa = 5 d, β = 0.22, Tc = -0.5 °C and "
        "w = 1.8 °C, with effective friction bounded below at 0.01 to preserve positive "
        "resistance. A cell with mass m per unit area failed when the downslope weight exceeded "
        "the Coulomb-adhesion resistance:",
    )

    p_entrain = find_para("and it stops where the speed reaches zero")
    _set_para_text(
        p_entrain,
        "and it stops where the speed reaches zero or leaves at the eave. Resting snow in "
        "traversed downslope cells (mj > 0) is entrained inelastically via momentum-conserving "
        "collision (v2 scaled by [m_moving / (m_moving + mj)]^2). Cells that cannot hold any "
        "snow (sin θ > μs cos θ and c = 0) route incoming snowfall continuously to the eave or "
        "to the first retaining cell. Mass balance (input = eave release + melt + residual) was "
        "checked in every run.",
    )

    p_model_note = find_para("The friction and adhesion values of the three surface classes")
    _set_para_text(
        p_model_note,
        p_model_note.text.replace(
            "Uneven snow distribution by wind, liquid-water retention in the snowpack and the "
            "structural response of the roof are not modelled; their consequences are discussed "
            "in Section 4.2.",
            "Within-roof spatial heterogeneity in snowfall accumulation, interface friction and "
            "adhesion is evaluated in Section 2.8; liquid-water retention in the snowpack, "
            "three-dimensional wind drift and structural roof response are not modelled and are "
            "discussed in Section 4.2.",
        ),
    )

    # 5. Clean revision-history language in Section 2.2, 2.8/2.9, 3.1, 4
    p_s22 = find_para("where mi are slab masses leaving the eave")
    _set_para_text(
        p_s22,
        "where mi are slab masses leaving the eave at their exact times and q(t) is continuous "
        "eave outflow. An event starts when a slab leaves or q exceeds 1.0 kg m-1 h-1, and ends "
        "when no such activity occurs for 1 h. The event definition, tie rules and secondary "
        "fixed-window metrics (largest release in any 10 min, 1 h and 3 h window) were "
        "pre-specified (Fig. 1b). A per-timestep maximum (Sstep,max) is reported only as a "
        "timestep-sensitivity diagnostic. Both objectives were taken as the worst case over the "
        "three winters.",
    )

    idx28 = find_para_idx("2.8 Changes from the submitted analysis")
    p_old28_h = doc.paragraphs[idx28]
    p_old28_b = doc.paragraphs[idx28 + 1]

    # Insert NEW Section 2.8 before old 2.8 (which becomes 2.9)
    _insert_para_before(
        p_old28_h, "2.8 Within-roof spatial variability analysis", style="Heading 2"
    )
    _insert_para_before(
        p_old28_h,
        "To test whether naturally occurring within-roof heterogeneity closes the uniform "
        "intermediate gap or degrades deliberate grading, all 132 constructable uniform designs "
        "and all 185 unique nondominated graded designs (317 designs total) were evaluated under "
        "paired spatially correlated random fields. Along the 24 cell centres xi in (0, 8) m, "
        "zero-mean Gaussian fields with exponential correlation Corr(Zi, Zj) = exp(-|xi - xj| / "
        "ell) were transformed into positive unit-mean lognormal multipliers "
        "M_i = exp(sigma Z_i - 0.5 sigma^2), where sigma = sqrt(ln(1 + CV^2)). Static and "
        "kinetic friction share a single multiplier field so that the physical ordering "
        "mu_k < mu_s and ratio mu_k / mu_s are preserved identically; adhesion multipliers apply "
        "to nonzero adhesion while keeping nominally zero adhesion strictly zero. Local snowfall "
        "is multiplied by area-normalized weights w_i = M_snow,i / mean(M_snow) so total "
        "roof-wide snowfall is conserved to machine precision. Spatial fields are held fixed "
        "within each simulated winter and paired via common random numbers so uniform and graded "
        "designs experience identical normalized perturbations at identical physical coordinates.",
        style="Normal",
    )
    _insert_para_before(
        p_old28_h,
        "Twelve pre-specified scenarios (S0-S8) were evaluated: homogeneous baseline (S0, N = 1); "
        "single-factor snowfall (S1, CV_snow = 0.20), friction (S2, CV_mu = 0.15) and adhesion "
        "(S3, CV_c = 0.25) at ell = 2.0 m (N = 50 each); combined interface variability (S4, "
        "N = 50); combined snowfall and interface variability at low (S5_low: 0.10/0.075/0.125, "
        "N = 50), primary intermediate (S5_mid: 0.20/0.15/0.25, N = 100) and high "
        "(S5_high: 0.35/0.25/0.40, N = 50) intensity; short (S6_short, ell = 0.5 m) and long "
        "(S6_long, ell = 6.0 m) correlation lengths (N = 50 each); positive friction-adhesion "
        "cross-correlation (S7, rho = +0.5, N = 50); and spatial variability combined with the "
        "Section 2.7 roof-wide parameter uncertainty (S8, N = 50). Because joint meter-scale "
        "roof-snow spatial covariance measurements are not available, all spatial variability "
        "parameters are exploratory sensitivity bounds informed qualitatively by snowpack and "
        "roof-interface variability studies (Taylor, 1985; Schweizer et al., 2008; Gaume et al., "
        "2014; Tominaga, 2018; Cao et al., 2024; Tominaga et al., 2025; Fasani et al., 2026). "
        "Realization-level outcomes are reported separately from design-level median, 95th "
        "percentile (Q95) and strict intermediate reliability Pint = P(91.9 + 1 < Lmax < "
        "6,417.0 - 1 kg m-1, total shed > 1 kg m-1, and Sevent,max <= 91.9 kg m-1), together "
        "with a relaxed release reliability P(Sevent,max <= 200 kg m-1). Independent unit tests "
        "verified exact reproduction of S0 (< 1e-12), snowfall conservation (< 1e-12), empirical "
        "covariance convergence, seed reproducibility, paired-grid (N = 24 vs 48) consistency "
        "and mass conservation (< 2.2e-11 kg m-1 across all 571,551 winter simulations).",
        style="Normal",
    )

    _set_para_text(p_old28_h, "2.9 Reproducibility and code availability")
    _set_para_text(
        p_old28_b,
        "All model code, configuration files, pre-specified analysis plans, verification tests, "
        "figure-generation scripts and machine-readable result tables are archived in the public "
        "code repository (Section Declarations). The production spatial variability factorial "
        "uses an optional C-accelerated kernel verified against the pure-Python reference solver "
        "to < 1e-10 kg m-1 across uniform and graded designs under homogeneous and spatially "
        "heterogeneous inputs. All random seeds and checkpointed outputs are fixed so every "
        "reported table and figure can be reproduced deterministically.",
    )

    p_31 = find_para("For a smooth 40-degree uniform roof")
    _set_para_text(
        p_31,
        p_31.text.replace("the submitted per-step metric", "a naive per-step release metric"),
    )

    # 6. Insert NEW Section 3.9 + Table 4 + Figure 9 right before Section 4. Discussion
    p_disc = find_para("4. Discussion")
    _insert_para_before(
        p_disc,
        "3.9 Within-roof spatial variability and uniform-gap persistence",
        style="Heading 2",
    )
    _insert_para_before(
        p_disc,
        "Across all 12 paired spatial scenarios (190,517 design-realization rows; 571,551 winter "
        "simulations; maximum mass-balance error 2.18e-11 kg m-1), natural within-roof spatial "
        "variability fundamentally distinguishes intermediate retained mass from low-release "
        "intermediate control (Table 4; Fig. 9). Under the primary scenario (S5_combined_mid, "
        "N = 100), 46.7% of uniform realizations fall inside the homogeneous intermediate "
        "Lmax band (91.9-6,417.0 kg m-1), confirming that local heterogeneity frequently "
        "sliding on nominally uniform roofs. However, 0 of 13,200 uniform realizations satisfy "
        "the low-release criterion Sevent,max <= 91.9 kg m-1 (maximum design-level Pint = 0.000 "
        "in every scenario S0-S8). Whenever uniform roofs enter the intermediate Lmax band under "
        "S5_combined_mid, sliding occurs as large episodic releases: realization-level "
        "Sevent,max has a median of 437.5 kg m-1 and Q95 of 2,646.4 kg m-1, while the lowest "
        "design-level median and Q95 among intermediate uniform designs are 185.0 kg m-1 "
        "(24x41d1) and 393.4 kg m-1, respectively (Fig. 9a, c, d).",
        style="Normal",
    )
    _insert_para_before(
        p_disc,
        "Deliberately graded designs retain a clear advantage in both intermediate reliability "
        "and release containment under paired spatial variability, while exhibiting non-trivial "
        "sensitivity in worst-case tails (Table 4; Fig. 9b-d). Under S5_combined_mid, the best "
        "graded designs reach strict Pint = 0.590 (5x12d0;6x4d0;6x2d0;3x5d0;4x17d0; median "
        "Sevent,max = 28.7 kg m-1, Q95 = 316.8 kg m-1) and 0.530 "
        "(3x10d0;3x13d0;4x5d1;4x15d2;3x23d2;4x14d2;3x20d0; median Sevent,max = 89.1 kg m-1, "
        "Q95 = 202.2 kg m-1, P(Sevent,max <= 200 kg m-1) = 0.940 versus 0.480 for uniform). "
        "The physical mechanism is structural decoupling: an upslope high-resistance retention "
        "zone locks most snow mass on the roof, limiting eave releases to snow accumulated on a "
        "short smooth lower segment. Nevertheless, spatial variability substantially degrades "
        "strict worst-case reliability: 100% of the 65 nominal intermediate graded designs "
        "exceed the strict 91.9 kg m-1 ceiling at Q95 (median Q95 = 877.7 kg m-1), and some "
        "geometry-only designs with marginal upslope slopes (e.g., 20x5d0;4x16d0) exhibit large "
        "right-tail excursions (median Sevent,max = 49.5 kg m-1 but Q95 = 3,600.9 kg m-1) when "
        "local friction reductions destabilize the upslope zone.",
        style="Normal",
    )
    _insert_para_before(
        p_disc,
        "Sensitivity across S1-S8 clarifies which factors govern this behaviour (Table 4; "
        "Fig. 9b, d). Single-factor snowfall (S1), friction (S2) and adhesion (S3) variability "
        "leave graded Pint high (0.900-1.000 vs 0.000 uniform), whereas combined interface "
        "variability (S4) reduces Pint to 0.680. Short spatial correlation length (S6_short, "
        "ell = 0.5 m) degrades graded Pint more strongly (0.380) than long correlation length "
        "(S6_long, ell = 6.0 m, 0.700) because meter-scale weak patches more readily breach "
        "retention segments. Positive friction-adhesion correlation (S7, Pint = 0.580) closely "
        "resembles S5_mid, while combining within-roof heterogeneity with roof-wide uncertainty "
        "(S8) lowers max Pint to 0.380 (uniform 0.000) while preserving a median and Q95 "
        "release advantage (77.3 vs 217.6 kg m-1 median; 306.2 vs 473.5 kg m-1 Q95). Under "
        "severe combined variability (S5_high), however, graded Q95 hypervolume gain collapses "
        "to +0.0000 and minimum graded Q95 (441.4 kg m-1) slightly exceeds uniform Q95 "
        "(432.9 kg m-1), demonstrating a clear boundary beyond which worst-case release "
        "containment is no longer retained.",
        style="Normal",
    )

    _insert_para_before(
        p_disc,
        "Table 4. Paired within-roof spatial variability summary across scenarios S0-S8 "
        "(132 uniform and 185 unique nondominated graded designs; common random fields).",
        style="Heading 3",
    )
    t4_headers = [
        "Scenario",
        "N",
        "U frac L-gap",
        "U max Pint",
        "G max Pint",
        "U min S_med (kg m-1)",
        "G min S_med (kg m-1)",
        "U min S_Q95 (kg m-1)",
        "G min S_Q95 (kg m-1)",
        "HV delta (med / Q95)",
    ]
    t4_rows = []
    for _, r in summ.iterrows():
        t4_rows.append(
            [
                str(r["scenario"]),
                str(int(r["n_realizations"])),
                f"{r['u_real_frac_lgap']:.3f}",
                f"{r['u_des_max_p_int_strict']:.3f}",
                f"{r['g_des_max_p_int_strict']:.3f}",
                f"{r['u_des_lgap_min_s_med']:.1f}",
                f"{r['g_des_lgap_min_s_med']:.1f}",
                f"{r['u_des_lgap_min_s_q95']:.1f}",
                f"{r['g_des_lgap_min_s_q95']:.1f}",
                f"{r['hv_delta_med']:+.4f} / {r['hv_delta_q95']:+.4f}",
            ]
        )
    _insert_table_before(doc, p_disc, t4_headers, t4_rows)
    _insert_image_before(p_disc, FIG_DIR / "figure_9_spatial_variability.png", width_in=6.3)
    _insert_para_before(
        p_disc,
        "Figure 9. Paired within-roof spatial variability results. (a) Design-level median "
        "(Lmax, Sevent,max) under S5_combined_mid (N = 100) relative to the homogeneous uniform "
        "Lmax gap (shaded) and 91.9 kg m-1 release ceiling (dashed). (b) Maximum design-level "
        "strict intermediate reliability Pint (<= 91.9 kg m-1) and relaxed reliability "
        "across all 12 scenarios S0-S8 (uniform Pint = 0.000 in all scenarios). (c) Empirical "
        "CDF of realization-level Sevent,max whenever Lmax lies inside the intermediate gap "
        "under S5_combined_mid. (d) Minimum design-level median and Q95 Sevent,max inside the "
        "intermediate Lmax band across variability intensity (S0, S5_low, S5_mid, S5_high, S8).",
        style="Normal",
    )

    # 7. Discussion & Limitations updates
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
        "The paired spatial variability analysis resolves a central physical objection to "
        "homogeneous roof-snow optimization: naturally occurring variability does cause "
        "nominally uniform roofs to occupy intermediate retained-load states (46.7% of "
        "realizations under S5_combined_mid), but it does so through uncontrolled bulk partial "
        "slides (median Sevent,max = 437.5 kg m-1, Q95 = 2,646.4 kg m-1) rather than reliable "
        "low-release behaviour (Pint = 0.000 across all 12 scenarios). Deliberate spatial "
        "grading therefore retains a genuine, physically explainable advantage in median release "
        "containment and intermediate reliability—especially when surface and geometry grading "
        "are combined to lock an upslope retention zone above a short smooth eave zone—even when "
        "both design classes face identical natural heterogeneity. At the same time, the results "
        "argue against overstating graded-roof robustness: strict Q95 compliance is lost for all "
        "nominal intermediate graded designs under moderate spatial variability, and worst-case "
        "Q95 advantages disappear under severe spatial variability (S5_high). In practice, "
        "spatial grading should be interpreted as a controllable risk-reduction mechanism rather "
        "than a guarantee of small releases under extreme heterogeneity.",
        style="Normal",
    )

    p_lim_b = doc.paragraphs[find_para_idx("4.2 Limitations") + 1]
    _set_para_text(
        p_lim_b,
        p_lim_b.text
        + " Finally, the within-roof spatial variability distributions (Section 2.8) are "
        "exploratory sensitivity assumptions rather than empirically calibrated joint roof-scale "
        "covariance models, and spatial fields are held stationary within each winter without "
        "storm-to-storm drift evolution or spatial meltwater routing.",
    )

    # 8. Conclusions update
    p_conc_b = doc.paragraphs[find_para_idx("5. Conclusions") + 1]
    conc_clean = p_conc_b.text.replace(
        "The timestep sensitivity of the submitted version arose mainly from the per-step "
        "release metric and largely disappeared with the event metric; the loss of intermediate "
        "trade-offs after post hoc mapping arose from applying constructability after a "
        "continuous search and did not occur when the rules were enforced during the search. ",
        "Using a physical-event release metric avoids the timestep sensitivity of per-step "
        "release definitions, and enforcing constructability inside the optimisation search "
        "avoids the loss of intermediate trade-offs caused by post hoc discretisation. ",
    )
    _set_para_text(
        p_conc_b,
        conc_clean
        + " When identical within-roof spatial variability in snowfall, friction and adhesion is "
        "applied to both uniform and graded roofs (12 paired scenarios, S0-S8), nominally uniform "
        "roofs frequently enter the intermediate retained-load band (46.7% of realizations under "
        "S5_combined_mid) but never achieve reliable low-release control (max Pint = 0.000 across "
        "all scenarios; realization median Sevent,max = 437.5 kg m-1). Deliberate spatial grading "
        "retains a substantial advantage in intermediate reliability (Pint up to 0.590; "
        "P(Sevent,max <= 200 kg m-1) up to 0.940) and median release containment (down to "
        "28.7 kg m-1 versus 185.0 kg m-1 for uniform), but loses strict worst-case (Q95) "
        "containment under moderate-to-high spatial variability. Passive spatial grading is "
        "therefore a partially robust, controllable design concept whose quantitative performance "
        "remains conditional on experimental calibration of interface and spatial snow properties.",
    )

    # 9. Fix Declarations (contamination + single author)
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

    # 10. Replace References with 100% Crossref-verified sorted list (35 entries)
    ref_idx = find_para_idx("References")
    for p in list(doc.paragraphs[ref_idx + 1 :]):
        p._p.getparent().remove(p._p)
    for entry in _format_verified_references():
        p = doc.add_paragraph(entry)
        p.style = "Normal"

    clean_path = OUT_DIR / "manuscript_R2_clean.docx"
    doc.save(str(clean_path))
    return clean_path


def _add_tracked_run(p_el, tag: str, text: str, author: str, date_iso: str, rev_id: int) -> None:
    if tag == "eq":
        r = parse_xml(f'<w:r {nsdecls("w")}><w:t xml:space="preserve"></w:t></w:r>')
        r.find(qn("w:t")).text = text
        p_el.append(r)
    elif tag == "ins":
        ins = parse_xml(
            f'<w:ins {nsdecls("w")} w:id="{rev_id}" w:author="{author}" w:date="{date_iso}">'
            f'<w:r><w:t xml:space="preserve"></w:t></w:r></w:ins>'
        )
        ins.find(f".//{qn('w:t')}").text = text
        p_el.append(ins)
    elif tag == "del":
        dele = parse_xml(
            f'<w:del {nsdecls("w")} w:id="{rev_id}" w:author="{author}" w:date="{date_iso}">'
            f'<w:r><w:delText xml:space="preserve"></w:delText></w:r></w:del>'
        )
        dele.find(f".//{qn('w:delText')}").text = text
        p_el.append(dele)


def build_tracked_manuscript(clean_path: Path) -> Path:
    """Create a proper OOXML tracked-changes DOCX comparing R1 baseline to R2 clean."""
    r1 = Document(str(R1_DOCX))
    r2 = Document(str(clean_path))
    r1_texts = [p.text for p in r1.paragraphs]
    r2_texts = [p.text for p in r2.paragraphs]

    sm = difflib.SequenceMatcher(None, r1_texts, r2_texts)
    out = Document(str(clean_path))
    author = "Onishi Tatsuki"
    date_iso = "2026-12-09T08:00:00Z"
    rev_id = 1

    # Map R2 paragraphs that were replaced or inserted vs R1
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        if tag == "insert":
            for j in range(j1, j2):
                p = out.paragraphs[j]
                if not p.text.strip() or p._element.xpath('.//*[local-name()="blip"]'):
                    continue
                txt = p.text
                for child in list(p._p):
                    if child.tag.endswith("}r"):
                        p._p.remove(child)
                _add_tracked_run(p._p, "ins", txt, author, date_iso, rev_id)
                rev_id += 1
        elif tag == "replace":
            n_pair = min(i2 - i1, j2 - j1)
            for k in range(n_pair):
                old_t = r1_texts[i1 + k]
                new_t = r2_texts[j1 + k]
                p = out.paragraphs[j1 + k]
                if not new_t.strip() or p._element.xpath('.//*[local-name()="blip"]'):
                    continue
                for child in list(p._p):
                    if child.tag.endswith("}r"):
                        p._p.remove(child)
                w_sm = difflib.SequenceMatcher(None, old_t.split(" "), new_t.split(" "))
                for wtag, a1, a2, b1, b2 in w_sm.get_opcodes():
                    if wtag == "equal":
                        chunk = " ".join(old_t.split(" ")[a1:a2])
                        if chunk:
                            _add_tracked_run(p._p, "eq", chunk + " ", author, date_iso, rev_id)
                    elif wtag == "delete":
                        chunk = " ".join(old_t.split(" ")[a1:a2])
                        if chunk:
                            _add_tracked_run(p._p, "del", chunk + " ", author, date_iso, rev_id)
                            rev_id += 1
                    elif wtag == "insert":
                        chunk = " ".join(new_t.split(" ")[b1:b2])
                        if chunk:
                            _add_tracked_run(p._p, "ins", chunk + " ", author, date_iso, rev_id)
                            rev_id += 1
                    elif wtag == "replace":
                        och = " ".join(old_t.split(" ")[a1:a2])
                        nch = " ".join(new_t.split(" ")[b1:b2])
                        if och:
                            _add_tracked_run(p._p, "del", och + " ", author, date_iso, rev_id)
                            rev_id += 1
                        if nch:
                            _add_tracked_run(p._p, "ins", nch + " ", author, date_iso, rev_id)
                            rev_id += 1
            for j in range(j1 + n_pair, j2):
                p = out.paragraphs[j]
                if not p.text.strip() or p._element.xpath('.//*[local-name()="blip"]'):
                    continue
                txt = p.text
                for child in list(p._p):
                    if child.tag.endswith("}r"):
                        p._p.remove(child)
                _add_tracked_run(p._p, "ins", txt, author, date_iso, rev_id)
                rev_id += 1

    tracked_path = OUT_DIR / "manuscript_R2_tracked.docx"
    out.save(str(tracked_path))
    return tracked_path


def build_highlights() -> Path:
    bullets = [
        "Paired within-roof spatial variability tested on 132 uniform and 185 graded roofs.",
        "Natural heterogeneity puts 46.7% of uniform runs in Lmax gap but 0% at low release.",
        "Deliberate spatial grading retains intermediate reliability up to Pint = 0.590.",
        "Graded roofs cut intermediate median release to 28.7 vs 185.0 kg m-1 for uniform.",
        "Strict Q95 containment degrades under moderate-to-high spatial variability.",
    ]
    for b in bullets:
        assert len(b) <= 85, f"Highlight exceeds 85 chars ({len(b)}): {b}"
    doc = Document()
    doc.add_heading("Highlights", level=1)
    for b in bullets:
        doc.add_paragraph(b, style="List Bullet")
    path = OUT_DIR / "highlights_R2.docx"
    doc.save(str(path))
    return path


def build_cover_letter() -> Path:
    doc = Document()
    doc.add_paragraph("December 9, 2026")
    doc.add_paragraph("Editor-in-Chief\nCold Regions Science and Technology")
    doc.add_paragraph(
        "Re: Second-round revision of manuscript CRST-D-26-01129\n"
        '"Spatially graded roofs for passive snow management in heavy-snowfall regions: '
        'constructable intermediate retention-release options and robustness limitations"'
    )
    doc.add_paragraph("Dear Editor,")
    doc.add_paragraph(
        "Thank you for the opportunity to submit the second-round revision of manuscript "
        "CRST-D-26-01129. We are grateful to Reviewer 2 for recommending acceptance and to "
        "Reviewer 1 for the constructive spatial-variability critique that motivated this "
        "targeted extension."
    )
    doc.add_paragraph(
        "To address Reviewer 1's concern directly without altering the accepted Round 1 "
        "physical-event framework, we implemented a paired within-roof spatial variability "
        "analysis applying identical spatially correlated random fields (snowfall redistribution, "
        "friction, adhesion, correlation length, cross-correlation and roof-wide uncertainty) to "
        "all 132 constructable uniform designs and all 185 unique nondominated graded designs "
        "across 12 scenarios (S0-S8; 190,517 design-realization pairs; 571,551 winter "
        "simulations). The results clarify both the strength and the boundary of passive "
        "spatial grading: natural heterogeneity frequently moves uniform roofs into intermediate "
        "retained-load states (46.7% of realizations under S5_combined_mid), yet never produces "
        "low-release intermediate control (Pint = 0.000 across all 12 scenarios; median "
        "Sevent,max = 437.5 kg m-1). Deliberate grading retains a substantial advantage in "
        "reliability (Pint up to 0.590; P(Sevent,max <= 200 kg m-1) up to 0.940) and median "
        "release containment (down to 28.7 kg m-1), while honestly losing strict worst-case "
        "(Q95) containment under moderate-to-high spatial variability."
    )
    doc.add_paragraph(
        "We also revised Figures 1-3 for clarity and editorial consistency, added Figure 9 and "
        "Table 4, corrected minor text-to-code and declaration inaccuracies, removed internal "
        "revision-history wording from the narrative, and verified all 35 references against "
        "Crossref metadata. This manuscript is original, has not been published elsewhere, and "
        "is not under consideration by another journal. The author declares no competing "
        "interests."
    )
    doc.add_paragraph(
        "Sincerely,\n\n"
        "Onishi Tatsuki\n"
        "Data Science and AI Innovation Research Promotion Center\n"
        "Shiga University, Hikone, Japan"
    )
    path = OUT_DIR / "cover_letter_CRST_R2.docx"
    doc.save(str(path))
    return path


def main() -> None:
    clean = build_clean_manuscript()
    tracked = build_tracked_manuscript(clean)
    hl = build_highlights()
    cl = build_cover_letter()
    print(f"Built:\n  {clean}\n  {tracked}\n  {hl}\n  {cl}")


if __name__ == "__main__":
    main()
