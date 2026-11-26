import hashlib
import unittest

from pedlab.verify_all_pdf_sources_v11 import (
    normalize_doi,aggregate,verify_rows,
    CSV_MAIN,CSV_RESULTS,CSV_WARNINGS,CSV_PDFS
)

def hash_bytes(b): return hashlib.sha256(b).hexdigest()
def encode(rows):
    import csv,io
    out=io.StringIO(newline="")
    writer=csv.DictWriter(out,fieldnames=list(rows[0]))
    writer.writeheader();writer.writerows(rows)
    return out.getvalue().encode("utf-8-sig")

class AllPDFSourceAuditTests(unittest.TestCase):
    def test_doi_normalization(self):
        self.assertEqual(normalize_doi("https://doi.org/10.5220/TEST."),
                         "10.5220/test")
        self.assertEqual(normalize_doi(""),"")

    def mock_inputs(self):
        missing={2,6,8,23,24}
        rows=[];pdfs=[];parts={}
        for i in range(1,29):
            yes=i not in missing
            pdf_name=f"{i:02d}_W{i}.pdf"
            pdfraw=b"%PDF-1.4\nFAKE_SAMPLE"
            rows.append({"catalogo_numero":str(i),"e5_rank":str(i),
                         "openalex_id":f"https://openalex.org/W{i}",
                         "titulo":f"Sample work {i}","doi_openalex":f"10.1234/test{i}",
                         "pdf_en_zip":"SI" if yes else "NO",
                         "coincidencia_doi":"DOI_DISCREPANTE" if i in (10,18) else "COINCIDE" if yes else "PENDIENTE_PDF",
                         "pasa_a_modelo_causal":"NO",
                         "tipo_de_evidencia":"PRE_POST_NO_CONTROL",
                         "tipo_archivo":"PDF_TEXTO_COMPLETO" if yes else "FALTA_DOCUMENTO",
                         "archivo_pdf":pdf_name if yes else ""})
            if yes:
                pdfs.append({"catalogo_numero":str(i),"openalex_id":f"https://openalex.org/W{i}",
                             "nombre_en_paquete":pdf_name,
                             "doi_en_openalex":f"10.1234/test{i}",
                             "pdf_sha256":hash_bytes(pdfraw)})
                parts["pdf/"+pdf_name]=pdfraw
        results=[{"catalogo_numero":"1","openalex_id":"https://openalex.org/W1",
                  "efecto_causal_certificado":"NO",
                  "media_pre_intervencion":"2.0","media_post_intervencion":"3.0",
                  "cambio_post_menos_pre":"1.0","media_pre_control":"",
                  "media_post_control":"","diferencia_cambios_descriptiva":""}
                 for i in range(16)]
        warnings=[{"catalogo_numero":"1","openalex_id":"https://openalex.org/W1",
                   "riesgo_sesgo_formal_completo":"NO"} for i in range(27)]
        for k,v in [(CSV_MAIN,rows),(CSV_PDFS,pdfs),(CSV_RESULTS,results),(CSV_WARNINGS,warnings)]:
            parts[k]=encode(v)
        return parts

    def test_accept_structural_audit_and_aggregate_only(self):
        parts=self.mock_inputs()
        candidates,pdfs,results,warnings=verify_rows(parts,{})
        report=aggregate(candidates,pdfs,results,warnings,"a"*64,"b"*64)
        self.assertEqual(report["n_fulltext_or_document_pdf"],23)
        self.assertEqual(report["n_candidates_missing_pdf"],5)
        self.assertEqual(report["n_doi_conflicts_between_bibliographic_metadata_and_source_pdf"],2)
        self.assertEqual(report["n_qualified_causal_policy_coefficients"],0)
        self.assertNotIn("https://openalex.org/",str(report))
        self.assertFalse(report["private_source_fulltext_exported_to_public"])

    def test_refuse_causal_conclusion(self):
        parts=self.mock_inputs()
        import csv,io
        rows=list(csv.DictReader(io.TextIOWrapper(io.BytesIO(parts[CSV_RESULTS]),encoding="utf-8-sig")))
        rows[0]["efecto_causal_certificado"]="SI"
        parts[CSV_RESULTS]=encode(rows)
        with self.assertRaises(ValueError):
            verify_rows(parts,{})

    def test_refuse_inconsistent_change(self):
        parts=self.mock_inputs()
        import csv,io
        rows=list(csv.DictReader(io.TextIOWrapper(io.BytesIO(parts[CSV_RESULTS]),encoding="utf-8-sig")))
        rows[0]["cambio_post_menos_pre"]="4.0"
        parts[CSV_RESULTS]=encode(rows)
        with self.assertRaises(ValueError):
            verify_rows(parts,{})

if __name__=="__main__":
    unittest.main()
