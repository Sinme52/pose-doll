"""Native image requests and review artifacts, without network or image generation."""
import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import chatgpt_request as native
import review_frames
from PIL import Image, ImageDraw


class NativeRequest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        for name in ('hero.png', 'run.pose.png', 'stand.png'):
            Image.new('RGBA', (64, 64), (50, 100, 150, 255)).save(self.root / name)
        self.sidecar = self.root / 'run.pose.json'
        self.data = {'description': 'Right knee raised on picture-left.', 'pose': {'props': [{'type': 'sword'}]},
                     'render': {'style': 'color', 'model': None}, 'warnings': ['check stride']}
        self.write_sidecar()

    def write_sidecar(self):
        self.sidecar.write_text(json.dumps(self.data), encoding='utf-8')

    def test_native_request_keeps_roles_order_and_transparency(self):
        result = native.build_request(self.root / 'hero.png', self.sidecar, consistency=self.root / 'stand.png')
        args = result['tool_args']
        self.assertEqual(args['referenced_image_paths'], [str(self.root / p) for p in ('hero.png', 'run.pose.png', 'stand.png')])
        self.assertTrue(args['transparent_background'])
        self.assertIn('IMAGE 3', args['prompt'])
        self.assertIn('Right knee raised', args['prompt'])
        self.assertIn('stand-ins', args['prompt'])
        self.assertEqual(result['warnings'], ['check stride'])
        self.assertNotIn('quality', args)
        self.assertNotIn('model', args)

    def test_plain_and_rigged_prompts_use_render_metadata(self):
        self.data['render']['style'] = 'plain'
        self.write_sidecar()
        args = native.build_request(self.root / 'hero.png', self.sidecar, background='opaque')['tool_args']
        self.assertNotIn('BLUE limbs', args['prompt'])
        self.assertNotIn('IMAGE 3', args['prompt'])
        self.assertFalse(args['transparent_background'])
        self.data['render']['model'] = 'hero.glb'
        self.write_sidecar()
        args = native.build_request(self.root / 'hero.png', self.sidecar)['tool_args']
        self.assertIn('rough 3D render of the SAME character', args['prompt'])

    def test_missing_image_or_invalid_sidecar_fails(self):
        with self.assertRaisesRegex(ValueError, 'image not found'):
            native.build_request(self.root / 'missing.png', self.sidecar)
        self.data = {'joints': {}}
        self.write_sidecar()
        with self.assertRaisesRegex(ValueError, 'sidecar'):
            native.build_request(self.root / 'hero.png', self.sidecar)

    def test_cli_writes_request_and_refuses_source_overwrite(self):
        script = Path(native.__file__)
        out = self.root / 'request.json'
        cmd = [sys.executable, str(script), '--character', str(self.root / 'hero.png'), '--sidecar', str(self.sidecar)]
        result = subprocess.run(cmd + ['--out', str(out)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(out.read_text())['kind'], 'chatgpt-image-request')
        before = self.sidecar.read_bytes()
        result = subprocess.run(cmd + ['--out', str(self.sidecar)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.sidecar.read_bytes(), before)


class Review(unittest.TestCase):
    def test_cli_produces_playback_and_layout_without_changing_sources(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            paths = []
            for i, x in enumerate((10, 30, 50)):
                path = root / f'{i}.png'
                image = Image.new('RGBA', (80, 80), (0, 0, 0, 0))
                ImageDraw.Draw(image).rectangle((x, 10, x + 10, 70), fill=(180, 50, 50, 255))
                image.save(path)
                paths.append(path)
            before = [p.read_bytes() for p in paths]
            out = root / 'review'
            argv = ['review_frames.py', '--images', *map(str, paths), '--sequence', '0,1,2,1', '--out-dir', str(out)]
            with mock.patch.object(sys, 'argv', argv), contextlib.redirect_stdout(io.StringIO()):
                review_frames.main()
            summary = json.loads((out / 'review.json').read_text())
            self.assertEqual(summary['sequence'], [0, 1, 2, 1])
            self.assertEqual(summary['frames'][0]['layout']['bbox'], [10, 10, 21, 71])
            with Image.open(out / 'anim.gif') as anim:
                self.assertEqual(anim.n_frames, 4)
            self.assertTrue((out / 'anim-64px-x4.gif').is_file())
            self.assertTrue((out / 'sheet.jpg').is_file())
            self.assertEqual([p.read_bytes() for p in paths], before)
            invalid = argv.copy()
            invalid[invalid.index('0,1,2,1')] = '3,0'
            with mock.patch.object(sys, 'argv', invalid), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):
                    review_frames.main()


if __name__ == '__main__':
    unittest.main()
