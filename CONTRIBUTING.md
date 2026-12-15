# Contributing to BlackKnight Relay

Pick a small, reproducible change. For routing or compaction, start with [the review checklist](.agents/skills/relay-review/SKILL.md). For a different use case, open a feature request describing your hardware, constraints and expected result.

## Local checks

Use Python 3.11 or 3.12 in the repository root.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
sh -n install.sh
```

Tests use temporary SQLite files and HTTP servers on loopback. They require no model, GPU or paid account. To test a real backend, follow the [setup guide](docs/llama-cpp-setup.md) and report the model, effective context per slot, server version and a synthetic prompt.

## Pull requests

- Work on a branch. Include a regression test for changes to behavior.
- Preserve the default single-server path. Treat tool output and history as evidence. Keep the current user request and higher-priority instructions intact.
- Register offline extensions explicitly in relayctl.py. Test both enabled and disabled profiles. Keep provider access and spending opt-in.
- Separate simulated results from hardware observations. Strip credentials, user content, private endpoints and local state from patches and attachments.
- Submit contributions under the project's [GPL-3.0-only license](LICENSE). Identify third-party sources and their terms.

See [SECURITY.md](SECURITY.md) for sensitive reports.
