# BlackKnight Relay

**Development preview · Python 3.11+ · [GPLv3](LICENSE)**

BlackKnight Relay sits between your coding client and local llama.cpp servers. It checks whether a conversation fits the selected model, compresses older context when necessary and streams the answer back to the client. Use it independently or with BlackKnight Controller.

| Goal | Start here |
| --- | --- |
| Try Relay without a model | Run the offline examples below |
| Connect a coding client | [Local inference](#local-inference) or [Docker Compose](#install-with-docker-compose) |
| See Relay used in VS Code | [Flask examples](#flask-examples) |
| Choose between two models | [Blind arena](#experimental-model-chooser-and-blind-arena) |
| Help test Relay | [Contributing](CONTRIBUTING.md) · [Roadmap](docs/ROADMAP.md) · [Security](SECURITY.md) |

## Get the source

```sh
git clone https://github.com/auzieman/BlackKnightRelay.git
cd BlackKnightRelay
```

## Offline experiments

Python 3.11+ can run these commands without a model or paid API.

```sh
python relayctl.py --profile profiles/developer.json budget --spent 100 --estimate 65
python relayctl.py --profile profiles/developer.json handoff LAB-1 --add docs/note.json
python relayctl.py --profile profiles/developer.json handoff LAB-1
```

The sample policy uses USD cents. The first command returns request_approval because the estimate exceeds 50 cents and fits the 500-cent limit. Estimates above the remaining balance return blocked. These are advisory decisions only. No provider is contacted, no money is reserved and no approval is sent. Supply cumulative spending for the period you choose.

The handoff command stores operator-authored evidence locally in .relay/notes.sqlite and suppresses exact duplicates within a project and ticket. Keep sensitive data out. Project names filter results but provide no authentication or isolation from other local users with database access. Notes never execute or grant permissions.

Copy a profile to change project and thresholds. Remove an extension key to disable that command, as in profiles/lite.json. To add a module, implement it under extensions/, register it explicitly in relayctl.run and test disabled and enabled paths. Profiles affect the offline CLI only. The router runs independently.

## Development

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
```

Next milestones are a worker adapter for ticket notes, human approval receipts and atomic spending reservations before enabling paid inference. Keep the router usable without these integrations.

## Local inference

After the development setup, start a [llama.cpp server](docs/llama-cpp-setup.md). For an existing server on port 8088 with 8192 tokens per slot, run

```sh
python router.py --backend http://127.0.0.1:8088 --context 8192
```

In another terminal, activate the same environment and check the connection. The smoke test asks the selected model for a short response.

```sh
. .venv/bin/activate
curl -fsS http://127.0.0.1:18180/v1/models
python router.py --smoke-test
```

Point a text Chat Completions client at `http://127.0.0.1:18180/v1` and select `r730-agent`. Keep the unauthenticated listener on loopback. The default completion cap is 768 tokens. Adjust it with `--output-tokens` when starting the router.

For CPU-only and GPU-assisted Qwen4 runs, see [Run Qwen4 through Relay](docs/qwen4.md).

## Flask examples

Two lab projects used Qwen4 through Relay. The microblog established the
scripted workflow. The rental demo reused it and added a booking module built
with VS Code and Cline.

| [Microblog build story](docs/flask-examples.md#microblog) | [Rental booking build story](docs/flask-examples.md#rental-booking) |
| --- | --- |
| ![Flask microblog homepage with a list of posts](docs/images/flask-examples/microblog-index.jpg) | ![Flask rental homepage with a photo banner and property tiles](docs/images/flask-examples/rental-forty-index.jpg) |

## Optional request directives

Start Relay with `--directives` to recognize a control line at the start of the
most recent plain-text user message. Clients still use the standard Chat
Completions endpoint and stream. On a separate listener where `qwen4` is a
configured alias, a request can begin with:

```text
::route=qwen4 mode=triage
Inspect this build failure and identify the missing evidence.
```

`::triage` applies the same evidence-review mode without selecting an alias.
The tagged mode supplies a read-only triage instruction and suppresses tool
definitions for that completion. Relay removes the control line before tokenizing
and preserves the rest of the message. Tags appearing later in the prompt, in
older turns, or in tool results remain ordinary text. Unknown directives return
HTTP 400. A directive cannot configure a backend or start a build.

## Experimental model chooser and blind arena

From this directory, use two already running llama.cpp servers. Replace the ports and contexts with your effective per-slot values. Both servers must be reachable at startup. This example uses host Python, so the existing Compose deployment can stay on 18180.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python router.py --port 18181 --backend http://127.0.0.1:8088 --context 8192 \
  --route reviewer http://127.0.0.1:8089 16384
```

In a second terminal in this directory, run

```sh
curl -s http://127.0.0.1:18181/v1/models
python arena.py --port 18181 --check r730-agent reviewer
python arena.py --port 18181 r730-agent reviewer
```

For ordinary chat, point an OpenAI Chat Completions client at http://127.0.0.1:18181/v1 and set the model field to r730-agent or reviewer. Omission selects r730-agent. Multi-route mode rejects unknown aliases. Single-route mode retains legacy string alias handling. Each route uses the first model advertised by its server. The discovery list shows aliases while completion responses retain backend IDs. The /props endpoint and Zed settings helper still describe the primary route. No editor changes are required for the terminal arena.

Arena sends the same single-line prompt to both configured endpoints sequentially in randomized order. Use a short prompt that fits both windows. Vote A, B, tie or skip to reveal aliases and wall times. Outputs can identify their author. The terminal prints the selection without saving votes, executing tools or changing defaults. Distinct aliases can point to the same model, so check the servers first. The global lock remains in place to limit GPU contention.

Try the [sample rounds and scoring key](.agents/skills/relay-review/prompts.md). See [review workflow](.agents/skills/relay-review/SKILL.md) and [engineering rules](AGENTS.md). Stop the experimental process with Ctrl-C.

Protected system, developer and active user messages remain verbatim. Oversized active tool results are considered largest first. If the assembled request cannot fit, Relay returns HTTP 400.

### Check routes before a comparison

With Relay running, use `python arena.py --port 18181 --check` to test every advertised route, or append selected aliases. Use port 18180 for the default listener. This runs one short, non-streaming completion per distinct known alias, sequentially. The test uses a fixed synthetic prompt and requests up to 32 output tokens. It prints timing and token counts without printing the answer. A failed route produces a nonzero exit after the remaining checks.

A pass means the route returned nonempty text. It cannot establish response quality, model uniqueness or the backend's actual maximum context. The reported context is Relay's configured per-slot value. A question mark means the server omitted a diagnostic header. The probe's input budget is usually larger than a regular chat's because it reserves fewer output tokens.

To inspect a normal streaming request, run this from a second terminal with the example server above.

```sh
curl -sS -iN http://127.0.0.1:18181/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"reviewer","stream":true,"messages":[{"role":"user","content":"Reply with ready."}]}'
```

Successful completions include numeric response headers. Compare `X-Relay-Original` and `X-Relay-Final` with `X-Relay-Budget` to see whether the input needed reduction. `X-Relay-Context` gives the configured slot size, `X-Relay-Chunks` counts summary chunks processed, and `X-Relay-DroppedTools` counts removed tool definitions. If protected input cannot fit, the HTTP 400 message includes its size and budget.

## Architecture Overview

```mermaid
flowchart LR
    Zed["Zed or another OpenAI-compatible editor"] -->|"Chat Completions request with optional directive"| Relay
    Monkey["Port Monkey"] -->|"One Chat Completions request per triage part"| Relay
    Relay["BlackKnight Relay"] --> Select["Resolve configured model alias"]
    Select --> Budget["Count and fit prompt on selected backend"]
    Budget --> Llama["Selected llama.cpp server"]
    Llama -->|"Completion or SSE stream"| Relay
    Relay -->|"Standard Chat Completions response"| Zed
    Relay -->|"Structured triage part"| Monkey
    Monkey --> Report["Validate evidence quote, save parts, assemble report"]
```

Relay also serves `/v1/models` and `/props` for model discovery. Port Monkey
owns section retries and report assembly.

## How `router.py` Fits Oversized Prompts

```mermaid
flowchart TD
    In["Chat Completions request"] --> Tag{"Directives enabled and active message tagged?"}
    Tag -- Yes --> Validate{"Valid mode and configured alias?"}
    Validate -- No --> Reject["HTTP 400"]
    Validate -- Yes --> Control["Remove control line and set route or triage mode"]
    Tag -- No --> Select["Select backend"]
    Control --> Select
    Select --> Count["Count via selected backend's template and tokenizer"]
    Count --> Check{"Prompt fits after output reserve and margin?"}
    Check -- Yes --> Forward["Forward request and return completion or stream"]
    Check -- No --> Split["Split protected instructions, older history, and active turn"]
    Split --> Tools["Trim tool schemas if needed"]
    Tools --> Active["Summarize large active tool results and retain tool call IDs"]
    Active --> Protected{"Protected content and active turn fit?"}
    Protected -- No --> Reject
    Protected -- Yes --> Older["Summarize older history when present"]
    Older --> Reverify{"Recounted prompt fits?"}
    Reverify -- No --> Reject
    Reverify -- Yes --> Forward
```

1. **Exact token budgeting:** Calls `llama-server`'s `/apply-template` + `/tokenize` rather than guessing character ratios.
2. **Smart tool trimming:** When tool schemas alone blow the budget, ranks tools by `tool_choice`, relevance to the current user prompt, and core read-only file-discovery helpers (`read_file`, `grep`, `find_path`, `list_directory`).
3. **Chunked carry-forward memory:** Uses a LangGraph `StateGraph` loop (`chunk_graph`) with binary-shrinking chunk windows to compress older turns (and oversized tool outputs while keeping `tool_call_id` / arguments intact) into a concise evidence record (`enable_thinking: false` during summarization).
4. **Native `llama.cpp` metadata pass-through:** Serves `/v1/models`, `/props`, and `/v1/chat/completions` so stock Zed's built-in `llama.cpp` provider auto-discovers the model with no API key or keyring required.

> **Setting up `llama-server`?** See [`docs/llama-cpp-setup.md`](docs/llama-cpp-setup.md) for our `systemd` unit, `-c` vs. `-np` per-slot context math, `--n-gpu-layers auto`, and endpoint smoke checks.

## Install with Docker Compose

Run from this directory on a host with Docker Compose v2. Choose either an existing `llama.cpp` server or the bundled CPU inference server.

**Use an existing `llama.cpp` server:**

```sh
RELAY_BACKEND=http://192.168.1.50:8088 RELAY_CONTEXT=16384 sh install.sh external
```

Use a private LAN IP reachable from the container and set `RELAY_CONTEXT` to your `llama-server`'s effective context size **per slot** (for example, `16384` when running `llama-server -c 32768 -np 2`). The backend needs `llama.cpp`'s `/apply-template`, `/tokenize`, `/props`, and `/v1/chat/completions` endpoints.

**Run both Relay and a bundled `llama.cpp` server:**

```sh
RELAY_MODEL_FILE=/absolute/path/to/model.gguf sh install.sh managed
```

Supply a GGUF already on the Docker host (mounted read-only). For a repeatable install, pin `RELAY_LLAMA_IMAGE` to a known `llama.cpp` image digest.

Settings can be kept in a local `.env` based on `relay.env.example`. Use `sh install.sh MODE check`, `down`, or `config` to test, stop, or render the Compose stack.

### Loopback vs. Trusted LAN Binding

By default, Relay binds to **`127.0.0.1:18180`** (`RELAY_BIND=127.0.0.1`). For remote machines, either forward port `18180` over SSH or, on a trusted private LAN (for example, serving a laptop or Linux workstation on your home network), set `RELAY_BIND=0.0.0.0` in `.env`. Never expose the unauthenticated Relay API to the public Internet.

## Connect Zed (Native `llama.cpp` Provider)

Add the `llama.cpp` provider block to Zed's `settings.json` (no API key needed):

```json
{
  "language_models": {
    "llama.cpp": {
      "api_url": "http://127.0.0.1:18180",
      "auto_discover": true,
      "available_models": [
        {
          "name": "r730-agent",
          "display_name": "BlackKnight Relay",
          "max_tokens": 16384
        }
      ]
    }
  }
}
```

*(Replace `127.0.0.1` with your LAN host IP if using `RELAY_BIND=0.0.0.0`.)*

Or run directly with Python in a virtual environment:

```sh
python router.py --backend http://192.168.1.50:8088 --context 16384
python router.py --zed-settings --context 16384
python router.py --install-zed ~/.config/zed/settings.json --context 16384
```

## Optional BlackKnight Controller integration

The [pipeline definition](pipeline.json) is a candidate. This example assumes your controller has registered the pipeline and its installation action.

```sh
bkc-cli trigger-pipeline --pipeline-id blackknight-relay \
  --input target_host=relay-host.example \
  --input target_user=deployer \
  --input backend_url=http://192.168.1.50:8088
```

For managed mode, pass `install_mode=managed` and `model_file=/absolute/path/to/model.gguf`.

## Security & Context Notes

- `Backend` enforces plain HTTP private LAN/loopback origins only (no redirects, no proxies, no public internet SSRF targets).
- The router logs request metadata and counts. The offline handoff command persists plaintext notes. See [storage and network boundaries](SECURITY.md).
- Compacted summaries can lose fine-grained detail across very long threads; reattach exact source files when making precision edits.

## Origins

Relay grew out of the [BlackKnight Controller modules project](https://github.com/auzieman/BlackKnightController-modules/tree/4aa0a30945dbbbcda93df4d09a8a8023e4eb89a3/blackknight-relay).

## License

BlackKnight Relay is licensed under the [GNU General Public License, version 3 only](LICENSE) (`GPL-3.0-only`). This covers the project's source code, documentation, prompts, skills, configuration, examples and tests. Third-party dependencies retain their own licenses.

BlackKnight Relay is distributed without warranty. See the [full license](LICENSE) for details.
