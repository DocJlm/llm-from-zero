"""Source arithmetic and invented counterexamples; zero model/software-case runs."""
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
import json
import math

D = Path(__file__).resolve().parent
out = D / 'arithmetic-v1.json'
assert not out.exists(), 'Preserve prior result; use a new version for changes.'
dec = Decimal
results = {}
results['instruction_table_7'] = {
    'overall_change_percentage_points': str(dec('75.26') - dec('72.89')),
    'relative_change_percent': str((dec('75.26') / dec('72.89') - 1) * 100),
    'content_change_percentage_points': str(dec('87.76') - dec('90.48')),
}
results['energy_figure_14'] = {
    'postfix_two_DF_absolute_difference': str(abs(dec('-15.533610777908851') - dec('-15.533610777902968'))),
    'postfix_complex_DF_vs_previously_printed_complex_nonDF': str(abs(dec('-15.533610777902968') - dec('-15.533592806497765'))),
    'meaning': 'Arithmetic on printed source numbers, not a PySCF execution.'
}
solves = {'GPT-5.2': [9, 8, 8, 7, 9], 'Gemini-3.0-Pro': [9, 8, 9, 10, 6], 'Seed2.0-Pro': [10, 9, 9, 9, 9]}
reported = {'GPT-5.2': dec('65.08'), 'Gemini-3.0-Pro': dec('63.49'), 'Seed2.0-Pro': dec('73.02')}
results['ICPC_figure_7'] = {
    name: {'bars': values, 'bar_total': sum(values), 'reported_percent': str(reported[name]),
           'percent_if_common_denominator_63': str((dec(sum(values)) / 63 * 100).quantize(dec('0.01')))}
    for name, values in solves.items()
}
results['ICPC_figure_7_caveat'] = '63 is a candidate denominator consistent with Seed/GPT totals and rounded percentages; the page does not explicitly print it. Gemini bars do not match that interpretation. Do not silently replace upstream values.'
hexes = ['68e63', '62571', '1f61c', 'b74a5']
binary = ['01101 00011 10011 00011', '01100 00101 01110 01001', '00001 11110 01100 01100', '10110 11101 00101 00101']
results['table_18_representation'] = [
    {'hex': h, 'printed_binary': b, 'equal': int(h, 16) == int(b.replace(' ', ''), 2),
     'binary_of_hex': format(int(h, 16), '020b')}
    for h, b in zip(hexes, binary)
]
results['diagnostic_failure_tags'] = {'printed_percentages': [33, 30, 25, 28], 'sum': 33 + 30 + 25 + 28,
                                      'meaning': 'Not a disjoint probability partition; overlap/denominator must be clarified.'}
results['diagnostic_round_and_call_growth_percent'] = {
    'rounds': str(((dec('55') / dec('31.4') - 1) * 100).quantize(dec('0.1'))),
    'calls': str(((dec('9.6') / dec('7.3') - 1) * 100).quantize(dec('0.1')))
}
results['table_19'] = {'first_test_pass_rate_percent': str(dec(17) / 22 * 100),
                       'final_test_pass_rate': '22/22', 'line_coverage_from_pass_count': None}
results['table_20'] = {'added': 28 + 1 + 27, 'removed': 26 + 27, 'net': 28 + 1 + 27 - 26 - 27,
                       'displayed_tests': 5 + 51}
results['FreeCAD_independent_geometry'] = {
    'assumption': 'Rectangle footprint entirely on cylinder top, joined without overlap of volumes.',
    'volume_mm3': math.pi * 40**2 * 40 + 50 * 30 * 20,
    'area_mm2': 2 * math.pi * 40**2 + 2 * math.pi * 40 * 40 + 2 * (50 + 30) * 20,
    'meaning': 'Analytic arithmetic only; not a FreeCAD GUI/API run or proof of the supplied CAD artifact.'
}
# Original fictional data, explicitly not an upstream benchmark nor a model result.
tests = [[1, 1, 1], [1, 1, 1]] + [[1, 1, 0] for _ in range(6)]
results['invented_test_granularity'] = {
    'test_outcomes': tests, 'subtest_success': str(Fraction(sum(map(sum, tests)), 24)),
    'whole_task_success': str(Fraction(sum(all(x) for x in tests), 8)),
    'label': 'original deterministic teaching counterexample'
}
filtered = [1] * 8 + [0] * 2
results['invented_selection'] = {'full': str(Fraction(sum(filtered), len(filtered))),
                                 'keep_first_eight': str(Fraction(sum(filtered[:8]), 8)),
                                 'label': 'same responses, changed denominator, no new capability'}
attempts = [[0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1], [1, 0, 0, 0]]
results['invented_multiple_attempts'] = {'outcomes': attempts, 'first_attempt': '1/4',
                                      'any_of_four': '4/4', 'single_output_selector_given': False,
                                      'meaning': 'Oracle existence among candidates differs from selecting one correct answer.'}
assert results['instruction_table_7']['overall_change_percentage_points'] == '2.37'
assert results['instruction_table_7']['content_change_percentage_points'] == '-2.72'
assert results['invented_test_granularity']['subtest_success'] == '3/4'
assert results['invented_test_granularity']['whole_task_success'] == '1/4'
assert round(results['FreeCAD_independent_geometry']['volume_mm3'], 2) == 231061.93
assert round(results['FreeCAD_independent_geometry']['area_mm2'], 2) == 23306.19
payload = {'status': 'arithmetic_completed', 'scope': 'printed-source arithmetic and invented counterexamples',
           'model_calls': 0, 'upstream_case_executions': 0, 'results': results}
out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps(payload, ensure_ascii=False, indent=2))
