from io import BytesIO
from PIL import Image
from helpdesk_app.error_renderer import clamp_degradation, render_error_popup_png
from helpdesk_app.schemas import ResetRequest, RunManifest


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


def test_schemas_validate_reset_and_manifest_contracts():
    req = ResetRequest(run_id="r1", scenario_id="01_original")
    assert req.scenario_id == "01_original"
    manifest = RunManifest(
        run_id="r1",
        scenario_id="01_original",
        terminal_status="COMPLETED",
        elapsed_seconds=4.1,
        vlm_calls=3,
        recovery_triggered=False,
        extracted_ticket={
            "username": "mira.chen",
            "service": "sso-gateway",
            "issue": "ERR_SSO_LOCKED_423",
        },
        steps=[],
    )
    assert manifest.terminal_status == "COMPLETED"


def test_font_loader_falls_back_to_requested_pixel_size_when_paths_missing():
    from helpdesk_app.error_renderer import _load_mono_font
    from scripts.smoke_test_m1 import _load_font

    f1 = _load_mono_font(24, search_paths=())
    f2 = _load_font(24, search_paths=())
    bbox1 = f1.getbbox("Auth-01")
    bbox2 = f2.getbbox("Auth-01")
    assert (bbox1[3] - bbox1[1]) >= 16
    assert (bbox2[3] - bbox2[1]) >= 16

