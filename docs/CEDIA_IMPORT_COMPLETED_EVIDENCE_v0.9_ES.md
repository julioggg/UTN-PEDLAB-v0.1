# UTN-PEDLAB — Importar matrices de extracción anotadas v0.9

## Qué ya está hecho
- CIEDA/HPC ejecutó v0.8: las 3 plantillas v0.8 partían con campos de
  extracción en blanco.
- Los 3 CSV ahora incorporan *anotaciones del equipo* sobre 28
  candidatos de impacto, 62 contextuales y 22 inciertos.
- **Estas anotaciones no sustituyen la comprobación del texto primario**:
  no incluyen los archivos PDF originales dentro del ZIP de esta fase.
- La matriz contiene una diferencia media intragrupo reportada de
  -0.56 puntos, que NO es una estimación causal controlada.
- Hay 0 costos por docente y 0 evaluaciones formales del riesgo de sesgo.

## Archivo exacto que debes subir

Desde ChatGPT, descarga:
`PEDLAB_HPC_EXTRACCION_COMPLETADA_PRIVADA_v0.9.zip`

El ZIP guarda *sin alterar* las tres matrices anotadas, los hashes
SHA-256 y una hoja README:

- `01_IMPACTO_28_CANDIDATOS_PRIVADO.csv`
- `02_CONTEXTO_62_REFERENCIAS_PRIVADO.csv`
- `03_INCIERTOS_22_REGISTROS_PRIVADO.csv`

En CEDIA JupyterLab, sube **solo** ese ZIP, SIN descomprimir, a:

`$HOME/UTN-PEDLAB-v0.1/data/private/evidence_extraction_v0.9/`

El importador también usa el ZIP original de adjudicación
`data/private/human_validation_v0.7/PEDLAB_HPC_ADJUDICACION_PRIVADA_v0.7.zip`
que debe estar intacto.

## Comandos exactos en Singularity

    cd "$HOME/UTN-PEDLAB-v0.1"
    git pull --ff-only
    mkdir -p data/private/evidence_extraction_v0.9
    ls -lh data/private/evidence_extraction_v0.9/
    bash hpc/19_import_completed_extraction.sh

El script falla si se alteraron archivos, faltan IDs, se duplicaron
OpenAlex IDs, cambió el título, DOI, estrato, ranking E5 o alguna
clasificación preliminar, o no coincide la adjudicación original.

## Resultados públicos SOLO agregados

`reports/evidence_extraction_import_v0.9/audit.json`
`reports/evidence_extraction_import_v0.9/README.md`

Los datos de referencias, abstracts, DOI, respuestas por artículo,
notas libres y URLs de fuente NO salen de la carpeta privada.

## Publicar reporte agregado si termina con SUCCESS

    git add reports/evidence_extraction_import_v0.9/
    git -c core.pager=cat diff --cached --stat
    git commit -m "Add privacy-safe audit of annotated faculty-development evidence extraction"
    git push origin main

No publicar el ZIP, los tres CSV, datos bajo data/private/,
archivos results/, archivos PDF ni notas de revisores.

## Siguiente paso científico

Verificar prioritariamente publicaciones primarias con DOI/editorial,
especialmente diseños con control o comparación antes-después. Para
cada estudio confirmar tabla, N, definición de resultado, tamaño de
efecto, SD/SE, estimación temporal y diseño con texto original.
Después completar el riesgo de sesgo con instrumentos apropiados.
No estimar costos si los autores no los reportan. El laboratorio
pedagógico UTN debe mantener parámetros como escenarios hipotéticos
cuando no exista evidencia transportable y validada.
