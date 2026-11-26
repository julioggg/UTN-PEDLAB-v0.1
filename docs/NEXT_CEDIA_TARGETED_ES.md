# UTN-PEDLAB · Fase siguiente: búsqueda bibliográfica más específica v0.2

Se revisaron los 100 títulos de la primera exploración y se encontraron
posibles versiones duplicadas, informes de revisión por pares y falsos
positivos de prioridad A. La búsqueda v0.2 aborda ese problema focalizando
los campos título y resumen, con seis grupos temáticos.

**En la terminal Singularity con asignación interactiva vigente:**

    cd "$HOME/UTN-PEDLAB-v0.1"
    git pull --ff-only
    git rev-parse --short HEAD
    bash hpc/04_targeted_openalex_interactive.sh

Si CEDIA muestra un nuevo SLURM_JOB_ID es normal. No ejecutar en login.

El script busca seis familias de trabajos en OpenAlex, con un límite inicial
de 50 resultados por familia (máximo 300 coincidencias antes de unificar IDs).
La consulta es \`search.title_and_abstract\`, no la búsqueda amplia sobre
texto completo. Detecta posibles títulos/DOI repetidos, pero no elimina
automáticamente versiones ni informes de pares.

**Revisar antes de publicar:**

    cat data/raw/openalex_targeted_v0.2.manifest.json
    cat reports/targeted_discovery_v0.2/metadata_qc.json
    cat reports/targeted_screening_queue_v0.2/queue_audit.json
    head -n 8 reports/targeted_screening_queue_v0.2/screening_queue.csv
    git status --short

**Subir SOLO resúmenes e índice bibliográfico públicos:**

    git add reports/targeted_discovery_v0.2/ reports/targeted_screening_queue_v0.2/
    git -c core.pager=cat diff --cached --stat
    git commit -m "Add targeted OpenAlex v0.2 bibliographic discovery"
    git push origin main

No subir raw data, información privada, logs ni tokens de OpenAlex.
Una API key gratuita puede ser necesaria para paginación a mayor escala;
esta ejecución utiliza solo una página por familia. Si aparece un fallo,
compartir error de forma segura y no repetir solicitudes masivas.

La recuperación sigue siendo exploratoria, NO revisión sistemática, ni
calibración causal de intervenciones. Primero validaremos resultados y
criterios de elegibilidad.
