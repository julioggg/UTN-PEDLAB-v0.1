# UTN-PEDLAB — Auditoría integral de 23 PDF privados, fase 21 (v1.1)

## Insumos
El investigador descargó 23 documentos originales y los entregó en
`articulos.zip`. Son 23 de los 28 candidatos de impacto obtenidos
por anotación humana de una búsqueda exploratoria OpenAlex
de 381 registros; faltan los candidatos 2, 6, 8, 23 y 24.

Se examinaron títulos/DOI en primera página, métodos y cuadros de
resultados; cuando un dato procedía de tablas, se contrastó su diseño
en la versión visual del PDF. Los 23 PDF originales se empaquetaron
sin alterarlos. El archivo incluye **16 filas de resultados
descriptivos** (no 16 efectos causales), 27 alertas metodológicas y
una hoja de Excel de 6 pestañas con las 28 referencias.

DOI en conflicto con los antiguos metadatos:
- Candidato 10, *Effectiveness of Faculty Development Programme for the
  Young Faculty*: DOI indicado en PDF `10.5220/0012533700003792` frente
  a DOI del catálogo `10.69848/sreports.v1i1.4797`.
- Candidato 18, *The Effect of Teacher Professional Development on
  Student Learning* (Afganistán): DOI impreso
  `10.68233/sjau.01012025-1`, no el DOI `bbrz` previamente listado.

No se reemplazan metadatos históricos; se guardan ambos valores
y la discordancia. La prepublicación medRxiv (candidato 17)
requiere verificar si existe publicación definitiva.
El candidato 22 solo está disponible como resumen ejecutivo.

## Diferenciar diseño, mediciones y causalidad
- Datos pre-post sin control, p.ej. autoeficacia docente o
  tests de pedagogía: cambio descriptivo, NO beneficio causal.
- Comparaciones de dos grupos no aleatorizados y mediciones
  retrospectivas pueden estar confundidas por selección.
- La investigación-acción de observación tiene n=98 observaciones
  iniciales vs n=13 posteriores, SIN pares ni efecto independiente.
- Wilcoxon r de autoevaluaciones (Pekkarinen) es efecto estadístico
  dentro del estudio; no un estimador causal transportable.
- Encuestas poscurso y resultados cualitativos sirven
  para protocolos y teoría; NO deben combinarse con
  diferencias de medias en un metaanálisis cuantitativo.
- Sin evaluación formal de riesgo de sesgo, no aceptar
  ningún coeficiente observado como parámetro causal calibrado.

## Descargar ZIP privado y cargar a CEDIA

Descargar desde esta conversación:
`UTN_PEDLAB_HPC_EVIDENCIA_23_PDF_v1.1.zip`

1) En sesión Singularity:
    cd "$HOME/UTN-PEDLAB-v0.1"
    git pull --ff-only
    mkdir -p data/private/primary_sources_v1.1

2) En JupyterLab File Browser, subir el ZIP **sin descomprimir** a:
    data/private/primary_sources_v1.1/

3) Volver a Singularity y ejecutar:
    bash hpc/21_verify_all_pdf_sources.sh

La fase requiere Python estándar, sin GPU y sin bajar dependencias.
También comprueba que sigue presente el ZIP privado de v0.9:
`data/private/evidence_extraction_v0.9/PEDLAB_HPC_EXTRACCION_COMPLETADA_PRIVADA_v0.9.zip`

## Qué verifica el importador
- SHA256 completo del ZIP v1.1 y de 23 PDF + matriz XLSX y 4 CSV.
- Cada PDF y referencia `openalex_id` están conectados a los
  28 candidatos del paquete v0.9 por título/DOI original/rank.
- Se preservan exactamente 23 PDF, 5 ausentes, 2 conflictos
  DOI, 16 outcomes y 27 advertencias.
- Comprobaciones aritméticas de cambios post-pre y cambios
  descriptivos entre grupos; se rechaza la columna causal.
- El informe público contiene SOLO conteos y hashes, sin DOI,
  títulos, resultados por fila, abstracts ni archivos PDF.

## Publicar solo agregados

Si aparece SUCCESS:

    git add reports/primary_source_verification_v1.1/
    git -c core.pager=cat diff --cached --stat
    git commit -m "Add aggregate audit of 23 primary-source PDFs and 28 candidates"
    git push origin main

No usar `git add -A`. El ZIP debe permanecer en
`data/private/`. No subir en GitHub textos completos,
matrices con filas individuales o notas de extracción.

## Etapa científica posterior
Para sustentar un artículo Q1:
1. Resolver DOI discrepantes y obtener los 5 PDF faltantes.
2. Seleccionar estudios aptos para síntesis por diseño/resultado,
   evaluar formalmente riesgo de sesgo (según diseño y pregunta).
3. Extraer desviaciones, covarianzas pre-post, efectos del comparador
   y datos necesarios para incertidumbre solo si están publicados.
4. No alterar el simulador con efectos causales no identificables.
5. Diseñar evaluación prospectiva, razonable y ética del PEDLAB UTN.
