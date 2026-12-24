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
