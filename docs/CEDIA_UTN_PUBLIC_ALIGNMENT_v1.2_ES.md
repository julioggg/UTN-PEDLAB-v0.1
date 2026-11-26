# Fase 22/23 — Mapa documental de correspondencia UTN-PEDLAB

## Hallazgo de temporalidad: modelo vigente de septiembre 2026
La **Actualización del Modelo Educativo de la UTN** fue aprobada el
21-09-2026 mediante resolución UTN-HCU-SO-2026-0234-R. Por tanto,
los informes de ejecución 2024 y 2025 documentan **actividad anterior**
al modelo 2026. No pueden demostrar su implementación.

Los planes/anexos describen prioridades; informes anuales describen
acciones *reportadas*; los indicadores públicos son mediciones agregadas
reportadas por la universidad. Ninguno es observación de aula.

## Pregunta científica central
¿En qué medida las prioridades pedagógicas de los planes y del modelo
educativo actualizado tienen **correspondencia documental verificable**
con acciones y métricas públicas, y qué brechas de evaluabilidad
preceden a la propuesta del laboratorio PEDLAB?

Este es un **análisis institucional ex-ante**, no una evaluación de
impacto ni una auditoría individual de docentes.

## Fuentes en el registro reproducible
\`docs/public_alignment_v1.2/source_registry.json\`
contiene enlaces oficiales de la UTN al PEDI, actualización del Modelo
Educativo 2026, Rendición de Cuentas 2025, formulario 2025,
Rendición de Cuentas 2024, modelo histórico 2020 e instructivo.

**Importante:** una fuente de 2024/25 no puede contarse como acción
de implementación del modelo aprobado en septiembre de 2026.

## En HPC CEDIA: etapa CPU (sin GPU)

    cd "$HOME/UTN-PEDLAB-v0.1"
    git pull --ff-only
    bash hpc/22_collect_public_utn_documents.sh

El script:
1) Ejecuta pruebas automáticas.
2) Descarga PDFs oficiales sin salir de dominios *.utn.edu.ec.
3) Conserva PDFs y hashes bajo \`results/utn_public_alignment_v1.2/pdf/\`
   (gitignored; nunca subir los textos completos a GitHub).
4) Extrae texto por página mediante \`pdftotext\` o PyMuPDF o pypdf.
5) Segmenta en ventanas cortas preservando página documental.
6) Calcula ranking TF-IDF lexical de pasajes para seis prioridades.
7) Genera cola privada de enlaces **candidatos por revisar** y
   reporte agregado público, sin declarar implementación verificada.

Si no pueden descargarse PDFs por restricciones de red, el script marca
\`not_downloaded\`. Puedes descargar personalmente el PDF desde
la URL del registro y subirlo **con el nombre exacto ID.pdf** en
\`results/utn_public_alignment_v1.2/pdf/\`. Luego reejecuta el script.
No inventar PDF no disponibles. Si el binario \`pdftotext\` no existe,
usar PyMuPDF disponible, o pedir apoyo al administrador; no instalar
paquetes arbitrariamente dentro del contenedor.

## Fase GPU E5 opcional (tras CPU, con GPU asignada)

    bash hpc/23_map_utn_policy_action_indicator_gpu.sh

Usa el mismo encoder \`intfloat/multilingual-e5-base\` y revisión
pinned del experimento de recuperación anterior, input token-safe
de máx. 512 tokens, normaliza embeddings e informa versión/GPU.
La similitud coseno es **recuperación temática**, NO evidencia validada.

Si CEDIA no asigna GPU, el ranking lexical ya genera una lista
auditable y permite comenzar la validación humana.

## Salidas, interpretación y privacidad
- Private: \`results/utn_public_alignment_v1.2/pdf/\` (PDFs)
- Private: \`results/utn_public_alignment_v1.2/pages.jsonl\`
- Private: \`results/utn_public_alignment_v1.2/link_candidates_lexical.csv\`
- Private: \`results/utn_public_alignment_v1.2/link_candidates_e5.csv\`
- Public aggregated only:
  \`reports/utn_public_alignment_v1.2/audit_lexical.json\`
  \`reports/utn_public_alignment_v1.2/audit_e5.json\` (si GPU)
- All candidate rows have \`PENDING_HUMAN_VALIDATION\`.
- Missing evidence remains **unobserved**, never "no existe".

No hacer \`git add -A\`. Tras revisar contenido de auditoría:
    
    git add reports/utn_public_alignment_v1.2/
    git -c core.pager=cat diff --cached --stat
    git commit -m "Add aggregated baseline UTN public policy-alignment retrieval audit"
    git push origin main

## Antes de cualquier figura publicable
Un par de revisores debe comprobar en fuentes primarias el sentido y
página de cada enlace, y marcar:
- \`P\` = prioridad política o meta (aprobada/documentada);
- \`A\` = acción institucional efectivamente REPORTADA;
- \`I\` = indicador operativo públicamente DOCUMENTADO;
- \`G\` = brecha de medición o falta de trazabilidad en documentación
  consultada (nunca afirmar ausencia institucional);
- \`U\` = insuficiente/ambiguo.

Calcular acuerdo entre revisores y adjudicar discrepancias. Para
reducir sesgo seleccionar muestras en bandas de similitud alta,
media y baja, además del top-k. Mantener documentados negativos.

Una arista se publica como **correspondencia documental** solo
tras verificar título, fecha, página, texto y adecuación del
concepto, su periodo temporal y su naturaleza operacional.

## Figuras científicas previstas, una vez validado el mapa
1. Diagrama Sankey/P-A-I con grosor según número de enlaces
   documentales validados (NO tamaño de impacto).
2. Heatmap de cobertura documental por prioridad y clase de evidencia.
3. Línea de tiempo: PEDI 2025–29 -> modelo aprobado Sep 2026 ->
   documentos de gestión anteriores/posteriores, sin inversión cronológica.
4. Evidencia internacional de 23 textos accesibles por diseño
   versus carencias de evaluación UTN (dos niveles, no comparación causal).

## Esqueleto del manuscrito
Título provisional:
**From Policy to Evaluability: A Reproducible Public-Document
Alignment Audit for a Proposed Pedagogical Development Laboratory
in Ecuadorian Higher Education**

Preguntas:
- RQ1. ¿Cuáles prioridades docentes oficiales son explícitas
  y qué evidencia pública las acompaña?
- RQ2. ¿Qué proporción de prioridades dispone de acciones
  reportadas y/o indicadores públicos verificables, estratificados
  por año y nivel de evidencia?
- RQ3. ¿Qué vacíos de evaluabilidad justifican la arquitectura
  prospectiva de PEDLAB?
- RQ4. ¿Cómo cambia el ranking/alineación al utilizar TF-IDF
  frente a multilingual E5, y qué grado de acuerdo humano obtiene?

Evitar presentar como "revisión sistemática PRISMA" la bibliografía
exploratoria OpenAlex (381 trabajos, 150 anotados, 23 PDF completos
o parciales de 28 candidatos de impacto).
La validación de 150 trabajos pertenece a la revisión bibliográfica
internacional y **NO** valida las correspondencias P-A-I UTN.
