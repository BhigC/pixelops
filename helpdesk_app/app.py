"""FastAPI server for the Fictional IT Helpdesk simulator (:5173)."""

from __future__ import annotations

import os
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from helpdesk_app.db import HelpdeskStore
from helpdesk_app.error_renderer import render_error_popup_png
from helpdesk_app.scenarios import SCENARIOS
from helpdesk_app.schemas import ClickEventIn, ClickEventOut, ResetRequest, ResetResponse

STATIC_DIR = Path(__file__).resolve().parent / "static"


def create_app(db_path: Path | None = None) -> FastAPI:
    resolved_db = Path(
        db_path
        or os.environ.get(
            "HELPDESK_DB_PATH",
            str(Path(__file__).resolve().parents[1] / "data" / "helpdesk.sqlite"),
        )
    )
    store = HelpdeskStore(resolved_db)
    app = FastAPI(title="AcmeGrid Internal IT Helpdesk", docs_url=None, redoc_url=None)
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/api/state")
    def get_state() -> dict:
        row = store.get_active_run_row()
        spec = SCENARIOS[row["scenario_id"]]
        columns = ["username", "service", "status"]
        if row["layout_mode"] == "rtl_dark":
            columns = ["status", "service", "username"]
        return {
            "run_id": row["run_id"],
            "scenario_id": row["scenario_id"],
            "layout_mode": row["layout_mode"],
            "title": spec.title,
            "ticket_id": spec.ticket_id,
            "ticket_summary": spec.ticket_summary,
            "columns": columns,
            "selected_row_id": row["selected_row_id"],
            "remediation_completed": bool(row["remediation_completed"]),
            "rows": [
                {
                    "row_id": r.row_id,
                    "username": r.username,
                    "service": r.service,
                    "status": "Remediated"
                    if (bool(row["remediation_completed"]) and r.row_id == row["target_row_id"])
                    else r.status,
                }
                for r in spec.rows
            ],
            "actions": [
                {
                    "action_id": a.action_id,
                    "label": a.label,
                    "style_variant": a.style_variant,
                }
                for a in spec.actions
            ],
        }

    @app.get("/api/ticket/error.png")
    def get_ticket_error_png() -> Response:
        row = store.get_active_run_row()
        spec = SCENARIOS[row["scenario_id"]]
        png = render_error_popup_png(
            username=spec.popup_username,
            service=spec.popup_service,
            error_code=spec.popup_error_code,
            message=spec.popup_message,
            dark_dialog=spec.popup_dark,
            low_contrast=spec.popup_low_contrast,
            blur_sigma=row["blur_sigma"],
            jpeg_quality=row["jpeg_quality"],
        )
        return Response(content=png, media_type="image/png", headers={"Cache-Control": "no-store"})

    @app.post("/api/events/click", response_model=ClickEventOut)
    def post_click(ev: ClickEventIn) -> ClickEventOut:
        try:
            return store.record_click(ev)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/internal/reset", response_model=ResetResponse)
    def post_reset(req: ResetRequest) -> ResetResponse:
        return store.reset_run(req)

    return app


app = create_app()
