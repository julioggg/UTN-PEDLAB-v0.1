# CEDIA GPU preflight: MIG A100 and E5 multilingual

Validated CPU session: SLURM interactive job 38070, 32 allocated CPUs.
Python 3.10.20 had numpy, scipy and sklearn, but no torch,
transformers or sentence_transformers. Availability of nvidia-smi
does NOT confirm CUDA allocation. Do not force GPU training on that
CPU session.

Official CEDIA guide: https://www.hpc.cedia.edu.ec/man/guias/gpu/

From the official CEDIA LOGIN node (where sbatch is exposed):

    cd "$HOME/UTN-PEDLAB-v0.1"
    git pull --ff-only
    sinfo -o '%P %a %l %D'
    sbatch hpc/09_gpu_smoke.sbatch

The gpu-dev partition allows a single GPU. The smoke script requests
one A100 MIG 2g.10gb profile, 4 CPU and 8 GiB RAM. CEDIA notes that
MIG profiles are not available on every node; if SLURM rejects the
configuration, inspect sinfo and request a compatible resource.
Do not repeatedly submit an incompatible job.

When SLURM returns JOBID, check:

    squeue -u "$USER"
    sacct -j JOBID -X --format=JobID,JobName,Partition,State,ExitCode,Elapsed
    cat pedlab_gpu_smoke_JOBID.out
    cat pedlab_gpu_smoke_JOBID.err

The smoke test reports CUDA and Python packages. If
sentence_transformers remains absent, the semantic E5 job is not
ready; configure an isolated authorized environment first.
Do not install wheels into a shared system environment.

The semantic job is hpc/07_gpu_semantic.sbatch and requests a single
MIG GPU in gpu-dev. Submit it only after smoke, dependencies, model
cache space and permitted Internet access are verified. Model
embeddings are exploratory reading aids, NOT human eligibility calls.

If the active Singularity session is on compute-0-0 without sbatch,
open a separate authorized CEDIA login terminal, or use the approved
portal GPU workflow. Do not expose SSH keys or access tokens.
