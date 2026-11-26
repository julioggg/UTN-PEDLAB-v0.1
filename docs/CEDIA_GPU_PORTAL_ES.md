# CEDIA GPU desde Open OnDemand o SSH

## Diagnóstico confirmado
La ejecución CPU v0.5 terminó (29 tests, 1024 escenarios) y se publicó
con commit 30aa773. La terminal Singularity en compute-0-0 sigue sin
sbatch/squeue; no se ha enviado ningún GPU job. El Python de esa
sesión CPU carecía de torch, transformers y sentence-transformers.

## Ruta web sin sbatch: Open OnDemand
Documentación: https://www.hpc.cedia.edu.ec/man/pasos/2-navegador/

1. Acceder a https://hpc.cedia.edu.ec con la cuenta autorizada.
2. En Interactive Apps, abrir JupyterLab con GPU o Escritorio remoto (GPU).
   Si la interfaz permite escoger GPU, seleccionar una sesión GPU.
3. En la NUEVA terminal de esa aplicación, no la sesión CPU anterior:

    cd "$HOME/UTN-PEDLAB-v0.1"
    git pull --ff-only
    bash hpc/10_gpu_portal_interactive.sh

4. Compartir la salida sin claves ni tokens. El script falla expresamente
   cuando no existe asignación SLURM, falta PyTorch o CUDA no opera.
   El archivo local results/gpu_preflight/portal_gpu_status.json
   queda ignorado por Git.

La presencia del comando nvidia-smi en el contenedor no demuestra CUDA
asignada. Cerrar sesión GPU al terminar para liberar recursos.

## Ruta CLI: nodo de acceso vía SSH
Desde otra terminal del equipo local con clave SSH autorizada:

    ssh TU_USUARIO@hpc.cedia.edu.ec
    cd "$HOME/UTN-PEDLAB-v0.1"
    git pull --ff-only
    command -v sbatch
    sbatch hpc/09_gpu_smoke.sbatch

El script usa gpu-dev, una A100 MIG 2g.10gb solicitada; confirmar
disponibilidad en el nodo real. Si no existe ese perfil en gpu-dev,
revisar sinfo y la documentación, no reintentar indefinidamente.

Manual GPU: https://www.hpc.cedia.edu.ec/man/guias/gpu/
Manual Python: https://www.hpc.cedia.edu.ec/man/guias/python/

## Investigación posterior
El motor GPU de texto público OpenAlex ya existe:
src/pedlab/semantic_gpu.py (multilingual-e5-base).
NO ejecutarlo todavía sin CUDA, Torch, SentenceTransformers y
espacio de caché /work/$USER/.cache/huggingface.
Los embeddings solo ayudan a priorizar cribado humano, no demuestran
beneficios ni sustituyen selección independiente de literatura.
