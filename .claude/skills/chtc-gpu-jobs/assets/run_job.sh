#!/bin/bash
# Template: executable for a CHTC GPU job. Runs inside the container named in
# the submit file, in the job's scratch directory, with the transferred inputs
# already in place. Fill the <placeholders> from the approved design.
set -euo pipefail

# ---- header: settles most "why is this run different" questions ------------
echo "=== host $(hostname)  $(date -Is) ==="
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv || true

# ---- everything the job writes goes to scratch ------------------------------
# The container filesystem is read-only and the home quota is small.
SCRATCH="${_CONDOR_SCRATCH_DIR:-$PWD}"
export HOME="$SCRATCH/home"
export HF_HOME="$SCRATCH/hf"
export TOKENIZERS_PARALLELISM=false
# The job's uid has no passwd entry in most images; libraries that look up the
# user name (compile caches) fail without these.
export USER="${USER:-job}" LOGNAME="${LOGNAME:-job}"
export TORCHINDUCTOR_CACHE_DIR="$SCRATCH/inductor" TRITON_CACHE_DIR="$SCRATCH/triton"
mkdir -p "$HOME" "$HF_HOME" results

# ---- GPU id ------------------------------------------------------------------
# HTCondor sets CUDA_VISIBLE_DEVICES to a GPU UUID. Software that expects an
# integer index crashes or picks the wrong device, so swap in the index.
if [[ "${CUDA_VISIBLE_DEVICES:-}" == GPU-* ]]; then
    GPU_UUID="$CUDA_VISIBLE_DEVICES"
    GPU_INDEX=$(nvidia-smi --query-gpu=index,uuid --format=csv,noheader \
        | awk -F', ' -v u="$GPU_UUID" '$2 == u { print $1 }')
    if [[ -z "$GPU_INDEX" ]]; then
        echo "ERROR: assigned GPU $GPU_UUID not found by nvidia-smi" >&2
        exit 1
    fi
    export CUDA_DEVICE_ORDER=PCI_BUS_ID
    export CUDA_VISIBLE_DEVICES="$GPU_INDEX"
    echo "=== GPU $GPU_UUID is device $GPU_INDEX ==="
fi

# ---- extra packages, without disturbing what the image ships -----------------
# Freeze the image's packages and install against them, so pip cannot change
# the versions of torch or the engine that the timings depend on.
# python3 -m pip list --format=freeze > "$SCRATCH/constraints.txt"
# python3 -m pip install --user -c "$SCRATCH/constraints.txt" -r <requirements file>

# Print the versions that matter; fail here, not an hour in, if an import breaks.
python3 -c "import torch; print('torch', torch.__version__, torch.cuda.get_device_name(0))"
# python3 -c "import <engine>; print('<engine>', <engine>.__version__)"

# ---- arguments from the submit file -------------------------------------------
RUN="${1:?run name required}"
# <other positional arguments; treat the placeholder 'none' as empty>

echo "=== run=$RUN commit=<code commit, passed in or read from a file> ==="

# ---- unit tests first -------------------------------------------------------------
# Catches an import error or a typo in seconds instead of after the model has
# spent ten minutes loading. Nothing is mocked.
# python3 -m pytest -q tests

# ---- the run ----------------------------------------------------------------------
# One process per engine configuration: tearing an engine down does not
# reliably free GPU memory.
# python3 -m <package>.<runner> <options from the design> --out "results/${RUN}.jsonl"

echo "=== done $(date -Is) ==="
ls -la results
