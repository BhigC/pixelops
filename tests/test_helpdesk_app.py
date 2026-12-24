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
