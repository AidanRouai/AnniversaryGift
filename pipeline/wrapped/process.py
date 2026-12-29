"""Make the web images: oriented, resized, sRGB, WebP, with no metadata at all."""
from __future__ import annotations

import io
import struct
from pathlib import Path

import pillow_heif
from PIL import Image, ImageCms, ImageOps

pillow_heif.register_heif_opener()
PIXEL_CHUNKS = {b"VP8 ", b"VP8L", b"VP8X", b"ALPH"}


def _to_srgb(im: Image.Image, icc: bytes | None) -> Image.Image:
    """iPhones shoot Display P3. Convert the pixels, because the profile is about to be removed."""
    if icc:
        try:
            return ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(icc)),
                                             ImageCms.createProfile("sRGB"), outputMode="RGB")
        except ImageCms.PyCMSError:
            pass
    return im


def convert(source: Path, dest: Path, small: Path, max_edge: int, quality: int) -> tuple[int, int]:
    with Image.open(source) as original:
        icc = original.info.get("icc_profile")
        im = _to_srgb(ImageOps.exif_transpose(original).convert("RGB"), icc)
    im.thumbnail((max_edge, max_edge), Image.Resampling.LANCZOS)
    # Rebuild from raw pixels so nothing attached to the source can follow along.
    clean = Image.frombytes("RGB", im.size, im.tobytes())
    dest.parent.mkdir(parents=True, exist_ok=True)
    clean.save(dest, "WEBP", quality=quality, method=5)
    tiny = clean.copy()
    tiny.thumbnail((960, 960), Image.Resampling.LANCZOS)
    tiny.save(small, "WEBP", quality=quality - 4, method=5)
    for f in (dest, small):
        if problems := metadata_in(f):
            raise RuntimeError(f"{f.name} still has metadata: {problems}")
    return clean.size


def metadata_in(path: Path) -> list[str]:
    """Walk the raw WebP container: any chunk that isn't pixels is a problem."""
    data = path.read_bytes()
    if data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        return ["not a WebP file"]
    found, i = [], 12
    while i + 8 <= len(data):
        name, size = data[i:i + 4], struct.unpack("<I", data[i + 4:i + 8])[0]
        if name not in PIXEL_CHUNKS:
            found.append(name.decode("latin1").strip())
        i += 8 + size + size % 2
    if struct.unpack("<I", data[4:8])[0] + 8 != len(data):
        found.append("trailing data")
    with Image.open(path) as im:
        if len(im.getexif()) or im.getexif().get_ifd(0x8825):
            found.append("EXIF")
    return found
