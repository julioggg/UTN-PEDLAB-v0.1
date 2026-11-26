# UTN-PEDLAB: verificación de 3 PDF originales (fase 20, v1.0)

## Objetivo
Documentar, sin exponer PDF ni notas privadas, la auditoría manual
de **tres artículos completos** adjuntados por el autor.

Artículos:
- Noben et al. (2021): autoeficacia docente, programa 5 ECTS,
  39 participantes, medida pre-post sin control.
- Viguera Figueroa et al. (2025): Ruta Formativa Docente, Chile,
  2639 participantes en ruta; grupo focal 23; análisis institucional
  descriptivo.
- Kapasheva et al. (2024): 84 docentes de Kazajistán, 42/42,
  dos grupos pre-post con asignación aleatoria no acreditada.

## Resultados metodológicos verificados del PDF
- Noben p. 6 §4.1: 5.06 (pre) a 5.62 (post), post-pre +0.56,
  IC95% [+0.32,+0.80]. Los autores usan pre-post -0.56.
  t(38)=-4.77, p publicado .000 (correctamente p<.001).
  No es efecto causal controlado.
- Kapasheva pp. 8–9 Tablas 3–6: pensamiento crítico,
  diferencia descriptiva de cambios +2.47619 puntos;
  competencia digital +11.714286 puntos. No puede derivarse
  un IC confiable del contraste de cambios sin datos de
  covarianza longitudinal. ANOVA posgrupo no es un
  efecto causal ajustado. Tablas tienen p=4.03E-05 y
  p=1.42E-12; el resumen perdió exponentes.
- Chile pp. 14–15, figuras de medianas académicas:
  sin estimador comparativo ajustado ni SE/IC
  para estimar un efecto causal. No extraer un valor
  de resultado estudiantil de la imagen como si
  fuera un impacto comparativo validado.

## Cómo subir el ZIP privado sin publicar los PDF

Descargar desde ChatGPT:
`PEDLAB_HPC_TRES_PDF_AUDITADOS_PRIVADO_v1.0.zip`

En CEDIA:

    cd "$HOME/UTN-PEDLAB-v0.1"
    git pull --ff-only
    mkdir -p data/private/primary_sources_v1.0

Abrir JupyterLab File Browser -> repositorio ->
`data/private/primary_sources_v1.0/` -> Upload ZIP
SIN DESCOMPRIMIR.

Luego:

    bash hpc/20_verify_primary_pdf_sources.sh

Valida:
- SHA256 completo del ZIP, inventario y hashes originales
  de los 3 PDFs, 3 CSV y XLSX.
- 3 identificadores y DOI cotejados contra los 28 candidatos
  del paquete privado de extracción v0.9 anterior.
- Cálculos descriptivos desde medias pre/post en CSV;
  no se afirma aleatorización ni validez causal.
- 12 alertas científicas documentadas; ninguna evaluación
  formal de riesgo de sesgo declarada como completada.

El importador produce ÚNICAMENTE agregados públicos:

`reports/primary_source_verification_v1.0/audit.json`

NUNCA `git add -A`, ni subir `data/private/`,
PDF originales, tablas individuales, hoja Excel ni resúmenes.

Después de SUCCESS:

    git add reports/primary_source_verification_v1.0/
    git -c core.pager=cat diff --cached --stat
    git commit -m "Add aggregate audit for three verified primary PDF sources"
    git push origin main

## Protocolo científico siguiente
No sustituir coeficientes sintéticos por diferencias
descriptivas sin identificación causal, errores estándar,
riesgo de sesgo y evaluación de transferibilidad a UTN.
La etapa posterior requiere al menos:
- Auditoría formal adecuada al diseño de los estudios.
- Revisión de otros candidatos con comparadores defendibles.
- Variables de resultado observables: aprendizaje,
  prácticas docentes y costos, no solo satisfacción.
- Diseño prospectivo de intervención UTN con evaluaciones
  antes y después y comparador institucional apropiado.
