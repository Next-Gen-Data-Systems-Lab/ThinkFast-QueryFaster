#!/bin/bash
set -euo pipefail

JOB="${1:?job id required}"
RUNS="${2:?comma-separated run names required}"
BATCHED_TOKENS="${3:?max batched tokens required}"
MAX_SEQS="${4:?max sequences required}"

echo "=== host $(hostname)  $(date -Is)  job=$JOB runs=$RUNS commit=$(cat COMMIT) ==="
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv

SCRATCH="${_CONDOR_SCRATCH_DIR:-$PWD}"
export HOME="$SCRATCH/home" HF_HOME="$SCRATCH/hf" TOKENIZERS_PARALLELISM=false
export USER="${USER:-job}" LOGNAME="${LOGNAME:-job}"
export PIXI_CACHE_DIR="$SCRATCH/pixi_cache"
export TORCHINDUCTOR_CACHE_DIR="$SCRATCH/inductor" TRITON_CACHE_DIR="$SCRATCH/triton"
mkdir -p "$HOME" "$HF_HOME" results logs

# HTCondor hands over a GPU UUID; vLLM needs the device index.
if [[ "${CUDA_VISIBLE_DEVICES:-}" == GPU-* ]]; then
    GPU_INDEX=$(nvidia-smi --query-gpu=index,uuid --format=csv,noheader \
        | awk -F', ' -v u="$CUDA_VISIBLE_DEVICES" '$2 == u { print $1 }')
    [[ -n "$GPU_INDEX" ]] || { echo "assigned GPU not found" >&2; exit 1; }
    export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES="$GPU_INDEX"
fi

pixi install --frozen -e gpu
eval "$(pixi shell-hook --frozen -e gpu)"
python -c "import torch, vllm; print('torch', torch.__version__, 'vllm', vllm.__version__, torch.cuda.get_device_name(0))"

python -m pytest -q tests

fetch() { python -c "import sys, httpx; print(httpx.get(sys.argv[1]).raise_for_status().text)" "$1"; }

wait_healthy() {
    local port="$1" n_servers="$2"
    until fetch "http://localhost:$port/health" > /dev/null 2>&1; do
        [[ $(jobs -r | wc -l) -eq $n_servers ]] || { echo "a server exited; see logs/" >&2; tail -n 50 "logs/${JOB}"_*_server.log >&2; exit 1; }
        sleep 10
    done
}

# vLLM sizes its cache from device-wide free memory, so the servers start one at a time.
vllm serve Qwen/Qwen3.5-9B --revision c202236235762e1c871ad0ccb60c8ee5ba337b9a \
    --port 8000 --language-model-only --enable-prefix-caching \
    --reasoning-parser qwen3 --enable-auto-tool-choice --tool-call-parser qwen3_coder \
    --logprobs-mode raw_logprobs --enable-prompt-tokens-details \
    --gpu-memory-utilization 0.78 \
    --max-num-batched-tokens "$BATCHED_TOKENS" --max-num-seqs "$MAX_SEQS" \
    > "logs/${JOB}_llm_server.log" 2>&1 &
wait_healthy 8000 1
vllm serve Qwen/Qwen3-Embedding-8B --revision 1d8ad4ca9b3dd8059ad90a75d4983776a23d44af \
    --port 8001 --runner pooling --convert embed --max-model-len 8192 \
    --gpu-memory-utilization 0.15 > "logs/${JOB}_embed_server.log" 2>&1 &
wait_healthy 8001 2

for run in ${RUNS//,/ }; do
    echo "=== $run $(date -Is) ==="
    python -m findall.run "configs/$run.toml"
done

fetch http://localhost:8000/metrics > "logs/${JOB}_metrics.txt"
echo "=== done $(date -Is) ==="
ls -la results
