# Fase 30: verificación final de los 107 acuerdos preliminares (v2.0)

En la fase 29 se comprobó que los 199 casos coincidían exactamente
con la matriz maestra de fase 27; se documentaron **92 adjudicaciones
finales**, y otros **107 casos** tenían igual grado y tipo de evidencia
de ambos evaluadores, pero carecían de verificación final independiente.

No se deben sumar los 107 a los 92 como si fueran adjudicados.

## Preparación automática (sin GPU, no repite OCR ni E5)

    cd "$HOME/UTN-PEDLAB-v0.1"
    git pull --ff-only
    bash hpc/30_prepare_utn_final_consensus_review.sh

Genera EN PRIVADO:
    $HOME/PEDLAB_PARA_DESCARGAR_UTN_FASE30/UTN_PEDLAB_107_ACUERDOS_PENDIENTES_VERIFICACION_FINAL.zip

Contiene:
- Guía española para adjudicador final.
- CSV con los 107 consensos preliminares, ordenados para atención
  prioritaria: problemas de cita/página, fuente OCR y grado A/A.
- Campos de decisión FINAL en blanco, sin autocompletar.
- Documento oficial, página física y texto de contexto para contraste.

## Responsable de revisión
El adjudicador debe consultar los PDF oficiales originales compartidos
anteriormente y verificar *cada uno* de los 107 casos. Si falta un
documento concreto del universo de siete fuentes oficiales, debe
acceder a su URL oficial que figura en el formulario.

Para cada caso completar:
- original_pdf_page_checked_FINAL = yes / no
- ocr_exact_quote_verified_FINAL = yes / no / not_applicable
- final_grade = A / B / C / D / U
- final_evidence_kind = policy_priority / planned_target / reported_action /
  reported_metric / direct_classroom_practice / student_outcome /
  other / unclear
- final_decision_rationale: razón concreta verificable
- final_source_page_or_visual_evidence: página y prueba documental
- final_review_status: VERIFIED_FINAL / RETURN_FOR_REVIEW

Si un caso es imposible de comprobar, clasificarlo U y devolverlo
para una auditoría adicional. No inventar una decisión afirmativa.

## Integridad y seguridad
No se modifican las decisiones de los evaluadores ni las 92
adjudicaciones ya registradas; las 107 siguen preliminares
hasta que se devuelva una verificación final firmada por adjudicador.

Los ZIP de revisión contienen fragmentos y evaluaciones:
no publicarlos en GitHub ni enviarlos a personas no autorizadas.

Después de la revisión humana, se podrá crear un importador para
los 107 casos respondidos, comprobar contra la fase 29 y publicar
solo cifras agregadas con deduplicación por acción/indicador.

Una correspondencia temática no demuestra implementación real del
Modelo Educativo 2026, ni competencia pedagógica, ni un efecto
causal sobre el aprendizaje.
