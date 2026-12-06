#!/usr/bin/env python3
"""Validate the distributable ChatGPT skill's metadata and local documentation links."""
import re
from pathlib import Path

import yaml

SKILL = Path(__file__).resolve().parent / 'pose-doll'


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skill-dir', type=Path, default=SKILL,
                        help='metadata source or an assembled, standalone skill folder')
    parser.add_argument('--standalone', action='store_true', help='also require the assembled runtime')
    args = parser.parse_args()
    skill = args.skill_dir.resolve()
    text = (skill / 'SKILL.md').read_text(encoding='utf-8')
    match = re.match(r'^---\n(.*?)\n---', text, re.S)
    assert match, 'SKILL.md needs YAML frontmatter'
    meta = yaml.safe_load(match[1])
    assert set(meta) == {'name', 'description'}
    assert meta['name'] == 'pose-doll' and isinstance(meta['description'], str) and meta['description'].strip()
    assert len(text.splitlines()) < 500
    for target in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)', text):
        if '://' not in target:
            assert (skill / target).is_file(), f'missing reference: {target}'
    ui = yaml.safe_load((skill / 'agents/openai.yaml').read_text(encoding='utf-8'))['interface']
    assert all(isinstance(ui[k], str) and ui[k].strip() for k in ('display_name', 'short_description', 'default_prompt'))
    assert 25 <= len(ui['short_description']) <= 64
    assert '$pose-doll' in ui['default_prompt']
    if args.standalone:
        for name in ('LICENSE', 'scripts/render.mjs', 'scripts/frames.py', 'scripts/pose2image.py',
                     'scripts/chatgpt_request.py', 'scripts/review_frames.py',
                     'scripts/node_modules/three/build/three.module.js'):
            assert (skill / name).is_file(), f'missing runtime file: {name}'
    print('ChatGPT skill metadata and references are valid')


if __name__ == '__main__':
    main()
