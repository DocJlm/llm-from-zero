"""Independent arithmetic on explicitly transcribed report examples, not a model evaluation."""
from datetime import date, datetime, timezone
from decimal import Decimal, localcontext
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'research/resolution-qwen2-paper-arithmetic-v1.json'


def identity(path):
    data = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(data),
                sha256=hashlib.sha256(data).hexdigest())


def main():
    assert not OUTPUT.exists(), 'Preserve the saved record; use a new revision for changed inputs.'
    cases = []

    def check(name, actual, expected, source):
        assert actual == expected, (name, actual, expected)
        cases.append(dict(name=name, actual=actual, expected=expected, source=source, passed=True))

    check('224_square_visual_content', (224 // 14) ** 2 // 4, 64, 'p4')
    check('224_square_with_two_boundaries', (224 // 14) ** 2 // 4 + 2, 66, 'p4')
    for width, height, expected in [(1092, 8204, 11427), (224, 28, 8), (1260, 700, 1125)]:
        assert width % 28 == height % 28 == 0
        check(f'figure2_{width}x{height}', (width // 28) * (height // 28), expected, 'p4 Figure2')
    check('figure2_video_spatial_positions', (336 // 28) * (644 // 28), 276, 'p4 Figure2')
    check('figure2_video_inferred_time_groups_not_sampler_result', 2208 // 276, 8, 'p4 Figure2')
    check('ablation_min_pixels', 100 * 28 * 28, 78400, 'p14 Table7 protocol')
    check('ablation_max_pixels', 16384 * 28 * 28, 12845056, 'p14 Table7 protocol')
    check('long_screenshot_original_pixels', 1792 * 14400, 25804800, 'p40 Figure21')
    check('dynamic_average_saves_vs3136', 3136 - 1924, 1212, 'p14 Table7; average count only')
    check('dynamic_average_uses_more_vs1600', 1924 - 1600, 324, 'p14 Table7; average count only')
    check('birthday_day_difference_same_year', (date(2024, 9, 17) - date(2024, 6, 24)).days, 85, 'p37 Figure18')
    check('september_endpoint_difference', (date(2024, 9, 17) - date(2024, 9, 1)).days, 16,
          'p37 wording:17 is inclusive count, not this endpoint difference')
    check('cuboid_area_cm2', 2 * (4 * 2 + 4 * 3 + 2 * 3), 52, 'p33 Figure15')
    check('cuboid_volume_cm3', 4 * 2 * 3, 24, 'p33 Figure15')
    check('cube_area_dm2', 6 * 3 ** 2, 54, 'p33 Figure15')
    check('cube_volume_dm3', 3 ** 3, 27, 'p33 Figure15')
    image_a = [39.2, 58.6, 36.7, 54.5, 82.5, 68.0, 50.8, 71.3]
    image_b = [43.4, 60.6, 36.7, 53.7, 82.8, 68.4, 50.3, 71.8]
    check('table8_image_up_down_equal', [sum(b > a for a, b in zip(image_a, image_b)),
          sum(b < a for a, b in zip(image_a, image_b)), sum(b == a for a, b in zip(image_a, image_b))],
          [5, 2, 1], 'p15 Table8; different backbone from72B long-context curve')
    video_a, video_b = [46.6, 43.9, 55.5], [47.4, 46.0, 57.9]
    check('table8_video_increases', sum(b > a for a, b in zip(video_a, video_b)), 3, 'p15 Table8')
    with localcontext() as context:
        context.prec = 60
        x = [Decimal(i) for i in range(1, 6)]
        weights = [(item - max(x)).exp() for item in x]
        probabilities = [item / sum(weights) for item in weights]
        chosen = [4, 3, 2]
        vector = [sum(probabilities[i] * (item + i) for i in chosen) for item in x]
        collapsed = sum(vector)
        printed = Decimal('31.451165958047895')
        assert abs(collapsed - printed) < Decimal('1e-12')
        assert len(vector) == len(x) == 5
        moe = dict(source='p49 Figure29', input=[str(v) for v in x],
                   selected_experts=chosen, probabilities=[str(v) for v in probabilities],
                   vector_formula_result=[str(v) for v in vector],
                   all_dimensions_sum=str(collapsed), published_scalar=str(printed),
                   finding='The reported scalar matches summing all five output features too; it is not the five-dimensional expert mixture output.',
                   method='Independent Decimal scalar loops, no imported/executed upstream snippet.')
    check('moe_vector_output_dimensions', len(vector), 5, 'p49 source formula and chosen vector-valued E')
    report = dict(created_utc=datetime.now(timezone.utc).isoformat(), status='source_arithmetic_checks_passed',
                  script=identity(Path(__file__)), source=identity(ROOT / '.references/multimodal-resolution/qwen2-vl-primary-v1/paper-arxiv-v2.pdf'),
                  cases=cases, moe=moe, recorded_exact_checks=len(cases),
                  additional_decimal_tolerance_check=True,
                  limits=['Source examples, not Lab101 frozen fixtures', 'No pretrained model inference',
                          'No author benchmark reproduced', 'No image resized', 'No upstream code executed',
                          'No inference latency, GPU memory or training measurement'])
    with OUTPUT.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(json.dumps(dict(report=identity(OUTPUT), exact_checks=len(cases),
                         moe_vector=[str(v) for v in vector], collapsed=str(collapsed)), ensure_ascii=False))


if __name__ == '__main__':
    main()
