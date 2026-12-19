"""Exercise all card tabs offscreen without reading user preferences or projects."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
import uuid


class CardUI(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec("PySide6") and importlib.util.find_spec("UnityPy"),
                         "optional editor dependencies missing")
    def test_full_table_and_project_edits(self):
        folder = Path(tempfile.gettempdir()) / ("cards-" + uuid.uuid4().hex)
        folder.mkdir(mode=0o777 if os.name == "nt" else 0o700)
        self.addCleanup(shutil.rmtree, folder)
        subprocess.run([sys.executable, "-B", "-X", "utf8", str(Path(__file__).resolve()),
                        "--fixture", str(folder)], env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
                       cwd=folder, check=True, timeout=120)


def exercise(folder):
    from test_card_roundtrip import TABLE, EDITOR, one, strict, sample, components
    from PySide6.QtWidgets import QApplication, QMessageBox
    import PySide6.QtCore as core
    sys.path.insert(0, str(EDITOR))
    settings = Mock()
    settings.value.side_effect = lambda key, default=None: default
    check = unittest.TestCase()
    with (patch.object(core, "QSettings", return_value=settings),
          patch.object(QMessageBox, "warning") as warning,
          patch.object(QMessageBox, "critical") as failure,
          patch.object(QMessageBox, "information"),
          patch.object(QMessageBox, "question", return_value=QMessageBox.Cancel) as question):
        import config
        config.PROJECTS_DIR = str(folder)
        from ui_main import MainWindow
        from project_manager import ProjectManager

        app = QApplication([])
        window = MainWindow()
        cards = json.loads(TABLE.read_text("utf-8-sig"))
        check.assertEqual(len(cards), 650)
        for guid, card in cards.items():
            before = strict(card)
            check.assertTrue(window.load_card_to_workbench(imported=card, import_guid=int(guid)), guid)
            check.assertFalse(window._dirty)
            # Repeat the exact all-tab synchronization used by save, without writing game data.
            window.sync_ui_to_model_only()
            check.assertIsNone(window._sync_error)
            check.assertEqual(strict(window.model.generate_json_dict()[guid]), before, guid)
            check.assertEqual(strict(card), before, guid)
            window._set_clean()
        print("Qt form round trips:", len(cards), flush=True)

        complex_key = next(k for k, c in cards.items()
                           if any(".EvolutionRestriction," in item["$type"] for item in components(c)))
        expected = {complex_key: cards[complex_key], "77": sample()}
        document = {"meta": {"保持": [None, False]}, "cards": expected}
        project = folder / "A.phantom"
        project.write_text(strict(document), encoding="utf-8")
        window.handle_project_switch("A")

        def save_reopen():
            check.assertTrue(window.save_card_to_project())
            check.assertFalse(window._dirty)
            check.assertEqual(strict(json.loads(project.read_bytes())), strict(document))
            other = ProjectManager(folder, settings)
            check.assertTrue(other.load_project("A"))
            check.assertEqual(strict(other.project_cards), strict(expected))

        check.assertTrue(window.load_card_to_workbench(complex_key))
        save_reopen()
        check.assertTrue(window.load_card_to_workbench("77"))
        for index in [2, 3, 4, 5, 1]:
            window.sidebar.setCurrentRow(index)
            window.update_json_preview(immediate=True)
            app.processEvents()
        check.assertFalse(window._dirty)
        save_reopen()
        window.tab_basic.cost_spin.setValue(7)
        expected["77"]["displaySunCost"] = one(expected["77"], "SunCost")["SunCostValue"]["BaseValue"] = 7
        save_reopen()

        window.tab_subtypes.logic_checkboxes[1].click()
        one(expected["77"], "Subtypes")["subtypes"].append(1)
        expected["77"]["subtypes"].append("Berry")
        window.tab_abilities.ability_rows[0].val_input.setValue(5)
        one(expected["77"], "GrantedTriggeredAbilities")["a"][0]["va"] = 5
        save_reopen()

        logic = window.tab_logic
        window.sidebar.setCurrentRow(5)
        node = logic.card_tree.topLevelItem(0).child(0)
        logic.card_tree.setCurrentItem(node)
        logic.inspector.widgets["DamageAmount"].setValue(8)
        logic.undo()
        save_reopen()
        logic.redo()
        one(expected["77"], "EffectEntitiesDescriptor")["entities"][0]["components"][0]["$data"]["DamageAmount"] = 8
        save_reopen()

        window.handle_external_import(project, 77)
        check.assertIsNone(window._original_guid)
        window.tab_basic.guid_spin.setValue(800001)
        expected["800001"] = copy.deepcopy(expected["77"])
        one(expected["800001"], "Card")["Guid"] = 800001
        save_reopen()
        window.tab_project.btn_new_card.click()
        window.tab_basic.guid_spin.setValue(800002)
        expected["800002"] = window.model.generate_json_dict()["800002"]
        check.assertEqual(one(expected["800002"], "Card")["Guid"], 800002)
        save_reopen()
        window.handle_project_switch("__create__:B")
        window.handle_project_switch("A")
        check.assertTrue(window.load_card_to_workbench("77"))
        save_reopen()

        before = project.read_bytes()
        warning.assert_not_called()
        failure.assert_not_called()
        question.assert_not_called()
        # An unfamiliar scalar must not silently turn into a list of characters.
        invalid = sample()
        invalid["tags"] = "future-tag-format"
        check.assertFalse(window.load_card_to_workbench(imported=invalid, import_guid=77))
        failure.assert_called_once()
        failure.reset_mock()
        check.assertEqual(project.read_bytes(), before)
        check.assertEqual(strict(window.model.generate_json_dict()), strict({"77": expected["77"]}))
        window.tab_basic.card_aff_input.setText("bad")
        with patch("ui.tab_export.update_bundle_with_card_data") as export:
            window.tab_export.btn_pack_bundle.click()
            export.assert_not_called()
        failure.assert_called_once()
        check.assertTrue(window._dirty)
        check.assertEqual(project.read_bytes(), before)
        window.tab_basic.card_aff_input.clear()
        save_reopen()
        window.close()
        app.processEvents()
        print("Project create, load, switch, stats, subtype, grants, skill, undo, redo, clone, reopen, invalid export OK")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--fixture"]:
        exercise(Path(sys.argv[2]))
    else:
        unittest.main()
