"""Library 2.0. Deterministic local indexes, no network or external dependencies."""
from __future__ import annotations
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import stat
import sys
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
PROFILE = "reference/catalog-profile.json"
LEGACY = "reference/legacy.json"
TOPICS = "reference/topics.json"
CATALOG = "DOCUMENT-CATALOG.json"
INDEX = "文档总索引.md"
STATES = set("verified partial experimental historical deprecated incorrect unverified".split())
ID = re.compile(r"[a-z][a-z0-9-]*(?:\.[a-z][a-z0-9-]*)+")
LINK = re.compile(r'!?\[[^\]\n]*\]\((<[^>\n]+>|[^)\n]+)\)|<(?:img|a)\b[^>]*?(?:src|href)=["\']([^"\']+)')
FENCE = re.compile(r"(?ms)^ *(```|~~~).*?^ *\1[^\n]*")
VERSION = re.compile(r"(?i)(?<![a-z0-9])(?:r-?[23]-\d+(?:[- ]?rc\d+)?|r\d+|v\d+(?:\.\d+)*)(?![a-z0-9])")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def valid_id(value):
    return isinstance(value, str) and ID.fullmatch(value) and not any(
        re.fullmatch(r"(?:v|r|rc|chapter)\d+(?:-\d+)*", part) for part in value.split("."))


def strings(values):
    return isinstance(values, list) and all(isinstance(v, str) and v.strip() for v in values)


def metadata(source, path):
    header = re.match(r"<!-- knowledge (.+?) -->\r?\n", source)
    require(header, f"{path}: missing knowledge metadata")
    item = json.loads(header[1])
    require(isinstance(item, dict) and valid_id(item.get("id")), f"{path}: invalid id")
    require(item.get("status") in STATES, f"{path}: invalid status")
    require(item.get("scope") and strings(item["scope"]), f"{path}: missing scope")
    for key in ("related", "evidence"):
        require(strings(item.setdefault(key, [])), f"{path}: invalid {key}")
    if item["status"] in ("verified", "partial", "incorrect"):
        require(item["evidence"], f"{path}: missing evidence")
    titles = re.findall(r"(?m)^# +(.+)", FENCE.sub("", source))
    require(len(titles) == 1, f"{path}: expected one H1")
    return dict(item, path=path, title=titles[0].strip())


def register(items, aliases):
    by_id = {}
    for item in items:
        key = item["id"]
        require(key not in by_id, f"duplicate id {key}: {item['path']}")
        by_id[key] = item
    for old, dest in aliases.items():
        require(valid_id(old) and old not in by_id and dest in by_id, f"bad alias {old}")
    for item in items:
        for ref in item["related"]:
            require(ref in by_id or ref in aliases, f"{item['path']}: unknown ID {ref}")
    return by_id


def anchors(source):
    source = FENCE.sub("", source)
    ids = set(re.findall(r'<[^>]*\b(?:name|id)=["\']([^"\']+)', source))
    headings = set()
    for name in re.findall(r"(?m)^ *#{1,6} +(.+)", source):
        name = re.sub(r"<[^>]+>", "", re.sub(r"\[([^\]]+)\]\(.+?\)", r"\1", name))
        base = re.sub(r"[^\w\- ]", "", name.strip().lower()).replace(" ", "-")
        key = base
        i = 1
        while key in headings:
            key = f"{base}-{i}"
            i += 1
        headings.add(key)
    return headings | ids


def links(source):
    for match in LINK.finditer(FENCE.sub("", source)):
        value = (match[1] or match[2]).strip("<> ")
        if not re.match(r"^[\w+.-]+:", value):
            yield value


def target(path, url):
    name, _, fragment = url.partition("#")
    name = unquote(name.split("?")[0]).replace("\\", "/")
    dst = posixpath.normpath(posixpath.join(posixpath.dirname(path), name)) if name else path
    require(dst and not dst.startswith(("/", "../")) and dst != ".." and ":" not in dst, f"outside repo: {url}")
    return dst, unquote(fragment)


def dump(data):
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def reparse(p):
    return p.is_symlink() or bool(getattr(p.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


class Library:
    def __init__(self, root):
        self.root = root
        self.sources = {}
        self.ids = {}
        self.profile = json.loads(self.read(PROFILE))
        self.legacy = json.loads(self.read(LEGACY))
        self.excluded = set(self.profile["excluded"])
        self.paths = None

    def read(self, path):
        if path not in self.sources:
            self.sources[path] = (self.root / path).read_text(encoding="utf-8-sig")
        return self.sources[path]

    def inventory(self):
        self.paths = {"."}
        for root, dirs, files in os.walk(self.root, onerror=fail):
            base = Path(root)
            dirs[:] = sorted(d for d in dirs if d not in self.excluded and not reparse(base / d))
            for name in dirs + files:
                p = base / name
                if not reparse(p):
                    self.paths.add(p.relative_to(self.root).as_posix())
        return sorted(p for p in self.paths if p.lower().endswith(".md"))

    def check_target(self, origin, url, evidence=False):
        dst, fragment = target("" if evidence else origin, url)
        if self.paths is not None:
            ok = dst in self.paths
        else:
            p = self.root / dst
            ok = p.exists() and p.resolve().is_relative_to(self.root) and not self.excluded.intersection(PurePosixPath(dst).parts)
        require(ok, f"{origin}: missing target {url}")
        if evidence:
            require((self.root / dst).is_file() and dst != origin, f"{origin}: bad evidence {url}")
        if fragment and dst.endswith(".md"):
            if dst not in self.ids:
                self.ids[dst] = anchors(self.read(dst))
            require(fragment in self.ids[dst], f"{origin}: unknown anchor {url}")
        return dst

    def validate(self, items, docs):
        aliases = self.legacy["aliases"]
        by_id = register(items, aliases)
        for name, key in self.legacy["chapters"].items():
            require(key in by_id and "/" not in name, f"invalid chapter mapping {name}")
            self.check_target(LEGACY, f"Library-docs/{name}/README.md", True)
        for name in self.legacy["archive"]:
            self.check_target("", "Library-docs/" + name)
        for item in items:
            if item["path"] in docs:
                for url in item["evidence"]:
                    self.check_target(item["path"], url, True)
        reverse = defaultdict(set)
        for path in sorted(docs):
            targets = {self.check_target(path, url) for url in links(self.read(path))}
            for dst in targets:
                if path != dst:
                    reverse[dst].add(path)
            parts = path.split("/")
            if len(parts) >= 3 and parts[0] == "Library-docs" and parts[1] in self.legacy["chapters"]:
                require("历史" in self.read(path) and any(t.startswith(("knowledge/", "guides/graphics/")) for t in targets),
                        f"{path}: missing legacy notice or current link")
                if parts[2:] == ["README.md"]:
                    dest = by_id[self.legacy["chapters"][parts[1]]]["path"]
                    require(dest in targets, f"{path}: expected direct link to {dest}")
        for item in items:
            for ref in item["related"]:
                reverse[by_id[aliases.get(ref, ref)]["path"]].add(item["path"])
            for url in item["evidence"]:
                reverse[target("", url)[0]].add(item["path"])
        return {p: sorted(v) for p, v in sorted(reverse.items())}

    def changed(self, changes):
        old = json.loads(self.read(TOPICS))
        require(self.legacy == old["mapping"], "mapping changed: run --write and --check")
        paths = set()
        for value in changes:
            path = target("", value)[0]
            require(path not in (PROFILE, LEGACY, INDEX, CATALOG, TOPICS, "tools/library_index.py"),
                    f"{path}: run full check")
            self.check_target("", path, True)
            paths.add(path)
        touched = paths.copy()
        for path in paths:
            touched.update(old["inbound"].get(path, []))
        # The generated catalog references every page and cannot be a local consumer.
        touched.discard(INDEX)
        docs = {p for p in touched if p.endswith(".md")}
        items = [v for v in old["topics"] if v["path"] not in docs]
        items += [metadata(self.read(p), p) for p in sorted(docs) if p.startswith("knowledge/")]
        self.validate(items, docs)
        print(f"Incremental: {len(paths)} inputs, {len(docs)} Markdown consumers, {len(self.sources)} files read")

    def group(self, path):
        first, *parts = path.split("/")
        if first in ("knowledge", "guides", "reference", "examples", "tests", "research", "archive"):
            return "topics"
        if first == "Library-docs" and len(parts) > 1:
            return "legacy_notes" if parts[0] in self.legacy["archive"] else parts[0]
        if first == "资源":
            return "legacy_notes"
        if first in ("tools", "mods"):
            return first + "/" + parts[0]
        if first == "agents":
            return "agent_checks" if parts[0].startswith("verification-") else first
        return first if first == "pvzh-launcher" else "root"

    def catalog(self, docs):
        prof = self.profile
        groups = {x["id"]: dict(x, count=0) for x in prof["groups"]}
        rows = []
        for path in docs:
            name = self.group(path)
            if name not in groups:
                groups[name] = dict(id=name, title=name, anchor=name.replace("/", "-"), scope="maintenance", count=0)
            group = groups[name]
            group["count"] += 1
            scope = prof["exceptions"].get(path, group["scope"])
            if path.startswith("knowledge/"):
                scope = "topic"
            elif path.startswith("guides/"):
                scope = "guide"
            if name in self.legacy["chapters"]:
                scope = "historical_reference"
            spec = prof["scope_definitions"][scope]
            src = self.read(path)
            heading = re.search(r"(?m)^# +(.+)", src)
            rows.append(dict(path=path, title=heading[1].strip() if heading else Path(path).stem,
                             group=name, scope=scope, scope_label=spec["label"], applicability=spec["meaning"],
                             revision_mentions=sorted(set(VERSION.findall(src))),
                             previously_without_inbound_md_link=path in prof["coverage"]["previously_without_inbound_md_link"]))
        source = self.read(INDEX)
        require(source.count("<!-- generated -->") == source.count("## 更新约定") == 1,
                "missing or ambiguous index boundary")
        header = source.split("<!-- generated -->")[0].rstrip()
        footer = source.split("## 更新约定")[-1].strip()
        lines = [header, "", "<!-- generated -->", "", f"共 **{len(rows)}** 篇 Markdown。旧章节按版本使用。[机器目录](DOCUMENT-CATALOG.json) · [正式知识](reference/topics.json)", "", "## 分类跳转", "", "| 分类 | 文档数 |", "| --- | ---: |"]
        for g in groups.values():
            lines.append("| [{title}](#{anchor}) | {count} |".format(**g))
        for g in groups.values():
            lines += ["", f'<a id="{g["anchor"]}"></a>', "", "## " + g["title"], "", "| 文档 | 适用范围 |", "| --- | --- |"]
            for row in rows:
                if row["group"] != g["id"]:
                    continue
                path = row["path"]
                label, text = prof["notes"].get(path, [row["title"], row["scope_label"]])
                if g["id"] in self.legacy["chapters"]:
                    text = "历史 · 参见任务地图"
                label = re.sub(r"[\[\]|]", " ", label)
                url = (path.replace("%", "%25").replace(" ", "%20").replace("#", "%23")
                           .replace("(", "%28").replace(")", "%29"))
                lines.append(f"| [{label}]({url}) | {text} |")
        self.sources[INDEX] = "\n".join(lines + ["", "## 更新约定", "", footer]) + "\n"
        for row in rows:
            if row["path"] == INDEX:
                row["revision_mentions"] = sorted(set(VERSION.findall(self.sources[INDEX])))
        for g in groups.values():
            if g["count"] == 0:
                raise ValueError("empty catalog group: " + g["id"])
        catalog = {k: prof[k] for k in ("schema_version", "product_context", "scope_definitions", "limits")}
        catalog["coverage"] = dict(prof["coverage"], eligible_markdown_count=len(docs),
                                   indexed_markdown_count=len(rows), missing=[], follow_reparse_points=False,
                                   excluded_directory_names=prof["excluded"],
                                   all_previous_no_inbound_paths_now_listed=set(prof["coverage"]["previously_without_inbound_md_link"]) <= set(docs))
        catalog["documents"] = rows
        catalog["groups"] = [{k:v for k,v in g.items() if k != "scope"} for g in groups.values()]
        catalog.update(updated_at=prof["updated_at"], generated_utc=prof["generated_utc"], topics=TOPICS)
        return catalog

    def full(self, write):
        docs = self.inventory()
        items = [metadata(self.read(p), p) for p in docs if p.startswith("knowledge/")]
        catalog = self.catalog(docs)
        self.paths.update((TOPICS, CATALOG))
        inbound = self.validate(items, docs)
        chapters = sorted(p.split("/")[1] for p in self.paths if re.fullmatch(r"Library-docs/\d\d\.[^/]+", p))
        migrated = self.legacy["chapters"]
        require(set(migrated) <= set(chapters), "unknown legacy chapter")
        stats = dict(migrated=len(migrated), pending=len(chapters)-len(migrated), archive_groups=len(self.legacy["archive"]))
        redirects = {p: migrated[p.split("/")[1]] for p in docs
                     if p.startswith("Library-docs/") and p.split("/")[1] in migrated}
        result = dict(topics=items, mapping=self.legacy, legacy_paths=redirects, pending=[p for p in chapters if p not in migrated],
                      counts=stats, inbound=inbound)
        stale = []
        for path, content in [(INDEX, self.sources[INDEX]), (CATALOG, dump(catalog)), (TOPICS, dump(result))]:
            output = self.root / path
            if not output.exists() or output.read_text(encoding="utf-8-sig") != content:
                stale.append(path)
                if write:
                    require(not output.is_symlink(), f"refuse symlink {path}")
                    output.write_text(content, encoding="utf-8", newline="\n")
        require(write or not stale, "stale index: " + ", ".join(stale))
        print(f"{len(docs)} Markdown, {len(items)} IDs; {stats}; updated {stale}")


def fail(error):
    raise error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--changed", nargs="+", metavar="PATH")
    args = parser.parse_args()
    lib = Library(ROOT)
    if args.changed:
        lib.changed(args.changed)
    else:
        lib.full(args.write)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError) as exc:
        sys.exit(f"Library: {exc}")
