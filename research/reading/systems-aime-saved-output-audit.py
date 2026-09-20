"""Read-only audit of already-read upstream data; never imports upstream code."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / '.references/datawhalechina/hello-agents/code/chapter12'
judge = json.loads((BASE / 'data_generation/evaluation_results/20251011_123929/llm_judge/llm_judge_results_20251011_124143.json').read_text(encoding='utf-8'))
win = json.loads((BASE / 'data_generation/evaluation_results/20251011_123929/win_rate/win_rate_results_20251011_124322.json').read_text(encoding='utf-8'))
findings = {'scope': 'stdlib JSON parsing and deterministic arithmetic; no upstream scripts/API/training executed', 'nested_json_errors': [], 'score_disagreements_visible_in_text': [], 'comparison_parse_failures': []}
for row in judge['results']:
    raw = row['evaluation_text'].removeprefix('```json\n').removesuffix('\n```')
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        findings['nested_json_errors'].append({'id': row['problem_id'], 'error': str(exc), 'saved_scores': row['scores']})
    else:
        if any(parsed[key] != value for key, value in row['scores'].items()):
            findings['score_disagreements_visible_in_text'].append(row['problem_id'])
for i, row in enumerate(win['comparisons'], 1):
    if row['reason'] == 'Failed to parse response':
        findings['comparison_parse_failures'].append({'comparison': i, 'saved_winner': row['actual_winner'], 'raw_text_states': 'Problem B', 'actual_order': row['actual_order']})
x = 3
for _ in range(1, 2023):
    x = sum(int(c) ** 2 for c in str(x))
a, b, n = 1, 2, 2
while b % 1000:
    a, b, n = b, (a + b) % 1000, n + 1
findings['independent_arithmetic'] = {
    'gen_aime_1_term2023': x,
    'gen_aime_9_first_divisible_index': n,
    'gen_aime_17_sum_squares_below1000': sum(k*k for k in range(1, 32)),
    'gen_aime_22_first_positive_mod1000_solution': next(k for k in range(1, 1000) if (k**3-k) % 1000 == 0),
    'gen_aime_22_first_three_digit_solution': next(k for k in range(100, 1000) if (k**3-k) % 1000 == 0),
    'gen_aime_29_claimed_n10_mod121': pow(5, 10, 121),
}
print(json.dumps(findings, ensure_ascii=False, indent=2))
