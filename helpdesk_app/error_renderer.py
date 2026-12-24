"""Pillow PNG generator for synthetic employee IT error dialogs."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont


def clamp_degradation(
    blur_sigma: float | None,
    jpeg_quality: int | None,
    default_sigma: float = 0.0,
    default_jpeg: int = 95,
) -> tuple[float, int]:
    """Clamp blur radius to [0.0, 4.0] and JPEG quality to [10, 100]."""
    sigma = default_sigma if blur_sigma is None else float(blur_sigma)
    quality = default_jpeg if jpeg_quality is None else int(jpeg_quality)
    sigma = max(0.0, min(4.0, sigma))
    quality = max(10, min(100, quality))
    return (round(sigma, 3), quality)


DEFAULT_MONO_FONTS = (
    "/System/Library/Fonts/Menlo.ttc",
    "/System/Library/Fonts/SFNSMono.ttf",
    "/Library/Fonts/Courier New.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
)


def _load_mono_font(
    size: int,
    search_paths: tuple[str, ...] | None = None,
) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    paths = DEFAULT_MONO_FONTS if search_paths is None else search_paths
    for path in paths:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default(size=size)


def render_error_popup_png(
    username: str,
    service: str,
    error_code: str,
    message: str,
    dark_dialog: bool = True,
    low_contrast: bool = False,
    blur_sigma: float | None = 0.0,
    jpeg_quality: int | None = 95,
) -> bytes:
    """Render a 460x240 error popup PNG with controlled blur and JPEG artifacts."""
    sigma, quality = clamp_degradation(blur_sigma, jpeg_quality)
    width, height = 460, 240

    if dark_dialog:
        bg = (26, 30, 40)
        header_bg = (128, 36, 44) if not low_contrast else (58, 44, 50)
        fg_primary = (238, 242, 252) if not low_contrast else (112, 118, 134)
        fg_code = (255, 198, 112) if not low_contrast else (126, 114, 96)
        fg_muted = (182, 192, 210) if not low_contrast else (96, 102, 116)
        border = (186, 200, 224)
    else:
        bg = (246, 248, 252)
        header_bg = (176, 42, 52)
        fg_primary = (22, 28, 40)
        fg_code = (164, 52, 20)
        fg_muted = (72, 82, 100)
        border = (52, 64, 86)

    img = Image.new("RGB", (width, height), bg)
    draw = ImageDraw.Draw(img)
    draw.rectangle([3, 3, width - 4, 38], fill=header_bg)

    title_font = _load_mono_font(14)
    field_font = _load_mono_font(16)
    msg_font = _load_mono_font(13)

    draw.text((14, 11), "AcmeGrid Endpoint Alert", fill=(245, 247, 252), font=title_font)
    draw.text((18, 58), f"User:    {username}", fill=fg_primary, font=field_font)
    draw.text((18, 94), f"Service: {service}", fill=fg_primary, font=field_font)
    draw.text((18, 130), f"Code:    {error_code}", fill=fg_code, font=field_font)
    draw.text((18, 178), message[:48], fill=fg_muted, font=msg_font)

    if quality < 95:
        jpeg_buf = BytesIO()
        img.save(jpeg_buf, format="JPEG", quality=quality)
        jpeg_buf.seek(0)
        img = Image.open(jpeg_buf).convert("RGB")

    if sigma > 0.0:
        img = img.filter(ImageFilter.GaussianBlur(radius=sigma))

    # Preserve outer dialog border frame so card contour contrast stays >= 1.5px across themes.
    framed = ImageDraw.Draw(img)
    framed.rectangle([1, 1, width - 2, height - 2], outline=border, width=2)

    out = BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()
