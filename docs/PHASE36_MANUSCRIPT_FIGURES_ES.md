# UTN-PEDLAB — Fase 36: figuras científicas de evidencia agregada

## Alcance y diseño

Se producen **cuatro figuras vectoriales SVG** y **dos tablas fuente** a partir
exclusivamente de informes agregados públicos existentes en el repositorio.
No hay necesidad de GPU, PDF originales, OCR, archivos privados ni librerías
gráficas adicionales. Los SVG son independientes de la resolución y conservan
textos y formas vectoriales editables mediante herramientas compatibles.

Las visualizaciones no contienen datos de docentes ni estudiantes, y no
son pruebas de implementación institucional o beneficio pedagógico.

## Ejecutar en CEDIA

~~~bash
cd "$HOME/UTN-PEDLAB-v0.1"
git pull --ff-only origin main
bash hpc/36_build_manuscript_figures.sh
~~~

Este comando rehace las pruebas de la fase 35 y comprueba los números
negativos de los contrastes, ejecuta pruebas propias de la fase 36,
genera los archivos y realiza un control de privacidad.
No sobrescribe resultados existentes.

La salida estará en \`reports/manuscript_figures_v0.1/\`.

## Figuras entregadas

- **Figure 1**: barras apiladas con evidencia documental A/B/C
  por los seis dominios (199 casos seleccionados, NO cobertura universal).
- **Figure 2**: 22 prioridades, siete acciones y dos indicadores,
  deduplicados dentro de los 39 casos A (31 entidades, NO censo UTN).
- **Figure 3**: políticas con mayor beneficio hipotético por cuartil
  de presupuesto simulado, cuatro × 256 escenarios; el criterio
  no incorpora costes ni equidad.
- **Figure 4**: contrastes pareados del beneficio sintético P3–P1 y
  P3–P4, intervalos de percentiles de los escenarios, NO IC empíricos.

Además:

- TABLE_4_GRADES_BY_POLICY_DOMAIN.csv
- TABLE_5_SYNTHETIC_WINNERS_BY_BUDGET.csv
- FIGURE_CAPTIONS.md
- audit.json: SHA256 de cada entrada y artefacto

Se recomienda comprobar visualmente las cuatro figuras en JupyterLab.
Los SVG se pueden convertir a PNG/TIFF a 600 dpi (manteniendo
dimensiones físicas apropiadas) durante la preparación editorial.
El script no etiqueta un SVG como "600 dpi" porque ese concepto
no es aplicable a geometría vectorial.

## Política de publicación

Antes del commit, revisar \`audit.json\`, las dos tablas y
\`FIGURE_CAPTIONS.md\`. Publicar únicamente la carpeta generada
dentro de \`reports/\`, nunca registros de \`results/\` ni los
formularios o PDF originales.
