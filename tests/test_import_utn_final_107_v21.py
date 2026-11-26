"""Regression tests for phase-31 final 199-case review merge and source provenance."""
import csv
import io
import unittest
from collections import Counter
from pedlab import import_utn_final_107_v21 as m
from pedlab.import_utn_adjudication_v19 import STATUS_ADJ, STATUS_PRE

COUNTS_PREV={
    "priority":{"A":11,"B":10,"C":8},
    "action":{"A":7,"B":2,"C":32},
    "indicator":{"A":2,"B":0,"C":20},
}
COUNTS_NEW={
    "priority":{"A":18,"B":4,"C":14},
    "action":{"A":1,"B":6,"C":19},
    "indicator":{"A":0,"B":4,"C":41},
}
KIND={"priority":"policy_priority","action":"reported_action",
      "indicator":"reported_metric"}

def fixtures():
    prior=[];final=[];master={};index=0
    for phase,counts in (("prior",COUNTS_PREV),("new",COUNTS_NEW)):
        counter=0;ocr_count=14 if phase=="prior" else 29
        for role,gradecounts in counts.items():
            for grade,n in gradecounts.items():
                for j in range(n):
                    caseid="UTN-SYN-%04d"%index;index+=1
                    is_ocr=counter<ocr_count;counter+=1
                    raw_kind=KIND[role] if grade in ("A","B") else "other"
                    old_grade=grade
                    if phase=="new" and role=="indicator" and grade=="C" and j<2:
                        old_grade="B"
                    prev={
                        "case_id":caseid,"priority_id":"P01",
                        "priority_name":"Source analysis",
                        "requested_evidence_role":role,
                        "official_source_url":"https://www.utn.edu.ec/a.pdf",
                        "PDF_physical_page":"3",
                        "source_is_OCR":"yes_unverified" if is_ocr else "no_native",
                        "grade_reviewer_A":old_grade,"grade_reviewer_B":old_grade,
                        "type_reviewer_A":raw_kind,"type_reviewer_B":raw_kind,
                        "source_matches_A":"yes","source_matches_B":"yes",
                        "adjudication_status":STATUS_ADJ if phase=="prior" else STATUS_PRE,
                        "final_grade":grade if phase=="prior" else "",
                        "final_evidence_kind":raw_kind if phase=="prior" else "",
                        "adjudication_rationale":"Original document visually checked" if phase=="prior" else "",
                        "visual_source_check":"Official PDF physical page three" if phase=="prior" else "",
                        "preliminary_consensus_grade":"" if phase=="prior" else old_grade,
                        "preliminary_consensus_evidence_kind":"" if phase=="prior" else raw_kind,
                    }
                    prior.append(prev)
                    master[caseid]={
                        "priority_id":"P01","priority_name":"Source analysis",
                        "requested_evidence_role":role,
                        "official_source_title":"UTN official document",
                        "official_source_url":prev["official_source_url"],
                        "PDF_physical_page":"3",
                        "source_is_OCR":prev["source_is_OCR"],
                        "source_text_full":"Official university text with documented policy or evidence. "+str(index)
                    }
                    if phase=="new":
                        done={
                            "case_id":caseid,
                            "priority_id":"P01","priority_name":"Source analysis",
                            "requested_evidence_role":role,
                            "official_source_title":"UTN official document",
                            "official_source_url":prev["official_source_url"],
                            "PDF_physical_page":"3",
                            "source_is_OCR":prev["source_is_OCR"],
                            "excerpt_private_for_page_check":master[caseid]["source_text_full"][:1200],
                            "reviewer_A_grade":old_grade,"reviewer_B_grade":old_grade,
                            "reviewer_A_evidence_kind":raw_kind,
                            "reviewer_B_evidence_kind":raw_kind,
                            "reviewer_A_source_matches":"yes",
                            "reviewer_B_source_matches":"yes",
                            "preliminary_consensus_grade":old_grade,
                            "preliminary_consensus_evidence_kind":raw_kind,
                            "original_pdf_page_checked_FINAL":"yes",
                            "ocr_exact_quote_verified_FINAL":"no" if is_ocr else "not_applicable",
                            "final_grade":grade,"final_evidence_kind":KIND[role] if grade=="A" else raw_kind,
                            "final_decision_rationale":"Adjudicator checked the original page and context",
                            "final_source_page_or_visual_evidence":"Physical page 3 of official original PDF",
                            "final_review_status":"VERIFIED_FINAL",
                        }
                        done["priority_review_flag"]=m.expected_flags(done)
                        final.append(done)
    assert len(prior)==199 and len(final)==107
    assert sum(x["source_is_OCR"]=="yes_unverified" for x in prior)==43
    # Only two of the 29 new OCR cases certify exact literal quotation.
    count=0
    for row in final:
        if row["source_is_OCR"]=="yes_unverified" and count<2:
            row["ocr_exact_quote_verified_FINAL"]="yes";count+=1
    assert count==2
    # Phase 27 master has exactly 90 cases in each retrieval engine plus 36 controls.
    for i,r in enumerate(prior):
        caseid=r["case_id"]
        master[caseid]["retrieved_lexical"]=str(i<90).lower()
        master[caseid]["retrieved_e5"]=str(45<=i<135).lower()
        master[caseid]["audit_control"]=str(i>=163).lower()
    return final,prior,master

class Phase31ReviewTests(unittest.TestCase):
    def test_all_199_final_and_no_changes_to_prior_92(self):
        final,previous,master=fixtures()
        combined=m.validate_and_combine(final,previous,master)
        self.assertEqual(len(combined),199)
        for i in range(92):
            for key,value in previous[i].items():
                self.assertEqual(combined[i][key],value)
        report=m.aggregate(combined,master)
        self.assertEqual((report["grades_A_direct"],report["grades_B_partial"],report["grades_C_thematic_only"]),(39,26,134))
        self.assertEqual(report["grade_distribution_by_requested_role"]["priority"],{"A":29,"B":14,"C":22})
        self.assertEqual(report["grade_distribution_by_requested_role"]["action"],{"A":8,"B":8,"C":51})
        self.assertEqual(report["grade_distribution_by_requested_role"]["indicator"],{"A":2,"B":4,"C":61})
        self.assertEqual(report["OCR_literal_quote_status"],{"no":27,"yes":2,"not_separately_recorded":14})
        self.assertEqual(report["retrieval_membership_descriptive_not_generalizable_precision"]["lexical"]["case_count"],90)
        self.assertEqual(report["retrieval_membership_descriptive_not_generalizable_precision"]["e5"]["case_count"],90)
        self.assertEqual(report["retrieval_membership_descriptive_not_generalizable_precision"]["audit_control"]["case_count"],36)
        self.assertIs(report["distinct_institutional_actions_or_indicators_deduplicated"],False)
        self.assertEqual(report["verified_policy_action_indicator_triads"],0)

    def test_ocr_noncertified_verbatim_does_not_block_documentary_grade(self):
        final,previous,master=fixtures()
        ocr=[r for r in final if r["source_is_OCR"]=="yes_unverified" and r["ocr_exact_quote_verified_FINAL"]=="no"]
        self.assertTrue(any(r["final_grade"]=="A" for r in ocr))
        item=ocr[0];original=next(r for r in previous if r["case_id"]==item["case_id"])
        self.assertTrue(m.verify_one(item,original,master[item["case_id"]]))

    def test_tampered_source_url_or_excerpt_is_rejected(self):
        final,previous,master=fixtures()
        final[0]["official_source_url"]="https://attacker.invalid/fake.pdf"
        with self.assertRaises(ValueError):m.validate_and_combine(final,previous,master)
        final,previous,master=fixtures()
        final[0]["excerpt_private_for_page_check"]="fabricated text"
        with self.assertRaises(ValueError):m.validate_and_combine(final,previous,master)

    def test_wrong_role_for_A_rejected(self):
        final,previous,master=fixtures()
        row=next(r for r in final if r["final_grade"]=="A")
        row["final_evidence_kind"]="reported_metric" if row["requested_evidence_role"]!="indicator" else "policy_priority"
        with self.assertRaises(ValueError):m.validate_and_combine(final,previous,master)

    def test_missing_visual_check_rejected(self):
        final,previous,master=fixtures()
        final[0]["original_pdf_page_checked_FINAL"]="no"
        with self.assertRaises(ValueError):m.validate_and_combine(final,previous,master)

    def test_no_automatic_label_for_missing_cases(self):
        final,previous,master=fixtures()
        with self.assertRaises(ValueError):
            m.validate_and_combine(final[:-1],previous,master)

    def test_csv_schema_is_stable_and_rejects_duplicates(self):
        final,previous,master=fixtures()
        stream=io.StringIO(newline="")
        writer=csv.DictWriter(stream,fieldnames=list(m.FINAL_FIELDS))
        writer.writeheader();writer.writerows(final)
        self.assertEqual(len(m.parse_final_csv(stream.getvalue().encode("utf-8-sig"))),107)
        final[1]["case_id"]=final[0]["case_id"]
        stream=io.StringIO(newline="")
        writer=csv.DictWriter(stream,fieldnames=list(m.FINAL_FIELDS))
        writer.writeheader();writer.writerows(final)
        with self.assertRaises(ValueError):m.parse_final_csv(stream.getvalue().encode("utf-8-sig"))

if __name__=="__main__":
    unittest.main()
