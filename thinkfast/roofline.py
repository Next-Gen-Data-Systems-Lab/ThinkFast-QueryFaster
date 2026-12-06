"""What a forward pass of Qwen3.5-9B (and JEV-9B's text model) asks of an H200.

A pass takes at least max(bytes read / memory bandwidth, FLOPs / peak compute).
"""

WEIGHT_BYTES = 2
HIDDEN, MLP, VOCAB = 4096, 12288, 248320
LINEAR_LAYERS, FULL_LAYERS = 24, 8
KV_HEADS, HEAD_DIM = 4, 256
STATE_HEADS = 32

PARAMETERS = {
    "MLP": (LINEAR_LAYERS + FULL_LAYERS) * 3 * MLP * HIDDEN,
    "linear attention": LINEAR_LAYERS * (4 * HIDDEN + 2 * STATE_HEADS) * HIDDEN,
    "full attention": FULL_LAYERS * (3 * HIDDEN + 2 * KV_HEADS * HEAD_DIM) * HIDDEN,
    "output scores": VOCAB * HIDDEN,
}
WEIGHTS = WEIGHT_BYTES * sum(PARAMETERS.values())
KV_BYTES = FULL_LAYERS * 2 * KV_HEADS * HEAD_DIM * WEIGHT_BYTES
READ_FLOPS = 2 * (sum(PARAMETERS.values()) - PARAMETERS["output scores"])

PEAK = 989e12
BANDWIDTH = 4.8e12
