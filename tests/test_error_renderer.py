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
