#!/bin/sh
# Run a text-only Qwen4 backend for Relay.
set -eu

mode=${1:-}
case "$mode" in
    cpu) set -- --device none --n-gpu-layers 0 ;;
    gpu)
        set -- --device "${QWEN_GPU_DEVICE:-CUDA0}" \
            --n-gpu-layers "${QWEN_GPU_LAYERS:-auto}" --cpu-moe
        ;;
    *) printf '%s\n' 'Usage: sh qwen4.sh cpu|gpu' >&2; exit 2 ;;
esac

: "${QWEN_MODEL_FILE:?Set QWEN_MODEL_FILE to the GGUF or its first shard}"
if [ ! -r "$QWEN_MODEL_FILE" ]; then
    printf 'Cannot read model file %s\n' "$QWEN_MODEL_FILE" >&2
    exit 2
fi

exec "${LLAMA_SERVER:-llama-server}" --host 127.0.0.1 \
    --port "${QWEN_PORT:-8089}" --model "$QWEN_MODEL_FILE" \
    --ctx-size "${QWEN_CONTEXT:-8192}" --parallel 1 --no-kv-offload "$@"
