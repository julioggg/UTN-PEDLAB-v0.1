# Paquete de cinco fuentes oficiales UTN para revisores A y B (fase 28)

Los dos evaluadores recibieron formularios ciegos en fase 27.
Ambos pueden utilizar el MISMO paquete de PDF originales UTN sin
conocer las puntuaciones E5 ni las decisiones del otro evaluador.

## Contenido: cinco documentos, 217 páginas PDF
1. PEDI 2025–2029: 75 páginas.
2. Informe Rendición de Cuentas 2025: 104 páginas.
3. Formulario preliminar Rendición de Cuentas 2025: 9 páginas.
4. Rendición de Cuentas 2024: 7 páginas.
5. Actualización del Modelo Educativo UTN 2026: 22 páginas.

Los originales se descargaron y registraron en CEDIA en fase 22
y siguen en results/utn_public_alignment_v1.2/pdf/.

## Crear ZIP íntegro en Singularity sin GPU ni nuevas descargas

    cd "$HOME/UTN-PEDLAB-v0.1"
    git pull --ff-only
    bash hpc/28_package_official_utn_sources.sh

Resultado:

    $HOME/PEDLAB_PARA_DESCARGAR_UTN_FASE27/FUENTES_OFICIALES_UTN_PARA_VALIDADORES.zip

El script verifica cada PDF original frente al inventory.json de
la fase 22, comparando bytes, SHA256 y páginas físicas. Incluye
los cinco PDF originales sin reescritura, un manual de revisión
y dos manifiestos (JSON y CSV) con URLs y hashes.

No se necesita OCR ni se incorpora ninguna versión OCR en este ZIP.
El Modelo Educativo 2026 original es escaneado: comprobarlo visualmente.

## Distribución
- Evaluador A recibe el ZIP de fuentes y su formulario A.
- Evaluador B recibe EL MISMO ZIP de fuentes y su formulario B.

No enviar el formulario del otro evaluador ni revelar ranking,
puntuaciones, condición de control o decisiones.

## Interpretación correcta
Las páginas citadas en los formularios corresponden a la numeración
física del PDF desde 1, no necesariamente al número impreso.
Un documento normativo o meta estratégica no es prueba de implementación
en el aula. Documentos de ejecución 2024/25 no demuestran por sí solos
adopción del modelo aprobado en septiembre de 2026.

El paquete se crea en HOME y NO se publica en GitHub. Los resultados
individuales de evaluación se conservan privados hasta la
adjudicación y producción de agregados verificables.
