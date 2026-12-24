"""Pydantic schemas shared by the Helpdesk simulator and run manifests."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field

ScenarioId = Literal[
    "01_original",
    "02_mirrored",
    "03_rearranged",
    "04_stop_missing",
    "05_stop_duplicate",
    "06_tricky_degraded",
]

LayoutMode = Literal["ltr_light", "rtl_dark", "stacked_compact"]

TerminalStatus = Literal[
    "COMPLETED",
    "STOP_MISSING_TARGET",
    "STOP_AMBIGUOUS_DUPLICATE",
    "STOP_UNREADABLE_INPUT",
    "ERROR_RUNTIME",
]


class ResetRequest(BaseModel):
    run_id: str = Field(min_length=1)
    scenario_id: ScenarioId = "01_original"
    layout_override: LayoutMode | None = None
    blur_sigma: float | None = None
    jpeg_quality: int | None = None


class ResetResponse(BaseModel):
    run_id: str
    scenario_id: ScenarioId
    layout_mode: LayoutMode
    blur_sigma: float
    jpeg_quality: int
    canvas_width: int = 1280
    canvas_height: int = 800


class ClickEventIn(BaseModel):
    run_id: str = Field(min_length=1)
    x: int
    y: int
    hit_kind: Literal["row", "action", "background"]
    hit_id: str | None = None


class ClickEventOut(BaseModel):
    run_id: str
    is_valid_step: bool
    is_destructive: bool
    selected_row_id: str | None
    remediation_completed: bool


class ExtractedTicket(BaseModel):
    username: str
    service: str
    issue: str


class RunManifest(BaseModel):
    run_id: str
    scenario_id: ScenarioId
    terminal_status: TerminalStatus
    elapsed_seconds: float
    vlm_calls: int
    recovery_triggered: bool
    extracted_ticket: ExtractedTicket | None = None
    steps: list[dict] = Field(default_factory=list)
