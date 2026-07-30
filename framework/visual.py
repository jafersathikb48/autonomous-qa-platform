from pathlib import Path

from PIL import Image, ImageChops


def diff_ratio(a: Path, b: Path, pixel_tolerance: int = 16) -> float:
    """Share of pixels whose brightness differs by more than the tolerance."""
    first, second = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    if first.size != second.size:
        return 1.0
    histogram = ImageChops.difference(first, second).convert("L").histogram()
    return sum(histogram[pixel_tolerance + 1:]) / (first.width * first.height)
