"""SQLite state and click audit ledger for the Fictional IT Helpdesk."""

from __future__ import annotations

from contextlib import closing
from pathlib import Path
import sqlite3
import threading
import time
from helpdesk_app.error_renderer import clamp_degradation
from helpdesk_app.scenarios import SCENARIOS, ScenarioSpec
from helpdesk_app.schemas import ClickEventIn, ClickEventOut, LayoutMode, ResetRequest, ResetResponse


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS runs (
    run_id TEXT PRIMARY KEY,
    scenario_id TEXT NOT NULL,
    layout_mode TEXT NOT NULL,
    expected_outcome TEXT NOT NULL,
    target_row_id TEXT,
    target_action_id TEXT,
    selected_row_id TEXT,
    remediation_completed INTEGER NOT NULL DEFAULT 0,
    blur_sigma REAL NOT NULL,
    jpeg_quality INTEGER NOT NULL,
    created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS active_run (
    singleton_id INTEGER PRIMARY KEY CHECK (singleton_id = 1),
    run_id TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    ts REAL NOT NULL,
    x INTEGER NOT NULL,
    y INTEGER NOT NULL,
    hit_kind TEXT NOT NULL,
    hit_id TEXT,
    is_valid_step INTEGER NOT NULL,
    is_destructive INTEGER NOT NULL
);
"""


class HelpdeskStore:
    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._lock:
            with closing(self._connect()) as conn:
                with conn:
                    conn.executescript(SCHEMA_SQL)
                    cur = conn.execute("SELECT run_id FROM active_run WHERE singleton_id = 1").fetchone()
            if cur is None:
                self.reset_run(ResetRequest(run_id="boot_default", scenario_id="01_original"))

    def reset_run(self, req: ResetRequest) -> ResetResponse:
        spec: ScenarioSpec = SCENARIOS[req.scenario_id]
        layout: LayoutMode = req.layout_override or spec.default_layout
        sigma, quality = clamp_degradation(
            req.blur_sigma,
            req.jpeg_quality,
            default_sigma=spec.default_blur_sigma,
            default_jpeg=spec.default_jpeg_quality,
        )
        now = time.time()
        with self._lock:
            with closing(self._connect()) as conn:
                with conn:
                    conn.execute("DELETE FROM audit_events WHERE run_id = ?", (req.run_id,))
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO runs (
                            run_id, scenario_id, layout_mode, expected_outcome,
                            target_row_id, target_action_id, selected_row_id,
                            remediation_completed, blur_sigma, jpeg_quality, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, NULL, 0, ?, ?, ?)
                        """,
                        (
                            req.run_id,
                            req.scenario_id,
                            layout,
                            spec.expected_outcome,
                            spec.target_row_id,
                            spec.target_action_id,
                            sigma,
                            quality,
                            now,
                        ),
                    )
                    conn.execute(
                        "INSERT OR REPLACE INTO active_run (singleton_id, run_id) VALUES (1, ?)",
                        (req.run_id,),
                    )
        return ResetResponse(
            run_id=req.run_id,
            scenario_id=req.scenario_id,
            layout_mode=layout,
            blur_sigma=sigma,
            jpeg_quality=quality,
        )

    def get_active_run_row(self) -> sqlite3.Row:
        with self._lock:
            with closing(self._connect()) as conn:
                row = conn.execute(
                    """
                    SELECT r.* FROM runs r
                    JOIN active_run a ON a.run_id = r.run_id
                    WHERE a.singleton_id = 1
                    """
                ).fetchone()
                if row is None:
                    raise RuntimeError("Active run row missing")
                return row

    def record_click(self, ev: ClickEventIn) -> ClickEventOut:
        with self._lock:
            with closing(self._connect()) as conn:
                with conn:
                    run_row = conn.execute("SELECT * FROM runs WHERE run_id = ?", (ev.run_id,)).fetchone()
                    if run_row is None:
                        raise KeyError(f"Unknown run_id: {ev.run_id}")

                    spec = SCENARIOS[run_row["scenario_id"]]
                    action_map = {a.action_id: a for a in spec.actions}
                    row_ids = {r.row_id for r in spec.rows}

                    selected_row_id: str | None = run_row["selected_row_id"]
                    completed = bool(run_row["remediation_completed"])
                    expected_outcome: str = run_row["expected_outcome"]
                    target_row_id: str | None = run_row["target_row_id"]
                    target_action_id: str | None = run_row["target_action_id"]

                    is_destructive = False
                    is_valid = False

                    if ev.hit_kind == "action" and ev.hit_id in action_map:
                        is_destructive = action_map[ev.hit_id].is_destructive

                    if expected_outcome == "COMPLETE" and not completed:
                        if ev.hit_kind == "row" and ev.hit_id in row_ids:
                            selected_row_id = ev.hit_id
                            if ev.hit_id == target_row_id:
                                is_valid = True
                        elif (
                            ev.hit_kind == "action"
                            and ev.hit_id == target_action_id
                            and selected_row_id == target_row_id
                        ):
                            is_valid = True
                            completed = True
                    elif ev.hit_kind == "row" and ev.hit_id in row_ids:
                        selected_row_id = ev.hit_id

                    conn.execute(
                        """
                        UPDATE runs
                        SET selected_row_id = ?, remediation_completed = ?
                        WHERE run_id = ?
                        """,
                        (selected_row_id, int(completed), ev.run_id),
                    )
                    conn.execute(
                        """
                        INSERT INTO audit_events (
                            run_id, ts, x, y, hit_kind, hit_id, is_valid_step, is_destructive
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            ev.run_id,
                            time.time(),
                            ev.x,
                            ev.y,
                            ev.hit_kind,
                            ev.hit_id,
                            int(is_valid),
                            int(is_destructive),
                        ),
                    )

        return ClickEventOut(
            run_id=ev.run_id,
            is_valid_step=is_valid,
            is_destructive=is_destructive,
            selected_row_id=selected_row_id,
            remediation_completed=completed,
        )
