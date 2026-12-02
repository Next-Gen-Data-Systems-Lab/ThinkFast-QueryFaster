#!/bin/bash
# Executable for chtc/crumb_agent.sub: the CRUMB agent-cost study (src.crumb_agent)
# in the vLLM v0.32 image, with Qwen3.5-9B as the scan and the agent.
set -euo pipefail

echo "=== host $(hostname)  $(date -Is) ==="
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv || true

SCRATCH="${_CONDOR_SCRATCH_DIR:-$PWD}"
export HOME="$SCRATCH/home"
export HF_HOME="$SCRATCH/hf"
export HF_HUB_ENABLE_HF_TRANSFER=1
export VLLM_WORKER_MULTIPROC_METHOD=spawn
export TOKENIZERS_PARALLELISM=false
# Torch inductor dies with "getpwuid(): uid not found" without these.
export USER="${USER:-scan}" LOGNAME="${LOGNAME:-scan}"
export TORCHINDUCTOR_CACHE_DIR="$SCRATCH/inductor" TRITON_CACHE_DIR="$SCRATCH/triton"
export VLLM_CACHE_ROOT="$SCRATCH/vllm_cache"
# transfer_input_files puts data/crumb at ./crumb.
export CRUMB_DIR="$SCRATCH/crumb"
mkdir -p "$HOME" "$HF_HOME" results

# HTCondor sets CUDA_VISIBLE_DEVICES to a GPU UUID; use the device index.
if [[ "${CUDA_VISIBLE_DEVICES:-}" == GPU-* ]]; then
    GPU_INDEX=$(nvidia-smi --query-gpu=index,uuid --format=csv,noheader \
        | awk -F', ' -v u="$CUDA_VISIBLE_DEVICES" '$2 == u { print $1 }')
    export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES="$GPU_INDEX"
fi

MODEL="${1:-Qwen/Qwen3.5-9B}"
MODES="${2:-calib,scan,tool,inline}"
TAG="${3:-agentcost}"
MAX_QUERIES="${4:-0}"
THINK_QUERIES="${5:-5}"
MAX_DOCS="${6:-0}"
MAX_NUM_SEQS="${7:-256}"
echo "=== model=$MODEL modes=$MODES tag=$TAG max_queries=$MAX_QUERIES think=$THINK_QUERIES docs=$MAX_DOCS seqs=$MAX_NUM_SEQS ==="
# The CUDA 12.9 build of vLLM 0.32 ships a torchcodec built for CUDA 13, whose
# import fails with OSError (libnvrtc.so.13), which vLLM does not catch. vLLM does
# catch ImportError and only needs torchcodec for audio and video, so a stub that
# raises ImportError takes its place.
if ! python3 -c "from vllm import LLM" 2>/dev/null; then
    echo "=== vllm.LLM does not import; replacing torchcodec with a stub ==="
    mkdir -p "$SCRATCH/stubs/torchcodec"
    echo 'raise ImportError("torchcodec disabled: built for another CUDA")' \
        > "$SCRATCH/stubs/torchcodec/__init__.py"
    export PYTHONPATH="$SCRATCH/stubs${PYTHONPATH:+:$PYTHONPATH}"
fi
python3 -c "import vllm; from vllm import LLM; print('vllm', vllm.__version__)"

echo "=== smoke test (mock engine, no GPU) ==="
python3 -m src.crumb_agent --model mock --modes calib,scan,tool,inline,tool_think \
    --max-queries 2 --think-queries 1 --max-docs 100 --tag _smoke \
    --results "$SCRATCH/smoke" --workdir "$SCRATCH/smoke_work"
echo "=== smoke test passed ==="

python3 -m src.crumb_agent --model "$MODEL" --modes "$MODES" --tag "$TAG" \
    --max-queries "$MAX_QUERIES" --think-queries "$THINK_QUERIES" --max-docs "$MAX_DOCS" \
    --max-num-seqs "$MAX_NUM_SEQS" --workdir "$SCRATCH/work"

echo "=== done $(date -Is) ==="
ls -la results
