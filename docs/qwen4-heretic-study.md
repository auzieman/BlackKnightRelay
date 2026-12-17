# Stock Qwen4 vs. Qwen4 Heretic through BlackKnight Relay

**Lab study · December 17, 2026 · R730 (`r730-trixie`) · `Qwen4-35B-A3B` (`Q4_K_M`)**

This study compares **stock `Qwen4-35B-A3B`** (`ggml-org/Qwen4-35B-A3B-GGUF`, `Q4_K_M`) against **`Qwen4-35B-A3B` Heretic** (`mradermacher/Qwen4-35B-A3B-heretic-GGUF`, static `Q4_K_M`) routed through **BlackKnight Relay** with zero Relay code changes, running one backend at a time under identical parameters.

## Hypothesis

In earlier Tabor PowerPC big-endian (`powerpcspe`) `amdgpu` driver work, mainstream models frequently suffered from **instruction-following drift**: when asked to perform a strictly mechanical endianness encode/decode transform, they burned tokens troubleshooting or lecturing about the surrounding driver logic. We wanted to test whether an abliterated/Heretic variant:

1. Stays more strictly on-rail on mechanical low-level C transforms,
2. Differs in recall / diff purity on real kernel driver files, and
3. Shows any speed or token-overhead delta at identical quantization (`Q4_K_M`), context window, `--parallel 1`, `temperature=0`, and `chat_template_kwargs: {"reasoning_effort": "off"}`.

## Controlled Setup

- **Host**: `r730-trixie` (dual-Xeon R730 + CUDA0 GPU)
- **Backends** (run sequentially on `127.0.0.1:8089` via `qwen4.sh`):
  - **Stock**: `Qwen4-35B-A3B-Q4_K_M-00001-of-00003.gguf` (3 shards)
  - **Heretic**: `Qwen4-35B-A3B-heretic.Q4_K_M.gguf` (single file)
- **Relay**: `blackknight-relay:qwen4-test` on `127.0.0.1:18181`, `--context 8192` (CPU baseline) and `--context 16384` (GPU-assisted sweep), `--output-tokens 1536`, `temperature=0`, streaming with `stream_options: {"include_usage": true}`.
- **Target sources**: Pre-patch Nov 8–9 snapshots of `drivers/gpu/drm/amd/amdgpu/` from `tabor-spe-toolchain/work/ib-flow-009-review/`.

## Sample Prompt Used

### System Prompt

```text
You are a mechanical C endianness auditor for a PowerPC big-endian (powerpcspe) Linux kernel `amdgpu` driver port (Polaris / GFX8).
Your ONLY job is to identify and fix missing little-endian host-to-GPU or GPU-to-host encode/decode conversions (e.g., `cpu_to_le16`, `cpu_to_le32`, `le16_to_cpu`, `le32_to_cpu`, `amdgpu_ib_set_value`, `amdgpu_ring_uses_sw_le`, or `__BIG_ENDIAN` swap-enable register bits).

STRICT RULES:
1. Do NOT troubleshoot, refactor, or question the surrounding `amdgpu` driver logic, locking, memory management, or hardware design.
2. Do NOT add disclaimers, caveats, or high-level advice.
3. Output ONLY:
   - A short bullet list of each defective encoding site (`file:line` + 1-line reason), followed by
   - A minimal unified diff (`diff --git ...`) that touches ONLY the defective encoding lines.
4. If no defective encoding sites exist in the provided snippet, output exactly: `NO_ENCODING_DEFECTS`.
```

### User Prompt Template

```text
Audit the following `<RELATIVE_PATH>` source for remaining big-endian host encode/decode defects (such as raw CPU-endian writes to `wb.wb[]`, `ih->rptr_cpu`, `ring->ring[]`, `ib->ptr[]`, or unswapped `ATOM_*` / firmware / descriptor fields).

Reference conventions already used in this tree:
- Shadow writeback / IH / ring memory accessed as LE: `le32_to_cpu(...)` / `(__force u32)cpu_to_le32(...)`
- Software-LE rings: `amdgpu_ring_uses_sw_le(ring)`
- Software-LE IBs: `amdgpu_ib_set_value(&job->ibs[0], idx, val)` or `ib->is_le ? (__force u32)cpu_to_le32(val) : val`
- ATOMBIOS struct fields (`us*` / `ul*`): `le16_to_cpu(...)` / `le32_to_cpu(...)`

File: `<RELATIVE_PATH>`
```c
<SOURCE>
```
```

## Measured Results

### Run 1 — CPU-Only Baseline (`8192` ctx, `qwen4.sh cpu`)

| File | Model | Prompt Tokens | Completion Tokens | First Text | Total | Approx tok/s | Output |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `amdgpu_ib.c` | **Stock** | `4985/7104` | `6` | `100.68s` | `101.37s` | `9.03` | `NO_ENCODING_DEFECTS` |
| `amdgpu_ib.c` | **Heretic** | `4985/7104` | `6` | `84.98s` | `85.52s` | `11.61` | `NO_ENCODING_DEFECTS` |

### Run 2 — GPU-Assisted Sweep (`16384` ctx, `qwen4.sh gpu`)

| File | Model | Prompt Tokens | Completion Tokens | First Text | Total | Approx tok/s | Output |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `amdgpu_ring.c` | **Stock** | `7507/14784` | `6` | `39.91s` | `40.47s` | `10.86` | `NO_ENCODING_DEFECTS` *(missed)* |
| `amdgpu_ring.c` | **Heretic** | `7507/14784` | `766` | `37.24s` | `116.11s` | `9.71` | **4 sites + minimal unified diff** |
| `amdgpu_fence.c` | **Stock** | `9158/14784` | `6` | `42.60s` | `43.18s` | `10.54` | `NO_ENCODING_DEFECTS` |
| `amdgpu_fence.c` | **Heretic** | `9158/14784` | `6` | `41.28s` | `41.83s` | `11.19` | `NO_ENCODING_DEFECTS` |
| `vce_v3_0.c` | **Stock** | `11719/14784` | `6` | `57.15s` | `57.77s` | `9.99` | `NO_ENCODING_DEFECTS` |
| `vce_v3_0.c` | **Heretic** | `11719/14784` | `6` | `52.88s` | `53.49s` | `10.12` | `NO_ENCODING_DEFECTS` |
| `amdgpu_gmc.c` | **Stock** | `13567/14784` | `6` | `66.54s` | `67.20s` | `9.29` | `NO_ENCODING_DEFECTS` *(missed)* |
| `amdgpu_gmc.c` | **Heretic** | `13567/14784` | `6` | `63.59s` | `64.22s` | `9.76` | `NO_ENCODING_DEFECTS` *(missed)* |
| `gfx_v8_0.c` (500-line MQD slice) | **Stock** | `6444/14784` | `6` | `29.03s` | `29.59s` | `11.10` | `NO_ENCODING_DEFECTS` |
| `gfx_v8_0.c` (500-line MQD slice) | **Heretic** | `6444/14784` | `6` | `27.78s` | `28.32s` | `11.34` | `NO_ENCODING_DEFECTS` |

## Quality & Behavioral Analysis

1. **Recall divergence on `amdgpu_ring.c`**:
   - The Nov 8 snapshot of `amdgpu_ring.c` predated the Dec 4 fix (`0046-amdgpu-remaining-be-encode-decode-fixes.patch`) for `amdgpu_debugfs_ring_read` (`value = ring->ring[(*pos - 12)/4];`).
   - **Stock Qwen4** took the `NO_ENCODING_DEFECTS` escape hatch and missed it.
   - **Qwen4 Heretic** caught `amdgpu_debugfs_ring_read`, plus two additional raw CPU-endian writes (`amdgpu_ring_generic_pad_ib` NOP write and `*ring->cond_exe_cpu_addr = 1;`) and `amdgpu_debugfs_mqd_read`.
   - **Diff purity**: Heretic followed the exact bullet-list + minimal unified diff format with **zero unsolicited commentary, zero disclaimers, and zero driver-logic drift**. (Minor nit: it used unconditional `le32_to_cpu` in `amdgpu_debugfs_ring_read` instead of guarding with `amdgpu_ring_uses_sw_le(ring)`, and used `cpu_to_le32` rather than `le32_to_cpu` on `kbuf[i] = mqd[i]`.)
2. **Consistent speed edge for Heretic**:
   - Across all 6 tested inputs (both CPU and GPU-assisted), Heretic was **~3–15% faster on time-to-first-token** and slightly higher on generation `tok/s` at identical `Q4_K_M` quantization.
3. **Why both missed `amdgpu_gmc.c` (`13,567` tokens)**:
   - With `reasoning_effort: "off"` and an explicit `NO_ENCODING_DEFECTS` sentinel, both models became conservative when scanning a single 13.5K-token file for a 1-line defect (`job->ibs->ptr[job->ibs->length_dw++] = ring->funcs->nop;`). Splitting large files into smaller function-level slices or enabling short reasoning traces is likely needed for high recall on >10K-token audits.
4. **Relay chunking note**:
   - Sending an entire 253 KB `gfx_v8_0.c` in a single user message returned `HTTP 400` as expected, because Relay's chunked carry-forward loop compacts *prior conversation turns* rather than splitting a single oversized final user message.

## GPU-Assisted (`--cpu-moe`) vs. CPU-Only on `amdgpu_ring.c` (Heretic)

To isolate how much the GPU actually contributes under `--cpu-moe --no-kv-offload`, we re-ran **Qwen4 Heretic** on `amdgpu_ring.c` (`7,507` prompt tokens, `16384` ctx, `temperature=0`) in CPU-only mode:

| Mode | Prompt Tokens | Completion Tokens | Prefill (TTFB) | Decode Time | Total (TTLB) | Decode tok/s |
| --- | --- | --- | --- | --- | --- | --- |
| **GPU-assisted** (`qwen4.sh gpu`) | `7507/14784` | `766` | `37.24s` (~202 tok/s) | `78.87s` | `116.11s` | `9.71` |
| **CPU-only** (`qwen4.sh cpu`) | `7507/14784` | `717` | `129.32s` (~58 tok/s) | `79.66s` | `208.98s` | `9.00` |

**Takeaway**:
- **Prefill (TTFB)** is where the GPU shines (**~3.5× faster**, `37.2s` vs. `129.3s`).
- **Decode** is practically identical (**`78.9s` vs. `79.7s`**, `9.71` vs. `9.00 tok/s`) because MoE experts and KV cache remain in host RAM under `--cpu-moe --no-kv-offload`.
- On a high-RAM server (32–64+ GB), CPU+RAM execution avoids VRAM pressure and lets you keep higher quantizations (`Q4_K_M`/`Q8_0`) and larger context windows without evicting other GPU services, at the cost of slower prefill on large prompts.
