"""Four advanced SVG figures from published non-sensitive evidence and synthetic scenarios.

A three-field alluvial uses real JOINT simulated scenario paths:
budget quartile -> benefit-only winning policy -> diagnostic-noise quartile.
No institutional P-A-I links, teacher records, PDF passages or OCR are used.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

from . import publication_figures_v36 as base

OUT = Path("reports/manuscript_figures_advanced_v0.1")
SCENARIOS = Path("reports/hpc_robustness_v0.4/scenario_summary.csv")
PRIMARY = Path("reports/primary_source_verification_v1.1/audit.json")
LITERATURE = Path("reports/human_validation_v0.7/audit.json")
POLICIES = ("P1", "P2", "P3", "P4")
NAMES = {"P1":"Workshop","P2":"Mentoring","P3":"Integrated lab","P4":"Reassessed lab"}
DOMAINS = {
    "P01":"Teaching evaluation",
    "P02":"Active methodologies",
    "P03":"Curriculum adjustments",
    "P04":"Digital skills and AI",
    "P05":"Inclusion and diversity",
    "P06":"Faculty development",
}

def require(condition, reason):
    if not condition:
        raise ValueError("Advanced figure evidence invalid: " + reason)

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def load_scenarios(path):
    with Path(path).open(newline="", encoding="utf-8-sig") as f:
        data=list(csv.DictReader(f))
    require(len(data)==1024, "scenario count must be 1024")
    ids=set()
    clean=[]
    for r in data:
        i=int(r["scenario_id"])
        require(i not in ids, "duplicate scenario ID")
        ids.add(i)
        winner=r["highest_mean_policy"].split("_")[0]
        require(winner in POLICIES, "unsupported winner")
        names=["budget_mult","diagnostic_noise_sd"]
        for p in POLICIES:
            names += [p+"_cost_usd",p+"_benefit_index",p+"_covered"]
        values={n:float(r[n]) for n in names}
        require(all(math.isfinite(v) for v in values.values()),"finite scenario values")
        require(values["budget_mult"]>0 and values["diagnostic_noise_sd"]>=0,
                "invalid budget or noise")
        for p in POLICIES:
            require(values[p+"_cost_usd"]>=0 and values[p+"_benefit_index"]>=0
                    and 0<=values[p+"_covered"]<=1, "invalid synthetic cost/benefit/coverage")
        clean.append({"id":i,"winner":winner,**values})
    require(ids==set(range(1024)), "scenario ID sequence")
    return clean

def ranked_quartiles(rows,key):
    order=sorted(range(len(rows)),key=lambda i:(rows[i][key],rows[i]["id"]))
    result=[0]*len(rows)
    for rank,i in enumerate(order):
        result[i]=rank//256+1
    require(Counter(result)==Counter({1:256,2:256,3:256,4:256}),
            "quartile sizes")
    return result

def build(root=Path(".")):
    root=Path(root)
    original=base.build_data(root)
    path=root/SCENARIOS
    rows=load_scenarios(path)
    audit=json.loads((root/"reports/hpc_robustness_v0.4/audit.json").read_text("utf-8"))
    require(sha(path)==audit["exported_csv_sha256"],"scenario source SHA256")
    budgets=ranked_quartiles(rows,"budget_mult")
    noises=ranked_quartiles(rows,"diagnostic_noise_sd")
    triples=Counter()
    by_budget=Counter()
    by_winner=Counter()
    for i,r in enumerate(rows):
        key=(budgets[i],r["winner"],noises[i])
        triples[key]+=1
        by_budget[(budgets[i],r["winner"])]+=1
        by_winner[r["winner"]]+=1
    require(sum(triples.values())==1024,"joint distribution count")
    require(all(by_winner[p]==original["winner_counts"][p] for p in POLICIES),
            "winner counts must agree with phase 35")
    for row in original["budget"]:
        b=int(row["budget_quartile"])
        for p in POLICIES:
            require(by_budget[(b,p)]==int(row[p+"_winner_count"]),
                    "budget quartile counts must agree with phase 35")
    lit=json.loads((root/LITERATURE).read_text("utf-8"))
    primary=json.loads((root/PRIMARY).read_text("utf-8"))
    require((lit["n_corpus"],lit["n_sample"],
             lit["sample_classification_counts"]["include_impact_candidate"],
             primary["n_fulltext_or_document_pdf"],
             primary["n_candidates_missing_pdf"])==(381,150,28,23,5),
            "bibliography source totals")
    return {
        "domains":original["domains"],"scenarios":rows,
        "triples":triples,"winners":by_winner,"budget":by_budget,
        "lit":lit,"primary":primary,
        "source_hashes":{
            **original["input_sha256"],str(SCENARIOS):sha(path),
            str(PRIMARY):sha(root/PRIMARY),str(LITERATURE):sha(root/LITERATURE),
        },
    }

def flow_ribbon(x0,y0,x1,y1,h,color):
    d=(f"M {x0:.2f} {y0:.2f} C {x0+150:.2f} {y0:.2f},"
       f"{x1-150:.2f} {y1:.2f}, {x1:.2f} {y1:.2f}"
       f" L {x1:.2f} {y1+h:.2f} C {x1-150:.2f} {y1+h:.2f},"
       f"{x0+150:.2f} {y0+h:.2f}, {x0:.2f} {y0+h:.2f} Z")
    return f'<path d="{d}" fill="{color}" fill-opacity="0.32"/>'

def three_field(data):
    C=data["triples"]
    scale=0.53
    positions={}
    for col,keys,ns in [
        ("B",range(1,5),[256]*4),
        ("W",POLICIES,[data["winners"][p] for p in POLICIES]),
        ("N",range(1,5),[256]*4),
    ]:
        gap=19
        total=sum(ns)*scale+gap*(len(ns)-1)
        y=245+(650-total)/2
        for key,n in zip(keys,ns):
            positions[(col,key)]=(y,n*scale,n)
            y+=n*scale+gap
    # Allocate each real (budget, winner, noise) joint segment in each node.
    left={}
    for b in range(1,5):
        cursor=positions[("B",b)][0]
        for w in POLICIES:
            for n in range(1,5):
                if C[(b,w,n)]:
                    left[(b,w,n)]=cursor
                    cursor+=scale*C[(b,w,n)]
    mid={}
    for w in POLICIES:
        cursor=positions[("W",w)][0]
        for b in range(1,5):
            for n in range(1,5):
                if C[(b,w,n)]:
                    mid[(b,w,n)]=cursor
                    cursor+=scale*C[(b,w,n)]
    right={}
    for n in range(1,5):
        cursor=positions[("N",n)][0]
        for w in POLICIES:
            for b in range(1,5):
                if C[(b,w,n)]:
                    right[(b,w,n)]=cursor
                    cursor+=scale*C[(b,w,n)]
    xB,xW,xN=180,565,955
    parts=[
        base.text(65,181,"FIELD 1 · SIMULATED BUDGET",18,base.COLORS["muted"],700),
        base.text(450,181,"FIELD 2 · WINNING POLICY",18,base.COLORS["muted"],700),
        base.text(850,181,"FIELD 3 · DIAGNOSTIC NOISE",18,base.COLORS["muted"],700),
        base.text(65,211,"Ranked quartiles",16,base.COLORS["muted"]),
        base.text(450,211,"Highest hypothetical mean benefit",16,base.COLORS["muted"]),
        base.text(850,211,"Ranked quartiles",16,base.COLORS["muted"]),
    ]
    for (b,w,n),count in sorted(C.items()):
        h=count*scale
        color=base.COLORS[w]
        parts.append(flow_ribbon(xB+24,left[(b,w,n)],xW,mid[(b,w,n)],h,color))
        parts.append(flow_ribbon(xW+24,mid[(b,w,n)],xN,right[(b,w,n)],h,color))
    for (col,key),(y,h,count) in positions.items():
        x={"B":xB,"W":xW,"N":xN}[col]
        parts.append(base.rect(x,round(y,2),24,round(h,2),
                    base.COLORS[key] if col=="W" else base.COLORS["navy"],3))
        label=(str(key)+" · "+str(count)) if col=="W" else ("Q"+str(key)+" · "+str(count))
        if col=="B":
            parts.append(base.text(x-12,y+h/2+6,label,18,weight=700,anchor="end"))
        else:
            parts.append(base.text(x+36,y+h/2+6,label,18,weight=700))
    return base.svg_frame(
        "Three-field alluvial of simulated policy choices",
        "Budget quartile → benefit-only winner → diagnostic noise quartile",
        "1,024 joint synthetic scenarios; ribbon thickness = counts, NOT effects.",
        parts,height=1000,
    )

def tint(start,end,fraction):
    a=bytes.fromhex(start.lstrip("#"))
    b=bytes.fromhex(end.lstrip("#"))
    f=max(0,min(1,fraction))
    return "#"+"".join(f"{round(x+(y-x)*f):02X}" for x,y in zip(a,b))

def evidence_heatmap(data):
    parts=[
        base.text(70,185,"Policy domain",21,weight=700),
        base.text(542,185,"A · Direct",20,base.COLORS["A"],700,"middle"),
        base.text(777,185,"B · Partial",20,base.COLORS["B"],700,"middle"),
        base.text(1012,185,"C · Thematic",20,base.COLORS["navy"],700,"middle"),
    ]
    for i,r in enumerate(data["domains"]):
        y=221+i*74
        parts.append(base.text(70,y+34,r["priority_id"]+"  "+DOMAINS[r["priority_id"]],20))
        for grade,x in [("A",440),("B",675),("C",910)]:
            count=r["grade_"+grade]
            frac=count/r["total"]
            fill=tint("#EFF5FA",base.COLORS[grade],0.18+0.82*frac)
            parts.append(base.rect(x,y,205,54,fill,9))
            parts.append(base.text(x+102,y+34,
                         f"{count}  ({frac*100:.1f}%)",19,weight=700,anchor="middle"))
    parts.append(base.text(70,707,"Percentages are conditional on retrieved cases within each domain.",
                           18,base.COLORS["muted"]))
    return base.svg_frame(
        "Heatmap of documentary evidence by policy domain",
        "Selected passage-level cases; no estimate of institutional coverage",
        "Six institutional domains × grades A/B/C; all cells sum to 199 cases.",
        parts,height=855,
    )

def bubble_landscape(data):
    rows=data["scenarios"]
    maxcost=max(r[p+"_cost_usd"] for r in rows for p in POLICIES)
    maxbenefit=max(r[p+"_benefit_index"] for r in rows for p in POLICIES)
    costmax=math.ceil(maxcost/5000)*5000
    benefitmax=math.ceil(maxbenefit/0.01)*0.01
    require(costmax>0 and benefitmax>0,"nonempty synthetic axes")
    L,R,T,B=130,1100,240,674
    X=lambda v:L+(R-L)*v/costmax
    Y=lambda v:B-(B-T)*v/benefitmax
    parts=[base.text(65,179,"4,096 modeled policy–scenario results (4 strategies × 1,024 scenarios)",
                     18,base.COLORS["muted"])]
    for i in range(6):
        c=costmax*i/5
        x=X(c)
        parts.append(base.line(round(x,2),T,round(x,2),B,base.COLORS["line"],1,"4 6"))
        parts.append(base.text(x,B+31,f"USD {c/1000:,.0f}k",16,
                               base.COLORS["muted"],anchor="middle"))
        benefit=benefitmax*i/5
        y=Y(benefit)
        parts.append(base.line(L,round(y,2),R,round(y,2),base.COLORS["line"],1,"4 6"))
        parts.append(base.text(L-16,round(y+5,2),f"{benefit:.3f}",16,
                               base.COLORS["muted"],anchor="end"))
    for p in POLICIES:
        for r in rows:
            coverage=r[p+"_covered"]
            parts.append(
                f'<circle cx="{X(r[p+"_cost_usd"]):.2f}" '
                f'cy="{Y(r[p+"_benefit_index"]):.2f}" '
                f'r="{1.6+2.8*math.sqrt(coverage):.2f}" '
                f'fill="{base.COLORS[p]}" fill-opacity="0.14"/>'
            )
    for i,p in enumerate(POLICIES):
        costs=sorted(r[p+"_cost_usd"] for r in rows)
        benefits=sorted(r[p+"_benefit_index"] for r in rows)
        cm=(costs[511]+costs[512])/2
        bm=(benefits[511]+benefits[512])/2
        parts.append(base.dot(round(X(cm),2),round(Y(bm),2),9,
                              base.COLORS[p],base.COLORS["white"]))
        parts.append(base.text(145+i*265,218,p+" · "+NAMES[p],17,base.COLORS[p],700))
    parts.append(base.text(
        615,750,"ILLUSTRATIVE COST (USD) — ASSUMED, NOT OBSERVED",
        19,weight=700,anchor="middle"))
    parts.append(base.text(
        65,805,"Coverage key (2.5× enlarged):",16,base.COLORS["muted"]))
    for x, fraction in [(495,0.25),(695,0.50),(890,1.0)]:
        # The key enlarges the same underlying radius function to remain legible
        # without changing any of the 4,096 scenario points.
        key_radius=2.5*(1.6+2.8*math.sqrt(fraction))
        parts.append(base.dot(x,799,round(key_radius,2),base.COLORS["muted"]))
        parts.append(base.text(
            x+22,805,f"{fraction*100:.0f}%",17,base.COLORS["navy"],700))
    parts.append(base.text(
        615,832,"Outlined dots mark policy-specific median cost and benefit",
        15,base.COLORS["muted"],anchor="middle"))
    return base.svg_frame(
        "Three-variable synthetic policy landscape",
        "Horizontal: assumed cost · Vertical: benefit index · Bubble: modeled coverage",
        "P0 omitted (fixed zero by design). Neither costs nor effects are observed UTN data.",
        parts,height=950,
    )

def literature_path(data):
    stages=[
        ("DISCOVERED",381,"Exploratory OpenAlex","#356FA6"),
        ("SAMPLED",150,"Rank-stratified sample","#177E89"),
        ("IMPACT CANDIDATES",28,"Preliminary screening","#B28C52"),
        ("PDFs AUDITED",23,"Source verification","#8068A8"),
    ]
    parts=[
        base.text(65,191,"381 → 150 denotes probability sampling, not screening exclusions.",
                  20,base.COLORS["muted"]),
        base.text(65,221,"The remaining 231 records were not all independently screened.",
                  19,base.COLORS["muted"]),
    ]
    for i,(title,n,sub,color) in enumerate(stages):
        x=65+i*288
        parts.extend([
            base.rect(x,280,246,191,base.COLORS["light"],13),
            base.rect(x,280,246,9,color,4),
            base.text(x+16,329,title,17,color,700),
            base.text(x+16,397,n,52,weight=700),
            base.text(x+16,439,sub,15,base.COLORS["muted"]),
        ])
        if i<3:
            parts += [base.line(x+250,369,x+283,369,color,3),
                      base.text(x+265,358,"›",28,color,700,"middle")]
    parts.extend([
        base.rect(65,531,535,106,"#FFF5EA",12),
        base.text(84,566,"5 candidate publications lack source PDFs",19,weight=700),
        base.text(84,599,"2 DOI/source identities require reconciliation",18,base.COLORS["muted"]),
        base.rect(619,531,515,106,"#EAF3F7",12),
        base.text(638,566,"0 qualified causal effect estimates",20,weight=700),
        base.text(638,599,"Formal risk-of-bias review not completed",17,base.COLORS["muted"]),
    ])
    return base.svg_frame(
        "Exploratory evidence: sampling and source audit",
        "381 discovery records → 150 reviewed → 28 candidates → 23 source documents",
        "Not a PRISMA review, exhaustive screening, or causal meta-analysis.",
        parts,height=785,
    )

FIGURES={
    "FIGURE_5_THREE_FIELD_ALLUVIAL.svg":three_field,
    "FIGURE_6_DOCUMENTARY_HEATMAP.svg":evidence_heatmap,
    "FIGURE_7_SYNTHETIC_BUBBLE_LANDSCAPE.svg":bubble_landscape,
    "FIGURE_8_EXPLORATORY_LITERATURE_FLOW.svg":literature_path,
}
CAPTIONS="""# UTN-PEDLAB — Additional publication figure captions

**Figure 5. Three-field alluvial.** The genuine joint distribution of
1,024 PUBLIC synthetic scenarios connects ranked budget-multiplier quartile,
the policy with highest *hypothetical benefit only* (P1–P4), and ranked
diagnostic-noise quartile. Each scenario contributes to exactly one triple.
Ribbon width represents scenario frequency, never institutional outcomes.
No policy optimization or causal improvement is claimed.

**Figure 6. Documentary heatmap.** Six prespecified pedagogical policy
domains crossed with the A/B/C grade assigned to 199 selected passage-level
retrieval cases. Cells contain counts and within-domain percentages.
This selected sample cannot estimate university-wide action coverage.

**Figure 7. Three-variable synthetic bubble landscape.** 4,096 policy–scenario
evaluations of four simulated active policies: horizontal position is assumed
cost (USD), vertical position is assumed benefit index, and symbol radius
scales with modeled instructor coverage. Outlined dots locate medians for
each policy (marginal medians, not necessarily one simulated observation).
P0 is omitted as its cost and benefit are both fixed at zero by construction.
No observed UTN teaching outcomes, expenditures or causal effects are shown.

**Figure 8. Bibliographic source-audit path.** 381 exploratory OpenAlex records
were collected; 150 were selected by a rank-stratified sample and coded.
Twenty-eight of the screened records are impact candidates, of which 23
had source PDFs/documents available for audit. The 381 to 150 transition
denotes SAMPLING and must not be represented as 231 exclusions.
Two DOI conflicts and five missing PDFs remain. This is NOT PRISMA and
cannot support effect-size meta-analysis or empirical simulation calibration.

All figures are resolution-independent SVG and use public nonsensitive
sources only. Source hashes and counts accompany the figures.
"""

def generate(data,out=OUT):
    out=Path(out)
    if out.exists():
        raise FileExistsError("Refuse to overwrite advanced visualizations")
    out.mkdir(parents=True,exist_ok=False)
    files={}
    for filename,make in FIGURES.items():
        image=make(data)
        require("<svg " in image and "</svg>" in image and "UTN-PEDLAB" in image,
                "SVG structural check "+filename)
        (out/filename).write_text(image,encoding="utf-8")
        files[filename]=sha(out/filename)
    alluvial=[
        {"budget_quartile":b,"benefit_only_winning_policy":p,
         "diagnostic_noise_quartile":n,"synthetic_scenario_count":data["triples"][(b,p,n)]}
        for b in range(1,5) for p in POLICIES for n in range(1,5)
        if data["triples"][(b,p,n)]>0
    ]
    bubbles=[]
    for p in POLICIES:
        r=data["scenarios"]
        cost=sorted(x[p+"_cost_usd"] for x in r)
        benefit=sorted(x[p+"_benefit_index"] for x in r)
        covered=sorted(x[p+"_covered"] for x in r)
        median=lambda x:(x[511]+x[512])/2
        bubbles.append({
            "policy":p,"synthetic_evaluations":1024,
            "median_illustrative_cost_usd":median(cost),
            "median_hypothetical_benefit_index":median(benefit),
            "median_modeled_coverage_fraction":median(covered),
        })
    for filename,rows in [
        ("TABLE_6_JOINT_THREE_FIELD_COUNTS.csv",alluvial),
        ("TABLE_7_SYNTHETIC_BUBBLE_SUMMARY.csv",bubbles),
    ]:
        (out/filename).write_bytes(base.csv_bytes(rows))
        files[filename]=sha(out/filename)
    (out/"ADDITIONAL_FIGURE_CAPTIONS.md").write_text(CAPTIONS,encoding="utf-8")
    files["ADDITIONAL_FIGURE_CAPTIONS.md"]=sha(out/"ADDITIONAL_FIGURE_CAPTIONS.md")
    audit={
        "status":"ADVANCED PUBLIC-ONLY FIGURES; NONCAUSAL SYNTHETIC AND SAMPLE-CONDITIONAL",
        "synthetic_joint_scenarios":1024,
        "synthetic_policy_scenario_points":4096,
        "documentary_retrieval_cases":199,
        "exploratory_literature_records":381,
        "reviewed_literature_sample":150,
        "impact_candidates":28,
        "source_documents_audited":23,
        "input_sha256":data["source_hashes"],
        "artifact_sha256":files,
        "read_private_records":False,
        "observed_teacher_student_effects":0,
        "verified_full_P_A_I_triads":0,
        "limitations":[
            "Alluvial shows true synthetic scenario three-field joint frequencies; not invented institutional P-A-I links",
            "Bibliometric author-keyword-journal triplets are not available in public project sources",
            "Heatmap denominator comprises 199 selected cases; not whole-university coverage",
            "Bubble landscape shows hypothetical model outputs, not observed UTN costs or effects",
            "The literature study is exploratory and rank-stratified, not a PRISMA review",
        ],
    }
    (out/"audit.json").write_text(json.dumps(audit,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("SUCCESS: four additional vector figures; two source-grounded tables")
    print("1,024 joint synthetic scenarios | 4,096 illustrative policy points")
    print("PRIVATE RECORDS READ: 0")
    print("OUTPUT:",out)
    return audit

def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",default=str(OUT))
    args=parser.parse_args()
    generate(build(),args.out)

if __name__=="__main__":
    main()
