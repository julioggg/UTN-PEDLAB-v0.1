# UTN-PEDLAB — CPU masiva y GPU A100/MIG en CEDIA

## Estado comprobado
Quinta fase terminada: 381 IDs únicos, 13 grupos de versiones posibles,
15 pruebas HPC correctas. Reportes en GitHub, commit 6da4521.

La infraestructura HPC de CEDIA documenta GPU A100 completas (40 GB)
y particiones MIG de 20, 10 y 5 GB. Documentación:
https://www.hpc.cedia.edu.ec/man/guias/gpu/

## 1. CPU: ejecutar el nuevo motor v0.4 en Singularity

En tu sesión interactiva ya asignada a SLURM:
    cd "$HOME/UTN-PEDLAB-v0.1"
    git pull --ff-only
    bash hpc/06_hpc_robustness_interactive.sh

Por defecto evalúa 1024 escenarios y 32 réplicas de 5 políticas:
163 840 evaluaciones sintéticas usando hasta 28 procesos CPU.
Respeta el límite de afinidad CPU para no exceder los recursos asignados.

Si deseas comprobar primero la instalación y el costo computacional:
    SCENARIOS=64 REPLICATES=8 WORKERS=8 bash hpc/06_hpc_robustness_interactive.sh

No ejecutes ambas corridas a la vez: comparten el mismo directorio.
Si necesitas ambas, ejecuta primero la pequeña y luego la completa.

Comprobar:
    cat results/robust_v0.4/hardware_probe.json
    cat reports/hpc_robustness_v0.4/audit.json
    head -n 4 reports/hpc_robustness_v0.4/scenario_summary.csv

La prueba publica solo escenarios sintéticos. No demuestra que la
intervención integrada mejore realmente los resultados educativos de UTN.

Subir resultados auditados:
    git add reports/hpc_robustness_v0.4/
    git -c core.pager=cat diff --cached --stat
    git commit -m "Add 1024-scenario CEDIA HPC synthetic robustness matrix"
    git push origin main

## 2. GPU: análisis de literatura por embeddings multilingües

Ya existe:
- src/pedlab/semantic_gpu.py
- hpc/07_gpu_semantic.sbatch

El código reconstruye resúmenes *públicos* almacenados localmente
desde la API OpenAlex y utiliza el encoder preentrenado
intfloat/multilingual-e5-base para crear embeddings semánticos,
ordenar los 381 candidatos por afinidad temática y detectar
en qué medida los textos superan 512 tokens (truncación del modelo).
Embeddings, textos y matrices locales se guardan en results/,
que Git ignora. GitHub recibe solo metadatos bibliográficos y puntuaciones
preliminares, sin clasificaciones de inclusión automáticas.

Se REQUIERE asignación GPU visible y paquetes CUDA Torch,
NumPy y SentenceTransformers. No instalar módulos o descargar
modelos de cientos de MB sin comprobar entorno, cuotas y cachés.
El script gpu está preparado para MIG 2g.10gb en partición gpu
(según ejemplo del manual); algunas combinaciones de nodos y MIG
pueden no estar disponibles. Puede adaptarse después de sinfo.

Un GPU de 10GB es suficiente en principio para un modelo E5 base con
batch pequeño, pero no se garantiza que esa combinación esté disponible
ni que la instalación actual tenga dependencias.

Para enviar desde nodo LOGIN (NO desde tu Singularity compute actual):
    cd "$HOME/UTN-PEDLAB-v0.1"
    git pull --ff-only
    sbatch hpc/07_gpu_semantic.sbatch

Si no puedes ejecutar sbatch en compute-0-0, como ya vimos,
abre una segunda conexión al nodo login de CEDIA y envíalo desde allí.
El GPU batch job valida CUDA y falla explícitamente si no hay entorno.

Diagnósticos posteriores:
    cat reports/semantic_triage_v0.4/audit.json
    head -n 8 reports/semantic_triage_v0.4/semantic_queue.csv
    git add reports/semantic_triage_v0.4/
    git -c core.pager=cat diff --cached --stat
    git commit -m "Add CUDA E5 semantic bibliographic triage"
    git push origin main

Si el entorno GPU carece de sentence_transformers, primero comprobar
con CEDIA los módulos y usar un entorno virtual autorizado con CUDA
sin sobrescribir instalaciones de la institución.

## 3. Ruta científica posterior

- Cribado doble de artículos con métodos explícitos de inclusión;
  la búsqueda actual es exploratoria y NO es una revisión sistemática.
- Recuperación por cursores en OpenAlex de varios miles de publicaciones,
  con costos/credenciales API y límites documentados (no scraping masivo).
- Calibración con tamaños de efecto, diseño, comparadores y riesgos de sesgo;
  sin ello no hay predicciones institucionales verificables.
- Optimización multiobjetivo formal presupuestaria y de equidad con
  baselines, sensibilidad, validación experta y experimentos replicados.
