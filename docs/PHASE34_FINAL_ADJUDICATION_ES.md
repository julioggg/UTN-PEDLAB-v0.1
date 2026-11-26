# UTN-PEDLAB — Fase 34: importación de la adjudicación humana

Se integran 12 pares, 39 casos, 6 propuestas de vínculos y 23 decisiones OCR. La deduplicación se limita a 39 casos documentales A seleccionados: no es un censo institucional ni prueba implementación, aprendizaje o efectos causales.

## Flujo en CEDIA

1. En Singularity ejecutar:
~~~bash
cd "$HOME/UTN-PEDLAB-v0.1"
git pull --ff-only origin main
mkdir -p results/utn_document_validation_v1.6
~~~

2. Subir **un solo archivo ZIP** mediante JupyterLab a la ruta:
results/utn_document_validation_v1.6/UTN_PEDLAB_FASE34_4_FORMULARIOS_COMPLETADOS_PRIVADO.zip

El paquete contiene cuatro CSV adjudicados y MANIFIESTO_SHA256_PRIVADO.json. No extraer manualmente ni sobrescribir los archivos originales de phase33_consensus_private/.

3. Ejecutar:
~~~bash
bash hpc/34_import_utn_final_entity_adjudication.sh
~~~

El importador coteja la estructura, registros, SHA256 y los campos inmutables con la fase 33; exige adjudicaciones completas; verifica la coherencia de equivalencias, referencias canónicas, roles, propuestas P–A–I y controles OCR. No relee las siete fuentes PDF y no certifica por sí mismo citas literales.

Salidas privadas: results/utn_document_validation_v1.6/phase34_final_private/.
Salidas agregadas (revisar antes del commit): reports/utn_entity_reconciliation_v2.2/.

**Nunca publicar formularios, OCR, textos, identidades de casos ni mapeos privados.** El software se niega a sobrescribir salidas anteriores.
