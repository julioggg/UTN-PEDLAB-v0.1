# CEDIA HPC — Importar adjudicación consolidada v0.7

El paquete descargable se generó a partir de los siguientes cinco
archivos entregados por el equipo académico:
- 02_FORMULARIO_REVISOR_A.csv
- 02_FORMULARIO_REVISOR_B.csv
- UTN_PEDLAB_adjudicacion_verificacion_parcial.xlsx
- UTN_PEDLAB_adjudicacion_completada.xlsx
- UTN_PEDLAB_ADJUDICACION_CONSOLIDADA_FINAL_150.xlsx

También incluye la extracción privada de 150 etiquetas e identificadores,
el manifiesto SHA256 y una nota de procedencia. Los originales se
conservan SIN EDITAR dentro del ZIP.

### 1. Descargar UN ZIP desde ChatGPT

Paquete **PEDLAB_HPC_ADJUDICACION_PRIVADA_v0.7.zip**
SHA256 esperado:
252813b3945f788ca701c99ae209a1c7115b5a77c34e040f2788928fdc79c4e9

No subir ni extraer estos datos en GitHub. El archivo contiene
resúmenes bibliográficos y notas de los dos evaluadores.

### 2. Preparar carpeta en CEDIA (JupyterLab)

    cd "$HOME/UTN-PEDLAB-v0.1"
    git pull --ff-only
    mkdir -p data/private/human_validation_v0.7

En el navegador de archivos de JupyterLab, abrir:
`UTN-PEDLAB-v0.1/data/private/human_validation_v0.7/`

Usar Upload Files (flecha arriba) y escoger el ZIP descargado.
NO subir a `reports/` ni a `results/`. Es preferible
mantener el archivo original intacto dentro de la carpeta privada.

Verificar en la terminal:

    ls -lh data/private/human_validation_v0.7/
    sha256sum data/private/human_validation_v0.7/PEDLAB_HPC_ADJUDICACION_PRIVADA_v0.7.zip

### 3. Procesar los resultados en CPU (no requiere A100)

    bash hpc/17_import_adjudication.sh

El script comprueba:
- SHA256 exacto del ZIP esperado y de cada uno de los seis orígenes.
- 150 OpenAlex ID únicos, dos formularios A y B con los mismos IDs.
- Identidad entre las decisiones A/B del CSV normalizado y las fuentes.
- ID, estrato y ranking E5 frente al manifiesto público de muestreo.
- Acuerdo original, 48 discrepancias, 2 conflictos entre versiones.
- Conteos finales, 22 casos «uncertain», sin resolver artificialmente.

No abre ni vuelve a guardar los Excel, solo conserva sus huellas.
El CSV normalizado se construyó previamente mediante lectura del Excel
consolidado, y se contrastó con las decisiones originales A y B.
No se realizaron verificaciones externas de DOI ni de los artículos.

### 4. Revisar el resultado y publicar SOLO agregados

    cat reports/human_validation_v0.7/audit.json
    git status --short

Después de revisar:

    git add reports/human_validation_v0.7/
    git -c core.pager=cat diff --cached --stat
    git commit -m "Add audited aggregated 150-record human adjudication results"
    git push origin main

La carpeta `data/private/` está excluida de Git.
No ejecutar `git add -A` para este paso.
No subir hojas individuales, resúmenes, notas, identidades o
documentos privados al repositorio público.

### 5. Qué aporta al artículo y qué sigue faltando

Esta fase registra:
- Cohen kappa original entre A y B,
- prevalencias provisionales por tipo de documento,
- pertinencia temática de los primeros 50 E5,
- estimaciones agregadas ponderadas por muestreo de 381 referencias.

Es una validación documental preliminar de **etiquetas aportadas por
evaluadores**; no prueba independencia de las personas ni verifica
externamente los artículos o sus enlaces. Las dos discrepancias entre
libros fueron consolidadas aplicando una regla de precedencia de
fuentes, no por arbitraje externo. Hay 22 casos inciertos.

El paso siguiente científico es revisar las fuentes primarias de
los candidatos de impacto, recuperar método/intervención, resultados,
tamaño de efecto y sesgo. Antes de calibrar políticas del laboratorio
se necesitan estimaciones de efecto verificables y, preferiblemente,
datos institucionales locales o un diseño prospectivo para evaluarlas.
