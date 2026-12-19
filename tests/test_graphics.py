"""Synthetic regression tests. No game or device is required."""
import importlib.util
from contextlib import contextmanager
import json
import math
import struct
from pathlib import Path
import sys
from tempfile import gettempdir
from uuid import uuid4
import shutil
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
A = next((ROOT / "Library-docs").glob("13.*/examples"))
B = next((ROOT / "Library-docs").glob("14.*/examples"))
sys.path.insert(0, str(B))
import batch_rebuild_sprites
import batch_extract_animations as batch
import extract_animation_mov as mov
from graphics.geometry import decoded_pivot, sprite_pivot, UnsupportedGeometry
from graphics import sprites as s


@contextmanager
def sample_directory():
    # Inherit the caller's Windows sandbox ACL instead of imposing mode 0700.
    path = Path(gettempdir()) / ("graphics-" + uuid4().hex)
    path.mkdir()
    try:
        yield path
    finally:
        shutil.rmtree(path)


def load_entry(path):
    spec = importlib.util.spec_from_file_location("legacy", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def pointer(value):
    return NS(read=lambda: value)


def node(cab, index, xyz=(0, 0, 0), scale=(1, 1, 1), angle=0, parent=None):
    t = NS(
        object_reader=NS(type=NS(name="Transform"), path_id=index, assets_file=cab),
        m_LocalPosition=NS(x=xyz[0], y=xyz[1], z=xyz[2]),
        m_LocalScale=NS(x=scale[0], y=scale[1], z=scale[2]),
        m_LocalRotation=NS(z=math.sin(angle/2), w=math.cos(angle/2)),
        m_Father=pointer(parent) if parent else None, m_Children=[],
    )
    t.m_GameObject = pointer(NS(m_IsActive=True, m_Component=[NS(component=pointer(t))]))
    return t


def example_sprite():
    # The crop starts 3.1 px from the left and 2 px from the bottom.
    rd = NS(settingsRaw=64, downscaleMultiplier=1,
            textureRect=NS(x=13.1, y=22, width=4, height=5),
            textureRectOffset=NS(x=3.1, y=2),
            uvTransform=NS(x=2, y=15, z=2, w=22))
    return NS(m_RD=rd, m_SpriteAtlas=None, m_AtlasTags=[], m_PixelsToUnits=2,
              m_Rect=NS(x=10, y=20, width=10, height=8),
              m_Pivot=NS(x=.5, y=.25), object_reader=NS(version=()))


class Geometry(unittest.TestCase):
    def test_centered_and_off_center_full(self):
        self.assertEqual(decoded_pivot((10, 8), (.5, .5), (10, 8)), (5, 4))
        self.assertEqual(decoded_pivot((12, 4), (.25, 1), (12, 4)), (3, 0))

    def test_symmetric_trim(self):
        self.assertEqual(decoded_pivot((20, 16), (.5, .5), (8, 10), crop_offset=(6, 3)), (4, 5))

    def test_asymmetric_trim_exposes_covered_point(self):
        # A small opaque rectangle used to cover this point at the old anchor.
        block = Image.new("RGBA", (6, 4), "red")
        pivot = decoded_pivot((16, 12), (.5, .5), block.size, crop_offset=(1, 7))
        self.assertEqual(pivot, (7, 5))  # A pivot may lie outside the crop.
        self.assertEqual(block.getpixel((3, 2))[3], 255)
        self.assertFalse(0 <= pivot[0] < block.width and 0 <= pivot[1] < block.height)

    def test_reject_unknown_scale_or_bounds(self):
        for offset in (None, (10, 0), (-1, 0), (math.nan, 0)):
            with self.subTest(offset=offset), self.assertRaises(UnsupportedGeometry):
                decoded_pivot((10, 10), (0, 1), (8, 9), crop_offset=offset)

    @patch("UnityPy.helpers.MeshHelper.MeshHandler")
    def test_subrect_rounding_and_tight_mesh(self, handler):
        mesh = handler.return_value
        mesh.m_Vertices = [(-1, 0, 0), (1, 0, 0), (0, 2.5, 0)]
        mesh.m_UV0 = []
        sprite = example_sprite()
        self.assertEqual(sprite_pivot(sprite, (4, 5)), (2, 5))
        mesh.m_UV0 = [(1, 1)]
        with self.assertRaises(UnsupportedGeometry):
            sprite_pivot(sprite, (4, 5))
        mesh.m_UV0 = []
        mesh.m_Vertices[2] = (0, 2, 0)
        with self.assertRaises(UnsupportedGeometry):
            sprite_pivot(sprite, (4, 5))

    def test_reject_unsupported_layouts(self):
        for field, value in (("settingsRaw", 17), ("downscaleMultiplier", .5),
                             ("m_SpriteAtlas", True), ("m_PixelsToUnits", 0)):
            sprite = example_sprite()
            setattr(sprite if field.startswith("m_") else sprite.m_RD, field, value)
            with self.subTest(field=field), self.assertRaises(UnsupportedGeometry):
                sprite_pivot(sprite, (4, 5))
        sprite = example_sprite()
        with self.assertRaises(UnsupportedGeometry):
            sprite_pivot(sprite, (10, 8))
        sprite.m_RD.uvTransform.y = -1
        with self.assertRaises(UnsupportedGeometry):
            sprite_pivot(sprite, (4, 5))


class Reconstruction(unittest.TestCase):
    def test_parent_rotation_negative_scale_and_world_z(self):
        cab = object()
        root = node(cab, 1, (10, 20, 3), (-2, 3, 2), math.pi/2)
        child = node(cab, 2, (1, 2, -1), parent=root)
        np.testing.assert_allclose(s.world_matrix(child) @ [1, 2, 1], [-2, 16, 1], atol=1e-9)
        self.assertEqual(s.world_z(child), 1)

    def test_cross_cab_identity_and_clip_selection(self):
        cab = object()
        root = node(cab, 1)
        self.assertFalse(s.is_descendant(node(object(), 1), root))
        def clip(file):
            return NS(m_Name="idle", object_reader=NS(assets_file=file, path_id=1))
        local, remote = clip(cab), clip(object())
        pairs = [NS(m_OverrideClip=pointer(c), m_OriginalClip=None) for c in (local, remote, local)]
        animator = NS(m_GameObject=root.m_GameObject, m_Controller=pointer(NS(m_Clips=pairs)))
        env = NS(objects=[NS(type=NS(name="Animator"), assets_file=cab, read=lambda: animator)])
        self.assertEqual(mov.clips_for_root(env, root), [local, remote])

    @patch("graphics.sprites.decode_sprite")
    def test_empty_disabled_default_can_be_animated_and_flipped(self, decode):
        cab = object()
        t = node(cab, 7, (4, 5, 0))
        sprite = NS(m_Name="square", m_PixelsToUnits=2, object_reader=NS(assets_file=cab, path_id=42))
        renderer = NS(m_GameObject=t.m_GameObject, m_Sprite=None, m_Enabled=False,
                      m_FlipX=True, m_FlipY=True)
        env = NS(objects=[NS(type=NS(name="SpriteRenderer"), assets_file=cab, read=lambda: renderer)])
        decode.return_value = Image.new("RGBA", (4, 6), "blue"), (1, 2)
        self.assertFalse(s.collect_layers(env, t))
        visibility = dict(enabled={7: True}, active={}, alpha={})
        self.assertFalse(s.collect_layers(env, t, {}, {7: None}, visibility))
        layers = s.collect_layers(env, t, {}, {7: pointer(sprite)}, visibility)
        mat = layers[0]["matrix"]
        np.testing.assert_allclose(mat @ [1, 2, 1], [4, 5, 1])
        np.testing.assert_allclose(mat @ [3, 4, 1], [3, 6, 1])

    def test_deterministic_render_order_and_safe_output(self):
        layer = dict(matrix=np.diag([1., -1., 1.]), sorting_layer=0, sorting_order=0, ppu=1)
        front = dict(layer, image=Image.new("RGBA", (4, 6), "blue"), z=-1)
        back = dict(layer, image=Image.new("RGBA", (4, 6), "red"), z=0)
        with sample_directory() as temp:
            a,b = [Path(temp) / name for name in ("a.png", "b.png")]
            s.render([front, back], a, padding=0)
            s.render([back, front], b, padding=0)
            with Image.open(a) as frame:
                self.assertEqual(frame.getpixel((2, 3)), (0, 0, 255, 255))
            with self.assertRaises(FileExistsError):
                s.render([back], a)
            self.assertEqual(a.read_bytes(), b.read_bytes())

    def test_subframe_and_discrete_keys(self):
        keys = [s.StreamKey(0, (0, 0, 3, 0)), s.StreamKey(2.5 / 30, (0, 0, 0, 1))]
        self.assertAlmostEqual(s.evaluate_polynomial_curve(keys, .05), .15)
        self.assertEqual(s.evaluate_polynomial_curve(keys, .08, True), 0)
        self.assertEqual(s.evaluate_polynomial_curve(keys, 2.5/30, True), 1)

    def test_streamed_sprite_swap_and_null(self):
        data = b"".join(struct.pack("<fII4f", t, 1, 0, 0, 0, 0, index)
                        for t, index in ((0, 0), (.15, 1)))
        stream = NS(data=struct.unpack("<14I", data), curveCount=0, discreteCurveCount=1)
        packed = NS(m_StreamedClip=stream, m_DenseClip=NS(m_CurveCount=0),
                    m_ConstantClip=NS(data=[]))
        muscle = NS(m_Clip=NS(data=packed), m_ValueArrayDelta=[NS(m_Start=0)])
        binding = NS(typeID=212, path=0, attribute=0, isPPtrCurve=True)
        pointer = NS(path_id=123)
        bindings = NS(genericBindings=[binding], pptrCurveMapping=[pointer, NS(path_id=0)])
        clip = NS(m_MuscleClip=muscle, m_ClipBindingConstant=bindings)
        root = node(object(), 7)
        self.assertIs(s.first_frame_pose(clip, root)[1][7], pointer)
        self.assertIs(s.evaluate_pose(clip, root, .14)[1][7], pointer)
        self.assertIsNone(s.evaluate_pose(clip, root, .15)[1][7])
        bindings.pptrCurveMapping.pop()
        with self.assertRaisesRegex(ValueError, "PPtr"):
            s.evaluate_pose(clip, root, .2)

    def test_entry_points_share_the_same_functions(self):
        for entry in (batch_rebuild_sprites, load_entry(A/"batch_rebuild_sprites.py"),
                      load_entry(A/"rebuild_sprite.py"), mov):
            self.assertIs(entry.collect_layers, s.collect_layers)
        self.assertIs(mov.render_fixed, s.render_fixed)

    def test_resume_rejects_stale_results(self):
        with sample_directory() as temp:
            directory = Path(temp)
            index, cab = directory/"index.json", directory/"cab.json"
            index.write_text("[]")
            cab.write_text("{}")
            bundles = directory/"pool"
            bundles.mkdir()
            resource = bundles/"one"
            resource.write_bytes(b"first")
            key = batch.input_key(index, cab, bundles)
            report, video = directory/"report.json", directory/"example.mp4"
            video.write_bytes(b"synthetic")
            data = dict(clips=[dict(mp4=str(video))])
            report.write_text(json.dumps(data))
            self.assertFalse(batch.completed_report(report, key))
            batch.write_report(report, dict(data, batch_input_sha256=key))
            self.assertTrue(batch.completed_report(report, key))
            resource.write_bytes(b"second")
            self.assertFalse(batch.completed_report(report, batch.input_key(index, cab, bundles)))
            video.write_bytes(b"")
            self.assertFalse(batch.completed_report(report, key))
