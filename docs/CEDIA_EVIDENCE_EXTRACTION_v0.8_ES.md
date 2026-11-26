# UTN-PEDLAB Stage 18 — evidence extraction v0.8 (ES)

## Estado validado
- El ZIP privado de adjudicación v0.7 pasó el control de SHA-256.
- El reporte público `reports/human_validation_v0.7/audit.json` se publicó
  en el commit b35e331.
- Dos revisores aportaron 150 evaluaciones; acuerdo original
  102/150 (68%), kappa Cohen nominal 0.558769.
- Las etiquetas consolidadas son **provisionales**:
  28 candidatos de impacto, 62 documentos de contexto, 38 excluidos,
  22 inciertos.

## ¿Para qué sirve esta fase?
Construye una plantilla PRIVADA y reproducible para verificar los 28
candidatos de intervención docente antes de reutilizar cualquier tamaño
de efecto en el modelo de políticas UTN.

NO se repite la codificación de los 150 artículos; tampoco se fuerza
un desenlace para los 22 inciertos. El objetivo inmediato no es
hacer más clasificación automática, sino verificar en las publicaciones
primarias la existencia y validez de diseños, efectos y costos.

## Ejecutar en Singularity de CEDIA

    cd "$HOME/UTN-PEDLAB-v0.1"
    git pull --ff-only
    bash hpc/18_prepare_evidence_extraction.sh

Requiere el ZIP privado ya cargado en:
`data/private/human_validation_v0.7/PEDLAB_HPC_ADJUDICACION_PRIVADA_v0.7.zip`.

No requiere GPU ni pip install. El programa verifica SHA-256 del ZIP
contra la auditoría pública v0.7 y los 150 identificadores del muestreo.

## Archivos que produce

Privado, ignorado por Git:
- `results/evidence_extraction_v0.8/01_IMPACTO_28_CANDIDATOS_PRIVADO.csv`
- `results/evidence_extraction_v0.8/02_CONTEXTO_62_REFERENCIAS_PRIVADO.csv`
- `results/evidence_extraction_v0.8/03_INCIERTOS_22_REGISTROS_PRIVADO.csv`
- `results/evidence_extraction_v0.8/04_GUIA_DE_EXTRACCION_ES.txt`

ZIP descargable privado creado directamente en HOME:
- `~/PEDLAB_FASE18_PARA_DESCARGAR/UTN_PEDLAB_FASE18_EVIDENCIA_28_PRIVADO.zip`

El ZIP contiene los tres CSV y guía de extracción. Cada CSV tiene
metadatos y texto de abstracts OpenAlex: **NO PUBLICAR EN GITHUB**.

Resultado público (solo conteos, sin títulos, abstracts ni decisiones
individuales):
- `reports/evidence_extraction_design_v0.8/audit.json`
- `reports/evidence_extraction_design_v0.8/README.md`

Se evita sobrescribir carpetas de salida existentes para proteger
cualquier extracción empírica que el equipo ya haya empezado.

## Descargar de la plataforma CEDIA

En el navegador, abrir la sesión JupyterLab y navegar a HOME:
`PEDLAB_FASE18_PARA_DESCARGAR`.
Seleccionar el ZIP -> **Download**. Después, abrir
`04_GUIA_DE_EXTRACCION_ES.txt` y `01_IMPACTO_28_CANDIDATOS_PRIVADO.csv`.

## Datos metodológicos por verificar
Para cada uno de los 28:
- DOI, referencia exacta, tipo de documento y acceso al texto completo.
- Si es estudio empírico primario de intervención pedagógica de docentes
  universitarios, no solo revisión de literatura o estudio descriptivo.
- Diseño, grupos, N, intervención, comparador y seguimiento.
- Resultado, instrumento, tamaño de efecto reportado (si existe),
  CI/SE/valor p y la página/tabla exacta de la fuente primaria.
- Evaluación de riesgo de sesgo apropiada según el diseño.
- Costos de implementación (solo si la publicación los reporta).

La plantilla NO tiene valores de efecto ya calculados. Los valores
faltantes permanecen en blanco (no escribir ceros). No completar
campos por suposición, ni usar las similitudes E5 como efectos causales.

## Publicar únicamente la auditoría

Si se ejecutó con éxito:

    git add reports/evidence_extraction_design_v0.8/
    git -c core.pager=cat diff --cached --stat
    git commit -m "Add reproducible private evidence-extraction preparation audit"
    git push origin main

No subir ni los 28 registros, ni notas, PDFs, archivos del ZIP,
las rutas `data/private/`, `results/` o toda la carpeta HOME.

## Siguiente acción después de descarga
Abrir/compartir las publicaciones accesibles de los 28 candidatos,
comprobar estudio primario y metodología. Esta fase NO verifica por
sí sola la causalidad ni la utilidad transferible de parámetros. No
presentar el trabajo OpenAlex como una revisión sistemática exhaustiva
tipo PRISMA.
