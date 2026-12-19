import os
import struct
import subprocess
import sys
import json
import shutil
import tempfile
import uuid
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path

ALIGNMENT = 16

def require_unitypy():
    try:
        import UnityPy
    except ImportError as exc:
        raise ImportError(
            "当前 Python 环境未安装 UnityPy 库，无法操作 UnityFS 资源包。请先运行 'pip install UnityPy'。"
        ) from exc
    return UnityPy

def is_unityfs(path: str) -> bool:
    with open(path, "rb") as f:
        return f.read(7) == b"UnityFS"

def script_dir() -> str:
    return os.path.dirname(os.path.abspath(__file__))

def find_vgmstream() -> str | None:
    base = script_dir()
    candidates = [
        os.path.join(base, "vgmstream-cli.exe"),
        os.path.join(base, "vgmstream-win64", "vgmstream-cli.exe"),
        os.path.join(base, "vgmstream", "vgmstream-cli.exe"),
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None

def prompt(text: str, default: str = "") -> str:
    """
    接收用户输入，并自动去除两端可能存在的 Windows/Mac 路径引号
    """
    if default:
        value = input(f"{text} [{default}]: ").strip()
        value = value or default
    else:
        value = input(f"{text}: ").strip()
    
    # 核心优化：直接剥离两端可能包裹的双引号 " 或单引号 '
    return value.strip('"' + "'")

def read_entries(data: bytes, didx_offset: int, didx_size: int) -> list[dict]:
    if (didx_size % 12 or min(didx_offset, didx_size) < 0
            or didx_offset + didx_size > len(data)):
        raise ValueError("DIDX 长度或位置非法")
    return [{"id": fid, "offset": start, "size": size}
            for fid, start, size in struct.iter_unpack(
                "<III", data[didx_offset:didx_offset + didx_size])]


def _layout(data: bytes, *, media_required=True):
    # Chunk lengths are exact. For example, an odd-sized INIT may precede STMG.
    chunks = {}
    pos = 0
    while pos < len(data):
        if len(data) - pos < 8:
            raise ValueError("块头截断或存在未识别的尾部字节")
        tag, size = struct.unpack_from("<4sI", data, pos)
        name = tag.decode("ascii")
        if not name.isprintable() or pos + 8 + size > len(data):
            raise ValueError(f"块 {tag!r} 标记或长度非法")
        if name in chunks:
            raise ValueError(f"不支持重复块 {name}")
        chunks[name] = pos + 8, size
        pos += 8 + size

    if not data.startswith(b"BKHD") or chunks["BKHD"][1] < 8:
        raise ValueError("缺少有效的 BKHD 头")
    if struct.unpack_from("<I", data, 8)[0] == 132 and chunks["BKHD"][1] < 20:
        raise ValueError("版本 132 的 BKHD 载荷不足 20 字节")
    if not media_required and "DIDX" not in chunks and "DATA" not in chunks:
        return chunks, []
    if "DIDX" not in chunks or "DATA" not in chunks:
        raise ValueError("媒体操作要求同时存在 DIDX 和 DATA")
    entries = read_entries(data, *chunks["DIDX"])
    ids = set()
    last = 0
    for entry in sorted(entries, key=lambda x: x["offset"]):
        if entry["id"] in ids:
            raise ValueError(f"重复媒体 ID {entry['id']}")
        ids.add(entry["id"])
        if not entry["size"] or entry["offset"] < last:
            raise ValueError("媒体为空或区间重叠")
        last = entry["offset"] + entry["size"]
        if last > chunks["DATA"][1]:
            raise ValueError("媒体越过 DATA 边界")
    return chunks, entries


def parse_bank(data: bytes) -> dict:
    """Ordered map of media bank chunks to (payload start, payload length)."""
    return _layout(data)[0]


def _media(data, chunks, entries):
    start = chunks["DATA"][0]
    return {e["id"]: data[start + e["offset"]:start + e["offset"] + e["size"]]
            for e in entries}


def _check_alignment(data, chunks, entries):
    start, size = chunks["DATA"]
    end = 0
    for e in entries:
        if (e["offset"] != end + (-end % ALIGNMENT)
                or any(data[start + end:start + e["offset"]])):
            raise ValueError("变长仅支持按 DIDX 顺序、16 字节对齐且间隙全零的 DATA")
        end = e["offset"] + e["size"]
    if end != size:
        raise ValueError("变长不支持 DATA 末端未引用字节")


def rebuild_bank(data: bytes, replacements: dict[int, bytes], *, standalone=False) -> bytes:
    """Only standalone media banks can be resized. No codec or event conversion."""
    chunks, entries = _layout(data)
    original = _media(data, chunks, entries)
    for fid, payload in replacements.items():
        if type(fid) is not int or fid not in original:
            raise ValueError(f"未知媒体 ID {fid}")
        if not isinstance(payload, bytes) or not payload:
            raise ValueError(f"媒体 {fid} 必须为非空 bytes")
    expected = original | replacements
    if expected == original:
        return data
    if list(chunks) != ["BKHD", "DIDX", "DATA"]:
        raise ValueError("附加块或非标准顺序仅允许逐字节透传，不能保证引用同步")
    # Later formats may carry explicit alignment or a bank hash.
    if struct.unpack_from("<I", data, 8)[0] != 132 or chunks["BKHD"][1] != 20:
        raise ValueError("媒体修改仅验证了版本 132、载荷 20 字节的 BKHD")
    base, _ = chunks["DATA"]
    resize = any(len(v) != len(original[k]) for k, v in replacements.items())
    if resize:
        if standalone is not True:
            raise ValueError("变长可能破坏外部 HIRC 长度引用，须先确认银行独立")
        _check_alignment(data, chunks, entries)
        buf = bytearray(data[:base])
        for i, e in enumerate(entries):
            buf.extend(bytes(-(len(buf) - base) % ALIGNMENT))
            payload = expected[e["id"]]
            struct.pack_into("<II", buf, chunks["DIDX"][0] + 12 * i + 4,
                             len(buf) - base, len(payload))
            buf.extend(payload)
        struct.pack_into("<I", buf, base - 4, len(buf) - base)
    else:
        # Keep even non-canonical gaps, padding and unordered indexes verbatim.
        buf = bytearray(data)
        for e in entries:
            if e["id"] in replacements:
                start = base + e["offset"]
                buf[start:start + e["size"]] = replacements[e["id"]]

    candidate = bytes(buf)
    layout, actual = _layout(candidate)
    if (list(layout) != list(chunks)
            or candidate[:chunks["DIDX"][0]] != data[:chunks["DIDX"][0]]
            or [e["id"] for e in actual] != list(original)
            or _media(candidate, layout, actual) != expected):
        raise ValueError("重读失败，块、媒体 ID 或内容不符合预期")
    if resize:
        _check_alignment(candidate, layout, actual)
    elif actual != entries:
        raise ValueError("等长替换改变了 DIDX")
    return candidate


@contextmanager
def staging_dir(parent=None):
    # On Windows inherit the parent ACL, including any restricted process token.
    root = Path(parent or tempfile.gettempdir()) / (".audio-" + uuid.uuid4().hex)
    root.mkdir(mode=0o777 if os.name == "nt" else 0o700)
    try:
        yield root
    finally:
        shutil.rmtree(root)


def _new_path(path):
    dest = Path(path)
    if os.name == "nt":
        reserved = os.path.isreserved(dest) if hasattr(os.path, "isreserved") else dest.is_reserved()
        if ":" in str(dest)[len(dest.drive):] or dest.name.endswith((" ", ".")) or reserved:
            raise ValueError("输出路径非法")
    if os.path.lexists(dest):
        raise FileExistsError(f"输出已存在，请选择未占用的目标: {dest}")
    return dest


def _publish(path, payload, validate):
    dest = _new_path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with staging_dir(dest.parent) as root:
        candidate = root / "candidate"
        with candidate.open("xb") as f:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        actual = candidate.read_bytes()
        if actual != payload:
            raise OSError("输出回读不一致")
        validate(actual)
        os.link(candidate, dest)  # atomic no-clobber, even if the name was taken meanwhile


def find_bkhd_text_assets(env) -> list[tuple]:
    text_assets = []
    for obj in env.objects:
        if obj.type.name != "TextAsset":
            continue
        asset = obj.read()
        raw = asset.m_Script.encode("utf-8", "surrogateescape")
        if raw.startswith(b"BKHD"):
            text_assets.append((obj, asset, raw))
    return text_assets


def _info(obj, asset):
    return {"type": "UnityFS", "cab": obj.assets_file.name,
            "path_id": obj.path_id, "name": asset.m_Name}


def select_bkhd_text_asset(text_assets, bundle_info=None, *, interactive=True):
    if not text_assets:
        raise ValueError("UnityFS 包中未找到 BKHD TextAsset")
    if bundle_info is not None:
        matches = [(obj, asset, raw) for obj, asset, raw in text_assets
                   if "path_id" in bundle_info and all(
                       bundle_info[k] == v for k, v in _info(obj, asset).items()
                       if k in bundle_info)]
        if len(matches) != 1:
            raise ValueError("找不到唯一匹配的银行，请核对 CAB、PathID 及名称")
        return matches[0]
    if len(text_assets) == 1:
        return text_assets[0]
    if not interactive:
        raise ValueError("包含多个银行，须明确目标 TextAsset")
    for i, (obj, asset, _) in enumerate(text_assets, 1):
        print(i, _info(obj, asset))
    choice = int(prompt("请选择唯一的 TextAsset 序号"))
    if not 1 <= choice <= len(text_assets):
        raise ValueError("无效的 TextAsset 序号")
    return text_assets[choice - 1]


def get_original_bank_data(bank_path, bundle_info=None, *, interactive=True):
    data = Path(bank_path).read_bytes()
    if data.startswith(b"UnityFS"):
        env = require_unitypy().load(data)
        obj, asset, raw = select_bkhd_text_asset(
            find_bkhd_text_assets(env), bundle_info, interactive=interactive)
        return raw, _info(obj, asset)
    if bundle_info is not None:
        raise ValueError("映射来自 UnityFS，请提供对应的原始 AB 包")
    if not data.startswith(b"BKHD"):
        raise ValueError("输入不是 UnityFS 或 BKHD 银行")
    return data, None


def iter_bkhd_banks(bank_path: str) -> list[tuple[bytes, dict | None]]:
    if is_unityfs(bank_path):
        env = require_unitypy().load(Path(bank_path).read_bytes())
        results = [(raw, _info(obj, asset))
                   for obj, asset, raw in find_bkhd_text_assets(env)]
        if not results:
            raise ValueError("UnityFS 包中未找到 BKHD TextAsset")
        return results
    return [get_original_bank_data(bank_path)]


def _unique_keys(pairs):
    values = {}
    for k, v in pairs:
        if k in values:
            raise ValueError(f"JSON 键重复: {k}")
        values[k] = v
    return values


def load_mapping_data(json_path: str) -> tuple[dict, dict, str | None]:
    with open(json_path, "r", encoding="utf-8") as jf:
        meta_data = json.load(jf, object_pairs_hook=_unique_keys)

    source_bundle = meta_data.get("source_bundle")
    if "mapping" in meta_data:
        return meta_data, meta_data["mapping"], source_bundle
    return meta_data, meta_data, source_bundle

def save_mapping_data(json_path: str, full_data: dict, meta_mapping: dict) -> None:
    if "mapping" in full_data:
        full_data["mapping"] = meta_mapping
        payload = full_data
    else:
        payload = meta_mapping

    with open(json_path, "w", encoding="utf-8") as jf:
        json.dump(payload, jf, indent=4, ensure_ascii=False)

def export_bank_bytes(bundle_path: str, output_path: str) -> dict:
    if not is_unityfs(bundle_path):
        raise ValueError("导出 .bytes 仅支持 UnityFS 资源包")
    data, info = get_original_bank_data(bundle_path)
    _publish(output_path, data, lambda raw: _layout(raw, media_required=False))
    print(f"[+] 已验证导出的银行: {output_path}")
    return info


def _other_objects(env, target):
    result = {}
    for name, member in env.file.files.items():
        if not hasattr(member, "objects"):
            raise ValueError("不支持含非序列化附属文件的 AB 回写")
        result[name] = {(obj.path_id, obj.type.name): sha256(obj.get_raw_data()).digest()
                        for obj in member.objects.values() if obj is not target}
    return result


def _check_external(bank_path):
    # A separate control bank can carry uInMemoryMediaSize for the same IDs.
    for peer in Path(bank_path).resolve().parent.iterdir():
        if peer.stem.casefold().startswith("global_data") and peer.is_file():
            raise ValueError("同目录存在 Global_Data，无法保证变长后的外部 HIRC 引用")


def _write_bundle(bundle_path, output_path, info, original, candidate, *, resize):
    raw = Path(bundle_path).read_bytes()
    unity = require_unitypy()
    env = unity.load(raw)
    assets = find_bkhd_text_assets(env)
    obj, asset, actual = select_bkhd_text_asset(assets, info, interactive=False)
    if actual != original:
        raise ValueError("原始 AB 包在操作期间发生变化")
    if resize and len(assets) != 1:
        raise ValueError("多银行 AB 包不能确认跨银行长度引用，拒绝变长")
    if original != candidate:
        others = _other_objects(env, obj)
        asset.m_Script = candidate.decode("utf-8", "surrogateescape")
        asset.save()
        raw = env.file.save()

    def validate(content):
        reread = unity.load(content)
        target, _, saved = select_bkhd_text_asset(
            find_bkhd_text_assets(reread), info, interactive=False)
        _layout(saved, media_required=False)
        if saved != candidate or (original != candidate and _other_objects(reread, target) != others):
            raise ValueError("AB 包回读失败，目标银行或无关对象与预期不符")

    _publish(output_path, raw, validate)


def import_bank_bytes(bundle_path: str, bank_bytes_path: str, output_path: str,
                      bundle_info: dict | None = None, *, standalone=False) -> None:
    if not is_unityfs(bundle_path):
        raise ValueError("导入 .bytes 仅支持 UnityFS 资源包")
    original, info = get_original_bank_data(bundle_path, bundle_info)
    candidate = Path(bank_bytes_path).read_bytes()
    chunks, entries = _layout(candidate, media_required=False)
    resize = False
    if original != candidate:
        if "DATA" not in chunks:
            raise ValueError("无媒体银行仅允许原样导入")
        replacements = _media(candidate, chunks, entries)
        expected = rebuild_bank(original, replacements, standalone=standalone)
        if expected != candidate:
            raise ValueError("导入文件包含未授权的块、布局或索引变更")
        resize = entries != _layout(original)[1]
        if resize:
            _check_external(bundle_path)
    _write_bundle(bundle_path, output_path, info, original, candidate, resize=resize)
    print(f"[+] 导入后 AB 包已验证: {output_path}")


def extract_bank(bank_path: str, out_dir: str) -> list[dict]:
    data, info = get_original_bank_data(bank_path)
    chunks, entries = _layout(data)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise FileExistsError("提取目标必须是新目录或空目录")
    wem = out / "wem"
    wem.mkdir()
    mapping = {}
    for entry in entries:
        fid = str(entry["id"])
        start = chunks["DATA"][0] + entry["offset"]
        dest = wem / f"{fid}.wem"
        with dest.open("xb") as f:
            f.write(data[start:start + entry["size"]])
        mapping[fid] = {"original_offset": entry["offset"],
                        "original_size": entry["size"], "wem_path": f"wem/{dest.name}"}

    metadata = {"bundle_info": info, "source_bundle": os.path.abspath(bank_path),
                "bank_sha256": sha256(data).hexdigest(), "mapping": mapping}
    with (out / "mapping.json").open("x", encoding="utf-8") as f:
        json.dump(metadata, f, indent=4, ensure_ascii=False)
    print(f"[+] 已提取 {len(entries)} 项，映射见 {out / 'mapping.json'}")
    return entries


def decode_wem_files(entries: list[dict], out_dir: str, vgmstream: str) -> None:
    wem_dir = os.path.join(out_dir, "wem")
    wav_dir = os.path.join(out_dir, "wav")
    os.makedirs(wav_dir, exist_ok=True)

    json_path = os.path.join(out_dir, "mapping.json")
    if os.path.isfile(json_path):
        full_data, meta_mapping, _ = load_mapping_data(json_path)
    else:
        full_data, meta_mapping = {}, {}

    print(f"[*] 开始将 WEM 解码为 WAV...")
    for entry in entries:
        file_id_str = str(entry["id"])
        wem_path = os.path.join(wem_dir, f"{file_id_str}.wem")
        wav_path = os.path.join(wav_dir, f"{file_id_str}.wav")
        
        if not os.path.isfile(wem_path):
            print(f"  [!] 未找到对应的 WEM 文件: {file_id_str}.wem，跳过")
            continue

        print(f"  [->] 正在转换: {file_id_str}.wem -> {file_id_str}.wav")
        result = subprocess.run(
            [vgmstream, "-o", wav_path, wem_path],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            print(f"  [!] {file_id_str}.wem 转换失败！")
            continue
        
        if file_id_str in meta_mapping:
            meta_mapping[file_id_str]["wav_path"] = os.path.relpath(wav_path, out_dir)

    save_mapping_data(json_path, full_data, meta_mapping)

def _load_project(root):
    if not root.is_dir():
        raise NotADirectoryError(root)
    manifest = root / "manifest.json"
    mapping = root / "mapping.json"
    if manifest.exists() and mapping.exists():
        raise ValueError("发现两种映射，请使用独立目录")
    if manifest.exists():
        data = json.loads(manifest.read_text(encoding="utf-8"), object_pairs_hook=_unique_keys)
        if not isinstance(data.get("entries"), list):
            raise ValueError("清单中的媒体映射无效")
        return data, data["entries"]
    if mapping.exists():
        data, table, _ = load_mapping_data(mapping)
        if "entries" in data:
            raise ValueError("mapping.json 不能包含序号清单")
        return data, [dict(entry, id=int(fid)) for fid, entry in table.items()]
    return {}, None


def _validate_project(data, entries, metadata, rows):
    if rows is None:
        return [str(e["id"]) for e in entries]
    if metadata.get("bank_sha256") != sha256(data).hexdigest():
        raise ValueError("银行摘要不符或缺失，请在新目录重新提取")
    if len(rows) != len(entries):
        raise ValueError("映射数量与银行不一致")
    width = max(3, len(str(len(entries))))
    names = []
    for i, (row, entry) in enumerate(zip(rows, entries), 1):
        fields = (row["id"], row["original_offset"], row["original_size"])
        if (any(type(v) is not int for v in fields)
                or fields != (entry["id"], entry["offset"], entry["size"])):
            raise ValueError("媒体映射与原始银行不一致")
        if "entries" in metadata:
            if row["seq"] != str(i).zfill(width):
                raise ValueError("媒体序号与银行顺序不一致")
            names.append(row["seq"])
        else:
            names.append(str(entry["id"]))
    return names


def repack_bank(bank_path: str, extract_dir: str, output_path: str,
                *, replacements: dict[int, bytes] | None = None, standalone=False) -> None:
    """CLI manual mode reads explicit WEM files. Pipeline always supplies this run's bytes."""
    _new_path(output_path)
    root = Path(extract_dir)
    if replacements is None and not root.is_dir():
        raise FileNotFoundError(f"提取目录不存在: {root}")
    metadata, rows = _load_project(root)
    if rows is not None and is_unityfs(bank_path) and not metadata.get("bundle_info"):
        raise ValueError("映射缺少 UnityFS 目标标识")
    original, info = get_original_bank_data(bank_path, metadata.get("bundle_info"))
    chunks, entries = _layout(original)
    names = _validate_project(original, entries, metadata, rows)
    if replacements is None:
        paths = {f"{name}.wem": e["id"] for name, e in zip(names, entries)}
        replacements = {}
        wem = root / "wem"
        if wem.is_dir():
            for path in wem.iterdir():
                if path.suffix.lower() != ".wem":
                    continue
                if rows is None:
                    raise ValueError("无对应映射，拒绝复用现存 WEM，请重新提取")
                if path.name not in paths:
                    raise ValueError(f"WEM 不在本次映射内: {path.name}")
                replacements[paths[path.name]] = path.read_bytes()
        if "entries" in metadata and replacements:
            media = _media(original, chunks, entries)
            if any(media[k] != v for k, v in replacements.items()):
                raise ValueError("流水线工程请使用 pipeline.py build，禁止重用提取目录")

    candidate = rebuild_bank(original, replacements, standalone=standalone)
    resize = any(e["id"] in replacements and len(replacements[e["id"]]) != e["size"]
                 for e in entries)
    if resize:
        _check_external(bank_path)
    if info:
        _write_bundle(bank_path, output_path, info, original, candidate, resize=resize)
    else:
        _publish(output_path, candidate, parse_bank)
    print(f"[+] 已验证重包输出: {output_path}")


def default_extract_dir(bank_path: str) -> str:
    base = os.path.splitext(os.path.basename(bank_path))[0]
    return os.path.join(os.path.dirname(os.path.abspath(bank_path)), f"{base}_extracted")

def default_repack_path(bank_path: str) -> str:
    root, ext = os.path.splitext(bank_path)
    if ext:
        return f"{root}_modified{ext}"
    return f"{bank_path}_modified"

def default_bytes_export_path(bundle_path: str) -> str:
    base = os.path.basename(bundle_path)
    root, ext = os.path.splitext(base)
    name = root or base
    return os.path.join(os.path.dirname(os.path.abspath(bundle_path)), f"{name}.bytes")

def action_export_bytes() -> None:
    bundle_path = prompt("请输入 Unity AB 包路径")
    if not os.path.isfile(bundle_path):
        print("[!] 找不到指定的 AB 包文件")
        return
    if not is_unityfs(bundle_path):
        print("[!] 该文件不是 UnityFS 资源包，无法使用 UnityPy 导出 .bytes")
        return

    output_path = prompt("请输入导出的 .bytes 保存路径", default_bytes_export_path(bundle_path))
    try:
        export_bank_bytes(bundle_path, output_path)
    except Exception as exc:
        print(f"[!] 导出失败: {exc}")

def confirm_standalone():
    return prompt("仅已核实无外部长度依赖的独立银行可变长。允许变长？(yes/no)", "no") == "yes"


def action_import_bytes() -> None:
    bundle_path = prompt("请输入原始 Unity AB 包路径")
    if not os.path.isfile(bundle_path):
        print("[!] 找不到指定的 AB 包文件")
        return
    if not is_unityfs(bundle_path):
        print("[!] 该文件不是 UnityFS 资源包，无法使用 UnityPy 导入 .bytes")
        return

    bank_bytes_path = prompt("请输入要导入的 .bytes / .bnk 文件路径")
    if not os.path.isfile(bank_bytes_path):
        print("[!] 找不到指定的 Bank 文件")
        return

    output_path = prompt("请输入导入后的新 AB 包保存路径", default_repack_path(bundle_path))
    bundle_info = None
    mapping_path = prompt(
        "可选：输入 mapping.json 路径以自动匹配 TextAsset (直接回车跳过)",
        "",
    )
    try:
        if mapping_path:
            meta_data, _, _ = load_mapping_data(mapping_path)
            bundle_info = meta_data.get("bundle_info")
            if not bundle_info:
                raise ValueError("映射缺少 UnityFS 目标标识")
            original, _ = get_original_bank_data(bundle_path, bundle_info)
            if sha256(original).hexdigest() != meta_data.get("bank_sha256"):
                raise ValueError("导入映射与原始银行不符")
        import_bank_bytes(bundle_path, bank_bytes_path, output_path, bundle_info, standalone=confirm_standalone())
    except Exception as exc:
        print(f"[!] 导入失败: {exc}")

def action_extract(decode_wav: bool = False) -> None:
    bank_path = prompt("请输入 AB 包 / .bytes / .bnk 文件路径")
    if not os.path.isfile(bank_path):
        print("[!] 找不到指定的文件")
        return

    out_dir = prompt("请输入输出解包目录", default_extract_dir(bank_path))
    try:
        entries = extract_bank(bank_path, out_dir)
    except Exception as exc:
        print(f"[!] 解包失败: {exc}")
        return

    print(f"[+] 原始 WEM 文件成功保存至: {os.path.join(out_dir, 'wem')}")

    if not decode_wav:
        return

    vgmstream = find_vgmstream()
    if not vgmstream:
        print("\n[!] 错误：未在当前目录或子目录下找到 vgmstream-cli.exe")
        print("    请将 vgmstream 工具解压到当前脚本所在的目录下以启用 WAV 解码功能。")
        return

    try:
        decode_wem_files(entries, out_dir, vgmstream)
        print(f"[+] 同名 WAV 文件成功保存至: {os.path.join(out_dir, 'wav')}")
    except Exception as exc:
        print(f"[!] 解码 WAV 失败 (本地备份已保留): {exc}")

def action_repack() -> None:
    bank_path = prompt("请输入原始 AB 包 / .bytes / .bnk 文件路径")
    if not os.path.isfile(bank_path):
        print("[!] 找不到指定的文件")
        return

    default_dir = default_extract_dir(bank_path)
    extract_dir = prompt("请输入解包目录(包含 mapping.json 和 wem 文件夹)", default_dir)
    if not os.path.isdir(extract_dir):
        print("[!] 找不到该解包目录")
        return

    output_path = prompt("请输入重包后的输出路径 (AB 包将自动通过 UnityPy 回写)", default_repack_path(bank_path))
    try:
        repack_bank(bank_path, extract_dir, output_path, standalone=confirm_standalone())
    except Exception as exc:
        print(f"[!] 重包失败: {exc}")

def show_menu() -> None:
    print("\n" + "="*30)
    print("      Wwise Bank 工具")
    print("="*30)
    print(" 1. 仅提取原始 WEM 音频")
    print(" 2. 提取并同步解码为【同名 WAV】(推荐听歌)")
    print(" 3. 重新打包 Bank (根据 WEM 目录及 JSON 替换)")
    print(" 4. 从 AB 包导出 Bank 为 .bytes (UnityPy)")
    print(" 5. 将 .bytes 导入回 AB 包 (UnityPy)")
    print(" 0. 退出程序")
    print("="*30)

def main() -> None:
    while True:
        show_menu()
        choice = prompt("请选择操作", "0")

        if choice == "1":
            action_extract(decode_wav=False)
        elif choice == "2":
            action_extract(decode_wav=True)
        elif choice == "3":
            action_repack()
        elif choice == "4":
            action_export_bytes()
        elif choice == "5":
            action_import_bytes()
        elif choice == "0":
            print("已安全退出，再见！")
            break
        else:
            print("[!] 输入无效，请重新选择")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[!] 操作被用户强行中断。请核对是否存在未完成的提取。")
        sys.exit(0)
