# UTN-PEDLAB: cribado bibliográfico inicial

Objetivo: evaluar críticamente los títulos, DOI y metadatos de las 100 coincidencias OpenAlex iniciales antes de ampliar las búsquedas a miles de referencias. La muestra original es un conjunto ordenado por relevancia, NO una recuperación sistemática ni una muestra representativa.

## CEDIA
Desde Singularity dentro de una asignación interactiva vigente:

    cd "$HOME/UTN-PEDLAB-v0.1"
    git pull --ff-only
    bash hpc/03_screening_queue_interactive.sh

El script utiliza los metadatos locales que ya obtuvimos (sin nuevas llamadas externas), comprueba su huella SHA-256 y crea un CSV con título, DOI, año, tipo, consultas coincidentes y prioridades de lectura. Nunca publica textos completos ni resúmenes. Las tres prioridades A/B/C son heurísticas en inglés, podrían perder estudios pertinentes y NO constituyen decisiones de inclusión ni validación humana. Los 100 registros se mantienen.

## Publicar resultados preliminares para examen bibliográfico

    git add reports/screening_queue_v0.1/
    git -c core.pager=cat diff --cached --stat
    git commit -m "Add preliminary OpenAlex screening queue"
    git push origin main

No subir data/raw, results, archivos institucionales ni credenciales. Los metadatos bibliográficos publicados son títulos y DOI provenientes de OpenAlex; el repositorio sigue privado.

## Continuación científica
- Auditoría de precisión de consultas en títulos y resúmenes; identificar estudios semillas.
- Fijar criterios explícitos de inclusión/exclusión e instrumentos de evaluación.
- Ampliar por períodos, registrar detalles de búsquedas y deduplicación.
- Realizar cribado humano independiente y adjudicación.
- Extraer características de intervención, medidas de resultados, comparadores, sesgos e intervalos.
- Recalibrar el simulador SOLO con parámetros defendibles y validaciones.
- Comparar políticas con condiciones emparejadas y optimización real.

Documentación actual OpenAlex: https://help.openalex.org/api/searching/
