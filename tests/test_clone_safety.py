"""Exercise real filesystem safety with an in-memory TextAsset codec."""
import copy
import hashlib
import importlib.util
import json
import os
import shutil
import uuid
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "mods/local-inventory/scripts/clone_card_into_card_data.py"
spec = importlib.util.spec_from_file_location("clone_tool", SCRIPT)
clone = importlib.util.module_from_spec(spec)
spec.loader.exec_module(clone)


def card(guid):
    component = {"$type": "Test.Card, Fixture", "$data": {"Guid": guid}}
    return {"entity": {"components": [component]}, "unrelated": {"alpha": 1}}


def fake_unity(data):
    asset = SimpleNamespace(m_Name="cards", m_Script=data, save=lambda: None)
    obj = SimpleNamespace(type=SimpleNamespace(name="TextAsset"), read=lambda: asset)
    return SimpleNamespace(objects=[obj], file=SimpleNamespace(save=lambda **opts: asset.m_Script.encode()))


def digest(path):
    return hashlib.sha256(path.read_bytes()).digest()


def synthetic_unityfs(cards):
    """One generated UnityFS 6 block, SerializedFile 17, TextAsset (class 49)."""
    from struct import pack

    def aligned(data):
        return data + bytes(-len(data) % 4)

    script = json.dumps(cards).encode()
    data = aligned(pack("<i", 5) + b"cards") + aligned(pack("<i", len(script)) + script)
    version = b"2018.4.36f1\0"
    # Android, no embedded type tree, one type and one object.
    meta = version + pack("<i?ii?h16xi", 13, False, 1, 49, False, -1, 1)
    meta = aligned(meta) + pack("<qiii9x", 1, 0, len(data), 0)
    offset = (20 + len(meta) + 15) // 16 * 16
    header = pack(">IIII4x", len(meta), offset + len(data), 17, offset)
    asset = (header + meta).ljust(offset, b"\0") + data
    size = len(asset)
    info = pack(">16xIIIHIQQI", 1, size, size, 0, 1, 0, size, 4) + b"fixture.assets\0"
    prefix = b"UnityFS\0" + pack(">I", 6) + b"5.x.x\0" + version
    return prefix + pack(">QIII", len(prefix) + 20 + len(info) + size, len(info), len(info), 64) + info + asset


class CloneSafety(unittest.TestCase):
    def setUp(self):
        # Windows sandbox tokens need the parent directory's inherited ACL.
        self.root = Path(tempfile.gettempdir()) / ("clone-" + uuid.uuid4().hex)
        self.root.mkdir(mode=0o777 if os.name == "nt" else 0o700)
        self.addCleanup(shutil.rmtree, self.root)
        self.src = self.root / "input"
        self.out = self.root / "output"
        self.dump = self.root / "card.json"
        self.cards = {"10": card(10), "20": card(20)}
        self.src.write_text(json.dumps(self.cards), encoding="utf-8")
        self.before = digest(self.src)
        if self._testMethodName != "test_unityfs_roundtrip":
            codec = patch.dict(sys.modules, UnityPy=SimpleNamespace(load=fake_unity))
            codec.start()
            self.addCleanup(codec.stop)

    def tearDown(self):
        self.assertEqual(digest(self.src), self.before)

    @unittest.skipUnless(importlib.util.find_spec("UnityPy"), "optional UnityPy dependency missing")
    def test_unityfs_roundtrip(self):
        self.src.write_bytes(synthetic_unityfs(self.cards))
        self.before = digest(self.src)
        clone.run(self.src, self.out, 10, 21, dump=self.dump)
        _, _, table = clone.load_cards_from_bundle(self.out)
        self.assertEqual(clone._identity(table["21"])["Guid"], 21)
        self.assertEqual(table.pop("21"), json.loads(self.dump.read_bytes()))
        self.assertEqual(table, self.cards)

    def test_success_reread_and_no_overwrite(self):
        clone.run(self.src, self.out, 10, 21, dump=self.dump)
        table = json.loads(self.out.read_bytes())
        self.assertEqual(clone._identity(table["21"])["Guid"], 21)
        self.assertEqual(table.pop("21"), json.loads(self.dump.read_bytes()))
        self.assertEqual(table, self.cards)
        result = digest(self.out)
        with self.assertRaises(FileExistsError):
            clone.run(self.src, self.out, 20, 22)
        self.assertEqual(digest(self.out), result)

    def test_existing_or_aliased_outputs(self):
        self.dump.write_bytes(b"keep")
        for out, dump in ((self.src, None), (self.out, self.src), (self.out, self.dump),
                          (self.out, self.out), (self.out, self.out / "child")):
            with self.subTest(out=out, dump=dump), self.assertRaises(FileExistsError):
                clone.run(self.src, out, 10, 21, dump=dump)
            self.assertFalse(self.out.exists())
            self.assertEqual(self.dump.read_bytes(), b"keep")

    def test_relative_absolute(self):
        previous = Path.cwd()
        try:
            os.chdir(self.root)
            with self.assertRaises(FileExistsError):
                clone.run(Path("input"), self.src, 10, 21)
            with self.assertRaises(FileExistsError):
                clone.run(self.src, Path("input"), 10, 21)
        finally:
            os.chdir(previous)

    def test_alias(self):
        os.link(self.src, self.out)
        with self.assertRaises(FileExistsError):
            clone.run(self.src, self.out, 10, 21)
        self.assertEqual(digest(self.out), self.before)

    def test_id_conflicts(self):
        for target in (10, 20, -1, 0, 2147483648, True):
            with self.subTest(target=target), self.assertRaises(ValueError):
                clone.run(self.src, self.out, 10, target)
            self.assertFalse(self.out.exists())

    def test_malformed_identities(self):
        for bad in (card(10), card(11), {"entity": {"components": []}},
                    {"entity": {"components": card(20)["entity"]["components"] * 2}}):
            table = {"10": card(10), "20": bad}
            snapshot = copy.deepcopy(table)
            with self.assertRaises(ValueError):
                clone.clone_card(table, 10, 30, None)
            self.assertEqual(table, snapshot)
        with self.assertRaises(ValueError):
            json.loads('{"10": {}, "10": {}}', object_pairs_hook=clone._unique)

    def test_bad_serialization(self):
        with patch.object(clone, "_serialize", return_value=self.src.read_bytes()):
            with self.assertRaises(ValueError):
                clone.run(self.src, self.out, 10, 30, dump=self.dump)
        self.assertEqual(list(self.root.iterdir()), [self.src])

    def test_write_failure(self):
        with patch.object(clone.os, "fsync", side_effect=[None, OSError("disk full")]):
            with self.assertRaises(OSError):
                clone.run(self.src, self.out, 10, 30, dump=self.dump)
        self.assertEqual(list(self.root.iterdir()), [self.src])

    def test_race_preserves_other_writer(self):
        publish = os.link

        def compete(temp, dest):
            if dest == self.out:
                self.out.write_bytes(b"other")
            publish(temp, dest)

        with patch.object(clone.os, "link", side_effect=compete):
            with self.assertRaises(FileExistsError):
                clone.run(self.src, self.out, 10, 30, dump=self.dump)
        self.assertFalse(self.dump.exists())
        self.assertEqual(self.out.read_bytes(), b"other")


if __name__ == "__main__":
    unittest.main()
