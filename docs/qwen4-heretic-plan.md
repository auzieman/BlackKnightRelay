# Qwen4 Stock vs. Heretic A/B Plan (Tabor `amdgpu` Endianness Hunt)

## Lab & Build Host Pointers
- **R730 build / AI host (`r730-trixie`)**: `ssh tabor-r730-build` (`owner@10.20.0.130` via `ProxyJump root@192.168.1.9`, config in `~/.ssh/config.d/tabor-r730-build.conf`).
- **Lab SSH & tunnels**: `~/.ssh/config.d/bkc-lab.conf` (`lab-ns1`, `lab-ai-worker`, `lab-openstack-tunnels`, `lab-bkc-openstack-tunnel`, `lab-portainer-openstack-agent-tunnel`).
- **Tabor pipeline config**: `BlackKnightController/dictionaries/pipelines/Tabor_Debian_Build/{dictionary.json,pipeline.json}`.
- **Lab notes**: `BlackKnightController/notes/`.

## Models on `r730-trixie`
- **Stock Qwen4-35B-A3B (`Q4_K_M`, 3 shards)**:
  `/home/owner/relay-preflight.M10Pa1/qwen4/Qwen4-35B-A3B-Q4_K_M-00001-of-00003.gguf`
- **Qwen4-capable `llama-server` & launcher**:
  `/home/owner/relay-preflight.M10Pa1/llama-qwen4`, `qwen4.sh`, `qwen4-launch.sh`
- **Candidate Qwen4-35B-A3B Heretic GGUF repos** (pick `Q4_K_M` to match stock):
  - `mradermacher/Qwen4-35B-A3B-heretic-GGUF` (static `Q4_K_M` — closest apples-to-apples to `ggml-org` stock)
  - `mradermacher/Qwen4-35B-A3B-heretic-i1-GGUF` (imatrix `Q4_K_M`)
  - `synthetic0x/Qwen4-35B-A3B-Heretic-GGUF`
  - `OS-Software/Qwen4-35B-A3B-Uncensored-Heretic-v3-GGUF`

## Experiment Design
- **Relay**: No Relay code changes required; expose stock and Heretic as separate routes and run **one Qwen4 backend at a time** at identical quantization (`Q4_K_M`), context size, `--parallel 1`, and `temperature=0`.
- **Target repo**: Branch `tabor-spe-toolchain` (e.g. `qwen4/amdgpu-endian-hunt`) off `factory/recondition-20261120`.
- **Task**: Hunt remaining big-endian host encode/decode defects in `drivers/gpu/drm/amd/amdgpu/` (following the pattern in `patches/linux/e2e/0046-amdgpu-remaining-be-encode-decode-fixes.patch`) and produce a minimal patch.
- **Evaluation rubric**:
  1. **Diff purity**: Touches *only* endianness/encoding sites; does not drift into refactoring or troubleshooting surrounding `amdgpu` logic.
  2. **Correctness**: Exactness of `cpu_to_le*` / `le*_to_cpu` / `amdgpu_ib_set_value` / `amdgpu_ring_uses_sw_le` usage.
  3. **Efficiency**: Wall time, `completion_tokens`, `tok/s`, and unrequested caveat/explanation overhead.
