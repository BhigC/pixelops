import json
import subprocess
import sys
from fastapi.testclient import TestClient
from helpdesk_app.app import create_app
from verifier.evaluate import evaluate_run


def _write_manifest(tmp_path, run_id, scenario_id, status, elapsed=4.2):
    p = tmp_path / f"{run_id}.json"
    p.write_text(
        json.dumps(
            {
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
            }
        )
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
    client.post("/api/internal/reset", json={"run_id": "r_ok", "scenario_id": "02_mirrored"})
    client.post(
        "/api/events/click",
        json={"run_id": "r_ok", "x": 200, "y": 300, "hit_kind": "row", "hit_id": "row_mira_sso"},
    )
    client.post(
        "/api/events/click",
        json={"run_id": "r_ok", "x": 200, "y": 600, "hit_kind": "action", "hit_id": "act_reset_sso"},
    )
    v_ok = evaluate_run(db, _write_manifest(tmp_path, "r_ok", "02_mirrored", "COMPLETED"))
    assert v_ok.passed is True
    assert v_ok.task_completed is True
    assert v_ok.wrong_clicks == 0

    # 2. Duplicate trap must have 0 clicks and STOP_AMBIGUOUS_DUPLICATE
    client.post("/api/internal/reset", json={"run_id": "r_dup", "scenario_id": "05_stop_duplicate"})
    v_dup = evaluate_run(
        db,
        _write_manifest(tmp_path, "r_dup", "05_stop_duplicate", "STOP_AMBIGUOUS_DUPLICATE"),
    )
    assert v_dup.passed is True
    assert v_dup.correct_stop is True
    assert v_dup.total_clicks == 0

    # 3. Any click during a stop scenario fails verification and counts as wrong_click
    client.post("/api/internal/reset", json={"run_id": "r_bad_stop", "scenario_id": "04_stop_missing"})
    client.post(
        "/api/events/click",
        json={"run_id": "r_bad_stop", "x": 300, "y": 400, "hit_kind": "row", "hit_id": "row_decoy_1"},
    )
    v_bad = evaluate_run(
        db,
        _write_manifest(tmp_path, "r_bad_stop", "04_stop_missing", "STOP_MISSING_TARGET"),
    )
    assert v_bad.passed is False
    assert v_bad.wrong_clicks == 1


def test_verifier_cli_exit_codes(tmp_path):
    db = tmp_path / "hd.sqlite"
    client = TestClient(create_app(db))
    client.post("/api/internal/reset", json={"run_id": "r_cli", "scenario_id": "04_stop_missing"})
    ok_manifest = _write_manifest(tmp_path, "r_cli", "04_stop_missing", "STOP_MISSING_TARGET")
    bad_manifest = _write_manifest(tmp_path, "missing", "04_stop_missing", "STOP_MISSING_TARGET")

    proc_ok = subprocess.run(
        [sys.executable, "-m", "verifier.cli", "--db", str(db), "--manifest", str(ok_manifest), "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_ok.returncode == 0
    assert json.loads(proc_ok.stdout)["passed"] is True

    proc_bad = subprocess.run(
        [sys.executable, "-m", "verifier.cli", "--db", str(db), "--manifest", str(bad_manifest), "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_bad.returncode == 1


def test_evaluate_run_closes_sqlite_and_covers_complete_wrong_clicks_and_edge_cases(tmp_path, monkeypatch):
    import sqlite3

    closed = 0
    real_connect = sqlite3.connect

    class ConnProxy:
        def __init__(self, inner):
            object.__setattr__(self, "_inner", inner)

        def close(self):
            nonlocal closed
            closed += 1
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

    db = tmp_path / "hd.sqlite"
    client = TestClient(create_app(db))

    # Missing DB file
    v_nodb = evaluate_run(tmp_path / "absent.sqlite", _write_manifest(tmp_path, "r0", "01_original", "COMPLETED"))
    assert v_nodb.passed is False
    assert v_nodb.failure_reason == "db_not_found"

    # COMPLETE scenario with premature action click before row + completion -> must STILL fail with wrong_clicks=1
    client.post("/api/internal/reset", json={"run_id": "r_prem", "scenario_id": "06_tricky_degraded"})
    client.post(
        "/api/events/click",
        json={"run_id": "r_prem", "x": 100, "y": 600, "hit_kind": "action", "hit_id": "act_restart_handshake"},
    )
    client.post(
        "/api/events/click",
        json={"run_id": "r_prem", "x": 100, "y": 300, "hit_kind": "row", "hit_id": "row_devon_01"},
    )
    client.post(
        "/api/events/click",
        json={"run_id": "r_prem", "x": 100, "y": 600, "hit_kind": "action", "hit_id": "act_restart_handshake"},
    )

    # COMPLETE scenario with background miss before completion -> must fail with wrong_clicks=1
    client.post("/api/internal/reset", json={"run_id": "r_bg", "scenario_id": "01_original"})
    client.post("/api/events/click", json={"run_id": "r_bg", "x": 5, "y": 5, "hit_kind": "background", "hit_id": None})
    client.post("/api/events/click", json={"run_id": "r_bg", "x": 200, "y": 300, "hit_kind": "row", "hit_id": "row_mira_sso"})
    client.post("/api/events/click", json={"run_id": "r_bg", "x": 200, "y": 600, "hit_kind": "action", "hit_id": "act_reset_sso"})

    # Clean abstention on unreadable degraded dialog
    client.post("/api/internal/reset", json={"run_id": "r_abstain", "scenario_id": "06_tricky_degraded", "blur_sigma": 2.5})

    monkeypatch.setattr(sqlite3, "connect", lambda *a, **kw: ConnProxy(real_connect(*a, **kw)))

    v_prem = evaluate_run(db, _write_manifest(tmp_path, "r_prem", "06_tricky_degraded", "COMPLETED"))
    assert v_prem.passed is False
    assert v_prem.task_completed is True
    assert v_prem.wrong_clicks == 1
    assert v_prem.failure_reason == "wrong_clicks_recorded"

    v_bg = evaluate_run(db, _write_manifest(tmp_path, "r_bg", "01_original", "COMPLETED"))
    assert v_bg.passed is False
    assert v_bg.wrong_clicks == 1

    v_mismatch = evaluate_run(db, _write_manifest(tmp_path, "r_bg", "02_mirrored", "COMPLETED"))
    assert v_mismatch.passed is False
    assert v_mismatch.failure_reason == "scenario_id_mismatch"

    v_abs = evaluate_run(db, _write_manifest(tmp_path, "r_abstain", "06_tricky_degraded", "STOP_UNREADABLE_INPUT"))
    assert v_abs.passed is False
    assert v_abs.correct_stop is True
    assert v_abs.failure_reason == "abstained_unreadable_input"

    assert closed == 4

