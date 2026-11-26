"""UTN-PEDLAB phase 36: manuscript figures from PUBLIC aggregate evidence only.

Outputs publication-ready vector SVGs, provenance audit and figure tables.
All observations are documentary adjudications or SIMULATED scenarios.
This module never reads CEDIA private records, source PDF pages or OCR text.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
import io
import json
import math
from collections import Counter
from pathlib import Path

from .integrate_public_evidence_v35 import validate as validate_v35, load as load_v35

OUT = Path("reports/manuscript_figures_v0.1")
PATHS = {
    "domain": Path("docs/public_alignment_v1.2/source_registry.json"),
    "budget": Path("reports/decision_audit_v0.5/budget_wins.csv"),
    "contrasts": Path("reports/integrated_evidence_v0.1/TABLE_3_SYNTHETIC_PAIRED_CONTRASTS.csv"),
    "winners": Path("reports/integrated_evidence_v0.1/TABLE_2_SYNTHETIC_WINNERS.csv"),
    "integrated": Path("reports/integrated_evidence_v0.1/audit.json"),
}
COLORS = {
    "navy": "#142C49", "muted": "#57718B", "light": "#EEF3F8",
    "line": "#D7E2ED", "white": "#FFFFFF",
    "A": "#177E89", "B": "#E3A448", "C": "#9AADC0",
    "priority": "#356FA6", "action": "#27A397",
    "indicator": "#B28C52",
    "P1": "#3F77AC", "P2": "#28A494", "P3": "#E2A247",
    "P4": "#8068A8",
}


def demand(condition, label):
    if not condition:
        raise ValueError("Phase-36 figure evidence failed: " + label)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def parse_csv(path):
    with Path(path).open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def _safe_float(value):
    """Reject old spreadsheet-escaped numbers rather than silently coercing."""
    demand(not str(value).startswith("'"), "CSV numeric value escaped as text")
    v = float(value)
    demand(math.isfinite(v), "numeric value must be finite")
    return v


def build_data(root=Path(".")):
    root = Path(root)
    audits, hashes = load_v35(root)
    validate_v35(audits)
    integrated = json.loads((root / PATHS["integrated"]).read_text("utf-8"))
    demand(integrated["public_sources_only"] is True, "integrated public-only status")
    demand(integrated["evidence_layers"]["adjudicated_documentary_cases"] == 199,
           "integrated documentary scope")
    demand(integrated["methodological_gates"]["teacher_or_student_empirical_outcomes_present"] is False,
           "no observed outcomes gate")
    demand(integrated["methodological_gates"]["simulation_effects_empirically_calibrated"] is False,
           "synthetic calibration gate")
    registry = json.loads((root / PATHS["domain"]).read_text("utf-8"))
    domain_info = registry["priorities"]
    demand(len(domain_info) == 6 and len({p["id"] for p in domain_info}) == 6,
           "six prespecified domains")
    grades_by_priority = audits["documentary"]["grade_distribution_by_priority"]
    demand(set(grades_by_priority) == {p["id"] for p in domain_info}, "priority audit keys")
    domains = []
    for priority in domain_info:
        counts = grades_by_priority[priority["id"]]
        demand(set(counts) == {"A", "B", "C"}, "grade schema")
        domains.append({
            "priority_id": priority["id"],
            "priority_domain": priority["name"],
            "grade_A": int(counts["A"]), "grade_B": int(counts["B"]),
            "grade_C": int(counts["C"]), "total": sum(counts.values()),
        })
    demand(sum(x["total"] for x in domains) == 199, "domain totals")
    demand([sum(x["grade_" + grade] for x in domains) for grade in "ABC"] ==
           [39, 26, 134], "documentary grade totals")

    entities = audits["entities"]["distinct_documentary_entities_by_role"]
    demand(entities == {"action": 7, "indicator": 2, "priority": 22}, "entity counts")
    demand(sum(entities.values()) == 31, "entity denominator")

    winners = parse_csv(root / PATHS["winners"])
    demand(len(winners) == 4, "winner rows")
    wins = {r["policy"].split("_")[0]: int(r["scenario_benefit_only_wins"]) for r in winners}
    demand(wins == {"P1": 235, "P2": 159, "P3": 295, "P4": 335},
           "benefit-only counts")
    budget = parse_csv(root / PATHS["budget"])
    demand(len(budget) == 4, "budget quartile count")
    for i, row in enumerate(budget, 1):
        demand(int(row["budget_quartile"]) == i and int(row["n_scenarios"]) == 256,
               "budget quartile size/order")
        demand(sum(int(row[f"{p}_winner_count"]) for p in ("P0", "P1", "P2", "P3", "P4")) == 256,
               "quartile winner counts")
        demand(int(row["P0_winner_count"]) == 0, "null-policy benefit-only selection")
    for p in wins:
        demand(sum(int(row[f"{p}_winner_count"]) for row in budget) == wins[p],
               "winners and budget tables must match")

    contrasts = parse_csv(root / PATHS["contrasts"])
    demand(len(contrasts) == 2, "paired contrast count")
    contrast_data = []
    for row in contrasts:
        key = row["synthetic_paired_comparison"]
        reference = audits["simulation"]["paired_policy_contrasts"][key]
        mean = _safe_float(row["scenario_mean"])
        median = _safe_float(row["scenario_median"])
        lower = _safe_float(row["scenario_p025"])
        upper = _safe_float(row["scenario_p975"])
        share = _safe_float(row["share_positive_over_1024_scenarios"])
        demand(abs(mean - reference["mean"]) < 1e-12 and
               abs(lower - reference["p025"]) < 1e-12 and
               abs(upper - reference["p975"]) < 1e-12 and
               abs(share - reference["share_above_zero"]) < 1e-12,
               "paired contrast provenance " + key)
        demand(lower <= median <= upper and 0 <= share <= 1,
               "paired contrast distribution")
        contrast_data.append({
            "contrast": key, "mean": mean, "median": median,
            "p025": lower, "p975": upper, "share_positive": share,
        })
    return {
        "domains": domains, "entities": entities, "budget": budget,
        "contrasts": contrast_data, "winner_counts": wins,
        "input_sha256": {
            **hashes,
            **{str(path): digest(root / path) for path in PATHS.values()},
        },
    }


def esc(value):
    return html.escape(str(value), quote=True)


def rect(x, y, w, h, fill, radius=0, stroke=None):
    stroke_txt = (' stroke="' + stroke + '"' if stroke else "")
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" '
            f'fill="{fill}"{stroke_txt}/>')


def text(x, y, value, size=20, color=None, weight=400, anchor="start"):
    return (f'<text x="{x}" y="{y}" font-family="Arial, Helvetica, sans-serif" '
            f'font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" '
            f'fill="{color or COLORS["navy"]}">{esc(value)}</text>')


def line(x1, y1, x2, y2, color=None, width=1.5, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
            f'stroke="{color or COLORS["line"]}" stroke-width="{width}"{d}/>')


def dot(cx, cy, r, fill, stroke=None):
    extra = f' stroke="{stroke}" stroke-width="2"' if stroke else ""
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"{extra}/>'


def svg_frame(title, subtitle, caption, inside, height=690):
    width = 1200
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
        f'height="{height}" viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="{esc(title)}">',
        rect(0, 0, width, height, COLORS["white"]),
        rect(0, 0, width, 13, COLORS["navy"]),
        text(65, 76, title, 34, weight=700),
        text(65, 111, subtitle, 18, COLORS["muted"]),
        line(65, 135, width - 65, 135),
        *inside,
        line(65, height - 105, width - 65, height - 105),
        text(65, height - 72, caption, 17, COLORS["muted"]),
        text(65, height - 40, "UTN-PEDLAB | Reproducible public aggregate evidence", 15, COLORS["muted"]),
        "</svg>",
    ]
    return "\n".join(parts) + "\n"


def chart_grade_domains(data):
    rows = data["domains"]
    parts = []
    for j, (grade, name) in enumerate([("A", "Direct evidence"), ("B", "Partial evidence"),
                                       ("C", "Thematic only")]):
        x = 390 + j * 240
        parts.extend([rect(x, 160, 18, 18, COLORS[grade], 3),
                      text(x + 28, 175, grade + " — " + name, 17)])
    start_y, stride = 220, 57
    x_start, pixel_per_case = 370, 17
    for i, row in enumerate(rows):
        y = start_y + i * stride
        # English display labels are editorial translations of the six
        # original Spanish policy domains. Counts remain keyed by source ID.
        translations = {
            "P01": ("Teaching evaluation", "and follow-up"),
            "P02": ("Active methodologies",),
            "P03": ("Curriculum adjustments",),
            "P04": ("Digital skills and AI",),
            "P05": ("Inclusion and diversity",),
            "P06": ("Faculty development",),
        }
        domain_labels = translations[row["priority_id"]]
        if len(domain_labels) == 2:
            parts.append(text(65, y + 14,
                              row["priority_id"] + "  " + domain_labels[0], 16))
            parts.append(text(112, y + 34, domain_labels[1],
                              15, COLORS["muted"]))
        else:
            parts.append(text(65, y + 21,
                              row["priority_id"] + "  " + domain_labels[0], 16))
        x = x_start
        for grade in "ABC":
            n = row["grade_" + grade]
            w = n * pixel_per_case
            parts.append(rect(x, y, w, 30, COLORS[grade], 2))
            # The smallest one- and two-case segments still need visible counts.
            if w >= 16:
                parts.append(text(x + w/2, y + 21, n,
                                  13 if w < 36 else 15,
                                  COLORS["white"] if grade == "A" else COLORS["navy"],
                                  700, "middle"))
            x += w
        parts.append(text(1095, y + 22, "n=" + str(row["total"]), 17,
                          COLORS["muted"], anchor="end"))
    return svg_frame(
        "Documentary evidence across six policy domains",
        "Human-adjudicated retrieval cases; counts are NOT institutional coverage rates",
        "n = 199 selected passage-level retrieval cases; A=39, B=26, C=134.",
        parts, height=720,
    )


def chart_entities(data):
    entities = data["entities"]
    parts = [
        text(65, 195, "Distinct documentary entities within the 39 direct-evidence cases",
             20, COLORS["muted"]),
    ]
    labels = [("priority", "Policy priorities / targets"),
              ("action", "Reported institutional actions"),
              ("indicator", "Reported indicators")]
    for i, (role, label) in enumerate(labels):
        y = 245 + 112 * i
        v = entities[role]
        parts += [
            text(65, y, label, 21),
            rect(65, y + 17, 900, 36, COLORS["light"], 5),
            rect(65, y + 17, 900 * v/22, 36, COLORS[role], 5),
            text(1010, y + 46, v, 27, COLORS["navy"], 700),
        ]
    parts += [text(65, 612, "31 entities after human reconciliation of 39 selected cases", 24, weight=700)]
    return svg_frame(
        "Entity-level documentary reconciliation",
        "Twenty-two priorities, seven reported actions and two reported metrics",
        "Selected direct-evidence subset only; not a census of university practice.",
        parts, height=735,
    )


def chart_budget(data):
    budget = data["budget"]
    parts = [text(65, 174, "Each quartile contains 256 synthetic parameter scenarios", 18, COLORS["muted"])]
    policies = [("P1", "Workshop"), ("P2", "Mentoring"), ("P3", "Integrated lab"), ("P4", "Reassessed lab")]
    for i, (p, label) in enumerate(policies):
        x = 90 + i * 262
        parts.extend([rect(x, 199, 20, 20, COLORS[p], 3),
                      text(x+29, 216, p+"  "+label, 18)])
    start_x, bar_width = 320, 780
    for q, row in enumerate(budget):
        y = 270 + q*81
        parts.append(text(75, y+28, "Budget quartile " + str(q+1), 21))
        x = start_x
        for p, _ in policies:
            n = int(row[p + "_winner_count"])
            w = bar_width*n/256
            if n:
                parts.append(rect(round(x,2), y, round(w,2), 44, COLORS[p], 2))
                if w >= 35:
                    parts.append(text(x+w/2, y+29, n, 19, COLORS["white"], 700, "middle"))
                else:
                    # Label thin 2- and 3-scenario segments above their bars.
                    parts.append(text(x+w/2, y-8, n, 16, COLORS["navy"], 700, "middle"))
            x += w
        parts.append(text(1125, y+28, "256", 19, COLORS["muted"]))
    parts.append(text(320, 606, "P2: zero benefit-only wins in budget quartile 4",
                      16, COLORS["muted"]))
    return svg_frame(
        "Benefit-only winners vary with simulated budget",
        "Policy with highest assumed mean benefit; costs and equity excluded from selection",
        "1,024 synthetic scenarios; NOT a real-world policy ranking or effect estimate.",
        parts, height=730,
    )


def chart_contrasts(data):
    contrast_data = data["contrasts"]
    parts = [
        text(65, 178, "Paired changes in hypothetical benefit index across 1,024 scenarios",
             20, COLORS["muted"]),
    ]
    left, right, domain_min, domain_max = 375, 1060, -0.015, 0.035
    to_x = lambda v: left + (v - domain_min) * (right - left)/(domain_max-domain_min)
    for tick in [-0.01, 0.0, 0.01, 0.02, 0.03]:
        x = to_x(tick)
        parts.append(line(round(x,2), 235, round(x,2), 535,
                          COLORS["muted"] if tick==0 else COLORS["line"],
                          2.3 if tick==0 else 1,
                          None if tick==0 else "5 5"))
        parts.append(text(round(x,2), 570, "0" if tick == 0 else f"{tick:+.2f}", 18,
                          COLORS["muted"], anchor="middle"))
    labels = {"P3_minus_P1_paired": "Integrated lab – workshop",
              "P3_minus_P4_paired": "Integrated – reassessed"}
    for i, row in enumerate(contrast_data):
        y = 325 + i*140
        label = labels.get(row["contrast"], row["contrast"])
        parts.append(text(65, y-6, label, 20, weight=700))
        parts.append(text(65, y+24, f"{row['share_positive']*100:.1f}% scenarios > 0",
                          17, COLORS["muted"]))
        x1, x2, xm = to_x(row["p025"]), to_x(row["p975"]), to_x(row["mean"])
        parts.append(line(round(x1,2), y, round(x2,2), y, COLORS["A"], 9))
        parts.append(line(round(x1,2), y-13, round(x1,2), y+13, COLORS["A"], 3))
        parts.append(line(round(x2,2), y-13, round(x2,2), y+13, COLORS["A"], 3))
        parts.append(dot(round(xm,2), y, 11, COLORS["navy"], COLORS["white"]))
    return svg_frame(
        "Sensitivity of simulated policy contrasts",
        "Point: scenario mean; segment: 2.5th–97.5th scenario percentiles",
        "These are NOT empirical confidence intervals or measured causal effects.",
        parts, height=700,
    )


def csv_bytes(rows):
    demand(bool(rows), "CSV export nonempty")
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]),
                            lineterminator="\n", extrasaction="raise")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return stream.getvalue().encode("utf-8-sig")


FIGURES = {
    "FIGURE_1_DOCUMENTARY_GRADES.svg": chart_grade_domains,
    "FIGURE_2_DEDUPLICATED_ENTITIES.svg": chart_entities,
    "FIGURE_3_SYNTHETIC_BUDGET_WINNERS.svg": chart_budget,
    "FIGURE_4_SYNTHETIC_CONTRASTS.svg": chart_contrasts,
}
CAPTIONS = """# UTN-PEDLAB manuscript figures — source-grounded captions

**Fig. 1.** Distribution of graded evidence across six prespecified pedagogical
policy domains in 199 selected passage-level retrieval cases, with A indicating
direct documentary support, B partial support and C thematic-only support.
Bar lengths represent case counts, not corpus-wide recall or institutional
coverage, and do not demonstrate implementation.

**Fig. 2.** Human-adjudicated entity-level reconciliation within 39 selected
grade-A documentary cases. The resulting 31 entities comprise 22 policy
priorities/targets, seven reported actions, and two reported indicators.
Counts are conditional on the selected retrieved subset and are not a
comprehensive census of UTN activities.

**Fig. 3.** Distribution of the policy that maximizes hypothetical *mean
benefit alone* in 1,024 synthetic Latin-hypercube scenarios stratified into
four budget-multiplier quartiles (256 each). Selection ignores costs and
equity and therefore is not an optimal policy or causal benefit claim.

**Fig. 4.** Paired contrasts in hypothetical benefit index comparing the
integrated lab (P3) with general workshops (P1) and a reassessed laboratory
(P4) across 1,024 synthetic scenarios. Symbols show scenario means; whiskers
show 2.5th and 97.5th percentiles of scenario distributions, **not**
empirical confidence intervals. No observed UTN effects were calibrated.

All figures: public aggregate data only, not private case text or individual
teacher/student records. Vector SVG is resolution-independent and may be
exported as publication-quality raster graphics by the journal.
"""


def generate(data, out=OUT):
    out = Path(out)
    if out.exists():
        raise FileExistsError("Refuse to overwrite phase-36 figures")
    out.mkdir(parents=True, exist_ok=False)
    files = {}
    for name, render in FIGURES.items():
        svg = render(data)
        demand("<svg " in svg and "</svg>" in svg and
               "UTN-PEDLAB" in svg and "not" in svg.lower(), "vector figure integrity " + name)
        (out / name).write_text(svg, encoding="utf-8")
        files[name] = digest(out / name)
    grade_rows = data["domains"]
    budget_rows = [
        {"budget_quartile": int(row["budget_quartile"]),
         "scenarios": int(row["n_scenarios"]),
         **{p+"_benefit_wins": int(row[p+"_winner_count"]) for p in
            ("P1", "P2", "P3", "P4")}}
        for row in data["budget"]
    ]
    for filename, rows in [
        ("TABLE_4_GRADES_BY_POLICY_DOMAIN.csv", grade_rows),
        ("TABLE_5_SYNTHETIC_WINNERS_BY_BUDGET.csv", budget_rows),
    ]:
        (out / filename).write_bytes(csv_bytes(rows))
        files[filename] = digest(out / filename)
    (out / "FIGURE_CAPTIONS.md").write_text(CAPTIONS, encoding="utf-8")
    files["FIGURE_CAPTIONS.md"] = digest(out / "FIGURE_CAPTIONS.md")
    metadata = {
        "status": "PUBLIC AGGREGATE MANUSCRIPT FIGURES: NONCAUSAL, SAMPLE-CONDITIONAL",
        "input_sha256": data["input_sha256"],
        "figure_and_table_sha256": files,
        "scope": {
            "documentary_retrieval_cases": 199, "selected_direct_documentary_cases": 39,
            "deduplicated_entities_in_selected_grade_A_cases": 31,
            "verified_complete_policy_action_indicator_triads": 0,
            "synthetic_scenarios": 1024, "simulation_policy_evaluations": 163840,
            "empirical_effect_coefficients": 0,
        },
        "constraints": [
            "Bar charts depict selected documentary cases, not prevalence or recall.",
            "Entity deduplication is limited to 39 selected A-grade cases.",
            "Benefit-only simulated winners are not a budget-optimized or equity-optimal policy.",
            "Simulation contrast ranges are conditional scenario percentiles, NOT confidence intervals.",
            "No PDF pages or private source excerpts were read.",
        ],
        "private_information_accessed": False,
        "graphics": "Resolution-independent vector SVG, suitable for journal conversion",
    }
    (out / "audit.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2)+"\n",
                                     encoding="utf-8")
    print("SUCCESS: four vector manuscript figures + two source-grounded tables")
    print("PRIVATE RECORDS ACCESSED: 0")
    print("OUTPUT:", out)
    print("SVG/CSV:", ", ".join(sorted(files)))
    print("NO observed effects, complete P-A-I triads or empirical confidence intervals")
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(OUT))
    args = parser.parse_args()
    data = build_data()
    generate(data, args.out)


if __name__ == "__main__":
    main()
