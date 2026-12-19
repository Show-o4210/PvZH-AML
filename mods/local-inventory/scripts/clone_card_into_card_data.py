#!/usr/bin/env python3
"""
Clone an existing card inside a UnityFS card_data_* bundle (TextAsset JSON),
assign a new Guid + prefabName, and write a new bundle.

Example:
  python scripts/clone_card_into_card_data.py \\
    --src reference/samples/card_data_5_device \\
    --out dist/card_mods/card_data_5 \\
    --from-id 10 --to-id 90001
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import sys
import tempfile
from contextlib import ExitStack, contextmanager
from pathlib import Path


def _script_to_text(script) -> str:
    if isinstance(script, str):
        return script
    if isinstance(script, bytes):
        return script.decode("utf-8")
    # array.array('B') / memoryview
    return bytes(script).decode("utf-8")


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _check_id(value):
    if type(value) is not int or not 1 <= value <= 2147483647:
        raise ValueError("card ID must be a positive int32")


def _identity(card):
    items = [comp["$data"] for comp in card["entity"]["components"]
             if comp.get("$type", "").split(",")[0].split(".")[-1] == "Card"]
    if len(items) != 1:
        raise ValueError("expected exactly one Card component")
    _check_id(items[0]["Guid"])
    return items[0]


def _validate(cards):
    if not isinstance(cards, dict) or not cards:
        raise ValueError("expected a nonempty card table")
    seen = set()
    for key, value in cards.items():
        guid = _identity(value)["Guid"]
        if guid in seen or str(guid) != key:
            raise ValueError(f"duplicate or mismatched Guid for card {key}")
        seen.add(guid)


def load_cards_from_bundle(path: Path) -> tuple[object, object, dict]:
    import UnityPy
    # Load from bytes to avoid auto-loading adjacent files and holding output locks.
    env = UnityPy.load(path.read_bytes())
    texts = [obj.read() for obj in env.objects if obj.type.name == "TextAsset"]
    matches = [obj for obj in texts if obj.m_Name == "cards"] if len(texts) > 1 else texts
    if len(matches) != 1:
        raise ValueError("expected one unambiguous cards TextAsset")
    data = matches[0]
    cards = json.loads(_script_to_text(data.m_Script), object_pairs_hook=_unique)
    _validate(cards)
    return env, data, cards


def clone_card(cards: dict, from_id: int, to_id: int, prefab_name: str | None) -> dict:
    _validate(cards)
    _check_id(from_id)
    _check_id(to_id)
    src_key = str(from_id)
    dst_key = str(to_id)
    if src_key not in cards:
        raise KeyError(f"source card {from_id} not in card_data")
    if dst_key in cards:
        raise ValueError(f"card {to_id} already exists")

    card = copy.deepcopy(cards[src_key])

    # entity.components[*].Card.Guid
    entity = card["entity"]
    _identity(card)["Guid"] = to_id

    # top-level distinguishers
    if prefab_name is None:
        prefab_name = f"mod-custom-{to_id}"
    card["prefabName"] = prefab_name

    # Make stats obviously different if fighter-like fields exist
    if "displayAttack" in card:
        card["displayAttack"] = 9
    if "displayHealth" in card:
        card["displayHealth"] = 9
    if "displaySunCost" in card:
        card["displaySunCost"] = 1

    # Mirror into components Attack/Health/SunCost when present
    for comp in entity.get("components") or []:
        typ = comp.get("$type") or ""
        data = comp.setdefault("$data", {})
        if ".Attack," in typ:
            data.setdefault("AttackValue", {})["BaseValue"] = 9
        elif ".Health," in typ:
            data.setdefault("MaxHealth", {})["BaseValue"] = 9
            data["CurrentDamage"] = 0
        elif ".SunCost," in typ:
            data.setdefault("SunCostValue", {})["BaseValue"] = 1
        elif ".Tags," in typ:
            tags = list(data.get("tags") or [])
            marker = f"modcard{to_id}"
            if marker not in tags:
                tags.append(marker)
            data["tags"] = tags

    # top-level tags list if present
    if isinstance(card.get("tags"), list):
        marker = f"modcard{to_id}"
        if marker not in card["tags"]:
            card["tags"] = list(card["tags"]) + [marker]

    cards[dst_key] = card
    return card


def _serialize(env, text_asset, cards: dict) -> bytes:
    # Compact JSON (game sample is compact).
    new_text = json.dumps(cards, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    text_asset.m_Script = new_text
    text_asset.save()

    # Prefer lz4 (common for UnityFS game bundles); fall back to default.
    for packer in ("lz4", "original", None):
        try:
            data = env.file.save() if packer is None else env.file.save(packer=packer)
            if data:
                return data
        except Exception as exc:  # noqa: BLE001
            print(f"WARN: save(packer={packer!r}) failed: {exc}", file=sys.stderr)
    raise RuntimeError("failed to serialize AssetBundle")


@contextmanager
def _stage(destination, content):
    destination.parent.mkdir(parents=True, exist_ok=True)
    file = tempfile.NamedTemporaryFile(dir=destination.parent, delete=False)
    temp = Path(file.name)
    try:
        with file:
            file.write(content)
            file.flush()
            os.fsync(file.fileno())
        if temp.read_bytes() != content:
            raise OSError("incomplete output")
        yield temp
    finally:
        temp.unlink(missing_ok=True)


def _check_paths(outputs, source=None):
    if source is not None and not source.is_file():
        raise FileNotFoundError(source)
    paths = [source.resolve(strict=True)] if source is not None else []
    for path in outputs:
        if os.name == "nt" and (":" in str(path)[len(path.drive):] or path.name.endswith((" ", "."))):
            raise ValueError("invalid Windows output path")
        dest = path.resolve()
        if (os.path.lexists(path) or dest in paths
                or any(dest in p.parents or p in dest.parents for p in paths)):
            raise FileExistsError(f"choose separate, unused output paths: {path}")
        paths.append(dest)


def run(source: Path, out: Path, from_id: int, to_id: int, prefab=None, dump=None):
    outputs = [out] if dump is None else [out, dump]
    _check_paths(outputs, source)
    env, text_asset, cards = load_cards_from_bundle(source)
    card = clone_card(cards, from_id, to_id, prefab)
    save_bundle(env, text_asset, cards, out, card=card, dump=dump)


def save_bundle(env, text_asset, cards: dict, out_path: Path, *, card=None, dump=None) -> None:
    """Keep the existing single-output API, with optional checked JSON sidecar."""
    out = Path(out_path)
    _check_paths([out] if dump is None else [out, dump])
    _validate(cards)
    if dump is not None and cards.get(str(_identity(card)["Guid"])) != card:
        raise ValueError("sidecar does not match card table")
    with ExitStack() as stack:
        bundle = stack.enter_context(_stage(out, _serialize(env, text_asset, cards)))
        if load_cards_from_bundle(bundle)[2] != cards:
            raise ValueError("rebuilt card table does not match")
        if dump is not None:
            content = (json.dumps(card, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
            snippet = stack.enter_context(_stage(dump, content))
        # link() atomically fails if a competing writer has created the name.
        # Keep our private link until both publications finish, for safe rollback.
        if dump is not None:
            os.link(snippet, dump)
        try:
            os.link(bundle, out)
        except BaseException:
            if dump is not None and not dump.is_symlink() and dump.is_file() and dump.samefile(snippet):
                dump.unlink()
            raise


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--src", type=Path, required=True, help="source card_data_* UnityFS")
    ap.add_argument("--out", type=Path, required=True, help="output card_data_* path")
    ap.add_argument("--from-id", type=int, default=10, help="template card id")
    ap.add_argument("--to-id", type=int, default=90001, help="new card id / Guid")
    ap.add_argument(
        "--prefab",
        default=None,
        help="new prefabName (default: mod-custom-<to-id>)",
    )
    ap.add_argument(
        "--dump-json",
        type=Path,
        default=None,
        help="optional path to dump only the new card JSON for inspection",
    )
    args = ap.parse_args()

    try:
        run(args.src, args.out, args.from_id, args.to_id, args.prefab, args.dump_json)
    except Exception as exc:
        print(f"clone failed: {exc}", file=sys.stderr)
        return 1
    print(f"wrote verified card table to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
