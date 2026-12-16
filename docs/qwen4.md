# Run Qwen4 through Relay

Use a [Qwen4-capable llama.cpp build](https://github.com/QwenLM/Qwen4) and the [ggml-org Qwen4-35B-A3B GGUF](https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF). Keep all shards of the chosen quantization in one directory and point `QWEN_MODEL_FILE` to the first shard. Use the same weights and slot size for the two runs.

From the Relay repository root, choose one of these commands.

```sh
export LLAMA_SERVER=/path/to/llama-server
export QWEN_MODEL_FILE=/path/to/Qwen4-35B-A3B-Q4_K_M-00001-of-00003.gguf

sh qwen4.sh cpu  # CPU-only, no device offload
sh qwen4.sh gpu  # GPU-assisted, with MoE weights kept in host RAM
```

The GPU mode needs a GPU-enabled llama.cpp build. Use `"$LLAMA_SERVER" --list-devices` to check device discovery. The launcher selects `CUDA0` by default. Set `QWEN_GPU_DEVICE` to a different device name from that list if needed. Check the startup log for the number of layers offloaded. Set `QWEN_GPU_LAYERS` to cap offload if needed. Both modes default to one 8192-token slot and loopback port 8089. The launcher passes `--no-kv-offload` to keep the active context cache in system RAM, including in GPU-assisted mode. Set `QWEN_CONTEXT` or `QWEN_PORT` to override the defaults and pass the matching values to Relay. For a 32K slot, start the backend with `QWEN_CONTEXT=32768 sh qwen4.sh cpu` or `QWEN_CONTEXT=32768 sh qwen4.sh gpu`, and set the final argument of the `--route qwen4` option below to `32768`. Relay reserves space in the slot for the requested output and its prompt margin. Give the client enough time to read the response. On the dual-Xeon R730, a 12,392-token CPU prompt took about 259 seconds to produce its first text.

To keep your existing default backend and expose Qwen4 as an additional model, start a separate Relay listener. This example uses an existing backend on port 8080 with 16384 tokens per slot.

```sh
python router.py --port 18181 --backend http://127.0.0.1:8080 --context 16384 \
  --route qwen4 http://127.0.0.1:8089 8192
python arena.py --port 18181 --check qwen4
```

Stop the first Qwen4 run before starting the second. Compare time to first text token and generation tokens per second on the same prompt and output cap. Record the quantization, slot size, llama.cpp revision and actual layer placement with each result.
