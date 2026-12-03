#!/bin/bash
set -euo pipefail

RUN="${1:?run name}"
STAGES="${2:?comma-separated stages: search, search_bm25, search_vector, search_both, embed, classify, qwen, jev, kev}"
SPLIT="${3:?dev or eval}"
QUERIES="${4:?number of queries}"
CONCURRENCY="${5:?requests in flight}"
DOCS="${6:?file of article ids, or all}"
COMMIT="${7:?code commit}"
ENGINE="${8:-plain}"
PASSES="${9:-on}"

QWEN_REV=c202236235762e1c871ad0ccb60c8ee5ba337b9a
JEV_REV=7ac669b8fb476ba926491e3d1c39f9330d68dbed
KEV_REV=db029f08b290afd9fee4aa4bbcd9ae48602d1eb0
EMBED_REV=1d8ad4ca9b3dd8059ad90a75d4983776a23d44af

echo "=== host $(hostname)  $(date -Is)  run=$RUN stages=$STAGES commit=$COMMIT ==="
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv

SCRATCH="${_CONDOR_SCRATCH_DIR:-$PWD}"
export HOME="$SCRATCH/home" HF_HOME="$SCRATCH/hf" TOKENIZERS_PARALLELISM=false
export USER="${USER:-job}" LOGNAME="${LOGNAME:-job}"
export PIXI_CACHE_DIR="$SCRATCH/pixi_cache"
export TORCHINDUCTOR_CACHE_DIR="$SCRATCH/inductor" TRITON_CACHE_DIR="$SCRATCH/triton"
mkdir -p "$HOME" "$HF_HOME" results logs
rm -f server.pids
# The article files are read-only; make them removable when the job ends.
trap 'chmod -R u+w articles 2> /dev/null || true' EXIT

# HTCondor hands over a GPU UUID; the servers need the device index.
if [[ "${CUDA_VISIBLE_DEVICES:-}" == GPU-* ]]; then
    GPU_INDEX=$(nvidia-smi --query-gpu=index,uuid --format=csv,noheader \
        | awk -F', ' -v u="$CUDA_VISIBLE_DEVICES" '$2 == u { print $1 }')
    [[ -n "$GPU_INDEX" ]] || { echo "assigned GPU not found" >&2; exit 1; }
    export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES="$GPU_INDEX"
fi

pixi install --frozen -e gpu
eval "$(pixi shell-hook --frozen -e gpu)"
# Saved with each run's settings.
export JOB_COMMIT="$COMMIT" JOB_QWEN_REV="$QWEN_REV" JOB_JEV_REV="$JEV_REV" JOB_KEV_REV="$KEV_REV"
export JOB_EMBED_REV="$EMBED_REV"
export JOB_HOST="$(hostname)" JOB_STAGES="$STAGES" JOB_ENGINE="$ENGINE" JOB_PASSES="$PASSES"
export JOB_GPU="$(nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader)"
export JOB_VERSIONS="$(python -c "import torch, vllm; print('torch', torch.__version__, 'vllm', vllm.__version__)")"
echo "$JOB_VERSIONS"
python -m pytest -q tests

QUERY_ARGS=(--split "$SPLIT" --queries "$QUERIES" --concurrency "$CONCURRENCY")
SELECT=("${QUERY_ARGS[@]}")
[[ "$DOCS" == all ]] || SELECT+=(--docs "$DOCS")

fetch() { python -c "import sys, httpx; httpx.get(sys.argv[1]).raise_for_status()" "$1"; }

# Starts a server in its own process group and waits until the URL answers. One log per stage.
serve() {
    local name="$1" url="$2"
    shift 2
    setsid "$@" > "logs/${RUN}_${stage}_${name}_server.log" 2>&1 &
    local pid=$!
    echo "$pid" >> server.pids
    until fetch "$url" 2> /dev/null; do
        kill -0 "$pid" || { tail -n 60 "logs/${RUN}_${stage}_${name}_server.log" >&2; return 1; }
        sleep 10
    done
}

# Ends the servers and waits until the GPU is empty: the next one sizes its cache from free memory.
stop_server() {
    [[ -f server.pids ]] || return 0
    while read -r pid; do kill -- "-$pid" 2> /dev/null || true; done < server.pids
    rm server.pids
    for _ in $(seq 60); do
        [[ $(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i "$CUDA_VISIBLE_DEVICES") -ge 2000 ]] || return 0
        sleep 5
    done
    echo "GPU memory not released" >&2
    return 1
}

# Makes the server it starts record every forward pass (thinkfast/passes.py), unless PASSES is off.
# The records are compressed when the stage ends.
passes() {
    [[ "$PASSES" == off ]] || echo "THINKFAST_PASSES=results/${RUN}_${stage}.passes.jsonl"
}

# ENGINE is one more server flag, or "plain" for none.
serve_qwen() {
    local extra=()
    [[ "$ENGINE" == plain ]] || extra=("$ENGINE")
    serve qwen http://localhost:8000/health \
        env $(passes) vllm serve Qwen/Qwen3.5-9B --revision "$QWEN_REV" --port 8000 \
        --language-model-only --enable-prefix-caching --reasoning-parser qwen3 \
        --enable-prompt-tokens-details --enable-per-request-metrics \
        --gpu-memory-utilization 0.78 ${extra[@]+"${extra[@]}"}
}

# Started only after the language model is healthy: each server sizes itself from free memory.
serve_embedder() {
    serve embed http://localhost:8001/health \
        vllm serve Qwen/Qwen3-Embedding-8B --revision "$EMBED_REV" --port 8001 \
        --runner pooling --convert embed --max-model-len 8192 \
        --gpu-memory-utilization 0.15
}

# The search agent over the whole collection, with the given search indexes.
search() {
    local name="$1"
    shift
    python -m thinkfast.run search --name "${RUN}_${name}_off" "${QUERY_ARGS[@]}" "$@"
    python -m thinkfast.run search --name "${RUN}_${name}_on" --thinking "${QUERY_ARGS[@]}" "$@"
}

stage_search() {
    serve_qwen
    search search
}

stage_search_bm25() {
    serve_qwen
    search search_bm25 --indexes bm25
}

stage_search_vector() {
    serve_qwen
    serve_embedder
    search search_vector --indexes vector
}

stage_search_both() {
    serve_qwen
    serve_embedder
    search search_both --indexes bm25 vector
}

# What the vector index costs on the GPU: the collection, three times, then each logged search query.
stage_embed() {
    serve_embedder
    python -m thinkfast.run embed --name "${RUN}_embed" --search-queries data/vector_queries.jsonl --repeats 3
}

# The agent model judging one given article at a time, for the speed ratio.
stage_classify() {
    serve_qwen
    python -m thinkfast.run classify --name "${RUN}_classify_off" "${SELECT[@]}"
    python -m thinkfast.run classify --name "${RUN}_classify_on" --thinking "${SELECT[@]}"
}

stage_qwen() {
    serve_qwen
    python -m thinkfast.run decide --name "${RUN}_qwen" --model qwen "${SELECT[@]}"
}

stage_jev() {
    python -c "
from huggingface_hub import snapshot_download
snapshot_download('autotrust/JEV-9B', revision='$JEV_REV', local_dir='JEV-9B',
                  ignore_patterns=['vl/*', 'videos/*', 'reports/*'])"
    serve jev http://localhost:8000/health \
        env $(passes) vllm serve JEV-9B --served-model-name autotrust/JEV-9B --port 8000 \
        --enable-lora --max-lora-rank 32 --lora-modules jev-decision=JEV-9B/adapter_vllm \
        --logprobs-mode processed_logprobs --max-model-len 40960 \
        --enable-per-request-metrics --gpu-memory-utilization 0.90
    python -m thinkfast.run decide --name "${RUN}_jev" --model jev "${SELECT[@]}"
}

stage_kev() {
    pixi install --frozen -e kev
    serve kev http://localhost:8000/v1/models \
        pixi run --frozen -e kev python -m kev.serve \
        --run "jaredpalmer/kev-9b@$KEV_REV" --port 8000 --device cuda
    python -m thinkfast.run decide --name "${RUN}_kev" --model kev "${SELECT[@]}"
}

# PASSES may list several settings, such as on,off,on,off, to measure what the records cost: the
# stages then run once per setting, under the run name with the setting's place and value added.
FAILED=""
BASE="$RUN"
SETTINGS=(${PASSES//,/ })
for i in "${!SETTINGS[@]}"; do
    PASSES="${SETTINGS[$i]}"
    export JOB_PASSES="$PASSES"
    [[ ${#SETTINGS[@]} -eq 1 ]] || RUN="${BASE}_$((i + 1))${PASSES}"
    for stage in ${STAGES//,/ }; do
        echo "=== stage $stage run $RUN $(date -Is) ==="
        set +e
        (set -e; "stage_$stage")
        status=$?
        set -e
        stop_server
        records="results/${RUN}_${stage}.passes.jsonl"
        [[ ! -f "$records" ]] || { gzip -c "$records" >> "$records.gz"; rm "$records"; }
        [[ $status -eq 0 ]] || FAILED="$FAILED $RUN:$stage"
    done
done

echo "=== done $(date -Is) failed:${FAILED:- none} ==="
ls -la results
[[ -z "$FAILED" ]]
