#!/usr/bin/env python3
"""Validate the distributable ChatGPT skill's metadata and local documentation links."""
import re
from pathlib import Path

import yaml

SKILL = Path(__file__).resolve().parent / 'pose-doll'


def main():
    text = (SKILL / 'SKILL.md').read_text(encoding='utf-8')
    match = re.match(r'^---\n(.*?)\n---', text, re.S)
    assert match, 'SKILL.md needs YAML frontmatter'
    meta = yaml.safe_load(match[1])
    assert set(meta) == {'name', 'description'}
    assert meta['name'] == 'pose-doll' and isinstance(meta['description'], str) and meta['description'].strip()
    assert len(text.splitlines()) < 500
    for target in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)', text):
        if '://' not in target:
            assert (SKILL / target).is_file(), f'missing reference: {target}'
    ui = yaml.safe_load((SKILL / 'agents/openai.yaml').read_text(encoding='utf-8'))['interface']
    assert all(isinstance(ui[k], str) and ui[k].strip() for k in ('display_name', 'short_description', 'default_prompt'))
    assert 25 <= len(ui['short_description']) <= 64
    assert '$pose-doll' in ui['default_prompt']
    print('ChatGPT skill metadata and references are valid')


if __name__ == '__main__':
    main()
