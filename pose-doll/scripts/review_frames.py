#!/usr/bin/env python3
"""Review existing animation frames without generating images or changing sources."""
import argparse
import json
from pathlib import Path

from frames import gif, sheet
from pose2image import layout


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--images', nargs='+', required=True)
    ap.add_argument('--sequence', help='indexes, e.g. 0,1,2,1; defaults to input order')
    ap.add_argument('--fps', type=float, default=6)
    ap.add_argument('--out-dir', required=True)
    args = ap.parse_args()
    try:
        images = [Path(p).expanduser().resolve() for p in args.images]
        for p in images:
            if not p.is_file():
                raise ValueError(f'frame not found: {p}')
        seq = [int(x) for x in args.sequence.split(',')] if args.sequence is not None else list(range(len(images)))
        if not seq or any(i < 0 or i >= len(images) for i in seq):
            raise ValueError('sequence indexes must refer to the input images')
        if not 0 < args.fps <= 100:
            raise ValueError('fps must be between 0 and 100')
        root = Path(args.out_dir).expanduser().resolve()
        skill = Path(__file__).resolve().parent.parent
        if skill in root.parents or root == skill:
            raise ValueError('write the review outside the skill')
        outputs = [root / n for n in ('anim.gif', 'anim-64px.gif', 'anim-64px-x4.gif', 'sheet.jpg', 'review.json')]
        if set(images).intersection(outputs):
            raise ValueError('review outputs must not overwrite input frames')
        measured = [{'image': str(p), 'layout': layout(p)} for p in images]
        root.mkdir(parents=True, exist_ok=True)
        gifs = []
        for size in (256, 64):
            gifs += gif([images[i] for i in seq], root / ('anim.gif' if size == 256 else 'anim-64px.gif'), size, args.fps)
        sheet_path = sheet([('results', images)], [str(i) for i in range(len(images))], root / 'sheet.jpg')
        summary = {'sequence': seq, 'fps': args.fps, 'frames': measured, 'gifs': gifs, 'sheet': sheet_path}
        (root / 'review.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    except (OSError, ValueError) as exc:
        ap.exit(1, f'{exc}\n')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
