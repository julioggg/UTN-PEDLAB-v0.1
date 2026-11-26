# Cómo descargar y distribuir los paquetes de revisión — UTN-PEDLAB

## Estado de partida validado en HPC

- 41 pruebas aprobadas en SLURM job 38084.
- 150 artículos muestreados en tres estratos de ranking.
- 21 registros de la muestra sin resumen.
- 8 registros muestreados superaban originalmente 512 tokens.
- Dos formularios privados de 150 filas cada uno; respuestas vacías.
- Commit de diseño público: bf175fc.
- Los formularios estaban en results/human_validation_v0.6 y NO en GitHub.

La versión inicial era CSV con columnas de respuesta y protocolo aparte;
los CSV *no tenían* guía integrada, fórmulas ni menús desplegables.

## Nuevo empaquetado (Python estándar, sin instalar paquetes)

Dentro de la sesión Singularity donde existe el repositorio:

    cd "$HOME/UTN-PEDLAB-v0.1"
    git pull --ff-only
    bash hpc/16_package_human_review.sh

El script comprueba 150 IDs únicos, que los archivos A y B tengan
idéntico conjunto de ID, orden independiente, campos de respuesta
BLANCOS y ninguna columna de ranking E5. Se niega a reemplazar
paquetes ya existentes para evitar pisar formularios distribuidos.

Se generan en tu $HOME:

    ~/PEDLAB_PARA_DESCARGAR/PEDLAB_VALIDACION_REVISOR_A.zip
    ~/PEDLAB_PARA_DESCARGAR/PEDLAB_VALIDACION_REVISOR_B.zip

Cada ZIP contiene:
- 01_LEER_PRIMERO_GUIA_ES.html — manual detallado de evaluación en español
- 02_FORMULARIO_REVISOR_A.csv (o B) — 150 títulos, DOI,
  resúmenes disponibles y campos por llenar
- 03_CATALOGO_CODIGOS_ES.csv — opciones exactas para codificación
- 04_ACLARACIONES_Y_ENTREGA.txt — entrega y confidencialidad.

No tienen menús desplegables: son CSV UTF-8 editables desde Excel
o Calc. Los evaluadores deben introducir literalmente los códigos
aceptados; una conversión a .xlsx antes de responder es posible,
pero para combinar resultados se conservará el CSV UTF-8 original
de 150 filas con su identificador estable.

## Descarga desde el NAVEGADOR CEDIA, sin SSH

1. En la sesión JupyterLab abierta desde el portal de CEDIA,
   ubica el panel izquierdo de archivos (File Browser).
2. Ve a tu carpeta personal HOME, luego a:
       PEDLAB_PARA_DESCARGAR
3. Haz clic derecho sobre cada ZIP y selecciona Download
   (o el menú de descarga del navegador de JupyterLab).
4. En tu computadora, verifica que ambos ZIP se hayan descargado.
5. Distribuye un ZIP diferente a cada revisor mediante un
   canal académico autorizado/privado; no publicar en GitHub.
6. Los evaluadores abren primero el archivo HTML y después el CSV.

JupyterLab muestra tu carpeta personal; por eso se crearon en HOME
y no dentro de results/ del repositorio.

## Alternativa Windows con SFTP (si tienes SSH configurado)

Manual oficial:
https://www.hpc.cedia.edu.ec/man/guias/ssh-windows/
https://www.hpc.cedia.edu.ec/man/guias/transferencia/

Para WinSCP: conectar por SFTP a hpc.cedia.edu.ec con la cuenta
CEDIA y llave privada autorizada, navegar a HOME/PEDLAB_PARA_DESCARGAR
y arrastrar los dos ZIP a tu equipo.

Nunca ejecutar scp/ssh desde la terminal de Singularity como si
fuera el equipo Windows; la conexión se hace desde tu computadora.

## Protocolo básico de doble codificación

- Solo docentes de educación SUPERIOR como población relevante.
- No clasificar como estudio de impacto un artículo solo por su título.
- La evaluación puede marcar:
  include_impact_candidate, include_context_candidate,
  exclude, uncertain.
- Razones y otros campos tienen catálogo en cada ZIP.
- Revisores NO comparten sus respuestas antes de la reconciliación.
- Fuentes sin resumen: verificar DOI, editor, fuente primaria;
  si no se puede determinar, marcar uncertain.
- Preservar openalex_id y encabezados; guardar CSV UTF-8.
- Después de la doble codificación se podrán calcular acuerdos
  y Precision@50 sobre estudios etiquetados/adjudicados.

## Privacidad

Estos ZIP incluyen resúmenes reconstruidos desde metadatos OpenAlex.
Mantenerlos privados a los evaluadores y equipo de revisión.
No enviarlos a un repositorio GitHub ni a un sitio abierto.
La guía del protocolo (SIN resúmenes) está en:
docs/HUMAN_E5_VALIDATION_PROTOCOL_v0.6.md
