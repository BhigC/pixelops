"""Apple M1 Metal smoke test for local qvac/VisionPsy2-850M on llama-server."""

from __future__ import annotations

import argparse
import base64
from io import BytesIO
import json
from pathlib import Path
import platform
import subprocess
import time
import httpx
from PIL import Image, ImageDraw, ImageFilter, ImageFont


def build_visionpsy_payload(
    image_png: bytes,
    prompt: str,
    max_tokens: int = 256,
) -> dict:
    """Build an OpenAI-compatible multimodal chat payload with image before text."""
    encoded = base64.b64encode(image_png).decode("ascii")
    return {
        "model": "VisionPsy2-850M",
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/png;base64,{encoded}"},
                    },
                    {"type": "text", "text": prompt},
                ],
            }
        ],
        "temperature": 0.0,
        "max_tokens": max_tokens,
        "chat_template_kwargs": {"enable_thinking": False},
    }


DEFAULT_SMOKE_FONTS = (
    "/System/Library/Fonts/Menlo.ttc",
    "/System/Library/Fonts/SFNSMono.ttf",
    "/Library/Fonts/Arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
)


def _load_font(
    size: int,
    search_paths: tuple[str, ...] | None = None,
) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    paths = DEFAULT_SMOKE_FONTS if search_paths is None else search_paths
    for candidate in paths:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default(size=size)


def make_smoke_popup_png(blur_sigma: float = 0.0) -> bytes:
    """Render a deterministic 512x256 synthetic IT error popup PNG."""
    img = Image.new("RGB", (512, 256), (24, 28, 38))
    draw = ImageDraw.Draw(img)
    draw.rectangle([2, 2, 509, 253], outline=(180, 195, 220), width=2)
    draw.rectangle([4, 4, 507, 42], fill=(155, 38, 46))

    title_font = _load_font(16)
    body_font = _load_font(18)
    draw.text((16, 12), "AcmeGrid SSO Agent - Authentication Error", fill=(255, 255, 255), font=title_font)
    draw.text((22, 66), "User: mira.chen", fill=(240, 244, 255), font=body_font)
    draw.text((22, 104), "Service: sso-gateway", fill=(240, 244, 255), font=body_font)
    draw.text((22, 142), "Code: ERR_SSO_LOCKED_423", fill=(255, 196, 112), font=body_font)
    draw.text((22, 188), "Session token locked after 3 MFA retries.", fill=(190, 200, 218), font=title_font)

    if blur_sigma > 0.0:
        img = img.filter(ImageFilter.GaussianBlur(radius=blur_sigma))
        draw = ImageDraw.Draw(img)
        draw.rectangle([2, 2, 509, 253], outline=(180, 195, 220), width=2)

    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def run_smoke_test(
    base_url: str = "http://127.0.0.1:8080/v1",
    out_path: Path | None = None,
) -> dict:
    """Query local VisionPsy2-850M server on clean and blurred error popups."""
    prompt = (
        "Read this IT error dialog and return JSON only with keys "
        '"username", "service", and "error_code".'
    )
    cases = [
        ("clean_0.0", 0.0),
        ("blurred_1.2", 1.2),
    ]
    results: list[dict] = []
    with httpx.Client(timeout=60.0) as client:
        for label, sigma in cases:
            png = make_smoke_popup_png(blur_sigma=sigma)
            payload = build_visionpsy_payload(png, prompt, max_tokens=160)
            t0 = time.perf_counter()
            resp = client.post(f"{base_url.rstrip('/')}/chat/completions", json=payload)
            elapsed = round(time.perf_counter() - t0, 3)
            resp.raise_for_status()
            body = resp.json()
            msg = body["choices"][0]["message"]
            content = (msg.get("content") or "").strip()
            if not content:
                raise AssertionError(
                    f"Empty content for {label}; reasoning_content={msg.get('reasoning_content')!r}"
                )
            exact_match = (
                "mira.chen" in content
                and "sso-gateway" in content
                and "ERR_SSO_LOCKED_423" in content
            )
            results.append(
                {
                    "case": label,
                    "blur_sigma": sigma,
                    "elapsed_seconds": elapsed,
                    "exact_fields_extracted": exact_match,
                    "raw_content": content,
                    "usage": body.get("usage", {}),
                }
            )

    if not results[0]["exact_fields_extracted"]:
        raise AssertionError(f"Clean OCR missed expected fields: {results[0]['raw_content']}")

    summary = {
        "platform": platform.platform(),
        "machine": platform.machine(),
        "base_url": base_url,
        "cases": results,
    }
    target = out_path or (Path(__file__).resolve().parents[1] / "results" / "m1_smoke_test.json")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(summary, indent=2) + "\n")
    return summary


def _wait_for_server(base_url: str, timeout_s: float = 45.0) -> None:
    health_url = base_url.rsplit("/v1", 1)[0] + "/health"
    deadline = time.perf_counter() + timeout_s
    with httpx.Client(timeout=2.0) as client:
        while time.perf_counter() < deadline:
            try:
                r = client.get(health_url)
                if r.status_code == 200:
                    return
            except httpx.HTTPError:
                pass
            time.sleep(0.4)
    raise TimeoutError(f"llama-server did not become healthy at {health_url} within {timeout_s}s")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run VisionPsy2-850M M1 smoke test.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8080/v1")
    parser.add_argument("--spawn-server", action="store_true", help="Start and stop start_visionpsy_server.sh automatically.")
    args = parser.parse_args()

    server_proc: subprocess.Popen | None = None
    root_dir = Path(__file__).resolve().parents[1]
    try:
        if args.spawn_server:
            server_proc = subprocess.Popen(
                ["bash", str(root_dir / "scripts" / "start_visionpsy_server.sh")],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
            _wait_for_server(args.base_url)
        report = run_smoke_test(base_url=args.base_url)
        print(json.dumps(report, indent=2))
    finally:
        if server_proc is not None:
            server_proc.terminate()
            try:
                server_proc.wait(timeout=8.0)
            except subprocess.TimeoutExpired:
                server_proc.kill()
