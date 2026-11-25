# UTN-PEDLAB v0.1 — Guía paso a paso para HPC CEDIA

## 0. Condiciones
El repositorio es **privado**: necesitas una clave SSH previamente autorizada o acceso HTTPS seguro a GitHub. No escribas tokens en URLs, scripts, chats ni archivos. Si GitHub no es accesible desde los nodos CEDIA, clona en tu computador y transfiere la carpeta mediante el mecanismo autorizado por CEDIA.

El piloto es **100 % sintético**: no mide docentes UTN y no estima efectos reales. Solo utiliza CPU y librería estándar de Python.

## 1. Comprobar entorno en la terminal del nodo de acceso

```bash
whoami
pwd
which git
which sbatch
sinfo -o '%P %a %l %D'
module avail python 2>&1 | head -30
```

Si no tienes `git` o `sbatch`, comparte el error completo. No ejecutes cómputo intensivo en el nodo de acceso.

## 2. Clonar (elige SOLO uno)

Con SSH previamente autorizado:
```bash
cd "$HOME"
git clone git@github.com:julioggg/UTN-PEDLAB-v0.1.git
cd UTN-PEDLAB-v0.1
```

Con HTTPS y autenticación segura, cuando esté configurada:
```bash
cd "$HOME"
git clone https://github.com/julioggg/UTN-PEDLAB-v0.1.git
cd UTN-PEDLAB-v0.1
```

No necesitas ningún ZIP adicional: todos los scripts están en GitHub.

## 3. Lanzar el piloto de simulación (CPU)

```bash
git status --short
git log -1 --oneline
sbatch hpc/01_pilot.sbatch
squeue -u "$USER"
```

**IMPORTANTE:** si no existe la partición `cpu`, no envíes trabajos a otras particiones al azar. Comparte `sinfo` y adaptamos el script. Si `module load python/3.11` falla, el script comprueba `python3` del sistema.

## 4. Revisar el trabajo finalizado

```bash
sacct -u "$USER" --format=JobID,JobName,State,ExitCode,Elapsed -n | tail -20
ls -lh pedlab_pilot_*.out pedlab_pilot_*.err
tail -n 50 pedlab_pilot_*.out
tail -n 50 pedlab_pilot_*.err
head -n 7 results/pilot/policy_summary.csv
cat results/pilot/run_manifest.json
```

Si `sacct` no está habilitado, usa los archivos .out/.err. Con `set -e`, un error interrumpe el trabajo antes de escribir resultados completos.

## 5. Exportar SOLO agregados sintéticos para revisión por ChatGPT

```bash
bash hpc/03_prepare_public_results.sh
ls -lh reports/synthetic_pilot_v0.1/
cat reports/synthetic_pilot_v0.1/audit.json
git status --short
```

Examina `reports/synthetic_pilot_v0.1` ANTES de subir. El script exporta únicamente campos agregados sintéticos predefinidos, no la base de registros de cada réplica. Nunca añadas `results/`, `data/raw/`, `data/private/` ni salidas de identificaciones individuales.

## 6. Confirmar y subir el reporte a GitHub

```bash
git add reports/synthetic_pilot_v0.1/
git diff --cached --stat
git diff --cached
git commit -m "Add audited synthetic pilot report from CEDIA HPC"
git push origin main
```

El `git push` debe ejecutarse desde un nodo interactivo donde la autenticación esté configurada y la política CEDIA permita tráfico externo; si no, transfiere el reporte a tu computador y haz `git push` allí.

## 7. Qué enviar al chat

1. La salida de `sbatch hpc/01_pilot.sbatch` con el JobID.
2. `tail -n 50 pedlab_pilot_<JOBID>.out` y el correspondiente error.
3. El SHA que aparece en `git log -1 --format=%H`, y la confirmación de `git push`.

Luego podré leer `reports/synthetic_pilot_v0.1/{audit.json,policy_summary.csv,sensitivity.csv}` directamente desde el conector GitHub.

## 8. Etapas posteriores

- Corpus bibliográfico OpenAlex (solo donde exista acceso a Internet permitido).
- Revisión humana de evidencia: extracción de mecanismos/efectos y sesgos.
- Construcción de supuestos calibrados y trazabilidad de fuentes.
- Selección de recursos GPU/MIG validada en CEDIA; no enviar por ahora `hpc/02_gpu_diagnostics.sbatch`.
- Optimización formal y validación externa para convertir el prototipo en investigación original.

**El piloto no constituye una publicación ni evidencia causal por sí solo.**
