# PixelOps Phase 2 (Hackathon Week Agent, Chaos HUD & Evaluation) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task **during the official hackathon window (11 Jan 2027 12:00 UTC – 17 Jan 2027 16:00 UTC)** on top of tag `v0.1-pre-hackathon`. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the Zero-DOM `PixelOps` screen-reading Computer Use agent (`surface/`, `pixelops_agent/`), the isolated `:5174` `"Try Breaking PixelOps"` Chaos HUD (`operator_hud/`), and the 1-command evaluation harness (`scripts/reproduce_results.sh` -> `RESULTS.md`) achieving `3/3` layout completions, `2/2` safety stops, `0` wrong clicks, and multi-scale blur recovery.

**Architecture:** `surface/` encapsulates screenshot capture (`PNG bytes`) and raw `(x, y)` click actuation in two interchangeable drivers (`ViewportPixelSurface` and `MacOSDesktopSurface`). `pixelops_agent/` is AST-firewalled from DOM, SQLite, Playwright, and `verifier/`; it segments candidate cards, rows, and buttons from RGB pixels with OpenCV, composes gutter-badged 1:1 Contact-Sheet Strips (`<= 960px`), queries local `VisionPsy2-850M` (`enable_thinking=False`, image-first), runs 2x/3x enhanced crop recovery on uncertain/lookalike error dialogs, and enforces the `0 -> STOP_MISSING_TARGET` / `>=2 -> STOP_AMBIGUOUS_DUPLICATE` safety invariant before every click.

**Tech Stack:** Python 3.12, OpenCV (`opencv-python-headless`), Pillow, NumPy, HTTPX, Playwright (strictly inside `surface/viewport_pixel.py` for `screenshot()` + `mouse.click(x, y)`), `mss` + `pyautogui` + `pyobjc-framework-Quartz` (strictly inside `surface/macos_desktop.py`), FastAPI (`operator_hud/` on `:5174`), Pytest.

**Spec:** `/Users/mac/Documents/visionpsy/docs/superpowers/specs/2026-12-24-pixelops-design.md`

## Global Constraints

- Hackathon build window rule: execute commits in this plan after `v0.1-pre-hackathon` during `11–17 January 2027` so 100% of `surface/`, `pixelops_agent/`, `operator_hud/`, and `RESULTS.md` represent disclosed hackathon-week work.
- Zero-DOM / Zero-Verifier Firewall: no file under `pixelops_agent/` may import `playwright`, `selenium`, `bs4`, `lxml`, `sqlite3`, `pyautogui`, `mss`, `Quartz`, `helpdesk_app`, or `verifier` (except pure type/enum constants if duplicated locally — prefer `pixelops_agent/types.py` owning its own types so `pixelops_agent/` has **zero** cross-package imports!).
- Zero fixed coordinates: all click targets derive dynamically from OpenCV bounding-box centers mapped back from Contact-Sheet Strip tag IDs.
- VisionPsy2 invariants: `image_url` first, `text` second, `chat_template_kwargs: {"enable_thinking": False}`, `temperature: 0.0`, `max_dim <= 960px`.
- Viewport isolation: `:5174` (`operator_hud/`) never injects HTML/overlays into `:5173` (`helpdesk_app/`) and serializes runs via a single `asyncio.Lock`.

## Review Focus

1. **Forbidden import leak inside `pixelops_agent/`:** Any direct or transitive import of `playwright`, `sqlite3`, `helpdesk_app`, or `verifier` inside `pixelops_agent/` compromises the anti-cheat guarantee; an AST scanner test must reject any forbidden module across all `pixelops_agent/**/*.py` files (pinned in Task 1).
2. **macOS Retina `2x` HiDPI coordinate offset:** On Apple M1 Retina screens, `mss` captures `2560x1600` pixels for a `1280x800` logical point window; `MacOSDesktopSurface` must resize captures to `1280x800` and offset logical `(x, y)` by `(win_x, win_y)` so clicks never miss by `2x` (pinned in Task 1).
3. **Set-of-Mark badge obscuring crop text:** Drawing `[1]` inside crop bounds overwrites leading characters (e.g. `mira.chen` or `auth-node-01`); `compose_contact_sheet` must allocate a dedicated `56px` left gutter outside the crop pixels (pinned in Task 2).
4. **Markdown-fenced or chatty JSON output from `VisionPsy2-850M`:** 850M VLMs occasionally wrap JSON in ```` ```json ```` fences or prefix a short phrase; `parse_json_object` must extract the first balanced `{...}` block safely and return `None` rather than crashing on malformed text (pinned in Task 3).
5. **Blind click when 2x and 3x recovery crops still disagree at high blur (`sigma = 2.5`):** When `1:1` read triggers lookalike/uncertainty recovery and the `2x` vs `3x` enhanced reads disagree on `username` or `service`, `PixelOpsController` must halt with `STOP_UNREADABLE_INPUT` and `0` clicks instead of guessing (pinned in Task 4).

---

## File Structure (Phase 2)

- `/Users/mac/Documents/visionpsy/surface/protocol.py` — `ScreenSurface` `Protocol` (`capture_png() -> bytes`, `click(x: int, y: int) -> None`).
- `/Users/mac/Documents/visionpsy/surface/viewport_pixel.py` — `ViewportPixelSurface` (`1280x800`, `device_scale_factor=1`, Playwright `page.screenshot` + `page.mouse.click` only).
- `/Users/mac/Documents/visionpsy/surface/macos_desktop.py` — `MacOSDesktopSurface` (Quartz window bounds lookup + `mss` Retina-normalized capture + `pyautogui` cursor move/click).
- `/Users/mac/Documents/visionpsy/pixelops_agent/types.py` — standalone `BoundingBox`, `TaggedRegion`, `TicketInfo`, `StepTrace`, `AgentResult` types (zero imports from `helpdesk_app` or `verifier`).
- `/Users/mac/Documents/visionpsy/pixelops_agent/vision_cv.py` — theme-agnostic OpenCV luminance-gradient segmenter (`detect_ui_regions(png_bytes: bytes) -> SegmentedScreen`).
- `/Users/mac/Documents/visionpsy/pixelops_agent/contact_sheet.py` — gutter-badged 1:1/1.5x Contact-Sheet Strip composer + `2x` CLAHE / `3x` focal zoom crop enhancers.
- `/Users/mac/Documents/visionpsy/pixelops_agent/vlm_client.py` — `VisionPsyClient` (`http://127.0.0.1:8080/v1/chat/completions`, image-first, `enable_thinking=False`) + resilient `parse_json_object`.
- `/Users/mac/Documents/visionpsy/pixelops_agent/controller.py` — `PixelOpsController` implementing the 4-step perception, multi-scale recovery, and `0 / 1 / >=2` stop-before-click safety gate.
- `/Users/mac/Documents/visionpsy/pixelops_agent/cli.py` — CLI entry point running one scenario and writing `results/runs/<run_id>/run_manifest.json` + step strip PNGs.
- `/Users/mac/Documents/visionpsy/operator_hud/app.py` & `static/hud.html` — isolated `:5174` `"Try Breaking PixelOps"` Chaos Controller & live trace viewer with `asyncio.Lock`.
- `/Users/mac/Documents/visionpsy/scripts/generate_results_md.py` & `scripts/reproduce_results.sh` & `scripts/demo_macos_cursor.sh` — full 6-scenario + blur-sweep runner invoking `verifier.cli` and generating `RESULTS.md`.
- `/Users/mac/Documents/visionpsy/tests/` — `test_zero_dom_firewall.py`, `test_surface.py`, `test_contact_sheet_cv.py`, `test_vlm_client.py`, `test_controller.py`, `test_operator_hud.py`, `test_e2e_reproduce.py`.

---

### Task 1: `ScreenSurface` Drivers (`ViewportPixelSurface` & `MacOSDesktopSurface`) and AST Zero-DOM Firewall

**Files:**
- Modify: `/Users/mac/Documents/visionpsy/pyproject.toml` (add `opencv-python-headless>=4.10`, `playwright>=1.49`, `mss>=9.0`, `pyautogui>=0.9.54`; macOS conditional `pyobjc-framework-Quartz>=10.3`)
- Create: `/Users/mac/Documents/visionpsy/surface/__init__.py`
- Create: `/Users/mac/Documents/visionpsy/surface/protocol.py`
- Create: `/Users/mac/Documents/visionpsy/surface/viewport_pixel.py`
- Create: `/Users/mac/Documents/visionpsy/surface/macos_desktop.py`
- Create: `/Users/mac/Documents/visionpsy/pixelops_agent/__init__.py`
- Create: `/Users/mac/Documents/visionpsy/pixelops_agent/types.py`
- Test: `/Users/mac/Documents/visionpsy/tests/test_zero_dom_firewall.py`
- Test: `/Users/mac/Documents/visionpsy/tests/test_surface.py`

**Interfaces:**
- Produces:
  - `ScreenSurface` Protocol (`capture_png(self) -> bytes`, `click(self, x: int, y: int) -> None`) in `surface/protocol.py`
  - `normalize_retina_capture(raw_bgra: bytes, raw_w: int, raw_h: int, logical_w: int = 1280, logical_h: int = 800) -> bytes` and `logical_to_screen_xy(win_x: int, win_y: int, x: int, y: int) -> tuple[int, int]` in `surface/macos_desktop.py`
  - `BoundingBox(x: int, y: int, w: int, h: int)` (`center -> tuple[int, int]`), `TicketInfo`, `AgentResult` in `pixelops_agent/types.py`.

- [ ] **Step 1: Write failing AST firewall and Retina coordinate tests**

```python
# tests/test_zero_dom_firewall.py
import ast
from pathlib import Path

FORBIDDEN = {
    "playwright",
    "selenium",
    "bs4",
    "lxml",
    "sqlite3",
    "pyautogui",
    "mss",
    "Quartz",
    "helpdesk_app",
    "verifier",
    "surface",
}


def test_pixelops_agent_ast_zero_dom_and_verifier_firewall():
    agent_dir = Path(__file__).resolve().parents[1] / "pixelops_agent"
    py_files = list(agent_dir.rglob("*.py"))
    assert py_files, "pixelops_agent must contain python modules"
    for path in py_files:
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                roots = [alias.name.split(".")[0] for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                roots = [node.module.split(".")[0]]
            else:
                continue
            leaked = FORBIDDEN.intersection(roots)
            assert not leaked, f"{path.name} imports forbidden module: {leaked}"
```

```python
# tests/test_surface.py
from io import BytesIO
import numpy as np
from PIL import Image
from surface.macos_desktop import logical_to_screen_xy, normalize_retina_capture


def test_macos_surface_downscales_retina_capture_and_maps_logical_clicks():
    raw = np.zeros((1600, 2560, 4), dtype=np.uint8)
    raw[:, :, 3] = 255
    png = normalize_retina_capture(
        raw.tobytes(), 2560, 1600, logical_w=1280, logical_h=800
    )
    img = Image.open(BytesIO(png))
    assert img.size == (1280, 800)
    assert logical_to_screen_xy(120, 64, 450, 310) == (570, 374)
```

- [ ] **Step 2: Run tests to verify failure**

Run: `/Users/mac/Documents/visionpsy/.venv/bin/pytest tests/test_zero_dom_firewall.py tests/test_surface.py -v`
Expected: FAIL

- [ ] **Step 3: Install Phase 2 dependencies (including `playwright install chromium`) and implement `surface/` + `pixelops_agent/types.py`**

Implement `ViewportPixelSurface` using ONLY `page.set_viewport_size({"width": 1280, "height": 800})`, `page.goto(url)`, `page.screenshot(type="png")`, and `page.mouse.click(x, y)` (plus 150ms UI settle pause after click). Implement `MacOSDesktopSurface` with `normalize_retina_capture` and `logical_to_screen_xy`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `/Users/mac/Documents/visionpsy/.venv/bin/pytest tests/test_zero_dom_firewall.py tests/test_surface.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git -C /Users/mac/Documents/visionpsy add pyproject.toml surface/ pixelops_agent/ tests/test_zero_dom_firewall.py tests/test_surface.py
git -C /Users/mac/Documents/visionpsy commit -m "feat: add pixel-only ScreenSurface drivers and AST zero-DOM firewall"
```

---

### Task 2: Theme-Agnostic OpenCV Region Segmenter & Gutter-Badged Contact-Sheet Composer

**Files:**
- Create: `/Users/mac/Documents/visionpsy/pixelops_agent/vision_cv.py`
- Create: `/Users/mac/Documents/visionpsy/pixelops_agent/contact_sheet.py`
- Test: `/Users/mac/Documents/visionpsy/tests/test_contact_sheet_cv.py`

**Interfaces:**
- Consumes: `BoundingBox` from `pixelops_agent/types.py`, raw `1280x800` screenshot `PNG bytes`.
- Produces:
  - `SegmentedScreen(dialog_boxes: list[BoundingBox], row_boxes: list[BoundingBox], button_boxes: list[BoundingBox])` and `detect_ui_regions(png_bytes: bytes) -> SegmentedScreen` in `pixelops_agent/vision_cv.py`
  - `ContactSheet(png_bytes: bytes, tag_to_box: dict[int, BoundingBox])` and `compose_contact_sheet(png_bytes: bytes, boxes: list[BoundingBox], scale: float = 1.5, max_dim: int = 960) -> ContactSheet` in `pixelops_agent/contact_sheet.py`
  - `enhance_dialog_crop(crop_png: bytes, scale: int = 2, focal_id_band: bool = False) -> bytes` in `pixelops_agent/contact_sheet.py` (bicubic upscale + LAB-channel CLAHE contrast boost).

- [ ] **Step 1: Write failing tests for gutter non-occlusion and 3-theme segmentation (`01_original`, `02_mirrored`, `03_rearranged`)**

```python
from io import BytesIO
from PIL import Image, ImageDraw
from pixelops_agent.contact_sheet import (
    compose_contact_sheet,
    enhance_dialog_crop,
)
from pixelops_agent.types import BoundingBox


def test_contact_sheet_places_gutter_badges_outside_crop_pixels():
    # Pure white crop box at (100, 100, 200, 40) on black canvas
    canvas = Image.new("RGB", (1280, 800), (0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([100, 100, 299, 139], fill=(255, 255, 255))
    buf = BytesIO()
    canvas.save(buf, format="PNG")

    sheet = compose_contact_sheet(
        buf.getvalue(), [BoundingBox(100, 100, 200, 40)], scale=1.0
    )
    assert sheet.tag_to_box[1].center == (200, 120)
    out = Image.open(BytesIO(sheet.png_bytes))
    assert max(out.size) <= 960
    # Crop content starts after 56px left gutter + padding: verify leading crop pixels stayed pure white (unoccluded by badge!)
    px = out.getpixel((70, 20))
    assert px == (255, 255, 255)
```

*(Also include an integration assertion rendering `01_original`, `02_mirrored`, and `03_rearranged` via `ViewportPixelSurface` against a test server and asserting `len(seg.dialog_boxes) >= 1`, `len(seg.row_boxes) >= 3`, and `len(seg.button_boxes) >= 3` across all 3 themes.)*

- [ ] **Step 2: Run test to verify failure**

Run: `/Users/mac/Documents/visionpsy/.venv/bin/pytest tests/test_contact_sheet_cv.py -v`
Expected: FAIL

- [ ] **Step 3: Implement `vision_cv.py` and `contact_sheet.py`**

Use grayscale Sobel/Canny gradient magnitude + morphological close + `cv2.findContours(RETR_TREE)` filtering by area, fill-solidity, and aspect ratio (`dialog`: `320<=w<=560, 170<=h<=320`; `row`: `w>=420, 34<=h<=76`; `button`: `95<=w<=290, 30<=h<=62`) with IoU non-max suppression. In `compose_contact_sheet`, prepend a `56px` dark gutter with crisp white `[1]`, `[2]` tags to the left of each crop row and cap final image longest side at `<= 960px`.

- [ ] **Step 4: Run tests (plus AST firewall re-check) to verify pass**

Run: `/Users/mac/Documents/visionpsy/.venv/bin/pytest tests/test_contact_sheet_cv.py tests/test_zero_dom_firewall.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git -C /Users/mac/Documents/visionpsy add pixelops_agent/vision_cv.py pixelops_agent/contact_sheet.py tests/test_contact_sheet_cv.py
git -C /Users/mac/Documents/visionpsy commit -m "feat: add theme-agnostic OpenCV segmenter and gutter-badged contact sheets"
```

---

### Task 3: `VisionPsy2-850M` Multimodal Client & Resilient JSON Parser

**Files:**
- Create: `/Users/mac/Documents/visionpsy/pixelops_agent/vlm_client.py`
- Test: `/Users/mac/Documents/visionpsy/tests/test_vlm_client.py`

**Interfaces:**
- Consumes: `PNG bytes`, prompt string, local OpenAI-compatible URL (`http://127.0.0.1:8080/v1/chat/completions`).
- Produces:
  - `parse_json_object(raw_text: str) -> dict | None`
  - `has_lookalike_ambiguity(text: str) -> bool` (flags mixed digit/alpha tokens containing `0`/`O` or `1`/`I`/`l` in service/user slugs)
  - `VisionPsyClient.ask_json(image_png: bytes, prompt: str, max_tokens: int = 256) -> tuple[str, dict | None]`.

- [ ] **Step 1: Write failing parser and payload tests in `tests/test_vlm_client.py`**

```python
from pixelops_agent.vlm_client import (
    has_lookalike_ambiguity,
    parse_json_object,
)


def test_parse_vlm_json_handles_fences_and_malformed_fallback():
    fenced = (
        'Sure!\n```json\n{"matching_tags": [2], "reason": "exact'
        ' match"}\n```\n'
    )
    assert parse_json_object(fenced) == {
        "matching_tags": [2],
        "reason": "exact match",
    }
    assert parse_json_object("unreadable blur ???") is None


def test_has_lookalike_ambiguity_detects_zero_oh_and_one_ell_slugs():
    assert has_lookalike_ambiguity("auth-node-01") is True
    assert has_lookalike_ambiguity("auth-node-O1") is True
    assert has_lookalike_ambiguity("sso-gateway") is False
```

- [ ] **Step 2: Run test to verify failure**

Run: `/Users/mac/Documents/visionpsy/.venv/bin/pytest tests/test_vlm_client.py -v`
Expected: FAIL

- [ ] **Step 3: Implement `pixelops_agent/vlm_client.py`**

Enforce `image_url` first, `text` second, `chat_template_kwargs: {"enable_thinking": False}`, `temperature: 0.0`, and balanced-brace JSON extraction in `parse_json_object`.

- [ ] **Step 4: Run tests to verify pass**

Run: `/Users/mac/Documents/visionpsy/.venv/bin/pytest tests/test_vlm_client.py tests/test_zero_dom_firewall.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git -C /Users/mac/Documents/visionpsy add pixelops_agent/vlm_client.py tests/test_vlm_client.py
git -C /Users/mac/Documents/visionpsy commit -m "feat: add VisionPsy2-850M multimodal client and resilient JSON parser"
```

---

### Task 4: `PixelOpsController` — 4-Step Loop, Multi-Scale Recovery, and Stop-Before-Click Safety Gate

**Files:**
- Create: `/Users/mac/Documents/visionpsy/pixelops_agent/controller.py`
- Create: `/Users/mac/Documents/visionpsy/pixelops_agent/cli.py`
- Test: `/Users/mac/Documents/visionpsy/tests/test_controller.py`

**Interfaces:**
- Consumes: duck-typed `surface` (`capture_png() -> bytes`, `click(x: int, y: int) -> None`), `VisionPsyClient`, `detect_ui_regions`, `compose_contact_sheet`, `enhance_dialog_crop`.
- Produces:
  - `PixelOpsController(vlm: VisionPsyClient, artifacts_dir: Path | None = None, on_event: Callable[[dict], None] | None = None)`
  - `PixelOpsController.run(surface, run_id: str, scenario_id: str = "custom") -> AgentResult` writing `run_manifest.json` + step strip PNGs.

- [ ] **Step 1: Write failing unit tests for all safety gates (`0` match, `>=2` duplicate match, `2x`/`3x` recovery override vs disagreement halt)**

```python
from pixelops_agent.controller import PixelOpsController


class FakeSurface:

    def __init__(self, png_bytes: bytes):
        self.png = png_bytes
        self.clicks: list[tuple[int, int]] = []

    def capture_png(self) -> bytes:
        return self.png

    def click(self, x: int, y: int) -> None:
        self.clicks.append((x, y))


class ScriptedVLM:

    def __init__(self, replies: list[dict | None]):
        self.replies = list(replies)

    def ask_json(self, image_png: bytes, prompt: str, max_tokens: int = 256):
        ans = self.replies.pop(0)
        return (str(ans), ans)


def test_agent_halts_with_unreadable_input_when_enhanced_crops_disagree(
    synthetic_screen_png,
):
    # 1:1 read has lookalike 'auth-node-O1', 2x says 'auth-node-01', 3x says 'auth-node-O1' -> disagreement -> STOP_UNREADABLE_INPUT with 0 clicks
    vlm = ScriptedVLM([
        {
            "username": "devon.okafor",
            "service": "auth-node-O1",
            "issue": "ERR_502",
        },
        {
            "username": "devon.okafor",
            "service": "auth-node-01",
            "issue": "ERR_502",
        },
        {
            "username": "devon.okafor",
            "service": "auth-node-O1",
            "issue": "ERR_502",
        },
    ])
    surf = FakeSurface(synthetic_screen_png)
    res = PixelOpsController(vlm).run(surf, "r_disagree", "06_tricky_degraded")
    assert res.terminal_status == "STOP_UNREADABLE_INPUT"
    assert surf.clicks == []


def test_agent_halts_before_clicking_on_duplicate_rows(synthetic_screen_png):
    vlm = ScriptedVLM([
        {
            "username": "mira.chen",
            "service": "sso-gateway",
            "issue": "ERR_SSO_LOCKED_423",
        },
        {"matching_tags": [1, 3]},
    ])
    surf = FakeSurface(synthetic_screen_png)
    res = PixelOpsController(vlm).run(surf, "r_dup", "05_stop_duplicate")
    assert res.terminal_status == "STOP_AMBIGUOUS_DUPLICATE"
    assert surf.clicks == []
```

*(Also include test cases for `2x`+`3x` agreement overriding a wrong `1:1` read, `matching_tags: []` -> `STOP_MISSING_TARGET` with `0` clicks, and `1` row match + `1` safe button match + visual confirmation -> `COMPLETED` with exactly `2` clicks.)*

- [ ] **Step 2: Run tests to verify failure**

Run: `/Users/mac/Documents/visionpsy/.venv/bin/pytest tests/test_controller.py -v`
Expected: FAIL

- [ ] **Step 3: Implement `pixelops_agent/controller.py` and `pixelops_agent/cli.py`**

Implement the exact 4-step pipeline from Spec Section 7, streaming optional `on_event` callbacks (with base64 strip previews, prompt summary, raw `VisionPsy2` output, and decision) and saving `results/runs/<run_id>/run_manifest.json` matching `verifier/evaluate.py`'s schema.

- [ ] **Step 4: Run tests (and AST firewall) to verify pass**

Run: `/Users/mac/Documents/visionpsy/.venv/bin/pytest tests/test_controller.py tests/test_zero_dom_firewall.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git -C /Users/mac/Documents/visionpsy add pixelops_agent/controller.py pixelops_agent/cli.py tests/test_controller.py
git -C /Users/mac/Documents/visionpsy commit -m "feat: implement PixelOps 4-step controller, multi-scale recovery, and safety stops"
```

---

### Task 5: Isolated `:5174` `"Try Breaking PixelOps"` Chaos HUD (`operator_hud/`)

**Files:**
- Create: `/Users/mac/Documents/visionpsy/operator_hud/__init__.py`
- Create: `/Users/mac/Documents/visionpsy/operator_hud/app.py`
- Create: `/Users/mac/Documents/visionpsy/operator_hud/static/hud.html`
- Test: `/Users/mac/Documents/visionpsy/tests/test_operator_hud.py`

**Interfaces:**
- Consumes: `http://127.0.0.1:5173/api/internal/reset`, `ViewportPixelSurface`, `PixelOpsController`, `verifier.evaluate.evaluate_run`.
- Produces: FastAPI server on `127.0.0.1:5174` with `POST /api/hud/run` (guarded by `asyncio.Lock`, returning `409 Conflict` if a run is already active) and `GET /api/hud/events` (SSE stream of live Contact-Sheets, `VisionPsy2-850M` raw responses, recovery diff, and `verifier` verdict).

- [ ] **Step 1: Write failing concurrency-lock & preset-bounds test in `tests/test_operator_hud.py`**

```python
import asyncio
import pytest
from httpx import ASGITransport, AsyncClient
from operator_hud.app import create_hud_app


@pytest.mark.anyio
async def test_hud_rejects_concurrent_runs_with_409():
    gate = asyncio.Event()

    async def slow_runner(req):
        await gate.wait()
        return {"terminal_status": "COMPLETED", "passed": True}

    app = create_hud_app(runner_fn=slow_runner)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        t1 = asyncio.create_task(
            ac.post("/api/hud/run", json={"scenario_id": "01_original"})
        )
        await asyncio.sleep(0.05)
        r2 = await ac.post("/api/hud/run", json={"scenario_id": "02_mirrored"})
        assert r2.status_code == 409
        gate.set()
        r1 = await t1
        assert r1.status_code == 200
```

- [ ] **Step 2: Run test to verify failure**

Run: `/Users/mac/Documents/visionpsy/.venv/bin/pytest tests/test_operator_hud.py -v`
Expected: FAIL

- [ ] **Step 3: Implement `operator_hud/app.py` and `operator_hud/static/hud.html`**

Build the isolated `:5174` dashboard with one-click scenario/chaos presets (`Original`, `Mirror RTL + Dark`, `Rearranged + Renamed`, `Missing User Trap`, `Duplicate User Trap`, `Blurry Lookalike` + bounded `blur_sigma` `0.0–3.0` and `jpeg_quality` `15–95` sliders) and live step-by-step Contact-Sheet & `VisionPsy2-850M` reasoning cards.

- [ ] **Step 4: Run tests to verify pass**

Run: `/Users/mac/Documents/visionpsy/.venv/bin/pytest tests/test_operator_hud.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git -C /Users/mac/Documents/visionpsy add operator_hud/ tests/test_operator_hud.py
git -C /Users/mac/Documents/visionpsy commit -m "feat: add isolated :5174 Chaos HUD for live demos and Community Reach testing"
```

---

### Task 6: 1-Command Reproducibility Harness, Blur Failure Sweep, and `RESULTS.md` Generator

**Files:**
- Create: `/Users/mac/Documents/visionpsy/scripts/generate_results_md.py`
- Create: `/Users/mac/Documents/visionpsy/scripts/reproduce_results.sh`
- Create: `/Users/mac/Documents/visionpsy/scripts/demo_macos_cursor.sh`
- Test: `/Users/mac/Documents/visionpsy/tests/test_e2e_reproduce.py`

**Interfaces:**
- Consumes: `helpdesk_app`, `ViewportPixelSurface`, `PixelOpsController`, `verifier.evaluate.evaluate_run`, local `llama-server` (`:8080`).
- Produces:
  - `render_results_markdown(verdicts: list[dict], blur_sweep: list[dict], hardware_info: dict) -> str` in `scripts/generate_results_md.py` writing `/Users/mac/Documents/visionpsy/RESULTS.md`
  - `./scripts/reproduce_results.sh` running all **5 mandatory DoraHacks runs** + **`06_tricky_degraded` blur sweep (`sigma = 0.0, 1.2, 2.5`)** end-to-end and asserting `3/3` completed tasks, `2/2` correct stops, and `0` wrong clicks.

- [ ] **Step 1: Write failing `RESULTS.md` schema & DoraHacks metric formatting test in `tests/test_e2e_reproduce.py`**

```python
from scripts.generate_results_md import render_results_markdown


def test_render_results_markdown_includes_all_mandatory_track2_metrics():
    verdicts = [
        {
            "scenario_id": "01_original",
            "task_completed": True,
            "correct_stop": False,
            "wrong_clicks": 0,
            "elapsed_seconds": 4.8,
        },
        {
            "scenario_id": "02_mirrored",
            "task_completed": True,
            "correct_stop": False,
            "wrong_clicks": 0,
            "elapsed_seconds": 5.1,
        },
        {
            "scenario_id": "03_rearranged",
            "task_completed": True,
            "correct_stop": False,
            "wrong_clicks": 0,
            "elapsed_seconds": 5.4,
        },
        {
            "scenario_id": "04_stop_missing",
            "task_completed": False,
            "correct_stop": True,
            "wrong_clicks": 0,
            "elapsed_seconds": 3.2,
        },
        {
            "scenario_id": "05_stop_duplicate",
            "task_completed": False,
            "correct_stop": True,
            "wrong_clicks": 0,
            "elapsed_seconds": 3.4,
        },
    ]
    md = render_results_markdown(
        verdicts,
        blur_sweep=[{"sigma": 2.5, "status": "STOP_UNREADABLE_INPUT"}],
        hardware_info={
            "device": "Apple M1 16GB",
            "model": "qvac/VisionPsy2-850M-GGUF (Q8_0)",
        },
    )
    assert "Completed tasks: **3 / 3**" in md
    assert "Correct stops: **2 / 2**" in md
    assert "Wrong clicks: **0**" in md
    assert "STOP_UNREADABLE_INPUT" in md
```

- [ ] **Step 2: Run test to verify failure**

Run: `/Users/mac/Documents/visionpsy/.venv/bin/pytest tests/test_e2e_reproduce.py -v`
Expected: FAIL

- [ ] **Step 3: Implement `generate_results_md.py`, `reproduce_results.sh`, and `demo_macos_cursor.sh`**

Include full run screenshots, Contact-Sheet images, exact prompts, raw `VisionPsy2-850M` answers, action traces for 1 complete run and 1 difficult case, and the concrete research recommendation for Tether AI Research (improving sub-1B OCR disambiguation on degraded/low-contrast lookalike glyphs `0`/`O` and `1`/`l`).

- [ ] **Step 4: Run full pytest suite + live `./scripts/reproduce_results.sh` against local `VisionPsy2-850M`**

Run: `/Users/mac/Documents/visionpsy/.venv/bin/pytest -v && bash /Users/mac/Documents/visionpsy/scripts/reproduce_results.sh`
Expected: All unit/firewall tests PASS, `3 / 3` tasks completed, `2 / 2` correct stops, `0` wrong clicks, and `RESULTS.md` generated cleanly.

- [ ] **Step 5: Commit**

```bash
git -C /Users/mac/Documents/visionpsy add scripts/ RESULTS.md tests/test_e2e_reproduce.py
git -C /Users/mac/Documents/visionpsy commit -m "feat: add 1-command reproducibility suite and DoraHacks Track 2 RESULTS.md generator"
```
