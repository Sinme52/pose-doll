"""Standalone distributions must retain the shared runtime and platform metadata."""
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('skill_build', ROOT / 'build-zip.py')
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


class Packaging(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = {target: build.build_bytes(target) for target in ('claude', 'chatgpt')}
        cls.packages = {target: dict(build.entries(data)) for target, data in cls.data.items()}

    def test_shared_sources_have_one_owner(self):
        self.assertFalse((ROOT / 'chatgpt/pose-doll/scripts').exists())
        self.assertFalse((ROOT / 'chatgpt/pose-doll/LICENSE').exists())
        a, b = self.packages['claude'], self.packages['chatgpt']
        shared = [name for name in a if name.startswith('pose-doll/scripts/')]
        self.assertGreater(len(shared), 40)
        for name in shared:
            self.assertEqual(a[name], b[name], name)
        self.assertEqual(a['pose-doll/LICENSE'], b['pose-doll/LICENSE'])

    def test_platform_metadata_and_helpers_are_selected(self):
        a, b = self.packages['claude'], self.packages['chatgpt']
        self.assertNotEqual(a['pose-doll/SKILL.md'], b['pose-doll/SKILL.md'])
        self.assertIn('pose-doll/agents/openai.yaml', b)
        self.assertNotIn('pose-doll/agents/openai.yaml', a)
        for name in build.CHATGPT_HELPERS:
            self.assertIn('pose-doll/' + name, b)
            self.assertNotIn('pose-doll/' + name, a)

    def test_both_archives_are_reproducible_and_exclude_development_files(self):
        for target in self.data:
            self.assertEqual(self.data[target], build.build_bytes(target))
            for name in self.packages[target]:
                parts = Path(name).parts
                self.assertEqual(parts[0], 'pose-doll')
                self.assertNotIn('test', parts)
                self.assertNotIn('__pycache__', parts)
                self.assertNotIn('..', parts)
                self.assertFalse(name.endswith('.pyc'))

    def test_bundles_run_from_an_isolated_directory(self):
        for target in self.data:
            with tempfile.TemporaryDirectory(prefix='pose-doll-bundle-') as tmp:
                stage = build.stage_skill(self.data[target], tmp)
                for command in ([sys.executable, str(stage / 'scripts/frames.py'), '--help'],
                                ['node', str(stage / 'scripts/render.mjs'), '--help']):
                    result = subprocess.run(command, cwd=tmp, capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertTrue(result.stdout.strip(), f'CLI did not execute: {command}')
                if target == 'chatgpt':
                    for script in ('chatgpt_request.py', 'review_frames.py'):
                        result = subprocess.run([sys.executable, str(stage / 'scripts' / script), '--help'],
                                                cwd=tmp, capture_output=True, text=True)
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertTrue(result.stdout.strip(), f'CLI did not execute: {script}')

    def test_stage_matches_zip_and_can_be_refreshed(self):
        with tempfile.TemporaryDirectory() as tmp:
            stage = build.stage_skill(self.data['chatgpt'], tmp)
            first = {p.relative_to(stage).as_posix(): p.read_bytes() for p in stage.rglob('*') if p.is_file()}
            build.stage_skill(self.data['claude'], tmp)
            second = {p.relative_to(stage).as_posix(): p.read_bytes() for p in stage.rglob('*') if p.is_file()}
            self.assertIn('agents/openai.yaml', first)
            self.assertNotIn('agents/openai.yaml', second)
            self.assertEqual({'pose-doll/' + name: data for name, data in second.items()}, self.packages['claude'])

    def test_stage_preserves_user_edits_and_unknown_folders(self):
        with tempfile.TemporaryDirectory() as tmp:
            stage = build.stage_skill(self.data['chatgpt'], tmp)
            changed = stage / 'SKILL.md'
            changed.write_text('user edit', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'changed'):
                build.stage_skill(self.data['claude'], tmp)
            self.assertEqual(changed.read_text(), 'user edit')
        with tempfile.TemporaryDirectory() as tmp:
            stage = Path(tmp) / 'pose-doll'
            stage.mkdir()
            (stage / 'keep.txt').write_text('keep')
            with self.assertRaisesRegex(ValueError, 'not generated'):
                build.stage_skill(self.data['chatgpt'], tmp)
            self.assertTrue((stage / 'keep.txt').exists())

    def test_stage_cannot_overwrite_sources(self):
        with self.assertRaisesRegex(ValueError, 'outside'):
            build.stage_skill(self.data['chatgpt'], ROOT)
        with self.assertRaisesRegex(ValueError, 'outside'):
            build.stage_skill(self.data['chatgpt'], ROOT / 'chatgpt')

    def test_incomplete_source_and_duplicate_runtime_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, 'incomplete'):
                build.build_bytes('chatgpt', Path(tmp))
            (Path(tmp) / 'chatgpt/pose-doll/scripts').mkdir(parents=True)
            with self.assertRaisesRegex(ValueError, 'remove the ChatGPT copy'):
                build.build_bytes('chatgpt', Path(tmp))


if __name__ == '__main__':
    unittest.main()
