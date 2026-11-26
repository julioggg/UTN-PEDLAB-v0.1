# UTN-PEDLAB — fase 31: cierre de 199 decisiones documentales (v2.1)

## Resultado de la verificación preliminar del CSV aportado
Los 107 registros presentan IDs únicos, páginas identificadas, rol
documental, fuente oficial, dos decisiones de revisores y adjudicación
final registrada. Los 107 IDs coinciden exactamente con los acuerdos
provisionales del ZIP privado de fase 29. No se alteraron las etiquetas
originales de A/B, ni la fuente/URL/página de cada caso.

Los 107 nuevos casos:
- Grado A: 19
- Grado B: 14
- Grado C: 74
- Grado D/U: 0
- Dos indicadores pasan de B preliminar a C final, por ausencia de medida.
- 29 casos OCR: 2 con cita literal certificada; 27 sin certificado
  de equivalencia literal exacta de la transcripción OCR. El adjudicador
  declara haber consultado la página física en los 107 casos.

Los 92 casos de fase 29 permanecen inalterados (A20/B12/C60).
Por tanto, la distribución DOCUMENTAL FINAL de 199 casos es:
- A: 39
- B: 26
- C: 134
- D/U: 0

Por rol documental:
- Prioridades (65): A29 / B14 / C22.
- Acciones reportadas (67): A8 / B8 / C51.
- Indicadores reportados (67): A2 / B4 / C61.

IMPORTANTE: 39 casos A NO equivalen a 39 prácticas docentes demostradas.
Una clasificación final de fuente no verifica el enlace entre
documentos ni demuestra efectos reales del laboratorio.

## Subir paquete privado para CEDIA
Descarga de ChatGPT:

    UTN_PEDLAB_FASE31_107_DECISIONES_FINALES_PRIVADO.zip

Subir el ZIP SIN extraer mediante JupyterLab a:

    $HOME/UTN-PEDLAB-v0.1/results/utn_document_validation_v1.6/

Ya deben existir en CEDIA:
- UTN_PEDLAB_ADJUDICACION_199_IMPORTAR_CEDIA_v1.9.zip
- MASTER_CANDIDATOS_PRIVADO.csv

## Ejecutar en Singularity (CPU suficiente)

    cd "$HOME/UTN-PEDLAB-v0.1"
    git pull --ff-only
    bash hpc/31_import_utn_final_107.sh

El importador verifica:
- hash exacto de ambos ZIP y del nuevo CSV fuente;
- 199 identidades en el master CEDIA;
- coincidencia de las 107 decisiones con la clase preliminar exacta;
- fuente, prioridad, rol, título, URL, página física y texto del caso;
- validez de grades A/B/C/D/U, significado del grado A y justificación;
- registro explícito de la validación visual y de OCR literal;
- preservación de las 92 adjudicaciones anteriores.

Genera:
- PRIVADO: results/utn_document_validation_v1.6/
    ADJUDICACION_FINAL_199_PRIVADO.csv
- PÚBLICO, SOLO agregados:
    reports/utn_document_validation_v2.1/audit.json
    reports/utn_document_validation_v2.1/README.md

## Comprobar y publicar solo cifras agregadas

    git add reports/utn_document_validation_v2.1/
    git diff --cached --name-only
    git commit -m "Add final aggregate documentary review audit for 199 UTN cases"
    git push origin main

No subir los dos ZIP, formularios de evaluadores, notas de campo,
textos PDF/OCR, archivos individuales ni la matriz de 199 filas.
Los datos de revisión seguirán privados en results/.

## Limitaciones científicas que deben quedar en el artículo
- Estas son 199 unidades de recuperación prioridad×rol×fragmento,
  no 199 políticas, acciones o mediciones diferentes.
- Los 27 fragmentos OCR nuevos con flag NO y los 14 antiguos
  sin certificación explícita de citas literales no pueden citarse
  entre comillas usando la transcripción como fuente verificada.
- El registro de cotejo visual fue proporcionado por el adjudicador;
  el importador NO inspecciona las 7 fuentes PDF visualmente.
- El informe de una actividad no demuestra implementación práctica
  observada de una política, ni calidad docente o resultado causal.
- El modelo institucional 2026 no puede constatarse implementado
  a partir de los informes 2024-25.
- El conjunto de siete PDF es una línea de base documental acotada,
  no un censo del sistema de aseguramiento de la UTN.
- Kappa de Cohen 0.521524 corresponde a las 199 decisiones iniciales
  independientes de A/B, NO a la concordancia de la adjudicación final.
- La comparación léxica/E5 todavía requiere controlar duplicación
  temática entre pasajes y justificar cualquier métrica de precisión.
- No se ha auditado aún un conjunto de tríadas P–A–I completas,
  ni deduplicado eventos/indicadores; no inventar enlaces.

SIGUIENTE: construir catálogo de evidencias de grado A/B,
agrupar por evento/indicador único, analizar cobertura por prioridad
y fechar cada relación antes de construir Sankey o heatmap final.
