"""Observe the pinned, unmodified Video-MME-linked evaluator on authored inputs."""
from pathlib import Path
from contextlib import redirect_stdout
from datetime import datetime, timezone
import hashlib
import io
import json
import re
import runpy
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / '.references/multimodal-video/videomme-code-v1/parser/source/eval_your_results.py'
TEMPLATE = ROOT / '.references/multimodal-video/videomme-code-v1/source/evaluation/output_test_template.json'
CASES = ROOT / 'research/video-videomme-parser-cases-v1.json'
DEST = ROOT / 'research/results/video-videomme-parser-first-v1'


def identity(path):
    data = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'bytes': len(data),
            'sha256': hashlib.sha256(data).hexdigest()}


def save(path, obj):
    with path.open('xb') as f:
        f.write((json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8'))


def main():
    if DEST.exists():
        raise SystemExit('Preserve the first observation; output already exists.')
    if not __debug__:
        raise SystemExit('Do not disable checks with -O.')
    frozen = json.loads(CASES.read_text(encoding='utf-8'))
    assert identity(SOURCE)['sha256'] == frozen['upstream_sha256']
    assert identity(TEMPLATE)['sha256'] == frozen['template_sha256']
    assert frozen['actual_results'] is None
    DEST.mkdir(parents=True)
    record = {'scope': frozen['scope'], 'started_at': datetime.now(timezone.utc).isoformat(),
              'python': sys.version, 'sources': [identity(SOURCE), identity(TEMPLATE)],
              'frozen_cases': identity(CASES), 'runner': identity(Path(__file__)),
              'parser': [], 'scores': [], 'passed': False}
    try:
        upstream = runpy.run_path(str(SOURCE))
        extract = upstream['extract_characters_regex']
        for case in frozen['parser_cases']:
            actual = extract(case['response'])
            item = {**case, 'actual': actual, 'passed': actual == case['expected']}
            record['parser'].append(item)
            assert item['passed'], item
        fixture = frozen['score_fixture']
        for case in frozen['score_cases']:
            videos = []
            for video in range(fixture['videos']):
                video_id = f'author-{video:03d}'
                questions = [{'question_id': f'{video_id}-{q}', 'task_type': fixture['task_type'],
                              'answer': fixture['ground_truth'], 'response': response}
                             for q, response in enumerate(case['responses_per_video'], 1)]
                videos.append({key: fixture[key] for key in ['duration', 'domain', 'sub_category', 'missing']}
                              | {'video_id': video_id, 'questions': questions})
            path = DEST / f"{case['id']}.inputs.json"
            save(path, videos)
            output = io.StringIO()
            with redirect_stdout(output):
                upstream['eval_your_results'](str(path), video_types='short', skip_missing=False,
                                             return_categories_accuracy=False)
            stdout = output.getvalue()
            (DEST / f"{case['id']}.stdout.txt").write_bytes(stdout.encode('utf-8'))
            printed = [float(x) for x in re.findall(r'Overall:\s*([0-9.]+)%', stdout)]
            extracted = [extract(q['response']) for v in videos for q in v['questions']]
            parsed = sum(x != '' for x in extracted)
            correct = sum(x == fixture['ground_truth'] for x in extracted)
            item = {'id': case['id'], 'input': identity(path), 'expected_questions': len(extracted),
                    'parsed': parsed, 'correct': correct, 'printed_overall_percent': printed,
                    'complete_denominator_percent': 100 * correct / len(extracted)}
            item['passed'] = (printed == [case['expected_printed_overall_percent']] * 2
                              and parsed == case['expected_parsed'] and correct == case['expected_correct']
                              and len(extracted) == 900)
            record['scores'].append(item)
            assert item['passed'], item
        try:
            json.loads(TEMPLATE.read_text(encoding='utf-8'))
        except json.JSONDecodeError as exc:
            record['template'] = {'actual_error': type(exc).__name__, 'message': str(exc),
                                  'line': exc.lineno, 'column': exc.colno, 'passed': True}
        else:
            raise AssertionError('Expected the unchanged template to fail strict JSON parsing.')
        assert [identity(SOURCE), identity(TEMPLATE)] == record['sources']
        assert identity(CASES) == record['frozen_cases']
        record['passed'] = True
    except Exception as exc:
        record['error'] = repr(exc)
        raise
    finally:
        record['finished_at'] = datetime.now(timezone.utc).isoformat()
        record['outputs'] = [identity(p) for p in sorted(DEST.iterdir()) if p.is_file()]
        save(DEST / 'report.json', record)
    print(json.dumps({'passed': record['passed'], 'parser_cases': len(record['parser']),
                      'score_cases': len(record['scores']), 'template_invalid_json': True,
                      'real_benchmark_execution': False}))


if __name__ == '__main__':
    main()
