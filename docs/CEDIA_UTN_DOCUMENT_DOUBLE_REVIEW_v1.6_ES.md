# Fase 27 — doble revisión humana del mapa P–A–I UTN (v1.6)

## Para qué sirve
El corpus de siete PDF oficiales UTN (5 con texto nativo, 2 con OCR
automático no validado) fue indexado en 1.039 fragmentos.
Dos motores diferentes recuperaron 90 candidatos cada uno:
similitud léxica y multilingual-E5-base en GPU A100/MIG. **Son
candidatos de búsqueda, no 180 relaciones institucionales confirmadas.**

El script compara ambos motores mediante identidad exacta
**prioridad + rol + documento + página física + desplazamiento**,
elimina casos repetidos y obtiene una unión de tamaño variable
(hasta 180). Se añaden 2 casos control por combinación
6 prioridades × 3 roles, donde existan; hasta 36 casos adicionales.
Son *controles de auditoría sin etiqueta*, NO ejemplos negativos conocidos.

Se crea un formulario de doble revisión ciega para A y B con los
mismos casos en orden distinto. Ninguno conoce el motor, rango,
puntuación ni condición de control de un caso.

## Ejecutar en Singularity (NO necesita GPU)
    cd "$HOME/UTN-PEDLAB-v0.1"
    git pull --ff-only
    bash hpc/27_prepare_utn_document_validation.sh

No volver a ejecutar las fases de extracción 22/25 sobre los PDF
escaneados; sobrescribirían el corpus combinado y se perdería la
indexación OCR. Se verifica que el hash de los 1.039 fragmentos
corresponda a la auditoría ya publicada y que E5 tenga
exactamente la revisión de encoder registrada en GitHub.

## Dónde descargar
JupyterLab debe mostrar el directorio
    $HOME/PEDLAB_PARA_DESCARGAR_UTN_FASE27/

Contendrá exactamente dos archivos ZIP:
    UTN_PEDLAB_VALIDACION_DOCUMENTAL_A.zip
    UTN_PEDLAB_VALIDACION_DOCUMENTAL_B.zip

**Un evaluador recibe SOLO el archivo A; el otro SOLO B.**
No compartir formularios ni respuestas durante la codificación.
En cada ZIP se encuentran guía española, CSV en blanco y notas.

El coordinador conserva en privado:
    results/utn_document_validation_v1.6/MASTER_CANDIDATOS_PRIVADO.csv
    results/utn_document_validation_v1.6/MANIFIESTO_PRIVADO.json

No subir ningún archivo de los directorios anteriores a GitHub.

## Código de evaluación
Cada registro apunta a PDF UTN oficial y página física. El evaluador
debe abrir el original y comprobar si el texto y contexto realmente
fundamentan el rol solicitado:
- P: prioridad normativa aprobada/declared;
- A: acción reportada de forma concreta por la institución;
- I: indicador operativo medido, distinguiendo metas planificadas.

Escala:
- A = prueba documental directa;
- B = apoyo parcial/indirecto;
- C = coincidencia temática sin prueba;
- D = contradicción o incompatibilidad cronológica/de alcance;
- U = insuficiente/ambiguo, incluida OCR no comprobable.

Columnas adicionales: página verificada, cita confirmada, fuente OCR,
periodo real, definición del indicador y notas del revisor.

Un grado A **no** confirma implementación del modelo 2026,
práctica observada ni aprendizaje causado por PEDLAB.
Actividades de 2024–25 no demuestran adopción del modelo en 2026.

## Antes de entregar resultados
Comprobar ambas hojas completadas por separado. No llenar por IA
las decisiones de los revisores humanos ni utilizar autoaceptación E5.
Después elaborar importador de adjudicación con:
concordancia por clase, kappa de Cohen cuando proceda,
porcentaje de citas comprobadas, precisión por motor y prioridad,
comparación con controles y relación de brechas de evaluabilidad.

Los controles no permiten inferir exhaustividad ni recall de todo el
universo documental sin una muestra/protocolo que lo justifique.
El corpus de solo siete documentos oficiales es un piloto, NO una
demostración de cobertura total del sitio utn.edu.ec.

## Publicación GitHub: SOLO agregados
Cuando el script imprima SUCCESS:
    git add reports/utn_document_validation_v1.6/
    git -c core.pager=cat diff --cached --name-only
    git commit -m "Add aggregate lexical-E5 overlap and blinded UTN review design"
    git push origin main

Los paquetes contienen texto de documentos y campos de codificación;
no publicarlos, ni sus hashes por fila, ni las respuestas. Las cifras
públicas siguen siendo solo auditoría de recuperación; ningún enlace
se considera humanamente verificado hasta tener revisiones completas.
