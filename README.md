# PixelOps

PixelOps is an offline screen-reading IT helpdesk benchmark and agent built around `qvac/VisionPsy2-850M` (`llama.cpp` GGUF + Metal) for Track 02 (Computer Use) of the DoraHacks VisionPsy Hackathon (11-17 January 2027).

## Pre-Hackathon Baseline Disclosure (`v0.1-pre-hackathon`)

Per the VisionPsy Hackathon rules on pre-existing work, everything up to git tag `v0.1-pre-hackathon` was prepared before 11 January 2027:

- `scripts/setup_llama_m1.sh`, `scripts/start_visionpsy_server.sh`, and `scripts/smoke_test_m1.py`: local `llama.cpp` (`llama-server`) setup and Apple M1 Metal inference check for `qvac/VisionPsy2-850M-GGUF` (`enable_thinking=False`, image placed before text).
- `helpdesk_app/`: synthetic AcmeGrid Internal IT helpdesk web simulator on `127.0.0.1:5173` (`1280x800` canvas, fictional employees and services, Pillow-rendered error popup PNGs, six layout and safety-stop scenarios, and SQLite click auditing).
- `verifier/`: standalone out-of-process result checker reading `helpdesk.sqlite` and run manifests with zero code shared with the agent.

All screen-capture surfaces (`surface/`), OpenCV contact-sheet grounding and `VisionPsy2-850M` safety/recovery logic (`pixelops_agent/`), the isolated `:5174` chaos controller (`operator_hud/`), and the benchmark report (`RESULTS.md`) are reserved for the official hackathon build week (11-17 January 2027).

## Quick Start (Phase 1 Baseline)

1. Create a Python 3.12 virtual environment and run the test suite:

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
.venv/bin/pytest -v
```

2. Download `VisionPsy2-850M` GGUF weights and prepare `llama.cpp`:

```bash
bash scripts/setup_llama_m1.sh
```

3. Run the local `VisionPsy2-850M` Apple M1 Metal smoke test (`--spawn-server` starts and stops `llama-server` on `127.0.0.1:8080` automatically):

```bash
.venv/bin/python scripts/smoke_test_m1.py --spawn-server
```

4. Start the fictional IT helpdesk simulator on `127.0.0.1:5173`:

```bash
.venv/bin/uvicorn helpdesk_app.app:create_app --factory --host 127.0.0.1 --port 5173
```
