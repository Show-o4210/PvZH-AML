"""Merge a project into a single, explicitly named cards TextAsset."""
import json
import os
from pathlib import Path
import tempfile

import UnityPy

import i18n
from project_manager import _parse


def _read_bundle(content, name):
    env = UnityPy.load(content)
    matches = []
    others = {}
    for obj in env.objects:
        key = (obj.assets_file.name, obj.path_id)
        if obj.type.name == "TextAsset":
            asset = obj.read()
            if asset.m_Name == name:
                matches.append((key, asset))
                continue
        if key in others:
            raise ValueError("Duplicate object in card bundle")
        others[key] = obj.get_raw_data()
    if len(matches) != 1:
        raise ValueError(f"Expected one TextAsset named {name!r}, found {len(matches)}")
    key, asset = matches[0]
    # Never replace punctuation, embedded BOMs or control characters in user strings.
    raw = asset.m_Script
    table, wrapper = _parse(raw.encode("utf-8") if isinstance(raw, str) else bytes(raw))
    if wrapper is not None or not table:
        raise ValueError("Expected a nonempty card map in the bundle")
    return env, asset, table, (key, others)


def _json(cards):
    return json.dumps(cards, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def update_bundle_with_card_data(bundle_in_path, bundle_out_path, modded_card_dict, target_asset_name="cards"):
    """Apply whole project cards by GUID and publish only a verified, new bundle."""
    source, output = Path(bundle_in_path), Path(bundle_out_path)
    if not source.is_file():
        return False, i18n.t("pack.no_bundle", path=bundle_in_path)
    try:
        if os.path.lexists(output) or source.resolve() == output.resolve():
            raise FileExistsError(f"Choose an unused output path: {output}")
        if os.name == "nt" and (":" in str(output)[len(output.drive):] or output.name.endswith((" ", "."))):
            raise ValueError("Invalid Windows bundle path")
        original = source.read_bytes()
        env, asset, cards, objects = _read_bundle(original, target_asset_name)
        if not isinstance(modded_card_dict, dict) or not all(isinstance(k, str) for k in modded_card_dict):
            raise ValueError("Expected a project keyed by GUID strings")
        for key, card in modded_card_dict.items():
            ids = [c["$data"]["Guid"] for c in card["entity"]["components"]
                   if c.get("$type", "").split(",")[0].split(".")[-1] == "Card"]
            if len(ids) != 1 or type(ids[0]) is not int or str(ids[0]) != key:
                raise ValueError(f"Missing or ambiguous card identity for {key}")
        updated = {**cards, **modded_card_dict}
        expected = _json(updated)
        # Validate identities before writing. A byte copy also avoids re-encoding
        # untouched Unity objects and JSON when the project has no changes.
        _parse(expected.encode("utf-8"))
        if expected == _json(cards):
            content = original
        else:
            asset.m_Script = expected
            asset.save()
            content = env.file.save(packer="lz4")

        output.parent.mkdir(parents=True, exist_ok=True)
        file = tempfile.NamedTemporaryFile(dir=output.parent, suffix=".tmp", delete=False)
        temp = Path(file.name)
        try:
            with file:
                file.write(content)
                file.flush()
                os.fsync(file.fileno())
            saved = temp.read_bytes()
            if saved != content:
                raise OSError("Incomplete card bundle write")
            _, _, result, actual_objects = _read_bundle(saved, target_asset_name)
            if _json(result) != expected or objects != actual_objects:
                raise ValueError("Card table or unrelated Unity object changed during packing")
            if os.name == "nt":
                os.rename(temp, output)  # refuses an existing destination on Windows
            else:
                os.link(temp, output)
        finally:
            temp.unlink(missing_ok=True)
        return True, i18n.t("pack.ok")
    except Exception as exc:
        return False, i18n.t("pack.fatal", err=str(exc))
