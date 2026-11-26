# UTN-PEDLAB — Fase 35: integración de evidencias públicas

El proyecto contiene **tres unidades no intercambiables**:
(1) casos de pasajes/documentos UTN, (2) bibliografía exploratoria,
y (3) escenarios computacionales **sintéticos**. Ninguna es un ensayo
pedagógico ni estima efectos causales observados en la UTN.

## Alcance
La fase 35 lee **solo** los informes JSON agregados ya presentes en
\`reports/\`, nunca \`results/\` ni \`data/private/\`.
Antes de producir nuevas tablas verifica que los conteos conservan
sus unidades y sus denominadores, incluida la concordancia entre:

- Siete documentos oficiales, 1.039 fragmentos recuperables,
  90 candidatos lexicales, 90 E5, 17 coincidencias, 36 controles,
  199 casos finales (39 A, 26 B, 134 C).
- Treinta y nueve casos A; 31 entidades documentales
  (22 de prioridad, 7 de acción, 2 de indicador) dentro de esa
  selección. Seis vínculos parciales; 0 tríadas P–A–I completas.
- Corpus OpenAlex exploratorio de 381 registros; revisión humana
  de 150; 28 candidatos de impacto; 23 PDF auditados; 5 PDF faltantes,
  2 discrepancias DOI, ninguna evaluación RoB ni efecto causal elegible.
- 1.024 escenarios con 32 réplicas × 5 políticas = 163.840
  evaluaciones **sintéticas**; estimaciones condicionales a supuestos,
  nunca intervalos de confianza empíricos.

## Ejecución en CEDIA

~~~bash
cd "$HOME/UTN-PEDLAB-v0.1"
git pull --ff-only origin main
bash hpc/35_integrate_public_evidence.sh
~~~

No requiere cargar ningún archivo privado, conexión GPU, nuevas
descargas ni volver a ejecutar OpenAlex/E5. Se niega a sobrescribir
un informe previo. Producirá:

- \`reports/integrated_evidence_v0.1/audit.json\`:
  hashes SHA256 de los informes fuente, verificaciones y criterios
  de suficiencia científica.
- \`TABLE_1_EVIDENCE_LAYERS.csv\`:
  magnitudes, unidades, fuente y alcance permitido.
- \`TABLE_2_SYNTHETIC_WINNERS.csv\`:
  conteos de políticas que maximizan SOLO beneficio hipotético.
- \`TABLE_3_SYNTHETIC_PAIRED_CONTRASTS.csv\`:
  cuantiles de escenarios; **no** intervalos de confianza.
- \`README.md\`: interpretación científica y límites.

## Resultados que sí se pueden reportar
La descripción de la selección documental, concordancia y adjudicación,
el conteo de entidades en la muestra y la sensibilidad de políticas
hipotéticas frente a parámetros/modelos dados.

## Resultados que NO se pueden reportar
Efectividad pedagógica demostrada, beneficio causal del PEDLAB,
detección universal de acciones institucionales, precisión/recall
institucional global, ausencia de una acción porque no apareció en la
muestra, revisión PRISMA exhaustiva o comparación empírica calibrada.

## Bloqueos editoriales
Faltan 5 PDF candidatos de impacto, 2 identidades DOI requieren
conciliación, no se aplicó una evaluación formal de riesgo de sesgo,
no se calificó ningún coeficiente causal y no se ha comprobado
portabilidad del marco en otra institución.

Antes de subir a GitHub, revisar la salida de \`git diff --cached\`.
Nunca publicar formularios privados, IDs de caso, PDF originales ni
texto OCR sin autorización.
