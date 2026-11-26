# UTN–PEDLAB | Fase 29: importar 199 casos y adjudicaciones (v1.9)

## Estado inicial comprobado en el Excel adjunto
El libro UTN_PEDLAB_ADJUDICACION_199_RESUELTA.xlsx fue leído directamente:
- 199 casos únicos, mismos campos de evidencia que la fase 27;
- 92 casos con estado ADJUDICADO: 20 A, 12 B, 60 C;
- 107 CONCORDANCIA PRELIMINAR — VERIFICAR: 19 A/A, 16 B/B, 72 C/C;
- 43 casos basados en OCR; 14 adjudicados con comprobación visual registrada;
- 29 OCR restantes únicamente con concordancia preliminar;
- acuerdo exacto previo entre codificadores 147/199 = 73,8693%;
- kappa de Cohen previo 0,521524 (sin ponderar);
- 59 diferencias iniciales en clase de evidencia.

**ATENCIÓN:** los 107 acuerdos entre revisores NO se han convertido a
adjudicaciones finales. Los 39 casos grado A al combinar ambas clases
(20 adjudicados + 19 preliminares) NO son 39 resultados ya confirmados.
Y un caso no es una acción institucional independiente.

## ZIP privado para CEDIA
Adjunto de ChatGPT:
UTN_PEDLAB_ADJUDICACION_199_IMPORTAR_CEDIA_v1.9.zip

El ZIP contiene una copia exacta del XLSX recibido, CSV de 199 casos
normalizados, JSON con hashes SHA256 y guía de transferencia.

Es imprescindible que se suba con JupyterLab, SIN extraer, al directorio:
$HOME/UTN-PEDLAB-v0.1/results/utn_document_validation_v1.6/

## Ejecutar sin GPU
    cd "$HOME/UTN-PEDLAB-v0.1"
    git pull --ff-only
    bash hpc/29_import_utn_document_adjudication.sh

El importador verifica tres hashes SHA256 (ZIP, Excel, CSV), 199 IDs,
las 92 adjudicaciones completas y los 107 acuerdos pendientes. Aparte,
compara cada ID, prioridad, rol, fuente oficial, URL, página y condición
OCR con MASTER_CANDIDATOS_PRIVADO.csv creado en fase 27.

Si cualquier identidad o fuente no coincide, FALLA sin publicar
el reporte. No se altera el formulario original de A/B.

Al finalizar:
- PRIVADO:
  results/utn_document_validation_v1.6/ADJUDICACION_199_IMPORTADA_PRIVADA.csv
- PÚBLICO AGREGADO SOLAMENTE:
  reports/utn_document_validation_v1.9/audit.json
  reports/utn_document_validation_v1.9/README.md

## Publicar solo reporte agregado una vez verificado

    git add reports/utn_document_validation_v1.9/
    git diff --cached --name-only
    git commit -m "Add aggregate adjudication audit: 92 final, 107 preliminary UTN cases"
    git push origin main

Nunca subir ZIP, XLSX, CSV individual, resultados del OCR ni
fuentes PDF al GitHub público.

## Antes de conclusiones del artículo
- Comprobar/auditar los 107 acuerdos provisionales con énfasis
  en los 29 casos con OCR.
- Separar indicadores administrativos, metas planificadas,
  prácticas docentes observadas y resultados de aprendizaje.
- E5 y búsqueda léxica recuperaron los mismos 90 cupos top-k
  (sus intersecciones se describen en la auditoría fase 27).
  No afirmar recall global o precisión institucional por este muestreo.
- Agrupar evidencias verificadas en eventos/indicadores únicos:
  múltiples fragmentos o prioridades pueden referir a la
  misma actuación institucional. Prohibido sumar como si
  fuesen diferentes.
- Crear enlaces de evidencia P-A-I solo tras comprobar
  compatibilidad documental, temporal y operacional.

## Interpretación de los resultados actuales
92 adjudicaciones sí pueden reportarse con denominador explícito
y descripción del diseño de selección. 107 registros mantienen
estatus preliminar. La matriz tiene 7 documentos institucionales,
no es un censo completo de las políticas o prácticas de UTN.
El laboratorio pedagógico es una propuesta de intervención futura,
no una intervención observada con efectos medidos.
