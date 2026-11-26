# UTN-PEDLAB v0.4: cómputo paralelo HPC y auditoría de hardware

## Verificaciones existentes
Quinta fase CEDIA: 15 pruebas aprobadas; 381 registros OpenAlex únicos
(100 iniciales + 297 focalizados - 16 ID coincidentes), 13 grupos de
posibles versiones. Commit de reportes: 6da4521. Sin selección humana
y sin efectos científicos cuantitativos validados.

## Motor de robustez (experimento SINTÉTICO)
La asignación interactiva del usuario mostró 32 CPU; el script aprovecha
hasta 28 procesos por defecto, pero siempre respeta el límite real de
afinidad y SLURM_CPUS_PER_TASK.

Carga propuesta: 1024 escenarios Latin-hypercube con 8 parámetros que
varían (presupuesto, capacidad de mentoría, capacidad curricular,
error de diagnóstico pedagógico, error de diagnóstico curricular
y tres multiplicadores de efectos). Cada escenario se evalúa con
32 réplicas y 5 políticas = 163840 evaluaciones de política.
Las mismas poblaciones, observaciones y perturbaciones aleatorias
son compartidas entre las políticas en cada réplica.
La asignación de tratamientos NO ve las necesidades latentes reales.
El código guarda distribuciones de sensibilidad, diferencias emparejadas
y trazabilidad SHA-256. Esto NO estima impactos reales en UTN.

## Ejecutar ahora en Singularity (con SLURM interactive activo)
    cd "$HOME/UTN-PEDLAB-v0.1"
    git status --short
    git pull --ff-only
    bash -n hpc/06_hpc_robustness_interactive.sh
    bash hpc/06_hpc_robustness_interactive.sh

Antes de una ejecución grande, puedes hacer una prueba de carga:
    SCENARIOS=64 REPLICATES=8 WORKERS=8 bash hpc/06_hpc_robustness_interactive.sh

**Cuidado:** ambas corridas escriben en results/robust_v0.4, por lo que
no deben ejecutarse simultáneamente. Si haces ambas, corre la pequeña
primero y la de 1024x32 después; publica solo la última.

## Comprobar
    cat results/robust_v0.4/hardware_probe.json
    cat reports/hpc_robustness_v0.4/audit.json
    head -n 5 reports/hpc_robustness_v0.4/scenario_summary.csv
    git status --short

## Subir a GitHub SOLO agregados sintéticos
    git add reports/hpc_robustness_v0.4/
    git -c core.pager=cat diff --cached --stat
    git commit -m "Add CEDIA HPC robust synthetic policy matrix"
    git push origin main

No publicar results/, data/raw/, datos personales, secretos, archivos
de entorno ni modelos descargados.

## GPU A100 / MIG
La documentación del HPC CEDIA registra A100 de 40 GB y MIG de
5/10/20 GB, y la cola gpu-dev para pruebas de GPU. Nuestra sesión
interactiva actual no necesariamente contiene una GPU. El diagnóstico
de hardware identificará CUDA, PyTorch, memoria visible y paquetes.
Cuando tengamos una asignación GPU autorizada correremos embeddings
multilingües E5 sobre títulos/resúmenes OpenAlex, con control de
truncación y validación humana. No inferir que 32 CPU implique GPU.

Referencias:
https://www.hpc.cedia.edu.ec/man/guias/gpu/
https://www.hpc.cedia.edu.ec/man/guias/slurm/

## Pendientes científicos para manuscrito
Los efectos y costos de configs/pilot.json son ilustrativos.
La prueba paralela es análisis de sensibilidad DE UN MODELO, no
validación causal. Necesitamos cribado doble de literatura, efectos
y distribuciones extraídas con procedencia y validación de expertos,
y una optimización multiobjetivo real bajo presupuesto/equidad.
