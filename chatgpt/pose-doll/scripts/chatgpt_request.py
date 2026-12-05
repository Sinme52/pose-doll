#!/usr/bin/env python3
"""Prepare a native image-tool request from a rendered pose; never call an API."""
import argparse
import json
from pathlib import Path

from pose2image import build_prompt


def image_path(value):
    path = Path(value).expanduser().resolve()
    if not path.is_file():
        raise ValueError(f'image not found: {path}')
    if path.suffix.lower() not in {'.png', '.jpg', '.jpeg', '.webp'}:
        raise ValueError(f'unsupported image extension: {path}')
    return path


def build_request(character, sidecar, *, consistency=None, background='transparent', extra=''):
    sidecar = Path(sidecar).expanduser().resolve()
    data = json.loads(sidecar.read_text(encoding='utf-8'))
    if not isinstance(data, dict) or not isinstance(data.get('description'), str) or not data['description'].strip():
        raise ValueError('sidecar must be a render.mjs result with a nonempty description')
    pose, render = data.get('pose'), data.get('render')
    if not isinstance(pose, dict) or not isinstance(render, dict):
        raise ValueError('sidecar must include pose and render objects from render.mjs')
    refs = [image_path(character), image_path(sidecar.with_suffix('.png'))]
    if consistency:
        refs.append(image_path(consistency))
    prompt = build_prompt(data['description'], rig=bool(render.get('model')),
                          style=render.get('style', 'color'), extra=extra, background=background,
                          has_props=bool(pose.get('props')), consistency=bool(consistency))
    return {
        'kind': 'chatgpt-image-request',
        'source_sidecar': str(sidecar),
        'input_roles': ['character appearance', 'target pose and camera'] +
                       (['appearance consistency only; do not copy the pose'] if consistency else []),
        'warnings': data.get('warnings') or [],
        'tool_args': {'prompt': prompt, 'referenced_image_paths': [str(p) for p in refs],
                      'transparent_background': background == 'transparent'},
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--character', required=True)
    ap.add_argument('--sidecar', required=True, help='render.mjs sidecar beside its .png')
    ap.add_argument('--consistency')
    ap.add_argument('--background', choices=('transparent', 'opaque', 'auto'), default='transparent')
    ap.add_argument('--extra', default='')
    ap.add_argument('--out', help='request JSON; defaults to <sidecar>.chatgpt-request.json')
    args = ap.parse_args()
    try:
        request = build_request(args.character, args.sidecar, consistency=args.consistency,
                                background=args.background, extra=args.extra)
        out = Path(args.out).expanduser().resolve() if args.out else Path(request['source_sidecar']).with_suffix('.chatgpt-request.json')
        protected = [Path(request['source_sidecar'])] + [Path(p) for p in request['tool_args']['referenced_image_paths']]
        if out in protected:
            raise ValueError('output must not overwrite a source image or its sidecar')
        if Path(__file__).resolve().parent.parent in out.parents:
            raise ValueError('write the request in the working directory, outside the skill')
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(request, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    except (OSError, ValueError, TypeError) as exc:
        ap.exit(1, f'{exc}\n')
    print(json.dumps({'ok': True, 'request': str(out), **request}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
