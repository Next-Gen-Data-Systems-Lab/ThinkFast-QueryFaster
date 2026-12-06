#!/bin/bash
set -euo pipefail

RUN="${1:?run name}"
STAGES="${2:?comma-separated stages: search, search_bm25, search_vector, search_both, search_vector_jev, search_vector_lora, embed, classify, qwen, jev, jevcache, jevcache_flight, jevcache_flight64, retrieve, retrieved_practice, retrieved, kev}"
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
# Every article is embedded whole: the longest is 20,806 tokens under this model's tokenizer, and the
# server refuses anything over its limit rather than cutting it.
serve_embedder() {
    serve embed http://localhost:8001/health \
        vllm serve Qwen/Qwen3-Embedding-8B --revision "$EMBED_REV" --port 8001 \
        --runner pooling --convert embed --max-model-len 24576 \
        --gpu-memory-utilization 0.15
}

# The search agent over the whole collection, with the given search indexes.
# Reasoning on only: the user's decision of 2026-12-04.
search() {
    local name="$1"
    shift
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

fetch_jev() {
    python -c "
from huggingface_hub import snapshot_download
snapshot_download('autotrust/JEV-9B', revision='$JEV_REV', local_dir='JEV-9B',
                  ignore_patterns=['vl/*', 'videos/*', 'reports/*'])"
}

# The agent's model with JEV-9B's adapter on one server. JEV-9B's language weights are bit-identical to
# Qwen3.5-9B's; its text checkpoint is used because the multimodal one gives wrong adapter probabilities
# with more than 8 sequences in a batch (JEV-9B's vl/serve.sh). The tokenizer is the agent's own.
serve_qwen_jev() {
    serve qwen http://localhost:8000/health \
        env $(passes) vllm serve JEV-9B --served-model-name Qwen/Qwen3.5-9B --port 8000 \
        --tokenizer Qwen/Qwen3.5-9B --tokenizer-revision "$QWEN_REV" \
        --enable-lora --max-lora-rank 32 --lora-modules jev-decision=JEV-9B/adapter_vllm \
        --logprobs-mode processed_logprobs \
        --enable-prefix-caching --reasoning-parser qwen3 \
        --enable-prompt-tokens-details --enable-per-request-metrics \
        --gpu-memory-utilization 0.78
}

# The vector agent with JEV-9B reranking each vector search's articles.
stage_search_vector_jev() {
    fetch_jev
    serve_qwen_jev
    serve_embedder
    search search_vector_jev --indexes vector --rerank
}

# The control: the same server, no reranking.
stage_search_vector_lora() {
    fetch_jev
    serve_qwen_jev
    serve_embedder
    search search_vector_lora --indexes vector
}

# What the vector index costs on the GPU: the collection, three times, then each logged search query.
stage_embed() {
    serve_embedder
    python -m thinkfast.run embed --name "${RUN}_embed" --search-queries data/vector_queries.jsonl --repeats 3
}

# The agent model judging one given article at a time, for the speed ratio.
stage_classify() {
    serve_qwen
    python -m thinkfast.run classify --name "${RUN}_classify_on" --thinking "${SELECT[@]}"
}

stage_qwen() {
    serve_qwen
    python -m thinkfast.run decide --name "${RUN}_qwen" --model qwen "${SELECT[@]}"
}

serve_jev() {
    serve jev http://localhost:8000/health \
        env $(passes) vllm serve JEV-9B --served-model-name autotrust/JEV-9B --port 8000 \
        --enable-lora --max-lora-rank 32 --lora-modules jev-decision=JEV-9B/adapter_vllm \
        --logprobs-mode processed_logprobs --max-model-len 40960 \
        --enable-per-request-metrics --gpu-memory-utilization 0.90 "$@"
}

stage_jev() {
    fetch_jev
    serve_jev
    python -m thinkfast.run decide --name "${RUN}_jev" --model jev "${SELECT[@]}"
}

# JEV-9B's scan with queries grouped, one setting after another: g<queries per group>_<repeat>, or
# g<queries per group>_c<requests in flight>_<repeat> (otherwise CONCURRENCY). Within a group the cache
# can supply each article to all but the first query; it is emptied after each group, as the whole
# collection would leave it. Each setting gets a fresh server and its own pass records; a setting whose
# records are compressed is done, and an interrupted one starts again.
cache_scan() {
    fetch_jev
    export VLLM_SERVER_DEV_MODE=1
    local setting group flight outer="$stage" docs=()
    [[ "$DOCS" == all ]] || docs=(--docs "$DOCS")
    for setting in "$@"; do
        stage="${outer}_${setting}"
        IFS=_ read -r group flight _ <<< "$setting"
        [[ "$setting" == *_*_* ]] && flight="${flight#c}" || flight="$CONCURRENCY"
        [[ ! -f "results/${RUN}_${stage}.passes.jsonl.gz" ]] || continue
        rm -f "results/${RUN}_${stage}".{jsonl,runs.jsonl,settings.jsonl,passes.jsonl}
        serve_jev --enable-prefix-caching --enable-prompt-tokens-details
        python -m thinkfast.run decide --name "${RUN}_${stage}" --model jev --group "${group#g}" \
            --fresh-cache --split "$SPLIT" --queries "$QUERIES" --concurrency "$flight" \
            ${docs[@]+"${docs[@]}"}
        stop_server
        gzip "results/${RUN}_${stage}.passes.jsonl"
    done
}

# Groups of 1, 10 and 100, mirrored.
stage_jevcache() {
    cache_scan g1_1 g10_1 g100_1 g100_2 g10_2 g1_2
}

# Groups of 10 and 100 with 128 and 256 requests in flight, mirrored, and groups of 1 once at 256:
# with 64 in flight the grouped settings' passes were far from full.
stage_jevcache_flight() {
    cache_scan g100_c128_1 g100_c256_1 g10_c128_1 g10_c256_1 g1_c256_1 \
        g10_c256_2 g10_c128_2 g100_c256_2 g100_c128_2
}

# Groups of 10 and 100 at 64 in flight with the same client as jevcache_flight: the baseline its 128 and
# 256 are compared with, since the client's connection reuse changed after cache1.
stage_jevcache_flight64() {
    cache_scan g100_c64_1 g10_c64_1
}

# Each query's first 500 articles under BM25 and under the vector index, on the embedding server alone.
# Done once per run: a restart keeps the lists already judged.
stage_retrieve() {
    [[ ! -s "results/${RUN}_retrieve.jsonl" ]] || return 0
    serve_embedder
    python -m thinkfast.run retrieve --name "${RUN}_retrieve" --split "$SPLIT" --queries "$QUERIES"
}

# Judging only retrieved articles, one setting after another: <judge>_<retriever>_k<articles per query>.
# One query at a time, the cache emptied after each, so no query finds another's articles; a fresh server
# and its own pass records per setting. Needs the retrieve stage's file from this run.
retrieved_scan() {
    [[ -s "results/${RUN}_retrieve.jsonl" ]] || { echo "no retrieved articles" >&2; return 1; }
    export VLLM_SERVER_DEV_MODE=1
    local setting judge retriever k outer="$stage"
    for setting in "$@"; do
        stage="${outer}_${setting}"
        IFS=_ read -r judge retriever k <<< "$setting"
        [[ ! -f "results/${RUN}_${stage}.passes.jsonl.gz" ]] || continue
        rm -f "results/${RUN}_${stage}".{jsonl,runs.jsonl,settings.jsonl,passes.jsonl}
        if [[ "$judge" == jev ]]; then
            serve_jev --enable-prefix-caching --enable-prompt-tokens-details
        else
            serve_qwen
        fi
        python -m thinkfast.run decide --name "${RUN}_${stage}" --model "$judge" --fresh-cache \
            --candidates "results/${RUN}_retrieve.jsonl" --retriever "$retriever" --k "${k#k}" \
            "${QUERY_ARGS[@]}"
        stop_server
        [[ ! -f "results/${RUN}_${stage}.passes.jsonl" ]] || gzip "results/${RUN}_${stage}.passes.jsonl"
    done
}

# The practice run: the smallest K with JEV-9B.
stage_retrieved_practice() {
    fetch_jev
    retrieved_scan jev_bm25_k50 jev_vector_k50
}

# JEV-9B at every K on both retrievers, sizes interleaved; Qwen3.5-9B at K = 500 on both, BM25 at
# K = 100 to check that its cost follows the tokens, and the vector index's top 50 and 100.
stage_retrieved() {
    fetch_jev
    retrieved_scan jev_bm25_k50 jev_vector_k500 jev_bm25_k200 jev_vector_k100 \
        jev_bm25_k100 jev_vector_k200 jev_bm25_k500 jev_vector_k50 \
        qwen_bm25_k500 qwen_vector_k500 qwen_bm25_k100 qwen_vector_k50 qwen_vector_k100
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
