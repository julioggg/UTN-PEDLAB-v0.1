# UTN-PEDLAB — Revisión semántica GPU con fragmentación completa v0.5

## Antecedentes validados
Sesión CEDIA SLURM 38084, GPU A100 MIG 2g.10gb (9.62 GiB CUDA),
PyTorch 2.5.1+cu121, SentenceTransformers 3.4.1. E5 multilingüe v0.4
procesó 381 ID OpenAlex, 323 resúmenes indexados, 58 solo título.
El primer análisis contabilizó 17 documentos con entrada >512 tokens:
eran potencialmente truncados por el encoder de 512 tokens.
El commit de los reportes originales es 18000d0.

Los 17 incluyen publicaciones de los primeros puestos del ranking
por lo que la calidad de recuperación requiere un análisis de sensibilidad.
Las puntuaciones medias de temas diversos están cerca de 0.8,
por lo que la similitud NO define elegibilidad o calidad de estudio.

## Implementación
El modelo se carga con la revisión exacta:
d128750597153bb5987e10b1c3493a34e5a4502a
`intfloat/multilingual-e5-base`.

Para los textos cortos se conserva la entrada idéntica al experimento
v0.4. Los textos largos se segmentan en ventanas medidas por el
tokenizador, con título en cada ventana, solapamiento y máximo de
512 tokens incluida la envoltura del modelo. Se verifica la cobertura
de los tokens del resumen (cero tokens descubiertos).

Cada ventana se codifica en GPU. El vector de un documento largo
se reconstruye promediando vectores de ventana con ponderación por
tamaño, seguido de normalización L2. Esto es una HEURÍSTICA, no una
estimación de calidad. Los documentos sin abstract continúan
con solo título y se etiquetan.

El sistema vuelve a calcular similitud frente a seis conceptos y
compara el ranking contra la cola v0.4, con coincidencias top-10,
top-25, top-50 y top-100 y desplazamientos de rango.
Se comprueban SHA-256 de los archivos originales.

## Comandos en Singularity dentro de la asignación GPU actual

    cd "$HOME/UTN-PEDLAB-v0.1"
    git pull --ff-only
    bash -n hpc/14_semantic_chunked_gpu.sh
    bash hpc/14_semantic_chunked_gpu.sh

El archivo de salida:
- results/semantic_chunked_v0.5/chunked_embeddings.npy (LOCAL / ignorado por Git)
- reports/semantic_chunked_v0.5/semantic_queue.csv
- reports/semantic_chunked_v0.5/audit.json
- reports/semantic_chunked_v0.5/README.md

## Revisar y publicar

    cat reports/semantic_chunked_v0.5/audit.json
    head -n 10 reports/semantic_chunked_v0.5/semantic_queue.csv
    wc -l reports/semantic_chunked_v0.5/semantic_queue.csv
    git status --short
    git add reports/semantic_chunked_v0.5/
    git -c core.pager=cat diff --cached --stat
    git commit -m "Add CEDIA token-aware multilingual E5 ranking comparison"
    git push origin main

No subir ningún archivo results/, data/raw/, claves, peso de modelo
o resumen OpenAlex reconstruido. No hubo intervención educativa ni
calibración de tamaño de efecto, ni selección humana independiente.
Los 381 registros siguen en una etapa EXPLORATORIA.

## Después de esta fase
Diseñar un subconjunto etiquetado por dos revisores humanos,
reconciliar versiones bibliográficas, cuantificar precisión del ranking
(Precision@k, nDCG) y analizar estudios elegibles con metodología
y estimación causal verificable. No presentar resultados de cosine
similarity como impactos docentes.
