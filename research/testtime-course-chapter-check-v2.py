"""Execute two teaching snippets; transfer frozen values, without Lab64 replay."""
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import traceback

ROOT = Path(__file__).resolve().parents[1]
CHAPTER = ROOT / 'research/reading/testtime-course-1110.md'
FIXTURE = ROOT / 'labs/64-test-time-selection/fixture.json'
REPORT = ROOT / 'labs/64-test-time-selection/outputs/formal-v1/report.json'
OUT = ROOT / 'research/reading/testtime-course-chapter-check-v2.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rational(row):
    return Fraction(row['n'], row['d'])


def main():
    if OUT.exists():
        raise FileExistsError(OUT)
    text = CHAPTER.read_text(encoding='utf-8')
    fixture = json.loads(FIXTURE.read_text(encoding='utf-8'))
    report = json.loads(REPORT.read_text(encoding='utf-8'))
    result = {'status': 'started', 'chapter_sha256': sha(CHAPTER),
              'fixture_sha256': sha(FIXTURE), 'report_sha256': sha(REPORT),
              'source_sha256': sha(Path(__file__)), 'checks': [], 'transfers': [],
              'code_blocks_executed': 0, 'subset_rows_examined': 0,
              'model_runs': 0, 'lab_report_builds': 0, 'lab_check_suites': 0}
    try:
        blocks = re.findall(r'```python\n(.*?)```', text, re.S)
        if len(blocks) != 2:
            raise ValueError('Expected two chapter snippets')
        ns = {}
        result['code_block_sha256'] = [hashlib.sha256(b.encode()).hexdigest() for b in blocks]
        for i, block in enumerate(blocks, 1):
            exec(compile(block, str(CHAPTER) + f'#python-{i}', 'exec'), ns)
            result['code_blocks_executed'] += 1
        candidates = fixture['pools'][0]['candidates']
        choose, compare = ns['choose_plurality'], ns['coverage_and_choice']
        gold = (Fraction(43), 'min')

        def check(name, condition):
            if not condition:
                raise ValueError(name)
            result['checks'].append(name)

        check('all-six-tie-to36', choose(candidates) == (Fraction(36), 'min'))
        check('empty-returns-none', choose([]) is None)
        check('all-invalid-returns-none', choose([candidates[-1]]) is None)
        check('same-rational-key', choose([candidates[0], candidates[2]]) == gold)
        summary = next(row for row in report['pools']['study-time']['summary'] if row['k'] == 3)
        actual = compare(candidates, 3, gold, choose)
        result['subset_rows_examined'] += 20
        check('twenty-subsets-match-saved', actual == (rational(summary['coverage']), rational(summary['methods']['plurality']['success'])))
        check('twenty-subsets-explicit-values', actual == (Fraction(4, 5), Fraction(3, 10)))
        check('empty-subset-zero', compare(candidates, 0, gold, choose) == (0, 0))
        result['subset_rows_examined'] += 1
        check('whole-pool-covered-but-wrong', compare(candidates, 6, gold, choose) == (1, 0))
        result['subset_rows_examined'] += 1
        for bad in (-1, 7, True):
            try:
                compare(candidates, bad, gold, choose)
            except ValueError:
                result['checks'].append('reject-k-' + repr(bad))
            else:
                raise ValueError('Invalid k accepted')
        for row in report['macro_by_k']:
            cells = [str(row['k']), str(rational(row['coverage']))]
            cells += [str(rational(row['methods'][method])) for method in
                      ['plurality', 'max_outcome', 'weighted_outcome_sum', 'step_product']]
            expected = '| ' + ' | '.join(cells) + ' |'
            if expected not in text:
                raise ValueError('Macro table absent: ' + expected)
            result['transfers'].append('macro-k-' + str(row['k']))
        for row in report['allocation']:
            value = rational(row['macro_success'])
            tex = '\\frac{' + str(value.numerator) + '}{' + str(value.denominator) + '}'
            compact = '\\frac' + str(value.numerator) + str(value.denominator)
            if not any(pattern in text for pattern in [tex, compact, str(value)]):
                raise ValueError('Allocation value absent')
            result['transfers'].append({'allocation': row['id'], 'swapped': row['swapped_hints'], 'value': str(value)})
        if report['lifecycle']['break_even'] != {'n': 160, 'd': 3} or '$Q<160/3$' not in text:
            raise ValueError('Lifecycle boundary mismatch')
        for row in report['lifecycle']['cases']:
            if f"{row['small']}与{row['large']}" not in text:
                raise ValueError('Lifecycle transfer mismatch')
            result['transfers'].append('lifecycle-Q-' + str(row['requests']))
        if text.count('<summary>展开解答</summary>') != 6:
            raise ValueError('Six solutions required')
        result.update(status='passed', scope='Two blocks executed once in a shared namespace; 11 snippet checks, 22 finite subset rows. Existing report transfers only; no Lab64 mechanism import, whole report build, training or random sampling.')
    except Exception as exc:
        result.update(status='failed', error=str(exc), traceback=traceback.format_exc())
        raise
    finally:
        with OUT.open('x', encoding='utf-8', newline='\n') as handle:
            handle.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
