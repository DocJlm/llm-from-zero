"""Small, inspectable scoring rules for the authored Lab83 fixture only."""
from collections import Counter
from fractions import Fraction
import unicodedata


def normalize(text, rule):
    if not isinstance(text, str) or len(text) > 256:
        raise ValueError('Text must be a string of at most 256 code points.')
    if rule == 'identity':
        return text
    if rule == 'strip':
        return text.strip()
    if rule == 'NFC':
        return unicodedata.normalize('NFC', text)
    raise ValueError('Unknown normalization rule.')


def check_tokens(tokens, normalized):
    if not isinstance(tokens, list) or len(tokens) > 32:
        raise ValueError('At most 32 explicitly supplied tokens are allowed.')
    if any(not isinstance(t, str) or not t for t in tokens):
        raise ValueError('Each token must be a nonempty string.')
    if ''.join(tokens) != normalized:
        raise ValueError('Authored tokens must concatenate to the normalized text.')


def ratio(value):
    """Preserve the exact fraction; the float is display only."""
    return {'numerator': value.numerator, 'denominator': value.denominator,
            'value': float(value)}


def prf(matches, predicted_count, reference_count):
    if reference_count <= 0:
        raise ValueError('This lab requires nonempty references.')
    # Empty completed predictions get zero by this task's explicit convention.
    precision = Fraction(matches, predicted_count) if predicted_count else Fraction(0)
    recall = Fraction(matches, reference_count)
    f1 = Fraction(2 * matches, predicted_count + reference_count)
    return {'precision': ratio(precision), 'recall': ratio(recall), 'f1': ratio(f1)}


def overlap(predicted, reference):
    pc, rc = Counter(predicted), Counter(reference)
    counts = [{'token': t, 'predicted': pc[t], 'reference': rc[t],
               'matched': min(pc[t], rc[t])} for t in sorted(pc.keys() | rc.keys())]
    matches = sum(row['matched'] for row in counts)
    return {'matched': matches, 'counts': counts,
            **prf(matches, len(predicted), len(reference))}


def lcs(predicted, reference):
    """Rows are prediction prefixes; columns are reference prefixes."""
    n, m = len(predicted), len(reference)
    table = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            table[i][j] = (table[i - 1][j - 1] + 1
                           if predicted[i - 1] == reference[j - 1]
                           else max(table[i - 1][j], table[i][j - 1]))
    i, j, pairs = n, m, []
    while i and j:
        if predicted[i - 1] == reference[j - 1]:
            pairs.append({'prediction_index': i - 1, 'reference_index': j - 1,
                          'token': predicted[i - 1]})
            i, j = i - 1, j - 1
        elif table[i - 1][j] >= table[i][j - 1]:
            i -= 1  # On equal scores, move up; another valid LCS may also exist.
        else:
            j -= 1
    return {'length': table[n][m], 'pairs': list(reversed(pairs)), 'table': table,
            'tie_rule': 'move_up_on_equal_nonmatching_cells',
            **prf(table[n][m], n, m)}


def score_text(record):
    rule, state = record['normalization'], record['state']
    if rule not in ('identity', 'strip', 'NFC') or state not in ('completed', 'missing'):
        raise ValueError('Unsupported rule or collection state.')
    refs = record['references']
    if not isinstance(refs, list) or not 1 <= len(refs) <= 4:
        raise ValueError('One to four nonempty references are required.')
    ref_ids = [r['id'] for r in refs]
    if any(not isinstance(x, str) or not x for x in ref_ids) or len(set(ref_ids)) != len(ref_ids):
        raise ValueError('Reference ids must be unique nonempty strings.')
    for ref in refs:
        cleaned = normalize(ref['raw'], rule)
        if not cleaned:
            raise ValueError('A normalized reference may not be empty.')
        check_tokens(ref['tokens'], cleaned)
    base = {'id': record['id'], 'kind': 'authored_example', 'state': state,
            'normalization': rule, 'raw': record['raw'], 'tokens': record['tokens'],
            'human_note': record['human_note']}
    if state == 'missing':
        if record['raw'] is not None or record['tokens'] is not None or not record.get('missing_reason'):
            raise ValueError('Missing output requires null text/tokens and a reason.')
        return {**base, 'missing_reason': record['missing_reason'], 'normalized': None,
                'per_reference': None, 'max_by_metric': None}
    cleaned = normalize(record['raw'], rule)
    check_tokens(record['tokens'], cleaned)
    rows = []
    for ref in refs:
        rows.append({'reference_id': ref['id'], 'raw': ref['raw'], 'tokens': ref['tokens'],
                     'normalized': normalize(ref['raw'], rule),
                     'raw_exact': record['raw'] == ref['raw'],
                     'normalized_exact': cleaned == normalize(ref['raw'], rule),
                     'overlap': overlap(record['tokens'], ref['tokens']),
                     'lcs_beta1': lcs(record['tokens'], ref['tokens'])})
    getters = {
        'raw_exact': lambda r: Fraction(int(r['raw_exact'])),
        'normalized_exact': lambda r: Fraction(int(r['normalized_exact'])),
        'overlap_f1': lambda r: Fraction(r['overlap']['f1']['numerator'], r['overlap']['f1']['denominator']),
        'lcs_beta1_f1': lambda r: Fraction(r['lcs_beta1']['f1']['numerator'], r['lcs_beta1']['f1']['denominator']),
    }
    best = {}
    for metric, getter in getters.items():
        winner = max(rows, key=getter)  # Stable fixture order breaks ties independently per metric.
        best[metric] = {'score': ratio(getter(winner)), 'reference_id': winner['reference_id']}
    return {**base, 'normalized': cleaned, 'per_reference': rows, 'max_by_metric': best}


def comprehension(values):
    return [x for x in values if x >= 0]


def append_loop(values):
    result = []
    for x in values:
        if x >= 0:
            result.append(x)
    return result


def positive_only_bug(values):
    return [x for x in values if x > 0]


def sorted_unique_bug(values):
    return sorted(set(x for x in values if x >= 0))


FUNCTIONS = {'comprehension': comprehension, 'append_loop': append_loop,
             'positive_only_bug': positive_only_bug, 'sorted_unique_bug': sorted_unique_bug}


def check_integer_list(values):
    if type(values) is not list or len(values) > 8:
        raise ValueError('A list of at most eight integers is required.')
    if any(type(x) is not int or not -3 <= x <= 3 for x in values):
        raise ValueError('Only int values in [-3, 3], not bool, are accepted.')


def exact_integer_list(left, right):
    return (type(left) is list and len(left) == len(right)
            and all(type(x) is int and x == y for x, y in zip(left, right)))


def grade_code(implementation_id, test):
    if implementation_id not in FUNCTIONS:
        raise ValueError('Only the four built-in authored functions can be called.')
    check_integer_list(test['input'])
    check_integer_list(test['expected'])
    values = list(test['input'])
    actual = FUNCTIONS[implementation_id](values)
    checks = {
        'returns_list': type(actual) is list,
        'returns_new_object': actual is not values,
        'integer_elements': type(actual) is list and all(type(x) is int for x in actual),
        'input_unchanged': exact_integer_list(values, test['input']),
        'expected_values_order_and_duplicates': exact_integer_list(actual, test['expected']),
    }
    return {'test_id': test['id'], 'input': test['input'], 'expected': test['expected'],
            'actual': actual, 'input_after': values, 'checks': checks,
            'status': 'passed' if all(checks.values()) else 'failed_contract'}


def run_fixture(fixture):
    if fixture['kind'] != 'authored_examples_not_model_outputs':
        raise ValueError('This driver accepts the authored teaching fixture only.')
    records = fixture['text_records']
    if len(records) != 8 or [r['id'] for r in records] != [f'T{i:02}' for i in range(1, 9)]:
        raise ValueError('Expected the eight identified teaching records.')
    task = fixture['code_task']
    if task['implementation_ids'] != list(FUNCTIONS):
        raise ValueError('Expected the four explicit implementation ids in fixed order.')
    tests = {t['id']: t for t in task['tests']}
    if len(tests) != 4 or len(task['tests']) != 4 or len(task['suites']) != 2:
        raise ValueError('Expected four tests and two suites.')
    if [s['id'] for s in task['suites']] != ['tests-v1', 'tests-v2']:
        raise ValueError('Unknown suite identities.')
    expected_ids = [['C01'], ['C01', 'C02', 'C03', 'C04']]
    for suite, ids in zip(task['suites'], expected_ids):
        if suite['test_ids'] != ids or any(t not in tests for t in ids):
            raise ValueError('The second suite must retain the first and add the three boundary cases.')
    # Validate every fixed input before calling any authored implementation.
    for test in tests.values():
        check_integer_list(test['input'])
        check_integer_list(test['expected'])
    text_results = [score_text(r) for r in records]
    code_results = []
    for suite in task['suites']:
        implementations = []
        for name in task['implementation_ids']:
            rows = [grade_code(name, tests[t]) for t in suite['test_ids']]
            implementations.append({'implementation_id': name, 'tests': rows,
                                    'passed_all': all(t['status'] == 'passed' for t in rows)})
        code_results.append({'suite_id': suite['id'], 'test_ids': suite['test_ids'],
                             'implementations': implementations})
    return {'text': text_results, 'code': code_results}
