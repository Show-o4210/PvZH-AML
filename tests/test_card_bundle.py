"""Public synthetic UnityFS regression, independent of original assets."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
import uuid

from test_clone_safety import card, synthetic_unityfs


@unittest.skipUnless(importlib.util.find_spec("UnityPy"), "requires UnityPy")
class CardBundle(unittest.TestCase):
    def setUp(self):
        with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "tools/card-editor"), *sys.path]):
            import bundle_packer
        self.pack = bundle_packer.update_bundle_with_card_data
        self.module = bundle_packer
        base = Path(tempfile.gettempdir()) / ("pack-" + uuid.uuid4().hex)
        base.mkdir(mode=0o777 if os.name == "nt" else 0o700)
        self.addCleanup(shutil.rmtree, base)
        self.src, self.out = base / "source", base / "candidate"
        self.cards = {"10": card(10), "20": dict(card(20), future=["测试，“🌿”\ufeff", None, False, 0])}
        # Store actual punctuation in the JSON instead of escaped code points.
        with patch.object(json, "dumps", new=lambda x: json.JSONEncoder(ensure_ascii=False).encode(x)):
            self.raw = synthetic_unityfs(self.cards)
        self.src.write_bytes(self.raw)

    def tearDown(self):
        self.assertEqual(self.src.read_bytes(), self.raw)

    def test_preserve_unicode_and_new_card(self):
        changes = {"10": dict(card(10), x="改动"), "30": card(30)}
        ok, msg = self.pack(self.src, self.out, changes)
        self.assertTrue(ok, msg)
        import UnityPy
        asset, = UnityPy.load(self.out.read_bytes()).objects
        self.assertEqual(json.loads(asset.read().m_Script), {**self.cards, **changes})

    def test_no_edit_and_no_overwrite(self):
        self.assertTrue(self.pack(self.src, self.out, self.cards)[0])
        self.assertEqual(self.raw, self.out.read_bytes())
        for dest in [self.src, self.out]:
            self.assertFalse(self.pack(self.src, dest, {"30": card(30)})[0])
            self.assertEqual(self.raw, dest.read_bytes())

    def test_wrong_identity_or_partial_name(self):
        for data, name in (({"10": card(11)}, "cards"), ({"20": {}}, "cards"), (self.cards, "car")):
            self.assertFalse(self.pack(self.src, self.out, data, name)[0])
            self.assertFalse(self.out.exists())

    def test_reopen_failure(self):
        first = self.module._read_bundle(self.raw, "cards")
        with patch.object(self.module, "_read_bundle", side_effect=[first, ValueError("failed check")]):
            self.assertFalse(self.pack(self.src, self.out, {"30": card(30)})[0])
        self.assertEqual(list(self.src.parent.iterdir()), [self.src])
