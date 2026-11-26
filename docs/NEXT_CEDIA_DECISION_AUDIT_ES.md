# UTN-PEDLAB · Fase 7: auditoría de decisión multicriterio

### Qué ya se confirmó
La corrida CEDIA 38070 produjo 1024 escenarios Latin-hypercube, 32
réplicas por escenario, cinco políticas, 163840 evaluaciones.
Los resúmenes sintéticos se publicaron en GitHub, commit 93f667a.

El ranking antiguo escogía únicamente la política con mayor índice
ilustrativo de beneficio. Eso NO considera costos ni equidad, y NO es
una solución de optimización.

### Fase 7: analizar sin volver a simular

Dentro de Singularity con asignación interactive SLURM:

    cd "$HOME/UTN-PEDLAB-v0.1"
    git status --short
    git pull --ff-only
    bash hpc/08_decision_audit_interactive.sh

Produce:
- budget_wins.csv: 4 estratos de presupuestos y número de victorias por política
- pareto_policy_counts.csv: nondominancia entre las cinco políticas existentes,
  para cuatro objetivos (beneficio, cobertura, costo y brecha contextual)
- input_correlations.csv: asociaciones de 8 supuestos de escenario con
  las diferencias entre P3/P1 y P3/P4
- surrogate_importance.csv: si scikit-learn está instalado, dos random
  forests de 400 árboles con 25% de datos reservados para validación y
  permutaciones en ese conjunto reservado (8 CPU como máximo)
- audit.json: R² de validación, MAE, hashes y advertencias.

El código verifica la huella SHA256 del CSV original antes de procesarlo.
No calcula el óptimo global: Pareto solo se refiere a cinco estrategias
preprogramadas. La brecha de cobertura contextual no es equidad medida.
La importancia del bosque aleatorio indica predicción de un simulador,
nunca causalidad real de políticas universitarias.

### Revisión y publicación

    cat reports/decision_audit_v0.5/audit.json
    cat reports/decision_audit_v0.5/budget_wins.csv
    cat reports/decision_audit_v0.5/pareto_policy_counts.csv
    head -n 10 reports/decision_audit_v0.5/surrogate_importance.csv
    git status --short

    git add reports/decision_audit_v0.5/
    git -c core.pager=cat diff --cached --stat
    git commit -m "Add CEDIA decision sensitivity and multicriteria audit"
    git push origin main

No subir results/, datos privados, credenciales, textos completos, ni
embeddings antes de comprobar derechos/licencias.

### GPU
La disponibilidad del binario nvidia-smi no significa una asignación
CUDA. La sesión observada tenía 32 CPU, sklearn, numpy y scipy,
pero no tenía torch/transformers/sentence_transformers en su Python
activo. Es necesario un trabajo GPU autorizado y un módulo o
entorno CUDA compatible. Documentación actual:
https://www.hpc.cedia.edu.ec/man/guias/gpu/

### Scientific validation gate
No existe todavía cribado humano independiente de las obras OpenAlex ni
tamaños de efecto verificados; los coeficientes de intervención siguen
siendo hipotéticos. No se debe describir el ranking o Pareto como
una recomendación institucional validada.
