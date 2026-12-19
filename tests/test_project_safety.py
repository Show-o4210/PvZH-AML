"""Project transactions on synthetic data only. No Qt, QSettings or real project directory."""
import copy
import hashlib
import importlib.util
import io
import json
import os
import shutil
import uuid
from contextlib import redirect_stdout
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

EDITOR = Path(__file__).resolve().parents[1] / "tools" / "card-editor"
spec = importlib.util.spec_from_file_location("editor_projects", EDITOR / "project_manager.py")
projects = importlib.util.module_from_spec(spec)
spec.loader.exec_module(projects)


def card(guid):
    component = {"$type": "Fixture.Card, Synthetic", "$data": {"Guid": guid}}
    return {"entity": {"components": [component]}, "note": "保留"}


def model(guid):
    return Mock(guid=guid, generate_json_dict=Mock(return_value={str(guid): card(guid)}))


class ProjectSafety(unittest.TestCase):
    def setUp(self):
        # Windows sandbox tokens need the parent directory's inherited ACL.
        self.root = Path(tempfile.gettempdir()) / ("project-" + uuid.uuid4().hex)
        self.root.mkdir(mode=0o777 if os.name == "nt" else 0o700)
        self.addCleanup(shutil.rmtree, self.root)
        self.path = self.root / "A.phantom"
        self.settings = Mock()
        self.settings.value.return_value = ""
        self.pm = projects.ProjectManager(self.root, self.settings)
        quiet = redirect_stdout(io.StringIO())
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)

    def two_cards(self):
        self.assertTrue(self.pm.create_project("A"))
        for n in (10, 20):
            self.assertTrue(self.pm.add_or_update_card(model(n)))
        self.original = hashlib.sha256(self.path.read_bytes()).digest()

    def intact(self):
        self.assertEqual(hashlib.sha256(self.path.read_bytes()).digest(), self.original)
        self.assertEqual(self.pm.project_cards, {"10": card(10), "20": card(20)})
        self.assertEqual(self.pm.current_project_name, "A")
        self.assertEqual(list(self.root.iterdir()), [self.path])

    def test_create_and_existing(self):
        self.two_cards()
        self.assertFalse(self.pm.create_project("A"))
        self.intact()

    def test_invalid_path(self):
        self.two_cards()
        for name in ("", ".", "..", "../A", "x/y", "x\\y", "A:stream", "C:\\x", "A.", "aux", "NUL.txt", "com1", "z\0"):
            with self.subTest(name=name):
                self.assertFalse(self.pm.create_project(name))
                self.assertFalse(self.pm.load_project(name))
                self.intact()

    def test_create_failure_keeps_previous(self):
        self.two_cards()
        with patch.object(projects.os, "fsync", side_effect=OSError):
            self.assertFalse(self.pm.create_project("new"))
        self.settings.setValue.assert_called_once_with("last_project", "A")
        self.intact()

    def test_rename_reopen_and_retry(self):
        self.two_cards()
        item = model(21)
        self.assertTrue(self.pm.add_or_update_card(item, "10"))
        item.generate_json_dict.return_value["21"]["note"] = "UI draft"
        manager = projects.ProjectManager(self.root, self.settings)
        self.assertTrue(manager.load_project("A"))
        expected = {"21": card(21), "20": card(20)}
        self.assertEqual(manager.project_cards, expected)
        self.assertEqual(self.pm.project_cards, expected)
        self.assertTrue(manager.add_or_update_card(model(21), 21))
        self.assertTrue(manager.delete_card(21))
        self.assertEqual(json.loads(self.path.read_bytes()), {"20": card(20)})

    def test_conflict_new_import_or_rename(self):
        self.two_cards()
        for original in (None, 10, 90):
            candidate = model(20)
            self.assertFalse(self.pm.add_or_update_card(candidate, original))
            candidate.generate_json_dict.assert_not_called()
            self.intact()

    def test_incomplete_write_and_replace_failure(self):
        self.two_cards()
        for target in ("fsync", "replace"):
            with patch.object(projects.os, target, side_effect=OSError("simulated")):
                self.assertFalse(self.pm.add_or_update_card(model(30), 10))
                self.assertFalse(self.pm.delete_card(10))
                self.intact()

    def test_serialization_and_wrong_identity(self):
        self.two_cards()
        item = model(30)
        item.generate_json_dict.side_effect = RuntimeError()
        self.assertFalse(self.pm.add_or_update_card(item, 10))
        self.intact()
        item = model(30)
        item.generate_json_dict.return_value["30"] = card(31)
        self.assertFalse(self.pm.add_or_update_card(item, 10))
        self.intact()

    def test_bad_staged_readback(self):
        self.two_cards()
        with patch.object(projects.Path, "read_bytes", return_value=b"{}"):
            self.assertFalse(self.pm.add_or_update_card(model(30), 10))
        self.intact()

    def test_external_change(self):
        self.two_cards()
        changed = self.path.read_bytes() + b"\n"
        self.path.write_bytes(changed)
        self.assertFalse(self.pm.add_or_update_card(model(30), 10))
        self.assertEqual(self.path.read_bytes(), changed)

    def test_duplicate_json_key(self):
        self.path.write_bytes(b'{"1":{},"1":{}}')
        self.assertFalse(self.pm.load_project("A"))
        self.assertIsNone(self.pm.current_project_name)

    def test_wrapped_metadata_preserved(self):
        data = {"version": 3, "extra": ["xyz"], "cards": {"10": card(10)}}
        self.path.write_text(json.dumps(data), encoding="utf-8")
        self.assertTrue(self.pm.load_project("A"))
        self.assertTrue(self.pm.add_or_update_card(model(20)))
        expected = copy.deepcopy(data)
        expected["cards"]["20"] = card(20)
        self.assertEqual(json.loads(self.path.read_bytes()), expected)

    def test_linked_project(self):
        self.two_cards()
        link = self.root / "other.phantom"
        try:
            link.symlink_to(self.path)
        except OSError:
            self.skipTest("symlink creation unavailable")
        self.assertFalse(self.pm.load_project("other"))
        self.assertFalse(self.pm.create_project("other"))
        self.assertEqual(hashlib.sha256(self.path.read_bytes()).digest(), self.original)


if __name__ == "__main__":
    unittest.main()
