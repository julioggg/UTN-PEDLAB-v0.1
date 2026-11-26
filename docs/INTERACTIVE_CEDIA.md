# CEDIA: ejecutar UTN-PEDLAB desde una sesión Singularity interactiva

Diagnóstico confirmado 2026-11-26 UTC:
- Host: `compute-0-0.hpc.cedia.edu.ec`
- Contenedor: `python-base-jupyter.sif`
- `SLURM_JOB_ID=38070`, `SLURM_JOB_PARTITION=interactive`, `SLURM_CPUS_PER_TASK=32`
- Python 3.10.20
- `sbatch/squeue/sinfo` no están disponibles dentro de Singularity. Esto es compatible con un trabajo interactivo ya asignado.

Estos valores son **ejemplo de una sesión concreta**, no ajustes permanentes del proyecto.

## Instrucciones

**1.** En la terminal `Singularity>`, actualizar código:

```bash
cd "$HOME/UTN-PEDLAB-v0.1"
git pull --ff-only
git rev-parse --short HEAD
bash -n hpc/01_interactive_pilot.sh
```

**2.** Ejecutar dentro de la asignación interactiva (no desde un nodo de acceso):

```bash
bash hpc/01_interactive_pilot.sh
```

El script valida que existe un `SLURM_JOB_ID` y que la partición es `interactive`. Ejecuta pruebas, el simulador de cinco políticas y nueve escenarios de sensibilidad. Los coeficientes son **sintéticos e ilustrativos**: nunca se deben interpretar como mejoras reales del aprendizaje en UTN.

**3.** Revisar resultados:

```bash
cat results/pilot/run_manifest.json
head -n 7 results/pilot/policy_summary.csv
wc -l results/sensitivity.csv
ls -lh results/logs/
```

Se espera 5 filas de políticas, más cabecera; el archivo de sensibilidad contiene 45 filas (9 escenarios × 5 políticas), más cabecera. Las pruebas son el control inicial, pero no sustituyen validación de efectos reales.

**4.** Crear exclusivamente un reporte agregado controlado:

```bash
bash hpc/03_prepare_public_results.sh
cat reports/synthetic_pilot_v0.1/audit.json
git status --short
git diff -- reports/synthetic_pilot_v0.1/
```

**5.** Si se confirma que no existen datos personales, publicar en el repositorio privado:

```bash
git add reports/synthetic_pilot_v0.1/
git diff --cached --stat
git commit -m "Add CEDIA interactive synthetic pilot report"
git push origin main
```

No subir `results/`, `data/raw/`, `data/private/`, logs, credenciales ni datos identificables.

**6.** Compartir el SHA del commit con ChatGPT; se consultarán directamente los reportes en GitHub.

## Si falla

- `SLURM_JOB_ID` ausente: abrir una sesión interactiva **autorizada** de CEDIA.
- Partición distinta de `interactive`: usar el trabajo por lotes con el planificador desde el login.
- Tiempo de asignación expirado: solicitar una nueva sesión interactiva y reintentar.
- Error de Python: enviar el traceback completo desde `results/logs/interactive_*.log`.
- Error de GitHub: inspeccionar autenticación SSH sin compartir credenciales.

La primera corrida es un test de integridad computacional. El siguiente hito de publicación exige parametrización basada en evidencia, evaluación de sesgo y optimización real.
