"""Photograph bytes for an authorised reasoning request.

The file on disk is not the payload. Orientation is applied, an optional
normalised region is cropped, and the result is a new JPEG with no EXIF.
"""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

_MAX_EDGE = 1280


def prepared_image_jpeg(path: Path, region: dict | None = None) -> bytes:
    """Return a metadata-free JPEG. ``region`` is x, y, w, h in 0..1."""
    from PIL import Image, ImageOps

    with Image.open(path) as raw:
        image = ImageOps.exif_transpose(raw).convert("RGB")
    if region:
        image = _crop(image, region)
    if max(image.size) > _MAX_EDGE:
        image.thumbnail((_MAX_EDGE, _MAX_EDGE), Image.Resampling.LANCZOS)
    out = BytesIO()
    image.save(out, format="JPEG", quality=85)
    return out.getvalue()


def _crop(image, region: dict):
    width, height = image.size
    try:
        x = float(region.get("x", 0))
        y = float(region.get("y", 0))
        w = float(region.get("w", 0))
        h = float(region.get("h", 0))
    except (TypeError, ValueError) as exc:
        raise ValueError("region is not a rectangle") from exc
    if max(x, y, w, h) <= 1.0:
        x, y, w, h = x * width, y * height, w * width, h * height
    left = max(0, min(width - 1, int(x)))
    top = max(0, min(height - 1, int(y)))
    right = max(left + 1, min(width, int(x + w)))
    bottom = max(top + 1, min(height, int(y + h)))
    if right <= left or bottom <= top:
        raise ValueError("region is empty")
    return image.crop((left, top, right, bottom))
