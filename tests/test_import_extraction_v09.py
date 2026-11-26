import csv
import io
import unittest
from pedlab.prepare_evidence_extraction import FIELDS_COMMON, GROUPS
from pedlab.import_extraction_v09 import validate_completed_rows, summarize


class CompletedEvidenceImportTests(unittest.TestCase):
    def setup_data(self):
        groups={}
        parts={}
        ids=0
        targets={"include_impact_candidate":28,
                 "include_context_candidate":62,"uncertain":22}
        for label,(name,fields) in GROUPS.items():
            rows=[]
            for _ in range(targets[label]):
                ids+=1
                row={k:"" for k in FIELDS_COMMON+fields}
                row.update({
                    "openalex_id":f"https://openalex.org/W{ids}",
                    "doi":f"https://doi.org/10.1234/{ids}",
                    "title":"Training university teachers",
                    "publication_year":"2022",
                    "type":"article",
                    "abstract_availability":"indexed_openalex",
                    "abstract_text_openalex":"Some OpenAlex abstract",
                    "e5_rank":str(ids),
                    "stratum":"high_1_50" if ids<=50 else "middle_51_200" if ids<=100 else "lower_201_381",
                    "preliminary_consolidated_label":label,
                    "original_adjudication_source":"Human adjudication",
                })
                rows.append(row)
            buffer=io.StringIO(newline="")
            writer=csv.DictWriter(buffer,fieldnames=FIELDS_COMMON+fields)
            writer.writeheader()
            writer.writerows(rows)
            parts[name]=buffer.getvalue().encode("utf-8-sig")
            groups[label]=rows
        return parts,groups

    def test_accept_completed_fields_and_keep_metadata(self):
        parts,baseline=self.setup_data()
        first_name=GROUPS["include_impact_candidate"][0]
        content=parts[first_name].decode("utf-8-sig")
        content=content.replace("Human adjudication", "Human adjudication",1)
        completed=validate_completed_rows(parts,baseline)
        self.assertEqual(sum(map(len,completed.values())),112)
        self.assertEqual(len(completed["include_impact_candidate"]),28)

    def test_immutable_title_mismatch_rejected(self):
        parts,baseline=self.setup_data()
        name=GROUPS["include_impact_candidate"][0]
        parts[name]=parts[name].replace(b"Training university teachers",b"Invented different title",1)
        with self.assertRaises(ValueError):
            validate_completed_rows(parts,baseline)

    def test_aggregate_has_no_raw_title_ids_or_abstracts(self):
        parts,baseline=self.setup_data()
        completed=validate_completed_rows(parts,baseline)
        manifest={"source_files":{key:{"sha256":"a"*64} for key in parts}}
        audit=summarize(completed,"b"*64,manifest)
        self.assertEqual(audit["records"]["impact_candidate"],28)
        self.assertEqual(audit["scientific_evidence_status"]["primary_source_pdfs_in_private_package"],0)
        self.assertFalse(audit["data_protection"]["record_level_labels_in_public_report"])
        self.assertNotIn("Training university teachers",str(audit))
        self.assertNotIn("https://openalex.org",str(audit))


if __name__=="__main__":
    unittest.main()
