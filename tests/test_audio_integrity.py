"""Synthetic banks, real disk, optional real UnityFS. No game media or converters."""
from contextlib import ExitStack, redirect_stdout
from importlib.util import find_spec, module_from_spec, spec_from_file_location
import io
import os
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import patch

AUDIO = Path(__file__).resolve().parents[1] / "tools" / "audio-tool"


def load(name):
    spec = spec_from_file_location(name, AUDIO / (name + ".py"))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bank = load("repack_bnk")
with patch.dict(sys.modules, repack_bnk=bank):
    pipeline = load("pipeline")


def chunk(name, payload):
    return struct.pack("<4sI", name, len(payload)) + payload


HEADER = chunk(b"BKHD", struct.pack("<5I", 132, 1234, 0, 0, 2))
HIRC = chunk(b"HIRC", bytes(4))


def fixture(a=b"abc", b=b"XYZ!", *, pad=b"\0", tail=b""):
    prefix = a + pad * (-len(a) % 16)
    index = struct.pack("<6I", 42, 0, len(a), 7, len(prefix), len(b))
    return HEADER + chunk(b"DIDX", index) + chunk(b"DATA", prefix + b + tail)


def bundle(*items):
    """Uncompressed UnityFS 6, one CAB, generated TextAssets with aligned fields."""
    pack = struct.pack

    def align(value, step=4):
        return value + bytes(-len(value) % step)

    def field(value):
        return align(pack("<i", len(value)) + value)

    version = b"2018.4.36f1\0"
    meta = version + pack("<i?ii?h16xi", 13, False, 1, 49, False, -1, len(items))
    data = b""
    for i, (name, payload) in enumerate(items, 1):
        row = field(name) + field(payload)
        meta = align(meta) + pack("<qiii", i, len(data), len(row), 0)
        data += align(row, 8)
    meta += bytes(9)
    start = (20 + len(meta) + 15) // 16 * 16
    header = pack(">IIII4x", len(meta), start + len(data), 17, start)
    cab = align(header + meta, 16) + data
    n = len(cab)
    info = pack(">16xIIIHIQQI", 1, n, n, 0, 1, 0, n, 4) + b"fixture.assets\0"
    prefix = b"UnityFS\0" + pack(">I", 6) + b"5.x.x\0" + version
    return prefix + pack(">QIII", len(prefix) + 20 + len(info) + n, len(info), len(info), 64) + info + cab


class AudioIntegrity(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(redirect_stdout(io.StringIO()))
        self.root = stack.enter_context(bank.staging_dir())
        self.src = self.root / "source"
        self.out = self.root / "output"
        self.src.write_bytes(fixture())

    def test_original_four_chunk_reproducer(self):
        source = (chunk(b"BKHD", bytes(16)) + chunk(b"DIDX", struct.pack("<III", 7, 0, 4))
                  + chunk(b"DATA", b"abcd") + HIRC)
        self.src.write_bytes(source)
        bank.repack_bank(self.src, self.root, self.out)
        self.assertEqual(self.src.read_bytes(), source)
        self.assertEqual(self.out.read_bytes(), source)
        self.assertEqual(list(bank.parse_bank(source)), ["BKHD", "DIDX", "DATA", "HIRC"])

    def test_extra_chunks_odd_sizes_and_unknown(self):
        suffix = HIRC + chunk(b"STID", b"123") + chunk(b"STMG", b"") + chunk(b"ENVS", b"!")
        unknown = chunk(b"Xx99", b"?")
        for data in (fixture() + HIRC, fixture() + unknown,
                     HEADER + unknown + fixture()[len(HEADER):] + suffix):
            with self.subTest(length=len(data)):
                self.assertEqual(bank.rebuild_bank(data, {7: b"XYZ!"}), data)
                for value in (b"1234", b"foo"):
                    with self.assertRaisesRegex(ValueError, "附加块"):
                        bank.rebuild_bank(data, {7: value}, standalone=True)

    def test_malformed_chunks(self):
        source = fixture()
        for bad in (source[:-1], source + b"\0", source + b"TAIL" + b"\xff" * 4,
                    source + HEADER, source + HIRC * 2, source[len(HEADER):],
                    HEADER + chunk(b"DIDX", bytes(13)) + chunk(b"DATA", b"0"),
                    HEADER + chunk(b"DATA", b"1"), HEADER + HIRC):
            with self.subTest(length=len(bad)), self.assertRaises(ValueError):
                bank.rebuild_bank(bad, {})

    def test_malformed_media(self):
        for pos, val in ((0, 7), (1, 0xFFFFFFFF), (2, 0), (4, 1), (5, 6)):
            bad = bytearray(fixture())
            struct.pack_into("<I", bad, len(HEADER) + 8 + pos * 4, val)
            self.src.write_bytes(bad)
            with self.subTest(field=pos), self.assertRaises(ValueError):
                bank.extract_bank(self.src, self.out)
            self.assertFalse(self.out.exists())

    def test_equal_length_preserves_gaps_and_tail(self):
        source = fixture(pad=b"a", tail=b"\x9c!")
        self.assertEqual(bank.rebuild_bank(source, {42: b"\xff\0c"}),
                         fixture(b"\xff\0c", pad=b"a", tail=b"\x9c!"))
        for bad in (fixture(pad=b"z"), fixture(tail=b"\0")):
            with self.assertRaises(ValueError):
                bank.rebuild_bank(bad, {7: b"changed"}, standalone=True)

    def test_longer_shorter_and_multiple(self):
        long = bytes(range(40))
        changed = bank.rebuild_bank(fixture(), {42: long}, standalone=True)
        self.assertEqual(changed, fixture(long))
        self.assertEqual(bank.rebuild_bank(changed, {42: b"abc"}, standalone=True), fixture())
        self.assertEqual(bank.rebuild_bank(changed, {42: b"abc", 7: long}, standalone=True),
                         fixture(b"abc", long))

    def test_external_lengths_require_isolation(self):
        with self.assertRaisesRegex(ValueError, "HIRC"):
            bank.rebuild_bank(fixture(), {42: b'longer'})
        (self.root / "Global_Data.bnk").write_bytes(HEADER + HIRC)
        with self.assertRaisesRegex(ValueError, "Global_Data"):
            bank.repack_bank(self.src, self.root, self.out, standalone=True,
                             replacements={42: b"longer"})
        self.assertFalse(self.out.exists())

    def test_unknown_header_or_media(self):
        other = fixture().replace(struct.pack("<I", 132), struct.pack("<I", 150), 1)
        extended = chunk(b"BKHD", HEADER[8:] + b"abcd") + fixture()[len(HEADER):]
        self.assertEqual(bank.rebuild_bank(other, {}), other)
        for source, updates in ((other, {42: b"def"}), (extended, {42: b"def"}),
                                (fixture(), {5: b"x"}), (fixture(), {7: b""})):
            with self.assertRaises(ValueError):
                bank.rebuild_bank(source, updates, standalone=True)

    def test_unbound_wem_folder_never_implicitly_reused(self):
        with self.assertRaises(FileNotFoundError):
            bank.repack_bank(self.src, self.root / "missing", self.out)
        self.assertFalse(self.out.exists())
        (self.root / "wem").mkdir()
        (self.root / "wem/42.wem").write_bytes(b"old")
        with self.assertRaisesRegex(ValueError, "无对应映射"):
            bank.repack_bank(self.src, self.root, self.out)
        self.assertFalse(self.out.exists())
        bank.repack_bank(self.src, self.root, self.out, replacements={7: b"next"})
        self.assertEqual(self.out.read_bytes(), fixture(b"abc", b"next"))

    def test_manual_extraction_missing_media_and_wrong_source(self):
        project = self.root / "project"
        bank.extract_bank(self.src, project)
        with self.assertRaises(FileExistsError):
            bank.extract_bank(self.src, project)
        (project / "wem/42.wem").write_bytes(b"123")
        (project / "wem/7.wem").unlink()
        bank.repack_bank(self.src, project, self.out)
        self.assertEqual(self.out.read_bytes(), fixture(b"123"))
        self.src.write_bytes(fixture(b"456"))
        with self.assertRaisesRegex(ValueError, "摘要"):
            bank.repack_bank(self.src, project, self.root / "wrong")

    def test_path_conflicts(self):
        os.link(self.src, self.out)
        other = self.root / "other"
        other.write_bytes(b"keep")
        for dest in (self.src, self.out, other, self.root / ".." / self.root.name / "source"):
            with self.assertRaises(FileExistsError):
                bank.repack_bank(self.src, self.root, dest, replacements={42: b"123"})
        self.assertEqual(self.src.read_bytes(), fixture())
        self.assertEqual(other.read_bytes(), b"keep")

    def test_failure_before_publication(self):
        for failure in (patch.object(bank.os, "fsync", side_effect=OSError("full")),
                        patch.object(bank, "parse_bank", side_effect=ValueError("verification"))):
            with failure, self.assertRaises((OSError, ValueError)):
                bank.repack_bank(self.src, self.root, self.out)
            self.assertEqual(list(self.root.iterdir()), [self.src])
            self.assertEqual(self.src.read_bytes(), fixture())

    def test_other_writer_wins_publication(self):
        link = os.link

        def race(path, dest):
            dest.write_bytes(b"other")
            link(path, dest)

        with patch.object(bank.os, "link", side_effect=race), self.assertRaises(FileExistsError):
            bank.repack_bank(self.src, self.root, self.out)
        self.assertEqual(self.out.read_bytes(), b"other")
        self.assertEqual(self.src.read_bytes(), fixture())

    def test_project_and_sequence_conflicts(self):
        for name in ("../other", "x\\y", ".", "folder/name"):
            with self.assertRaises(ValueError):
                pipeline.project_dir_name("dummy", {"name": name}, 1)
        for name in ("1.wav", "001.ogg"):
            (self.root / name).write_bytes(b"!")
        with self.assertRaises(ValueError):
            pipeline.scan_replace_files(self.root)

    def test_two_projects_with_same_basename(self):
        extracted = self.root / "extracted"
        inputs = self.root / "replace"
        a, b = [extracted / source / "audio" for source in ("A", "B")]
        for project in (a, b):
            project.mkdir(parents=True)
            (project / "manifest.json").touch()
        for dest in (inputs / "audio", inputs / "A/audio"):
            dest.mkdir(parents=True)
            (dest / "001.wav").touch()
        with patch.multiple(pipeline, OUTPUT_EXTRACTED=str(extracted), INPUT_REPLACE=str(inputs)):
            self.assertEqual(pipeline.resolve_replace_dir(a), str(inputs / "A/audio"))
            self.assertIsNone(pipeline.resolve_replace_dir(b))

    @unittest.skipUnless(find_spec("UnityPy"), "optional UnityPy dependency missing")
    def test_standalone_resize_and_bundle_import(self):
        self.src.write_bytes(bundle((b"fixture", fixture())))
        longer = b"*\x80" * 30
        bank.repack_bank(self.src, self.root, self.out, replacements={42: longer}, standalone=True)
        self.assertEqual(bank.get_original_bank_data(self.out)[0], fixture(longer))
        payload = self.root / "short.bnk"
        payload.write_bytes(fixture())
        restored = self.root / "restored"
        bank.import_bank_bytes(self.out, payload, restored, standalone=True)
        self.assertEqual(bank.get_original_bank_data(restored)[0], fixture())

    @unittest.skipUnless(find_spec("UnityPy"), "optional UnityPy dependency missing")
    def test_multiple_banks_and_unrelated_objects(self):
        raw = bundle((b"A", fixture()), (b"B", fixture(b"old")), (b"plain", b"\xff!"))
        self.src.write_bytes(raw)
        a, b = bank.iter_bkhd_banks(self.src)
        for info in (None, {"path_id": 5}, dict(b[1], cab="other")):
            with self.assertRaises(ValueError):
                bank.get_original_bank_data(self.src, info, interactive=False)
        modified = self.root / "b.bnk"
        modified.write_bytes(fixture(b"new"))
        bank.import_bank_bytes(self.src, modified, self.out, b[1])
        self.assertEqual(bank.iter_bkhd_banks(self.out), [a, (fixture(b"new"), b[1])])
        self.assertEqual(self.src.read_bytes(), raw)
        modified.write_bytes(fixture(b"longer"))
        with self.assertRaisesRegex(ValueError, "多银行"):
            bank.import_bank_bytes(self.src, modified, self.root / "multi", b[1], standalone=True)

    @unittest.skipUnless(find_spec("UnityPy"), "optional UnityPy dependency missing")
    def test_import_export_noop_and_incompatible(self):
        raw = bundle((b"test", fixture() + HIRC))
        self.src.write_bytes(raw)
        export = self.root / "export"
        info = bank.export_bank_bytes(self.src, export)
        self.assertEqual(export.read_bytes(), fixture() + HIRC)
        bank.import_bank_bytes(self.src, export, self.out, info)
        self.assertEqual(self.out.read_bytes(), raw)
        for bad in (fixture(), fixture()[:-1], fixture(b"New") + HIRC):
            export.write_bytes(bad)
            with self.assertRaises(ValueError):
                bank.import_bank_bytes(self.src, export, self.root / "bad", info)
        self.assertEqual(self.src.read_bytes(), raw)

    @unittest.skipUnless(find_spec("UnityPy"), "optional UnityPy dependency missing")
    def test_pipeline_independent_runs_failed_conversion_and_stale_cache(self):
        self.src.write_bytes(bundle((b"audio", fixture())))
        raw, info = bank.get_original_bank_data(self.src)
        extracted = self.root / "extracted"
        project = extracted / "audio"
        incoming = self.root / "replace"
        incoming.mkdir()
        output = self.root / "result"
        built = output / "audio_modified"
        with patch.object(pipeline, "decode_wem_dir"):
            pipeline.extract_bank_to_project(raw, info, self.src, project, "")
            with self.assertRaises(FileExistsError):
                pipeline.extract_bank_to_project(raw, info, self.src, project, "")
        # Even if a previous tool left a changed WEM, it must not enter this run.
        (project / "wem/001.wem").write_bytes(b"stale")
        with self.assertRaisesRegex(ValueError, "pipeline.py build"):
            bank.repack_bank(self.src, project, self.out)
        before = {f: f.read_bytes() for f in project.rglob("*") if f.is_file()}

        def convert(wavs, destination, *_):
            for wav in wavs:
                (Path(destination) / Path(wav).with_suffix(".wem").name).write_bytes(Path(wav).read_bytes())

        def normalize(_, source, destination, config):
            Path(destination).write_bytes(Path(source).read_bytes())

        with patch.multiple(pipeline, INPUT_AB=str(self.root), INPUT_REPLACE=str(incoming),
                            OUTPUT_EXTRACTED=str(extracted), OUTPUT_MODIFIED=str(output),
                            preflight_build=lambda _: ("", ""), normalize_audio=normalize,
                            run_zsound2wem=convert):
            first = incoming / "001.wav"
            first.write_bytes(b"new")
            self.assertEqual(pipeline.cmd_build(), 0)
            self.assertEqual(bank.get_original_bank_data(built)[0], fixture(b"new"))
            with self.assertRaises(FileExistsError):
                pipeline.cmd_build()
            built.rename(self.root / "first")
            first.unlink()
            (incoming / "002.wav").write_bytes(b"next")
            with patch.object(pipeline, "run_zsound2wem"), self.assertRaises(RuntimeError):
                pipeline.cmd_build()
            self.assertFalse(built.exists())
            self.assertEqual(pipeline.cmd_build(), 0)
            self.assertEqual(bank.get_original_bank_data(built)[0], fixture(b"abc", b"next"))
        self.assertEqual({f: f.read_bytes() for f in project.rglob("*") if f.is_file()}, before)


if __name__ == "__main__":
    unittest.main()
