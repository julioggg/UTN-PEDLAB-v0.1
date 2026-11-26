# Paso 2: recuperar evidencia bibliográfica desde CEDIA

La fase piloto se ejecutó correctamente en la asignación interactiva SLURM `38070`. El nuevo trabajo **también debe ejecutarse dentro de una asignación interactiva vigente**; si expiró, abre otra sesión mediante los mecanismos autorizados de CEDIA.

## 1. Actualizar y revisar

```bash
cd "$HOME/UTN-PEDLAB-v0.1"
git status --short
git pull --ff-only
git rev-parse --short HEAD
bash -n hpc/02_openalex_interactive.sh
```

## 2. Recuperar hasta 100 coincidencias bibliográficas (antes de deduplicar)

```bash
bash hpc/02_openalex_interactive.sh
```

El script exige `SLURM_JOB_ID` y partición `interactive`. No reserva GPU. Consulta OpenAlex vía HTTPS con cuatro estrategias exploratorias de búsqueda, máximo 25 registros por estrategia. La deduplicación conserva todas las estrategias que encontraron un mismo trabajo.

OpenAlex permite consultas básicas sin clave. Para mayores límites, utiliza una clave personal en la variable `OPENALEX_API_KEY` definida solo en la sesión local, **no en GitHub ni aquí**. La clave se envía como encabezado de autorización y no aparece en reportes.

Si aparece un error de Internet, no repitas muchas veces. Comparte únicamente el mensaje de error, ocultando cualquier dato de autenticación.

## 3. Evaluar calidad de metadatos

```bash
cat reports/bibliographic_discovery_v0.1/metadata_qc.json
ls -lh data/raw/openalex_pilot.jsonl
cat data/raw/openalex_pilot.manifest.json
git status --short
```

Los resultados NO son una revisión sistemática. Los registros recuperados son candidatos sin selección humana y no contienen estimaciones causales verificadas.

## 4. Compartir exclusivamente reportes agregados

```bash
git add reports/bibliographic_discovery_v0.1/
git diff --cached --stat
git diff --cached
git commit -m "Add CEDIA OpenAlex bibliographic discovery QC"
git push origin main
```

No subir `data/raw/`, `results/`, identidades, documentos internos ni claves.

Después comunica: **“OpenAlex completado, revisa GitHub”**, para que podamos verificar el informe de calidad, ajustar las búsquedas e iniciar el cribado por expertos.

## Nota científica
La prueba OpenAlex no confirma efectos de capacitación ni evidencia suficiente para enviar el manuscrito. La simulación actual usa parámetros sintéticos y contiene varios límites de validez identificados en `docs/AUDIT_PILOT_38070.md`.
