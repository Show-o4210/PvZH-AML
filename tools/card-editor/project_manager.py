"""Read .phantom files without changing them. Commit one checked revision at a time."""
import copy
import json
import os
from pathlib import Path
import re
import tempfile


def _unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"Duplicate key: {key}")
        obj[key] = value
    return obj


def _guid(value):
    key = str(value)
    if not re.fullmatch(r"[1-9][0-9]{0,9}", key) or int(key) > 2147483647:
        raise ValueError("Invalid card GUID")
    return key


def _parse(content):
    raw = json.loads(content.decode("utf-8-sig"), object_pairs_hook=_unique)
    if not isinstance(raw, dict):
        raise ValueError("Expected a project object")
    cards = raw.get("cards", raw)
    if not isinstance(cards, dict):
        raise ValueError("Expected a card map")
    for key, card in cards.items():
        _guid(key)
        if not isinstance(card, dict):
            raise ValueError("Expected a card object")
        # Older projects may omit the identity component. Never rebind one silently.
        identities = [c["$data"]["Guid"] for c in card.get("entity", {}).get("components", [])
                      if c.get("$type", "").split(",")[0].split(".")[-1] == "Card"]
        if identities and (len(identities) != 1 or _guid(identities[0]) != key):
            raise ValueError("Inconsistent card identity")
    return cards, raw if "cards" in raw else None


def _publish(path, content, expected):
    """Stage beside the destination. Only an explicitly loaded revision can be replaced."""
    file = tempfile.NamedTemporaryFile(dir=path.parent, suffix=".tmp", delete=False)
    temp = Path(file.name)
    try:
        with file:
            file.write(content)
            file.flush()
            os.fsync(file.fileno())
        check = temp.read_bytes()
        if check != content:
            raise OSError("Incomplete project write")
        result = _parse(check)
        if expected is None:
            # On Windows rename refuses existing targets. Unix rename would overwrite.
            if os.name == "nt":
                os.rename(temp, path)
            else:
                os.link(temp, path)
        else:
            if path.is_symlink() or not path.is_file() or path.read_bytes() != expected:
                raise FileExistsError("Project changed outside the editor")
            os.replace(temp, path)
        return result
    finally:
        try:
            temp.unlink(missing_ok=True)
        except OSError as exc:
            print(f"Could not remove temporary project: {exc}")


class ProjectManager:
    def __init__(self, projects_dir=None, settings=None):
        if projects_dir is None:
            import config
            projects_dir = config.PROJECTS_DIR
        if settings is None:
            from PySide6.QtCore import QSettings
            settings = QSettings("ModdingTool", "PhantomEngine_Project")
        self.settings = settings
        self.projects_dir = Path(projects_dir).absolute()
        self.projects_dir.mkdir(parents=True, exist_ok=True)
        self._root = self.projects_dir.resolve(strict=True)
        self.current_project_name = None
        self.project_cards = {}
        self._wrapper = self._snapshot = None
        self.last_error = None
        self.auto_load_last_project()

    def _path(self, name):
        if (not isinstance(name, str) or not name.strip() or name.endswith((" ", "."))
                or re.search(r'[<>:"/\\|?*\x00-\x1f]', name)
                or re.fullmatch(r"CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[0-9¹²³]",
                                name.split(".")[0].rstrip(), re.I)):
            raise ValueError("Invalid project name")
        path = self.projects_dir / (name + ".phantom")
        if (path.is_symlink() or path.parent.resolve(strict=True) != self._root
                or path.resolve().parent != self._root):
            raise ValueError("Unsafe project path")
        return path

    def auto_load_last_project(self):
        last = self.settings.value("last_project", "")
        return bool(last) and self.load_project(last)

    def get_all_projects(self):
        return sorted(p.name[:-8] for p in self.projects_dir.glob("*.phantom")
                      if p.is_file() and not p.is_symlink())

    def _accept(self, name, parsed, content):
        self.current_project_name = name
        self.project_cards, self._wrapper = parsed
        self._snapshot = content
        self.last_error = None
        return True

    def _remember(self, name):
        try:
            self.settings.setValue("last_project", name)
        except Exception as exc:
            print(f"Could not remember project: {exc}")

    def _fail(self, key, exc):
        self.last_error = key
        print(f"{key}: {exc}")
        return False

    def create_project(self, name):
        try:
            path = self._path(name)
            if path.exists():
                raise FileExistsError(name)
            parsed = _publish(path, b"{}", None)
        except Exception as exc:
            return self._fail("proj.create_fail", exc)
        self._remember(name)
        return self._accept(name, parsed, b"{}")

    def load_project(self, name):
        try:
            path = self._path(name)
            if not path.is_file():
                raise FileNotFoundError(name)
            content = path.read_bytes()
            parsed = _parse(content)
        except Exception as exc:
            return self._fail("proj.load_fail", exc)
        self._remember(name)
        return self._accept(name, parsed, content)

    def _commit(self, cards):
        try:
            path = self._path(self.current_project_name)
            if self._snapshot is None:
                raise ValueError("No project loaded")
            raw = {**self._wrapper, "cards": cards} if self._wrapper is not None else cards
            content = json.dumps(raw, indent=4, ensure_ascii=False, allow_nan=False).encode("utf-8")
            parsed = _publish(path, content, self._snapshot)
        except FileExistsError as exc:
            return self._fail("proj.changed", exc)
        except Exception as exc:
            return self._fail("dlg.save_fail_body", exc)
        return self._accept(self.current_project_name, parsed, content)

    def save_current_project(self):
        return self._commit(self.project_cards)

    def add_or_update_card(self, card_model, original_guid=None):
        """Only a card loaded from this project's roster may replace an existing key."""
        try:
            new = _guid(card_model.guid)
            old = None if original_guid is None else _guid(original_guid)
            if old is not None and old not in self.project_cards:
                raise ValueError("Missing original GUID")
            if new != old and new in self.project_cards:
                return self._fail("proj.guid_conflict", new)
            candidate = self.project_cards.copy()
            if old is not None and old != new:
                del candidate[old]
            candidate[new] = copy.deepcopy(card_model.generate_json_dict()[new])
        except Exception as exc:
            return self._fail("dlg.save_fail_body", exc)
        return self._commit(candidate)

    def delete_card(self, guid):
        candidate = self.project_cards.copy()
        if str(guid) not in candidate:
            return self._fail("dlg.save_fail_body", "Missing GUID")
        del candidate[str(guid)]
        return self._commit(candidate)
