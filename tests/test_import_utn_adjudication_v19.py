"""Regression tests for private source-matched adjudication import."""
import csv
import io
import json
import tempfile
import unittest
from pathlib import Path
from pedlab import import_utn_adjudication_v19 as m

def row(i,adjudicated):
    pr="P%02d"%(i%6+1)
    role=("priority","action","indicator")[i%3]
    grade="A" if i%4==0 else ("B" if i%4==1 else "C")
    if role=="priority": kind="policy_priority"
    elif role=="action":kind="reported_action"
    else:kind="reported_metric"
    result={
        "case_id":"UTN-test-%03d"%i,"priority_id":pr,"priority_name":pr,
        "requested_evidence_role":role,
        "official_source_url":"https://www.utn.edu.ec/fake%d.pdf"%i,
        "PDF_physical_page":str(i+1),"source_is_OCR":"yes_unverified" if i%5==0 else "no_native",
        "grade_reviewer_A":grade,"grade_reviewer_B":grade,
        "type_reviewer_A":kind,"type_reviewer_B":kind,
        "source_matches_A":"yes","source_matches_B":"yes",
        "adjudication_status":m.STATUS_ADJ if adjudicated else m.STATUS_PRE,
        "final_grade":grade if adjudicated else "",
        "final_evidence_kind":kind if adjudicated else "",
        "adjudication_rationale":"Source page checked by adjudicator" if adjudicated else "",
        "visual_source_check":"Original PDF page checked" if adjudicated else "",
        "preliminary_consensus_grade":"" if adjudicated else grade,
        "preliminary_consensus_evidence_kind":"" if adjudicated else kind
    }
    return result

def records():
    return [row(i,i<92) for i in range(199)]

def master(rows):
    result={}
    for i,row in enumerate(rows):
        result[row["case_id"]]={
            "case_id":row["case_id"],
            "priority_id":row["priority_id"],
            "priority_name":row["priority_name"],
            "requested_evidence_role":row["requested_evidence_role"],
            "official_source_url":row["official_source_url"],
            "PDF_physical_page":row["PDF_physical_page"],
            "source_is_OCR":row["source_is_OCR"],
            "retrieved_lexical":str(i<90).lower(),
            "retrieved_e5":str(45<=i<135).lower(),
            "audit_control":str(i>=163).lower(),
        }
    return result

class UTNAdjudicationImportTests(unittest.TestCase):
    def test_all_199_cases_and_grade_roles(self):
        rows=records()
        for r in rows:self.assertIn(m.review_decision(r),(m.STATUS_ADJ,m.STATUS_PRE))
        mm=master(rows)
        self.assertTrue(m.compare_master(rows,mm))
        summary=m.summarize(rows,mm,"f"*64)
        self.assertEqual(summary["total_cases"],199)
        self.assertEqual(summary["adjudicated_cases"],92)
        self.assertEqual(summary["preliminary_consensus_cases"],107)
        self.assertEqual(summary["phase27_engine_source_membership_counts"]["lexical"],90)
        self.assertEqual(summary["phase27_engine_source_membership_counts"]["e5"],90)
        self.assertEqual(summary["policy_action_indicator_triads_validated"],False)

    def test_preliminary_must_never_become_final(self):
        r=row(101,False)
        r["final_grade"]="A"
        with self.assertRaises(ValueError):
            m.review_decision(r)

    def test_adjudication_requires_documentation(self):
        r=row(2,True)
        r["adjudication_rationale"]=""
        with self.assertRaises(ValueError):m.review_decision(r)

    def test_grade_a_requires_matching_role(self):
        r=row(0,True)
        r["final_evidence_kind"]="reported_metric"
        with self.assertRaises(ValueError):m.review_decision(r)

    def test_source_id_identity_must_match_master(self):
        rows=records()
        mm=master(rows)
        rows[0]["official_source_url"]="https://www.utn.edu.ec/altered.pdf"
        with self.assertRaisesRegex(ValueError,"mismatch"):
            m.compare_master(rows,mm)

    def test_read_csv_rejects_duplicate_case_ids(self):
        rows=records()
        rows[1]["case_id"]=rows[0]["case_id"]
        data=io.StringIO(newline="")
        w=csv.DictWriter(data,fieldnames=list(m.FIELDS))
        w.writeheader();w.writerows(rows)
        with self.assertRaises(ValueError):
            m.read_rows(data.getvalue().encode("utf-8-sig"))

    def test_cohen_kappa_handles_identical_reviewers(self):
        observed,kappa=m.cohen_kappa(records())
        self.assertEqual(observed,1.0)
        self.assertEqual(kappa,1.0)

    def test_private_master_csv_import(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"master.csv"
            rows=list(master(records()).values())
            fields=list(rows[0])
            with path.open("w",encoding="utf8",newline="") as f:
                writer=csv.DictWriter(f,fieldnames=fields)
                writer.writeheader();writer.writerows(rows)
            self.assertEqual(len(m.csv_master(path)),199)

if __name__=="__main__":
    unittest.main()
