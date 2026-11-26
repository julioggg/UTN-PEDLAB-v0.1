import hashlib
import unittest
from pedlab.import_public_utn_ocr_v15 import verify_ocr_records,extend_existing_pages,EXPECTED_SOURCES

class OCRSourceTests(unittest.TestCase):
    def rows(self):
        data=[]
        for sid,(n,h) in EXPECTED_SOURCES.items():
            for page in range(1,n+1):
                txt="Aprendizaje universitario y estrategias docentes "*7
                data.append({"source_id":sid,"pdf_page":page,
                    "source_pdf_sha256":h,
                    "manual_validation_status":"PENDING_HUMAN_VALIDATION",
                    "ocr_language":"spa","ocr_text":txt,
                    "ocr_text_sha256":hashlib.sha256(txt.encode("utf8")).hexdigest()})
        return data

    def test_original_and_page_coverage(self):
        self.assertEqual(verify_ocr_records(self.rows()),{"MODELO_2026":22,"INSTRUCTIVO_2024":15})

    def test_reject_duplicate_and_modified_text(self):
        data=self.rows()
        data[1]["pdf_page"]=1
        with self.assertRaises(ValueError):verify_ocr_records(data)
        data=self.rows()
        data[0]["ocr_text"]="OCR altered"
        with self.assertRaises(ValueError):verify_ocr_records(data)

    def test_cannot_claim_human_validation(self):
        data=self.rows()
        data[0]["manual_validation_status"]="VALIDATED"
        with self.assertRaises(ValueError):verify_ocr_records(data)

    def test_merge_is_idempotent_and_preserves_original_actions(self):
        data=self.rows()
        registry={"sources":[
            {"id":"MODELO_2026","reference_year":2026,"roles":["priority"]},
            {"id":"INSTRUCTIVO_2024","reference_year":2024,"roles":["normative_rule"]}]}
        original=[
           {"source_id":"PEDI_2025_2029","year":2025,"roles":["priority"],
             "page":1,"word_offset":0,"text":"Strategic plan"},
           {"source_id":"RC_2025","year":2025,
             "roles":["reported_action","observed_indicator"],
             "page":2,"word_offset":0,"text":"Official reported activities"}]
        merged,n,old_count=extend_existing_pages(original,data,registry)
        self.assertEqual(old_count,2)
        self.assertGreaterEqual(sum(n.values()),37)
        self.assertTrue(any(r["source_id"]=="RC_2025" for r in merged))
        again,n2,old_count2=extend_existing_pages(merged,data,registry)
        self.assertEqual(len(merged),len(again))
        self.assertEqual(n,n2)
        self.assertEqual(old_count2,2)
if __name__=="__main__": unittest.main()
