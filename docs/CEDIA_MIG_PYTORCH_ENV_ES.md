# UTN-PEDLAB: A100 MIG GPU 10 GiB, Python CUDA propio

Diagnóstico real de la sesión del usuario: SLURM JOB 38084,
partición interactive, GPU NVIDIA A100-SXM4-40GB con MIG 2g.10gb,
driver 535.247.01, biblioteca libcuda.so.1 accesible y dispositivos
/dev/nvidia visibles en Singularity python-base-jupyter.sif.
El único bloqueo confirmado era la ausencia de PyTorch y
sentence-transformers en Python 3.10.20. El módulo del sistema falla
dentro del contenedor porque falta el ejecutable Lmod en la ruta
referenciada, y el montaje /work/$USER no es visible.

Referencias:
- https://www.hpc.cedia.edu.ec/man/guias/python/
- https://www.hpc.cedia.edu.ec/man/guias/gpu/
- https://pytorch.org/get-started/previous-versions/
- https://docs.nvidia.com/cuda/archive/12.1.0/cuda-toolkit-release-notes/

### Primera fase (sin instalar nada)

Dentro de la sesión GPU actual y con autorización:

    cd "$HOME/UTN-PEDLAB-v0.1"
    git pull --ff-only
    bash hpc/12_prepare_gpu_env.sh check

La preparación revisa ruta writable, espacio libre filesystem,
posible cuota de usuario y compatibilidad básica de venv. No hace
cambios cuando se usa check. El almacenamiento preferido es /work
cuando exista y sea writable; si no, se propone HOME en una carpeta
privada de usuario. El resultado df no mide necesariamente la cuota
individual del usuario.

### Instalar (solo con espacio/cuota confirmados)

Si el workspace tiene por lo menos unos 12 GiB realmente disponibles
para la cuota del usuario, y la sesión GPU sigue activa:

    bash hpc/12_prepare_gpu_env.sh install

No modifica /usr/local Python compartido. Crea entorno venv separado,
usa Torch 2.5.1 con CUDA 12.1, Transformers 4.48.3,
SentenceTransformers 3.4.1 y numpy<2, y comprueba la GPU mediante
una operación matricial CUDA. NVIDIA documenta para CUDA 12.1 GA
un driver Linux >=530.30.02; el observado es 535.247.01.
Esto hace técnicamente plausible la compatibilidad, que igualmente
DEBE confirmarse mediante la prueba real en la GPU MIG.

Si /work se vuelve visible fuera de Singularity, es recomendable
configurar PEDLAB_ENV_BASE en una ubicación autorizada de /work:

    export PEDLAB_ENV_BASE="/work/$USER/utn-pedlab-gpu"
    bash hpc/12_prepare_gpu_env.sh check
    bash hpc/12_prepare_gpu_env.sh install

Solo hacerlo si la ruta está montada y puedes escribir en ella.
Si el espacio de HOME es insuficiente, NO ejecutar install: salir a una
terminal host del portal y habilitar un ambiente en /work siguiendo
el manual CEDIA. Evitar llenar HOME o reinstalar paquetes globales.

### Ejecutar el encoder E5 cuando CUDA haya pasado

    bash hpc/13_run_semantic_gpu_env.sh

El modelo intfloat/multilingual-e5-base es preentrenado y publico.
Su descarga y cache consumen almacenamiento e Internet.
Genera vectores de títulos y resúmenes públicos OpenAlex; la cola
semántica exportada permanece en reports/semantic_triage_v0.4.
Los embeddings y textos locales permanecen en results/ ignorado por Git.
No se toman decisiones de elegibilidad ni se calculan efectos reales.

Si los informes son correctos, publicar SOLO reportes:

    git add reports/semantic_triage_v0.4/
    git -c core.pager=cat diff --cached --stat
    git commit -m "Add CEDIA CUDA multilingual E5 bibliography triage"
    git push origin main

### Nota científica
Hay 381 candidatos bibliográficos sin cribado independiente ni tamaños
de efecto verificados. Los embeddings y la optimización son etapas
computacionales, no validación real de intervenciones en UTN.

## Corrección v0.4.1: fallo pip en CUDA-only index

La primera instalación real en SLURM 38084 descargó parte de Torch
2.5.1+cu121 y varias bibliotecas NVIDIA, pero pip 26.1.1 rechazó
algunos metadatos del espejo del índice de PyTorch (Jinja2 y
`typing-extensions`) y, al intentar construir una distribución fuente,
no encontró `flit_core` en ese índice CUDA. El entorno virtual
quedó creado pero sin torch y sin numpy.

Se actualizó `hpc/12_prepare_gpu_env.sh` para instalar primero
las dependencias Python comunes desde PyPI, solicitar después de forma
explícita el wheel `torch==2.5.1+cu121` mediante ambos índices
y finalmente instalar SentenceTransformers desde PyPI. Se evitan
paquetes fuente con `--only-binary=:all:` y se comprueba la
consistencia con `pip check`.

Si la cuota personal lo permite, reutiliza el mismo venv:

    cd "$HOME/UTN-PEDLAB-v0.1"
    git pull --ff-only
    bash -n hpc/12_prepare_gpu_env.sh
    bash hpc/12_prepare_gpu_env.sh install

No borrar la carpeta del entorno incompleto ni usar sudo. Las descargas
parciales de la instalación anterior pueden requerir repetición porque
se utilizó `--no-cache-dir`. Si el proceso falla, copiar desde
la PRIMERA línea `ERROR` de pip, no ejecutar aún el script E5.
