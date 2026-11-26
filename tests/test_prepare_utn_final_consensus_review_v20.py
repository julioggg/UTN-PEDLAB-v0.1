import csv
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from pedlab import prepare_utn_final_consensus_review_v20 as phase
from pedlab import import_utn_adjudication_v19 as previous

class Phase30FinalConsensusTests(unittest.TestCase):
    def fixtures(self):
        records=[];master={}
        for i in range(199):
            is_pre=i>=92
            role=("priority","action","indicator")[i%3]
            grade="A" if i%5==0 else ("B" if i%5==1 else "C")
            kind={"priority":"policy_priority","action":"reported_action",
                  "indicator":"reported_metric"}[role]
            rid="UTN-TEST%03d"%i
            ocr="yes_unverified" if (is_pre and i<121) else "no_native"
            row={
                "case_id":rid,"priority_id":"P01","priority_name":"Teacher evaluation",
                "requested_evidence_role":role,"official_source_url":"https://www.utn.edu.ec/p.pdf",
                "PDF_physical_page":str(i%9+1),"source_is_OCR":ocr,
                "grade_reviewer_A":grade,"grade_reviewer_B":grade,
                "type_reviewer_A":kind,"type_reviewer_B":kind,
                "source_matches_A":"no" if i==150 else "yes",
                "source_matches_B":"yes",
                "adjudication_status":previous.STATUS_PRE if is_pre else previous.STATUS_ADJ,
                "final_grade":"" if is_pre else grade,
                "final_evidence_kind":"" if is_pre else kind,
                "adjudication_rationale":"" if is_pre else "Original source checked",
                "visual_source_check":"" if is_pre else "yes",
                "preliminary_consensus_grade":grade if is_pre else "",
                "preliminary_consensus_evidence_kind":kind if is_pre else "",
            }
            records.append(row)
            master[rid]={
                "case_id":rid,"source_text_full":"Relevant original institutional source content: "+str(i)+" " * 31,
                "official_source_title":"UTN Source","official_source_url":row["official_source_url"],
                "priority_id":row["priority_id"],"priority_name":row["priority_name"],
                "requested_evidence_role":role,"PDF_physical_page":row["PDF_physical_page"],
                "source_is_OCR":ocr,
            }
        return records,master

    def test_107_and_zero_autofilled_final_labels(self):
        rows,master=self.fixtures()
        packet=phase.prepare_preliminary(rows,master)
        self.assertEqual(len(packet),107)
        self.assertEqual(len({r["case_id"] for r in packet}),107)
        self.assertTrue(all(not r[k] for r in packet for k in phase.EDITABLE_FIELDS))
        self.assertTrue(all(r["case_id"] not in {x["case_id"] for x in rows[:92]} for r in packet))
        self.assertEqual(sum(r["source_is_OCR"]=="yes_unverified" for r in packet),29)
        self.assertEqual(sum("CITA_O_PAGINA_DUDOSA" in r["priority_review_flag"] for r in packet),1)

    def test_reject_invalid_agreement_and_missing_passage(self):
        rows,master=self.fixtures()
        rows[92]["grade_reviewer_B"]="U"
        with self.assertRaises(ValueError): phase.prepare_preliminary(rows,master)
        rows,master=self.fixtures()
        master[rows[92]["case_id"]]["source_text_full"]=""
        with self.assertRaises(ValueError): phase.prepare_preliminary(rows,master)

    def test_csv_handles_untrusted_pdf_formula_and_utf8(self):
        rows,master=self.fixtures()
        packet=phase.prepare_preliminary(rows,master)
        packet[0]["excerpt_private_for_page_check"]="=SUM(1+2)"
        data=phase.serialize_csv(packet)
        converted=list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))
        self.assertEqual(len(converted),107)
        self.assertEqual(set(converted[0]),set(phase.SHEET_FIELDS))
        self.assertEqual(converted[0]["excerpt_private_for_page_check"],"'=SUM(1+2)")

    def test_private_zip_not_overwritten_and_public_audit_aggregated(self):
        records,master=self.fixtures()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with patch.object(phase,"load_bundle",return_value=(records,{})),\
                 patch.object(phase,"csv_master",return_value=master),\
                 patch.object(phase,"compare_master",return_value=True):
                result=phase.package(
                    private_root=root/"private",output_root=root/"download",
                    public_root=root/"report")
                self.assertEqual(result["preliminary_cases_to_verify"],107)
                self.assertEqual(result["preliminary_cases_with_OCR"],29)
                self.assertEqual(result["already_final_adjudications_unmodified"],92)
                self.assertEqual(result["final_grade_fields_prefilled"],0)
                self.assertNotIn("UTN-TEST",json.dumps(result))
                with ZipFile(root/"download"/phase.PACKET_NAME) as z:
                    self.assertIsNone(z.testzip())
                    table=list(csv.DictReader(io.StringIO(
                        z.read(phase.CSV_NAME).decode("utf-8-sig"))))
                    self.assertEqual(len(table),107)
                    self.assertTrue(all(not r["final_grade"] for r in table))
                with self.assertRaises(FileExistsError):
                    phase.package(root/"private",root/"download",root/"report")

if __name__=="__main__":
    unittest.main()
