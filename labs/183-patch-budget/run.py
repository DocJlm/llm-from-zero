"""Count image patches with an integer-grid search. Dimensions are always height, width."""
import argparse
from fractions import Fraction
import json

CASES = {
    'stamp': (64, 64), 'label': (80, 320), 'thin-label': (48, 320),
    'square': (256, 256), 'one-extra-pixel': (257, 256),
    'ledger': (384, 640), 'turned-ledger': (640, 384),
    'wide': (720, 1280), 'poster': (1080, 1920), 'portrait': (1920, 1080),
}
LIMITS = (2048, 3600)


def plan(height, width, maximum):
    """Largest common scale that fits a rectangle in the chosen cell budget."""
    patch = 16
    raw = max(1, (height // patch) * (width // patch))
    budget = min(max(raw, 256), maximum)
    # Scale here is measured in cells per original pixel. The processor searches
    # up to 100x in pixel space. Enumerate integer row capacities independently.
    scale = Fraction(0)
    for rows in range(1, budget + 1):
        columns = budget // rows
        possible = min(Fraction(rows, height), Fraction(columns, width))
        scale = max(scale, possible)
    scale = min(scale, Fraction(100, patch))

    def cells(pixels):
        length = pixels * scale
        return -(-length.numerator // length.denominator)

    rows, columns = cells(height), cells(width)
    valid = rows * columns
    return dict(height=height, width=width, maximum=maximum, floored_cells=raw,
                budget=budget, rows=rows, columns=columns, valid=valid,
                padding=maximum-valid, resized_pixels=[rows*patch, columns*patch])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='按原图长宽计算有效图块与补齐行数')
    parser.add_argument('--case', choices=CASES, default='thin-label')
    parser.add_argument('--maximum', choices=LIMITS, type=int, default=3600)
    args = parser.parse_args()
    print(json.dumps(plan(*CASES[args.case], args.maximum), indent=2))
