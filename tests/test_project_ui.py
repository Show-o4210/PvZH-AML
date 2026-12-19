"""Optional Qt smoke test, isolated from real settings, projects and the desktop."""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import uuid


class WorkbenchTest(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec("PySide6") and importlib.util.find_spec("UnityPy"),
                         "optional editor dependencies missing")
    def test_project_and_import_workflow(self):
        folder = Path(tempfile.gettempdir()) / ("workbench-" + uuid.uuid4().hex)
        folder.mkdir(mode=0o777 if os.name == "nt" else 0o700)
        self.addCleanup(shutil.rmtree, folder)
        # Keep Qt and the tool's unqualified imports out of the test runner.
        subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "--fixture", str(folder)],
                       cwd=folder, env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
                       check=True, timeout=45)


def exercise(folder):
    import json
    from unittest.mock import Mock, patch
    from PySide6.QtWidgets import QApplication, QMessageBox
    import PySide6.QtCore as core
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/card-editor"))
    settings = Mock()
    settings.value.side_effect = lambda key, default=None: default
    with patch.object(core, "QSettings", return_value=settings):
        import config
        config.PROJECTS_DIR = str(folder)
        from ui_main import MainWindow
        app = QApplication([])
        w = MainWindow()
        with (patch.object(QMessageBox, "warning") as warning,
              patch.object(QMessageBox, "critical") as failure,
              patch.object(QMessageBox, "information") as success,
              patch.object(QMessageBox, "question", return_value=QMessageBox.Cancel)):
            w.handle_project_switch("__create__:A")
            assert w.pm.current_project_name == "A"
            w.tab_basic.guid_spin.setValue(100)
            assert w.save_card_to_project()
            w.handle_project_switch("__create__:A")
            warning.assert_called_once()
            w.tab_project.btn_new_card.click()
            w.tab_basic.guid_spin.setValue(200)
            assert w.save_card_to_project()
            before = (folder / "A.phantom").read_bytes()
            w.tab_project.on_card_double_clicked(w.tab_project.card_list.item(0))
            w.tab_basic.guid_spin.setValue(200)
            assert not w.save_card_to_project()
            failure.assert_called_once()
            assert w._dirty and str(w._original_guid) == "100"
            assert (folder / "A.phantom").read_bytes() == before
            w.handle_external_import(folder / "A.phantom", 200)
            success.assert_not_called()
            w.tab_basic.guid_spin.setValue(300)
            assert w.save_card_to_project()
            assert set(json.loads((folder / "A.phantom").read_bytes())) == {"200", "300"}
            w.handle_external_import(folder / "A.phantom", 200)
            success.assert_called_once()
            assert w._original_guid is None and not w.save_card_to_project()
            w.tab_basic.guid_spin.setValue(400)
            assert w.save_card_to_project()
            w.handle_project_switch("__create__:B")
            assert w._original_guid is None and not w.pm.project_cards
            w.handle_project_switch("A")
            assert set(w.pm.project_cards) == {"200", "300", "400"}
            w.close()
            app.processEvents()


if __name__ == "__main__":
    if sys.argv[1:2] == ["--fixture"]:
        exercise(Path(sys.argv[2]))
    else:
        unittest.main()
