"""Geometry for unscaled, unrotated Sprite images decoded by UnityPy 1.25."""
from __future__ import annotations

import math


class UnsupportedGeometry(ValueError):
    """No reliable mapping between the decoded image and local coordinates."""


def decoded_pivot(original_size, pivot, decoded_size, *, crop_offset=None):
    """Return top-left pixel coordinates. Offset is from original bottom-left.

    Omit crop_offset only when the decoder returns the entire original canvas.
    A caller with a resampled bitmap must restore the original scale first.
    """
    w, h = original_size
    x, y = pivot
    width, height = decoded_size
    if crop_offset is None:
        if (width, height) != (w, h):
            raise UnsupportedGeometry("cropped bitmap needs a measured offset")
        crop_offset = (0, 0)
    ox, oy = crop_offset
    if not all(map(math.isfinite, (w, h, width, height, ox, oy, x, y))):
        raise UnsupportedGeometry("non-finite sprite dimensions or pivot")
    if min(w, h, width, height) <= 0 or min(ox, oy, w-ox-width, h-oy-height) < -0.001:
        raise UnsupportedGeometry("decoded bounds outside original rectangle")
    return x * w - ox, height - (y * h - oy)


def _check_layout(sprite):
    rd = sprite.m_RD
    if sprite.m_SpriteAtlas or (sprite.m_AtlasTags and any(
        obj.type.name == "SpriteAtlas" for obj in sprite.assets_file.objects.values()
    )):
        raise UnsupportedGeometry("SpriteAtlas render-data substitution")
    if rd.settingsRaw not in (0, 64) or rd.downscaleMultiplier != 1:
        raise UnsupportedGeometry("packed, rotated, scaled or unknown sprite layout")
    if not math.isfinite(sprite.m_PixelsToUnits) or sprite.m_PixelsToUnits <= 0:
        raise UnsupportedGeometry("invalid pixels per unit")


def sprite_pivot(sprite, decoded_size):
    """Check the actual Pillow crop against UV origin and local mesh bounds.

    A tag alone is not an Atlas override. No explicit UV remapping, packed
    rotation, replacement atlas or independent scale is inferred here.
    """
    from UnityPy.helpers.MeshHelper import MeshHandler

    _check_layout(sprite)
    rd, r, p = sprite.m_RD, sprite.m_Rect, sprite.m_Pivot
    t, offset, uv = rd.textureRect, rd.textureRectOffset, rd.uvTransform
    ppu = sprite.m_PixelsToUnits
    left, bottom = round(t.x), round(t.y)
    width, height = decoded_size
    if (round(t.x + t.width) - left, round(t.y + t.height) - bottom) != decoded_size:
        raise UnsupportedGeometry("decoded size differs from the rounded crop")
    for actual, expected in (
        (uv.x, ppu), (uv.z, ppu), (uv.y, r.x + p.x*r.width), (uv.w, r.y + p.y*r.height),
        (offset.x, t.x - r.x), (offset.y, t.y - r.y),
    ):
        if not math.isclose(actual, expected, abs_tol=0.001):
            raise UnsupportedGeometry("UV transform or trim offset disagrees with source")
    # Pillow rounds both box endpoints. Use the effective lower-left pixel
    # boundary rather than subtracting a fractional offset from integer pixels.
    result = decoded_pivot(
        (r.width, r.height), (p.x, p.y), decoded_size,
        crop_offset=(left - r.x, bottom - r.y),
    )
    mesh = MeshHandler(rd, sprite.object_reader.version)
    mesh.process()
    if not mesh.m_Vertices or any(u or v for u, v in mesh.m_UV0 or []):
        raise UnsupportedGeometry("missing vertices or explicit UV mesh")
    xs, ys, zs = zip(*mesh.m_Vertices)
    if len(set(zs)) != 1 or not all(map(math.isfinite, (*xs, *ys, *zs))):
        raise UnsupportedGeometry("non-planar or non-finite mesh")
    measured = (-min(xs)*ppu, max(ys)*ppu, (max(xs)-min(xs))*ppu, (max(ys)-min(ys))*ppu)
    if any(abs(a-b) > 0.01 for a, b in zip(measured, (*result, width, height))):
        raise UnsupportedGeometry("local mesh does not span the decoded crop")
    return result


def decode_sprite(sprite):
    _check_layout(sprite)
    image = sprite.image.convert("RGBA")
    return image, sprite_pivot(sprite, image.size)
