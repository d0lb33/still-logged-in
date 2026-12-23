"""Compare matched, ungraded drive captures from tools/sandbox.sh --compare."""
from pathlib import Path
import argparse
import subprocess

import numpy as np


def face(path):
    # Fixed crop on Sam's dialogue close-up. Decode in presentation order.
    data = subprocess.check_output([
        'ffmpeg', '-v', 'error', '-i', str(path), '-an', '-vf', 'scale=320:360',
        '-pix_fmt', 'gray', '-f', 'rawvideo', '-'
    ])
    frames = np.frombuffer(data, np.uint8).reshape(-1, 360, 320)
    return frames[:, 55:245, 94:238].astype(np.float32)


def compare(reference, path):
    candidate = face(path)
    if reference.shape != candidate.shape:
        raise ValueError(f'Mismatched capture lengths for {path}')
    series = candidate.mean(axis=(1, 2))
    correlation = np.corrcoef(reference.mean(axis=(1, 2)), series)[0, 1]
    error = np.abs(reference - candidate).mean()
    change = np.abs(np.diff(candidate, axis=0)).mean(axis=(1, 2))
    print(f'{path.name}  frames={len(series)}  luma MAE={error:.3f}/255  '
          f'brightness correlation={correlation:.3f}  peak interframe MAE={change.max():.3f}/255')
    return error, correlation


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--previous', type=Path, help='Optional previous C++ s.clock clip')
    parser.add_argument('--directory', type=Path,
                        default=Path(__file__).resolve().parents[1] / 'build/sandbox')
    args = parser.parse_args()
    swift = face(args.directory / 'swift-drive.mp4')
    if args.previous:
        print('Previous')
        compare(swift, args.previous)
    print('Current')
    mae, correlation = compare(swift, args.directory / 'cpp-drive.mp4')
    # Catch a missing shadow pass or a phase error. This is a lighting
    # regression check for the recorded take, not a visual quality score.
    if len(swift) != 370 or not (mae < 4 and correlation > .90):
        raise SystemExit('Check studio lamp selection, exposure and capture timing.')
