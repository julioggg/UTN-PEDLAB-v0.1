# CEDIA HPC — `Singularity>` sin comandos SLURM

## Síntoma

```text
Singularity> sbatch hpc/01_pilot.sbatch
bash: sbatch: command not found
```

## Interpretación

El código se clonó correctamente, pero `sbatch`, `sinfo` y `squeue` no están presentes en la sesión activa del contenedor. Esto no demuestra que SLURM falte del clúster. En la documentación de CEDIA se indica que la gestión SLURM se realiza desde el nodo de acceso.

## Diagnóstico no intrusivo (en Singularity)

```bash
printf 'current_host=%s\n' "$(hostname)"
printf 'allocated_job=%s\n' "${SLURM_JOB_ID:-none}"
printf 'slurm_client=%s\n' "$(command -v sbatch || echo unavailable)"
pwd
```

Si no hay acceso al cliente SLURM, usar `exit` para regresar al entorno del anfitrión donde se lanzó Singularity. Si `exit` termina toda la sesión, volver a abrir una terminal del nodo de acceso del portal Open OnDemand o reconectar por SSH a CEDIA.

```bash
exit
```

## En la terminal del nodo de acceso (fuera del contenedor)

```bash
hostname
command -v sbatch
command -v sinfo
sinfo -o '%P %a %l %D'
cd "$HOME/UTN-PEDLAB-v0.1"
git rev-parse HEAD
sbatch hpc/01_pilot.sbatch
squeue -u "$USER"
```

### Si sigue faltando `sbatch`

No ejecutar el piloto en un nodo de login ni instalar SLURM con pip/apt. Verificar acceso a la terminal del nodo de acceso de CEDIA y recopilar:

```bash
printf 'host=%s user=%s slurm_job=%s\n' "$(hostname)" "$(whoami)" "${SLURM_JOB_ID:-none}"
command -v module || true
echo "$PATH"
ls -ld /usr/bin/sbatch /opt/slurm/bin/sbatch 2>/dev/null || true
```

Si el nodo de acceso oficial tampoco expone SLURM, contactar al soporte CEDIA con ese diagnóstico. No publicar claves, tokens ni credenciales.

Documentación:
- https://www.hpc.cedia.edu.ec/man/guias/slurm/
- https://www.hpc.cedia.edu.ec/en/solicitar-acceso/
