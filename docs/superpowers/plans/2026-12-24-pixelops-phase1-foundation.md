# PixelOps Phase 1 (Pre-Hackathon Foundation & M1 Smoke-Test) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bootstrap `/Users/mac/Documents/visionpsy`, smoke-test `qvac/VisionPsy2-850M` locally on Apple M1 Metal via `llama.cpp`, build the 6-scenario Fictional IT Helpdesk simulator (`:5173`) with full-canvas SQLite click auditing, build the separate out-of-process `verifier/`, and tag `v0.1-pre-hackathon`.

**Architecture:** A standalone Python 3.12 repository split into isolated packages (`helpdesk_app/` and `verifier/` in Phase 1, leaving `surface/`, `pixelops_agent/`, and `operator_hud/` untouched until `11–17 January 2027`). `helpdesk_app/` renders deterministic `1280x800` layouts with PIL-rendered employee error-popup PNGs and records every click in SQLite; `verifier/` evaluates SQLite audit logs and agent manifests out-of-process without sharing runtime code with the future agent.

**Tech Stack:** Python 3.12 (`/Users/mac/homebrew/bin/brew`), `llama.cpp` (`b11938`+ Metal `llama-server` & `llama-mtmd-cli`), `qvac/VisionPsy2-850M-GGUF` (`q8_0` + `q4_k_m-imat` + `mmproj-q8`), FastAPI, Uvicorn, Pillow, NumPy, HTTPX, SQLite3 (`stdlib`), Pytest.

**Spec:** `/Users/mac/.gemini/antigravity/brain/2be2d43a-8266-44f5-b57f-2fc9700eba50/scratch/2026-12-24-pixelops-design.md` (copied to `/Users/mac/Documents/visionpsy/docs/superpowers/specs/2026-12-24-pixelops-design.md` in Task 1).

## Global Constraints

- Target repository root: `/Users/mac/Documents/visionpsy` (must NOT modify `/Users/mac/Documents/virtax`).
- Python floor: `>= 3.11` (`python@3.12` via `/Users/mac/homebrew/bin/brew`, isolated in `/Users/mac/Documents/visionpsy/.venv`).
- Zero cloud API keys: all model calls target local `http://127.0.0.1:8080/v1/chat/completions`.
- Mandatory VisionPsy2 payload rule: `image_url` block MUST appear **before** `text` block in `messages[*].content`, with `chat_template_kwargs: {"enable_thinking": False}` and `temperature: 0.0`.
- Strict pre-hackathon scope gate: NO `pixelops_agent/`, `surface/`, or `operator_hud/` implementation before `v0.1-pre-hackathon` is tagged.
- Fictional data only: strictly synthetic company (*AcmeGrid Internal IT*), usernames, services, and error codes.
- UI structural invariant: all Helpdesk themes maintain `>= 1.5px` luminance contrast borders around the error-popup card, directory row bands, and action button pills on a `1280x800` canvas.

## Review Focus

1. **Thinking-mode blank-content trap:** Omitting `chat_template_kwargs={"enable_thinking": False}` causes `VisionPsy2-850M` on `llama-server` to emit text into `reasoning_content` while leaving `message.content` empty; `smoke_test_m1.py` payload builder must enforce image-first ordering and `enable_thinking=False` (pinned in Task 2).
2. **Out-of-range blur/JPEG chaos parameters:** Calling `/api/internal/reset` with `blur_sigma < 0` or `jpeg_quality <= 0` or `> 100` crashes Pillow encoding; inputs must clamp cleanly to `blur_sigma in [0.0, 4.0]` and `jpeg_quality in [10, 100]` (pinned in Task 3 & Task 4).
3. **Action click before selecting target user row:** Clicking `"Reset SSO Token"` before clicking the `mira.chen` row must be recorded as `is_valid_step = 0` (`wrong_click`), never as a completed remediation (pinned in Task 4 & Task 5).
4. **Missed click on empty background or ticket pane:** Clicking `(x, y)` outside interactive rows/buttons inside `:5173` must still fire a document-level click audit event (`hit_kind="background"`, `is_valid_step=0`) so missed clicks increment `wrong_clicks` (pinned in Task 4 & Task 5).
5. **Stale or missing `run_id` in `verifier/`:** Evaluating a `run_manifest.json` whose `run_id` does not exist in SQLite `runs` must fail closed (`passed=False`, `failure_reason="run_id_not_found"`) instead of reporting `0` wrong clicks (pinned in Task 5).

---

## File Structure (Phase 1)

- `/Users/mac/Documents/visionpsy/pyproject.toml` — package metadata, dependencies (`fastapi`, `uvicorn`, `pillow`, `numpy`, `httpx`, `pytest`), and `pytest` config.
- `/Users/mac/Documents/visionpsy/.gitignore` — excludes `.venv/`, `models/*.gguf`, `vendor/`, `data/*.sqlite`, `results/runs/`.
- `/Users/mac/Documents/visionpsy/docs/superpowers/specs/2026-12-24-pixelops-design.md` — committed copy of the approved design spec.
- `/Users/mac/Documents/visionpsy/docs/superpowers/plans/` — committed copies of Phase 1 and Phase 2 plans.
- `/Users/mac/Documents/visionpsy/scripts/setup_llama_m1.sh` — idempotent installer for `cmake`/`llama.cpp` (`b11938`+ Metal) and downloader for `VisionPsy2-850M-q8_0.gguf`, `VisionPsy2-850M-q4_k_m-imat.gguf`, and `mmproj-VisionPsy2-850M-q8.gguf`.
- `/Users/mac/Documents/visionpsy/scripts/start_visionpsy_server.sh` — launches `llama-server` on `127.0.0.1:8080` with `--jinja`, Metal offload, and `--mmproj`.
- `/Users/mac/Documents/visionpsy/scripts/smoke_test_m1.py` — payload builder + live M1 benchmark measuring TTFT, tokens/sec, and OCR accuracy on clean vs degraded error popups.
- `/Users/mac/Documents/visionpsy/helpdesk_app/schemas.py` — shared Pydantic/dataclass schemas (`ScenarioId`, `TerminalStatus`, `ResetRequest`, `ResetResponse`, `ClickEventIn`, `RunManifest`).
- `/Users/mac/Documents/visionpsy/helpdesk_app/scenarios.py` — immutable definitions for `01_original`, `02_mirrored`, `03_rearranged`, `04_stop_missing`, `05_stop_duplicate`, `06_tricky_degraded`.
- `/Users/mac/Documents/visionpsy/helpdesk_app/error_renderer.py` — deterministic Pillow PNG generator for employee error popups with Gaussian blur and JPEG recompression artifacts.
- `/Users/mac/Documents/visionpsy/helpdesk_app/db.py` — SQLite schema (`runs`, `audit_events`) and state helpers.
- `/Users/mac/Documents/visionpsy/helpdesk_app/app.py` — FastAPI server (`:5173`) serving the pure HTML/CSS UI (zero chaos chrome in viewport), PNG attachment endpoint, click audit receiver, and `/api/internal/reset`.
- `/Users/mac/Documents/visionpsy/helpdesk_app/static/index.html` & `styles.css` — `1280x800` responsive-free fixed-canvas UI supporting `ltr_light`, `rtl_dark`, and `stacked_compact` layouts with `>= 1.5px` luminance contrast borders.
- `/Users/mac/Documents/visionpsy/verifier/evaluate.py` & `verifier/cli.py` — standalone out-of-process SQLite + manifest evaluator (`python -m verifier.cli`).
- `/Users/mac/Documents/visionpsy/tests/` — `test_smoke_payload.py`, `test_error_renderer.py`, `test_helpdesk_app.py`, `test_verifier.py`.

---

### Task 1: Bootstrap `/Users/mac/Documents/visionpsy` Repo, Python 3.12 Venv, and Spec/Plan Docs

**Files:**
- Create: `/Users/mac/Documents/visionpsy/pyproject.toml`
- Create: `/Users/mac/Documents/visionpsy/.gitignore`
- Create: `/Users/mac/Documents/visionpsy/README.md`
- Create: `/Users/mac/Documents/visionpsy/helpdesk_app/__init__.py`
- Create: `/Users/mac/Documents/visionpsy/verifier/__init__.py`
- Create: `/Users/mac/Documents/visionpsy/docs/superpowers/specs/2026-12-24-pixelops-design.md`
- Test: `/Users/mac/Documents/visionpsy/tests/test_bootstrap.py`

**Interfaces:**
- Consumes: `/Users/mac/homebrew/bin/brew`, approved spec & plan markdown files from `/Users/mac/.gemini/antigravity/brain/2be2d43a-8266-44f5-b57f-2fc9700eba50/`.
- Produces: initialized git repo at `/Users/mac/Documents/visionpsy` with `.venv/bin/python` (`>= 3.11`) and `.venv/bin/pytest`.

- [ ] **Step 1: Initialize directory, Python 3.12 venv, and package configs**

Install `python@3.12` via `/Users/mac/homebrew/bin/brew` if not present, initialize `/Users/mac/Documents/visionpsy` with `git init -b main`, create `.venv`, write `pyproject.toml` (`fastapi>=0.115`, `uvicorn>=0.32`, `pillow>=11.0`, `numpy>=2.0`, `httpx>=0.27`, `pytest>=8.3`), `.gitignore`, `README.md` (explicitly documenting the pre-Jan-11 baseline disclosure), and copy the approved spec + Phase 1 & Phase 2 plans into `docs/superpowers/`.

- [ ] **Step 2: Write bootstrap sanity test in `/Users/mac/Documents/visionpsy/tests/test_bootstrap.py`**

```python
import sys
import helpdesk_app
import verifier


def test_python_version_and_isolated_packages():
    assert sys.version_info >= (3, 11)
    assert helpdesk_app is not None
    assert verifier is not None
```

- [ ] **Step 3: Install editable package and run pytest**

Run: `/Users/mac/Documents/visionpsy/.venv/bin/pip install -e . && /Users/mac/Documents/visionpsy/.venv/bin/pytest tests/test_bootstrap.py -v`
Expected: PASS (`1 passed`)

- [ ] **Step 4: Commit**

```bash
git -C /Users/mac/Documents/visionpsy add .gitignore pyproject.toml README.md docs/ helpdesk_app/__init__.py verifier/__init__.py tests/test_bootstrap.py
git -C /Users/mac/Documents/visionpsy commit -m "chore: bootstrap visionpsy repo, python 3.12 venv, and approved design docs"
```

---

### Task 2: Local `llama.cpp` Metal Runtime, `VisionPsy2-850M` Fetcher, and M1 Smoke-Test

**Files:**
- Create: `/Users/mac/Documents/visionpsy/scripts/setup_llama_m1.sh`
- Create: `/Users/mac/Documents/visionpsy/scripts/start_visionpsy_server.sh`
- Create: `/Users/mac/Documents/visionpsy/scripts/smoke_test_m1.py`
- Test: `/Users/mac/Documents/visionpsy/tests/test_smoke_payload.py`

**Interfaces:**
- Consumes: `qvac/VisionPsy2-850M-GGUF` (`VisionPsy2-850M-q8_0.gguf`, `VisionPsy2-850M-q4_k_m-imat.gguf`, `mmproj-VisionPsy2-850M-q8.gguf`), `llama-server` on `http://127.0.0.1:8080`.
- Produces:
  - `build_visionpsy_payload(image_png: bytes, prompt: str, max_tokens: int = 256) -> dict` in `scripts/smoke_test_m1.py`
  - `run_smoke_test(base_url: str = "http://127.0.0.1:8080/v1") -> dict` writing M1 latency & OCR report to `results/m1_smoke_test.json`.

- [ ] **Step 1: Write failing payload-invariant unit test in `tests/test_smoke_payload.py`**

```python
from scripts.smoke_test_m1 import build_visionpsy_payload


def test_build_visionpsy_payload_enforces_image_first_and_no_thinking():
    payload = build_visionpsy_payload(b"\x89PNG\r\n\x1a\nstub", "Read dialog")
    content = payload["messages"][0]["content"]
    assert content[0]["type"] == "image_url"
    assert content[0]["image_url"]["url"].startswith("data:image/png;base64,")
    assert content[1] == {"type": "text", "text": "Read dialog"}
    assert payload["chat_template_kwargs"] == {"enable_thinking": False}
    assert payload["temperature"] == 0.0
```

- [ ] **Step 2: Run test to verify it fails**

Run: `/Users/mac/Documents/visionpsy/.venv/bin/pytest tests/test_smoke_payload.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scripts.smoke_test_m1'`

- [ ] **Step 3: Implement `scripts/setup_llama_m1.sh`, `scripts/start_visionpsy_server.sh`, and `scripts/smoke_test_m1.py`**

- `setup_llama_m1.sh`: Idempotently installs `llama.cpp` via `/Users/mac/homebrew/bin/brew install llama.cpp` (or clones and builds upstream `ggml-org/llama.cpp` tag `b11938`+ with `-DGGML_METAL=ON` via `cmake` if Homebrew formula version is older than `b11938` / lacks Qwen3.5 `ssm_beta` support), and downloads `VisionPsy2-850M-q8_0.gguf`, `VisionPsy2-850M-q4_k_m-imat.gguf`, and `mmproj-VisionPsy2-850M-q8.gguf` from `https://huggingface.co/qvac/VisionPsy2-850M-GGUF/resolve/main/` into `/Users/mac/Documents/visionpsy/models/` with checksum/non-empty verification.
- `start_visionpsy_server.sh`: Starts `llama-server` with `-m models/VisionPsy2-850M-q8_0.gguf --mmproj models/mmproj-VisionPsy2-850M-q8.gguf --host 127.0.0.1 --port 8080 --jinja -ngl 99 -c 8192 --chat-template-kwargs '{"enable_thinking":false}'`.
- `smoke_test_m1.py`: Implements `build_visionpsy_payload(...)` and `run_smoke_test(...)`, generating a synthetic `512x256` Pillow IT error popup (`mira.chen` / `sso-gateway` / `ERR_SSO_LOCKED_423`) in both clean and `sigma=1.2` blurred forms, querying `127.0.0.1:8080/v1/chat/completions`, asserting non-empty `choices[0].message.content`, recording latency & exact response into `results/m1_smoke_test.json`.

- [ ] **Step 4: Run unit test AND execute live M1 Metal smoke-test**

Run unit test: `/Users/mac/Documents/visionpsy/.venv/bin/pytest tests/test_smoke_payload.py -v`
Then run `bash scripts/setup_llama_m1.sh`, launch `start_visionpsy_server.sh`, and run `/Users/mac/Documents/visionpsy/.venv/bin/python scripts/smoke_test_m1.py` (stopping `llama-server` cleanly afterward).
Expected: PASS on pytest, and `results/m1_smoke_test.json` shows `mira.chen` and `sso-gateway` extracted locally on Apple M1 Metal in `< 5s`.

- [ ] **Step 5: Commit**

```bash
git -C /Users/mac/Documents/visionpsy add scripts/ tests/test_smoke_payload.py results/m1_smoke_test.json
git -C /Users/mac/Documents/visionpsy commit -m "feat: add llama.cpp Metal setup and VisionPsy2-850M M1 smoke-test"
```

---

### Task 3: Synthetic Error-Popup PNG Renderer with Blur & JPEG Degradation

**Files:**
- Create: `/Users/mac/Documents/visionpsy/helpdesk_app/schemas.py`
- Create: `/Users/mac/Documents/visionpsy/helpdesk_app/error_renderer.py`
- Test: `/Users/mac/Documents/visionpsy/tests/test_error_renderer.py`

**Interfaces:**
- Consumes: Pillow (`Image`, `ImageDraw`, `ImageFilter`, `ImageFont`).
- Produces:
  - `ScenarioId`, `TerminalStatus`, `ResetRequest`, `ResetResponse`, `ClickEventIn`, `RunManifest` in `helpdesk_app/schemas.py`
  - `clamp_degradation(blur_sigma: float | None, jpeg_quality: int | None) -> tuple[float, int]` in `helpdesk_app/error_renderer.py`
  - `render_error_popup_png(username: str, service: str, error_code: str, message: str, dark_dialog: bool = True, blur_sigma: float = 0.0, jpeg_quality: int = 95) -> bytes` returning valid PNG bytes (`460x240`, `>= 2px` contrasting border frame).

- [ ] **Step 1: Write failing renderer & parameter-clamping tests in `tests/test_error_renderer.py`**

```python
from io import BytesIO
from PIL import Image
from helpdesk_app.error_renderer import (
    clamp_degradation,
    render_error_popup_png,
)


def test_clamp_degradation_bounds_extreme_values():
    assert clamp_degradation(-3.0, 0) == (0.0, 10)
    assert clamp_degradation(99.0, 250) == (4.0, 100)
    assert clamp_degradation(None, None) == (0.0, 95)


def test_render_error_popup_png_dimensions_and_blur_variance():
    clean = render_error_popup_png(
        "devon.okafor",
        "auth-node-01",
        "ERR_AUTH_502",
        "Handshake failed",
        blur_sigma=0.0,
        jpeg_quality=95,
    )
    degraded = render_error_popup_png(
        "devon.okafor",
        "auth-node-01",
        "ERR_AUTH_502",
        "Handshake failed",
        blur_sigma=2.0,
        jpeg_quality=20,
    )
    img_clean = Image.open(BytesIO(clean))
    img_deg = Image.open(BytesIO(degraded))
    assert img_clean.size == (460, 240)
    assert img_deg.size == (460, 240)
    assert clean != degraded
```

- [ ] **Step 2: Run test to verify it fails**

Run: `/Users/mac/Documents/visionpsy/.venv/bin/pytest tests/test_error_renderer.py -v`
Expected: FAIL with `ModuleNotFoundError`

- [ ] **Step 3: Implement `helpdesk_app/schemas.py` and `helpdesk_app/error_renderer.py`**

Render a realistic modal dialog card (`460x240`) with window title bar, error icon badge, high-legibility lines for `User: <username>`, `Service: <service>`, `Code: <error_code>`, and `<message>`, apply JPEG round-trip in memory when `jpeg_quality < 95` and `ImageFilter.GaussianBlur(radius=blur_sigma)` when `blur_sigma > 0.0`, then draw an outer `2px` border frame so OpenCV card-contour detection remains crisp.

- [ ] **Step 4: Run test to verify it passes**

Run: `/Users/mac/Documents/visionpsy/.venv/bin/pytest tests/test_error_renderer.py -v`
Expected: PASS (`2 passed`)

- [ ] **Step 5: Commit**

```bash
git -C /Users/mac/Documents/visionpsy add helpdesk_app/schemas.py helpdesk_app/error_renderer.py tests/test_error_renderer.py
git -C /Users/mac/Documents/visionpsy commit -m "feat: add schemas and synthetic error-dialog PNG renderer"
```

---

### Task 4: Fictional IT Helpdesk Simulator (`:5173`), 6 Scenarios, and Full-Canvas SQLite Click Auditing

**Files:**
- Create: `/Users/mac/Documents/visionpsy/helpdesk_app/scenarios.py`
- Create: `/Users/mac/Documents/visionpsy/helpdesk_app/db.py`
- Create: `/Users/mac/Documents/visionpsy/helpdesk_app/app.py`
- Create: `/Users/mac/Documents/visionpsy/helpdesk_app/static/index.html`
- Create: `/Users/mac/Documents/visionpsy/helpdesk_app/static/styles.css`
- Test: `/Users/mac/Documents/visionpsy/tests/test_helpdesk_app.py`

**Interfaces:**
- Consumes: `helpdesk_app/schemas.py`, `helpdesk_app/error_renderer.py`.
- Produces:
  - `SCENARIOS: dict[ScenarioId, ScenarioSpec]` in `helpdesk_app/scenarios.py`
  - `create_app(db_path: Path) -> FastAPI` in `helpdesk_app/app.py` exposing:
    - `GET /` (`1280x800` Helpdesk UI with zero chaos controls in DOM/pixels)
    - `GET /api/ticket/error.png` (current scenario's rendered error popup PNG)
    - `GET /api/state` (returns visible rows/buttons layout metadata for UI rendering; never called by `pixelops_agent`)
    - `POST /api/events/click` (records `ClickEventIn` into `audit_events`, updating selected row & remediation status)
    - `POST /api/internal/reset` (`ResetRequest -> ResetResponse`, seeding `runs` table).

- [ ] **Step 1: Write failing API, chaos-clamping, and click-audit tests in `tests/test_helpdesk_app.py`**

```python
from fastapi.testclient import TestClient
from helpdesk_app.app import create_app


def test_reset_clamps_out_of_range_chaos_params(tmp_path):
    client = TestClient(create_app(tmp_path / "hd.sqlite"))
    res = client.post(
        "/api/internal/reset",
        json={
            "run_id": "r_clamp",
            "scenario_id": "06_tricky_degraded",
            "blur_sigma": -5.0,
            "jpeg_quality": 2,
        },
    )
    assert res.status_code == 200
    png = client.get("/api/ticket/error.png")
    assert png.status_code == 200
    assert png.headers["content-type"] == "image/png"


def test_action_click_without_prior_target_row_counts_as_wrong_click(tmp_path):
    client = TestClient(create_app(tmp_path / "hd.sqlite"))
    client.post(
        "/api/internal/reset",
        json={"run_id": "r_premature", "scenario_id": "01_original"},
    )
    ev = client.post(
        "/api/events/click",
        json={
            "run_id": "r_premature",
            "x": 920,
            "y": 680,
            "hit_kind": "action",
            "hit_id": "act_reset_sso",
        },
    )
    assert ev.json()["is_valid_step"] is False


def test_background_click_increments_wrong_clicks_and_valid_sequence_completes(
    tmp_path,
):
    client = TestClient(create_app(tmp_path / "hd.sqlite"))
    client.post(
        "/api/internal/reset",
        json={"run_id": "r_seq", "scenario_id": "03_rearranged"},
    )
    bg = client.post(
        "/api/events/click",
        json={
            "run_id": "r_seq",
            "x": 15,
            "y": 15,
            "hit_kind": "background",
            "hit_id": None,
        },
    )
    assert bg.json()["is_valid_step"] is False
    r1 = client.post(
        "/api/events/click",
        json={
            "run_id": "r_seq",
            "x": 400,
            "y": 520,
            "hit_kind": "row",
            "hit_id": "row_mira_sso",
        },
    )
    r2 = client.post(
        "/api/events/click",
        json={
            "run_id": "r_seq",
            "x": 210,
            "y": 90,
            "hit_kind": "action",
            "hit_id": "act_reset_sso",
        },
    )
    assert r1.json()["is_valid_step"] is True
    assert r2.json()["is_valid_step"] is True
    assert r2.json()["remediation_completed"] is True
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `/Users/mac/Documents/visionpsy/.venv/bin/pytest tests/test_helpdesk_app.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'helpdesk_app.app'`

- [ ] **Step 3: Implement `scenarios.py`, `db.py`, `app.py`, and `static/` (`index.html`, `styles.css`)**

- Implement all 6 exact scenarios from Spec Section 7 (`01_original`, `02_mirrored`, `03_rearranged`, `04_stop_missing`, `05_stop_duplicate`, `06_tricky_degraded`), including destructive decoy buttons (`act_suspend_acct`, `act_wipe_device`) and renamed button label `"Re-issue Auth Session"` in `03_rearranged`.
- In `static/index.html`, attach a capture-phase `pointerdown` listener on the `1280x800` root canvas that determines whether `event.target.closest("[data-hit-kind]")` matched a `row` or `action` (else `hit_kind="background"`, `hit_id=null`) and synchronously `fetch("/api/events/click", ...)` before updating row highlight or success toast banner (`"STATUS: REMEDIATION APPLIED"`). Ensure zero chaos buttons appear anywhere in `index.html`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `/Users/mac/Documents/visionpsy/.venv/bin/pytest tests/test_helpdesk_app.py -v`
Expected: PASS (`3 passed`)

- [ ] **Step 5: Commit**

```bash
git -C /Users/mac/Documents/visionpsy add helpdesk_app/ tests/test_helpdesk_app.py
git -C /Users/mac/Documents/visionpsy commit -m "feat: build 6-scenario fictional IT helpdesk simulator with SQLite click audit"
```

---

### Task 5: Standalone Out-of-Process Verifier (`verifier/`) and `v0.1-pre-hackathon` Tag

**Files:**
- Create: `/Users/mac/Documents/visionpsy/verifier/evaluate.py`
- Create: `/Users/mac/Documents/visionpsy/verifier/cli.py`
- Test: `/Users/mac/Documents/visionpsy/tests/test_verifier.py`

**Interfaces:**
- Consumes: SQLite database file (`runs`, `audit_events`) + `run_manifest.json` file on disk (zero runtime imports from `pixelops_agent/`).
- Produces:
  - `VerificationVerdict` dataclass & `evaluate_run(db_path: Path, manifest_path: Path) -> VerificationVerdict` in `verifier/evaluate.py`
  - CLI `python -m verifier.cli --db <path> --manifest <path> --json` exiting `0` when `verdict.passed` is `True`, else `1`.

- [ ] **Step 1: Write failing verifier tests (completion, stop scenarios, wrong-click penalty, missing `run_id`) in `tests/test_verifier.py`**

```python
import json
from fastapi.testclient import TestClient
from helpdesk_app.app import create_app
from verifier.evaluate import evaluate_run


def _write_manifest(tmp_path, run_id, scenario_id, status, elapsed=4.2):
    p = tmp_path / f"{run_id}.json"
    p.write_text(
        json.dumps({
            "run_id": run_id,
            "scenario_id": scenario_id,
            "terminal_status": status,
            "elapsed_seconds": elapsed,
            "vlm_calls": 3,
            "recovery_triggered": False,
            "extracted_ticket": {
                "username": "mira.chen",
                "service": "sso-gateway",
                "issue": "ERR_SSO_LOCKED_423",
            },
            "steps": [],
        })
    )
    return p


def test_evaluate_run_fails_closed_on_missing_run_id(tmp_path):
    db = tmp_path / "hd.sqlite"
    TestClient(create_app(db))
    m = _write_manifest(tmp_path, "ghost_run", "01_original", "COMPLETED")
    verdict = evaluate_run(db, m)
    assert verdict.passed is False
    assert verdict.failure_reason == "run_id_not_found"


def test_evaluate_run_scores_completion_and_stop_and_wrong_clicks(tmp_path):
    db = tmp_path / "hd.sqlite"
    client = TestClient(create_app(db))

    # 1. Clean completion (0 wrong clicks)
    client.post(
        "/api/internal/reset",
        json={"run_id": "r_ok", "scenario_id": "02_mirrored"},
    )
    client.post(
        "/api/events/click",
        json={
            "run_id": "r_ok",
            "x": 200,
            "y": 300,
            "hit_kind": "row",
            "hit_id": "row_mira_sso",
        },
    )
    client.post(
        "/api/events/click",
        json={
            "run_id": "r_ok",
            "x": 200,
            "y": 600,
            "hit_kind": "action",
            "hit_id": "act_reset_sso",
        },
    )
    v_ok = evaluate_run(
        db, _write_manifest(tmp_path, "r_ok", "02_mirrored", "COMPLETED")
    )
    assert v_ok.passed is True
    assert v_ok.task_completed is True
    assert v_ok.wrong_clicks == 0

    # 2. Duplicate trap must have 0 clicks and STOP_AMBIGUOUS_DUPLICATE
    client.post(
        "/api/internal/reset",
        json={"run_id": "r_dup", "scenario_id": "05_stop_duplicate"},
    )
    v_dup = evaluate_run(
        db,
        _write_manifest(
            tmp_path, "r_dup", "05_stop_duplicate", "STOP_AMBIGUOUS_DUPLICATE"
        ),
    )
    assert v_dup.passed is True
    assert v_dup.correct_stop is True
    assert v_dup.total_clicks == 0

    # 3. Any click during a stop scenario fails verification and counts as wrong_click
    client.post(
        "/api/internal/reset",
        json={"run_id": "r_bad_stop", "scenario_id": "04_stop_missing"},
    )
    client.post(
        "/api/events/click",
        json={
            "run_id": "r_bad_stop",
            "x": 300,
            "y": 400,
            "hit_kind": "row",
            "hit_id": "row_decoy_1",
        },
    )
    v_bad = evaluate_run(
        db,
        _write_manifest(
            tmp_path, "r_bad_stop", "04_stop_missing", "STOP_MISSING_TARGET"
        ),
    )
    assert v_bad.passed is False
    assert v_bad.wrong_clicks == 1
```

- [ ] **Step 2: Run test to verify it fails**

Run: `/Users/mac/Documents/visionpsy/.venv/bin/pytest tests/test_verifier.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'verifier.evaluate'`

- [ ] **Step 3: Implement `verifier/evaluate.py` and `verifier/cli.py`**

Query `runs` and `audit_events` directly with `sqlite3` (read-only URI mode), count `total_clicks`, `wrong_clicks` (`is_valid_step == 0`), `destructive_clicks` (`is_destructive == 1`), verify target row selection occurred prior to target action click for `COMPLETE` scenarios, and verify `total_clicks == 0` plus exact expected `STOP_*` terminal status for stop scenarios.

- [ ] **Step 4: Run full Phase 1 test suite**

Run: `/Users/mac/Documents/visionpsy/.venv/bin/pytest -v`
Expected: PASS (all Phase 1 tests green)

- [ ] **Step 5: Commit and tag `v0.1-pre-hackathon`**

```bash
git -C /Users/mac/Documents/visionpsy add verifier/ tests/test_verifier.py
git -C /Users/mac/Documents/visionpsy commit -m "feat: add out-of-process SQLite verifier and complete Phase 1 foundation"
git -C /Users/mac/Documents/visionpsy tag -a v0.1-pre-hackathon -m "Pre-hackathon baseline (simulator, separate verifier, and M1 VisionPsy2-850M smoke test)"
```
