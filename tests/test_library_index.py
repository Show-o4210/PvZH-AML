"""Checks are read-only and use the public project tree."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import library_index as idx


class KnowledgeTests(unittest.TestCase):
    def example(self, **overrides):
        values = dict(id='assets.sprite.pivot', scope=['original canvas'],
                      status='verified', evidence=['tests/test_graphics.py'])
        values.update(overrides)
        return idx.metadata('<!-- knowledge '+json.dumps(values)+' -->\n# Test\n', 'test.md')

    def test_unique(self):
        item = self.example()
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            idx.register([item, item], {})

    def test_requires_header_and_id(self):
        with self.assertRaises(ValueError):
            idx.metadata('# No header', 'test.md')
        for value in ('A', '', '04.abc', 'assets.rc1.pivot', 'assets..pivot', 'assets.v7.name', None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.example(id=value)

    def test_status_scope_evidence(self):
        for changes in (dict(status='pass'), dict(scope=[]), dict(evidence=[]), dict(related='abc')):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.example(**changes)
        for state in idx.STATES:
            self.example(status=state)

    def test_alias_and_related(self):
        item = self.example(related=['assets.old'])
        with self.assertRaisesRegex(ValueError, 'unknown ID'):
            idx.register([item], {})
        idx.register([item], {'assets.old':item['id']})
        with self.assertRaisesRegex(ValueError, 'bad alias'):
            idx.register([item], {'assets.old':'assets.missing'})

    def test_heading_collisions_and_literals(self):
        found = idx.anchors('# Test!\n## Test!\n<a id="保留"></a>\n```\n# ignored\n```')
        self.assertEqual(found, {'test', 'test-1', '保留'})

    def test_reject_bad_files_and_fragments(self):
        lib = idx.Library(ROOT)
        for bad in ['../secret', 'knowledge/nothing.md', 'MAP.md#missing', 'C:/windows', '/root/file']:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                lib.check_target('README.md', bad)
        lib.check_target('README.md', 'MAP.md#贴图与动画')

    def test_broken_chapter_mapping(self):
        lib = idx.Library(ROOT)
        lib.legacy['chapters'] = {'missing':'assets.sprite.pivot'}
        with self.assertRaisesRegex(ValueError, 'missing target'):
            lib.validate([self.example()], set())

    def test_every_topic_reachable(self):
        lib = idx.Library(ROOT)
        mapped = {idx.target('MAP.md', v)[0] for v in idx.links(lib.read('MAP.md'))}
        pages = {p.relative_to(ROOT).as_posix() for p in (ROOT/'knowledge').rglob('*.md')}
        self.assertTrue(pages)
        self.assertFalse(pages - mapped)

    def test_incremental_checks_evidence_consumers(self):
        lib = idx.Library(ROOT)
        lib.changed(['tests/test_graphics.py'])
        self.assertIn('knowledge/assets/pivot.md', lib.sources)
        self.assertNotIn('文档总索引.md', lib.sources)
        self.assertNotIn('agents/verification-2026-10-11.md', lib.sources)


class PreservationTests(unittest.TestCase):
    def test_no_destructive_troubleshooting(self):
        for pattern in ('12.*/04.*md', '16.*/04.*md', '20.*/01.*md', '20.*/03.*md', '27.*/*.md'):
            files = list((ROOT/'Library-docs').glob(pattern))
            self.assertTrue(files)
            for path in files:
                src = path.read_text(encoding='utf-8-sig')
                with self.subTest(path=path.name):
                    self.assertIn('guides/save-safety.md', src)
                    self.assertNotRegex(src, r'(?i)(?:pm\s+(?:clear|uninstall)|adb\s+uninstall|rm\s+-rf|用卸载重装|卸载旧包再装|需卸载重装|卸载再安装)')

    def test_recovery_conditions(self):
        doc = (ROOT/'guides/save-safety.md').read_text(encoding='utf-8')
        for text in ('保存现场', 'Android 用户', '恢复条件', '无法恢复', '可丢弃', '关闭按钮', '原档'):
            self.assertIn(text, doc)


if __name__ == '__main__':
    unittest.main()
