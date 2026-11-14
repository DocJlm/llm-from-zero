"""Read and validate a downloaded Lab171 payload using its external frame count and mode."""
import argparse
from pathlib import Path
from run import unpack


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', type=Path)
    parser.add_argument('--frames', type=int, required=True)
    parser.add_argument('--mode', choices=('rank', 'fields'), required=True)
    args = parser.parse_args()
    frames = unpack(args.path.read_bytes(), args.frames, args.mode)
    print(f'{len(frames)} frames')
    if frames:
        print(f'First semantic ID: {frames[0][0]}; first acoustic ID: {frames[0][1]}')
