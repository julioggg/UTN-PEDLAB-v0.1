# UTN-PEDLAB: fase 25, integración OCR de 37 páginas

El archivo privado UTN_PEDLAB_OCR_37_PAGINAS_PARA_CEDIA_v1.5.zip
contiene la extracción automática en español de 22 páginas del Modelo
Educativo UTN 2026 y 15 páginas del Instructivo 2024.

Estos documentos se habían descargado directamente de servidores UTN.
Los originales siguen en results/utn_public_alignment_v1.2/pdf/,
y el ZIP OCR NO los duplica. El importador compara hashes SHA256 de
ambos originales y la extracción de cada página.

PASO 1. Descargar el ZIP de ChatGPT; subirlo, SIN EXTRAER, a
$HOME/UTN-PEDLAB-v0.1/results/utn_public_alignment_v1.2/
utilizando el administrador de archivos de JupyterLab.

PASO 2. En Singularity, ejecutar:

    cd "$HOME/UTN-PEDLAB-v0.1"
    git pull --ff-only
    bash hpc/25_import_public_utn_ocr.sh

Comprobar:
- 37 páginas OCR únicas, 22+15, con status pendiente.
- El número original de fragmentos del corpus de cinco PDF sigue intacto.
- El recuperador genera candidatos de PRIORIDAD, ACCIÓN REPORTADA
  e INDICADOR REPORTADO; ninguno queda validado automáticamente.
- La salida pública solo contiene totales y hashes de auditoría.

PASO 3. Opcionalmente ejecutar E5 con GPU/MIG ya autorizada:

    bash hpc/23_map_utn_policy_action_indicator_gpu.sh

PASO 4. Si SUCCESS, publicar únicamente la auditoría agregada:

    git add reports/utn_public_alignment_v1.2/
    git -c core.pager=cat diff --cached --stat
    git commit -m "Add aggregate audit of seven-source UTN documentary baseline"
    git push origin main

Nunca subir results/, PDF, OCR, texto por página o CSV individual.
El texto OCR no está validado humanamente: comprobar en la página
original fechas, cifras, tablas, negaciones y citas antes de
publicar afirmaciones. El documento de 2026 NO demuestra que el
modelo esté implementado en las aulas; los informes 2024-25 son
antecedentes cronológicos, no pruebas posteriores a la adopción.
