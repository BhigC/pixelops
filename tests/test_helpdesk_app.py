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
    body = res.json()
    assert body["blur_sigma"] == 0.0
    assert body["jpeg_quality"] == 10
    png = client.get("/api/ticket/error.png")
    assert png.status_code == 200
    assert png.headers["content-type"] == "image/png"


def test_action_click_without_prior_target_row_counts_as_wrong_click(tmp_path):
    client = TestClient(create_app(tmp_path / "hd.sqlite"))
    client.post("/api/internal/reset", json={"run_id": "r_premature", "scenario_id": "01_original"})
    ev = client.post(
        "/api/events/click",
        json={"run_id": "r_premature", "x": 920, "y": 680, "hit_kind": "action", "hit_id": "act_reset_sso"},
    )
    assert ev.status_code == 200
    assert ev.json()["is_valid_step"] is False
    assert ev.json()["remediation_completed"] is False


def test_background_click_increments_wrong_clicks_and_valid_sequence_completes(tmp_path):
    client = TestClient(create_app(tmp_path / "hd.sqlite"))
    client.post("/api/internal/reset", json={"run_id": "r_seq", "scenario_id": "03_rearranged"})
    bg = client.post(
        "/api/events/click",
        json={"run_id": "r_seq", "x": 15, "y": 15, "hit_kind": "background", "hit_id": None},
    )
    assert bg.json()["is_valid_step"] is False
    r1 = client.post(
        "/api/events/click",
        json={"run_id": "r_seq", "x": 400, "y": 520, "hit_kind": "row", "hit_id": "row_mira_sso"},
    )
    r2 = client.post(
        "/api/events/click",
        json={"run_id": "r_seq", "x": 210, "y": 90, "hit_kind": "action", "hit_id": "act_reset_sso"},
    )
    assert r1.json()["is_valid_step"] is True
    assert r2.json()["is_valid_step"] is True
    assert r2.json()["remediation_completed"] is True


def test_all_six_scenarios_and_zero_chaos_controls_in_html(tmp_path):
    client = TestClient(create_app(tmp_path / "hd.sqlite"))
    for sc in (
        "01_original",
        "02_mirrored",
        "03_rearranged",
        "04_stop_missing",
        "05_stop_duplicate",
        "06_tricky_degraded",
    ):
        res = client.post("/api/internal/reset", json={"run_id": f"run_{sc}", "scenario_id": sc})
        assert res.status_code == 200
        st = client.get("/api/state")
        assert st.status_code == 200
        assert st.json()["scenario_id"] == sc

    html = client.get("/").text
    assert "1280" in html or "helpdesk-canvas" in html
    assert "Try Breaking PixelOps" not in html
    assert "/api/internal/reset" not in html


def test_stacked_compact_grid_row_fits_error_popup_without_overflow():
    from pathlib import Path
    import re

    css = (Path(__file__).resolve().parents[1] / "helpdesk_app" / "static" / "styles.css").read_text()
    m = re.search(
        r"#helpdesk-canvas\.layout-stacked_compact\s+\.workspace\s*\{[^}]*grid-template-rows:\s*(\d+)px\s+1fr",
        css,
    )
    assert m is not None
    assert int(m.group(1)) >= 345


def test_index_html_guards_error_png_reload_by_run_id(tmp_path):
    client = TestClient(create_app(tmp_path / "hd.sqlite"))
    html = client.get("/").text
    assert 'src="/api/ticket/error.png"' not in html
    assert "lastRunId" in html


def test_sqlite_connections_close_cleanly_under_concurrent_clicks(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    import sqlite3
    from helpdesk_app.db import HelpdeskStore
    from helpdesk_app.schemas import ClickEventIn, ResetRequest

    closed_count = 0
    real_connect = sqlite3.connect

    class ConnProxy:
        def __init__(self, inner):
            object.__setattr__(self, "_inner", inner)

        def close(self):
            nonlocal closed_count
            closed_count += 1
            return self._inner.close()

        def __getattr__(self, name):
            return getattr(self._inner, name)

        def __setattr__(self, name, value):
            setattr(self._inner, name, value)

        def __enter__(self):
            self._inner.__enter__()
            return self

        def __exit__(self, exc_type, exc, tb):
            return self._inner.__exit__(exc_type, exc, tb)

    monkeypatch.setattr(sqlite3, "connect", lambda *a, **kw: ConnProxy(real_connect(*a, **kw)))
    store = HelpdeskStore(tmp_path / "conc.sqlite")
    assert hasattr(store, "_lock")
    store.reset_run(ResetRequest(run_id="r_conc", scenario_id="01_original"))
    before = closed_count

    with ThreadPoolExecutor(max_workers=6) as pool:
        list(
            pool.map(
                lambda i: store.record_click(
                    ClickEventIn(run_id="r_conc", x=10 + i, y=10, hit_kind="background", hit_id=None)
                ),
                range(12),
            )
        )
    assert closed_count >= before + 12

