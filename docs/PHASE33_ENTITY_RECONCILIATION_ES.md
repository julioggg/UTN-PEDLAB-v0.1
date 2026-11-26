# UTN-PEDLAB — Fase 33: conciliación documental privada

## Propósito

Preparar una conciliación humana de los 39 casos grado A adjudicados en la fase 31.
El código es público; los datos de revisión, documentos, OCR, identificadores de caso
y notas permanecen únicamente en CEDIA, bajo results/ (excluido por .gitignore).

No se infieren automáticamente acciones únicas, tríadas P–A–I, implementación
en aula ni efectos causales.

## Primer uso en CEDIA

Desde Singularity:

~~~bash
cd "$HOME/UTN-PEDLAB-v0.1"
git pull --ff-only origin main
mkdir -p results/utn_document_validation_v1.6/phase33_review_import_private
chmod 700 results/utn_document_validation_v1.6/phase33_review_import_private
~~~

Usando JupyterLab, subir solamente estos dos formularios privados
a la carpeta creada:

- FASE32_REVISOR_A_39_CASOS_COMPLETADO.csv
- FASE32_REVISOR_B_39_CASOS_PRIVADO.csv

No sobrescribir los originales de phase32_entity_review_private, incluidos
FASE32_REVISOR_A_39_CASOS_PRIVADO.csv, FASE32_REVISOR_B_39_CASOS_PRIVADO.csv
y MANIFIESTO_PRIVADO.json.

Luego:

~~~bash
cd "$HOME/UTN-PEDLAB-v0.1"
bash hpc/33_prepare_utn_entity_consensus.sh
~~~

El programa verifica hashes SHA256 y los 21 campos inmutables frente a las
matrices originales. Genera, sin sobrescribir, en
results/utn_document_validation_v1.6/phase33_consensus_private/:

- REVISAR_12_PARES_PRIVADO.csv
- REVISAR_39_CASOS_PRIVADO.csv
- REVISAR_CANDIDATOS_PAI_PRIVADO.csv
- REVISAR_OCR_PRIVADO.csv
- AUDITORIA_PRELIMINAR_PRIVADA.json
- UTN_PEDLAB_FASE33_ADJUDICADOR_PRIVADO.zip

El paquete debe ir al adjudicador humano por un canal privado.
Nunca publicar estos archivos en GitHub. El conteo de pares es resultado del
contenido de los CSV; el nombre REVISAR_12_PARES conserva la denominación
del paquete de trabajo actual.

Si un archivo falta, el procedimiento se detiene con una ruta explícita.
Si los originales o sus huellas no coinciden, falla sin generar el paquete.
Si ya existe phase33_consensus_private, se niega a sobrescribirla.
