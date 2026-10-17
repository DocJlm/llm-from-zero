"""Finite authored examples of TALL metric semantics, with explicit Python2-map compatibility."""
from pathlib import Path
from fractions import Fraction
from datetime import datetime, timezone
import ast
import builtins
import hashlib
import json
import operator
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / '.references/multimodal-video/tall-primary-v1/source/main.py'
CASES = ROOT / 'research/video-tall-metric-cases-v1.json'
DEST = ROOT / 'research/results/video-tall-metrics-first-v1'


def identity(path):
    b = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}


class IntervalError(ValueError):
    pass


def interval(values, duration):
    try:
        start, end = [Fraction(x) for x in values]
    except (ValueError, TypeError, ZeroDivisionError) as exc:
        raise IntervalError('finite rational endpoints required') from exc
    if not 0 <= start < end <= duration:
        raise IntervalError('require 0 <= start < end <= duration')
    return start, end


def project_iou(gt, pred, duration):
    a, b = interval(gt, duration)
    c, d = interval(pred, duration)
    intersection = max(Fraction(0), min(b, d) - max(a, c))
    union = (b - a) + (d - c) - intersection
    return intersection / union


def main():
    if DEST.exists() or not __debug__:
        raise SystemExit('Preserve first output and keep assertions enabled.')
    frozen = json.loads(CASES.read_text(encoding='utf-8'))
    source = SOURCE.read_bytes()
    assert identity(SOURCE)['sha256'] == frozen['main_sha256']
    selected = b''.join(source.splitlines(keepends=True)[29:87])
    assert hashlib.sha256(selected).hexdigest() == frozen['selected_sha256']
    tree = ast.parse(selected.decode('utf-8'))
    definitions = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
    assert [n.name for n in definitions] == ['calculate_IoU', 'nms_temporal', 'compute_IoU_recall_top_n_forreg']
    module = ast.Module(body=definitions, type_ignores=[])
    ast.increment_lineno(module, 29)
    env = {'operator': operator, 'map': lambda fn, *items: list(builtins.map(fn, *items))}
    exec(compile(module, str(SOURCE), 'exec'), env)
    iou, nms, recall = [env[n.name] for n in definitions]
    DEST.mkdir(parents=True)
    report = {'scope': frozen['scope'], 'started_at': datetime.now(timezone.utc).isoformat(),
              'python': sys.version, 'numpy': np.__version__, 'source': identity(SOURCE),
              'cases': identity(CASES), 'runner': identity(Path(__file__)),
              'execution': frozen['compatibility'], 'function_lines': [[30,34],[36,62],[67,87]],
              'function_bodies_unchanged': True, 'iou': [], 'rejections': [], 'ranking': [], 'passed': False}

    def upstream_query(query, k, threshold):
        scores = np.array([query['scores']], dtype=np.float64)
        pred = np.array(query['predictions'], dtype=np.float64).reshape(1, -1, 2)
        gt = f"author_{query['gt'][0]}_{query['gt'][1]}"
        return recall(k, threshold, scores, pred, [gt], [])

    try:
        for case in frozen['iou_cases']:
            exact = project_iou(case['gt'], case['prediction'], frozen['duration'])
            original = iou(case['gt'], case['prediction'])
            item = {'id': case['id'], 'project_fraction': str(exact), 'upstream_float': original}
            item['passed'] = exact == Fraction(case['expected_project']) and original == float(Fraction(case['expected_upstream']))
            report['iou'].append(item)
            assert item['passed'], item
        for case in frozen['project_rejections']:
            try:
                project_iou(case['gt'], case['prediction'], frozen['duration'])
            except IntervalError as exc:
                report['rejections'].append({'id': case['id'], 'error': type(exc).__name__, 'message': str(exc), 'passed': True})
            else:
                raise AssertionError(case['id'])
        for case in frozen['ranking_cases']:
            threshold = Fraction(case['threshold'])
            upstream_counts = [upstream_query(q, case['k'], float(threshold)) for q in frozen['queries']]
            project_scores = [[project_iou(q['gt'], p, frozen['duration']) for p in q['predictions'][:case['k']]] for q in frozen['queries']]
            ge = sum(any(x >= threshold for x in values) for values in project_scores)
            gt = sum(any(x > threshold for x in values) for values in project_scores)
            item = {'id': case['id'], 'upstream_per_query': upstream_counts, 'upstream_correct': sum(upstream_counts),
                    'project_ge_correct': ge, 'project_gt_correct': gt, 'denominator': len(frozen['queries'])}
            item['passed'] = (item['upstream_correct'] == case['expected_upstream_correct']
                              and ge == case['expected_project_ge_correct'] and gt == case['expected_project_gt_correct']
                              and item['denominator'] == frozen['query_denominator'])
            report['ranking'].append(item)
            assert item['passed'], item
        mean = sum((project_iou(q['gt'], q['predictions'][0], frozen['duration']) if q['predictions'] else Fraction(0)) for q in frozen['queries']) / len(frozen['queries'])
        assert mean == Fraction(frozen['top1_mean_iou_expected'])
        report['top1_mean_iou_fraction'] = str(mean)
        case = frozen['coupled_nms']
        pair = project_iou(*case['predictions'], frozen['duration'])
        assert pair == Fraction(case['pair_iou_expected'])
        starts, ends = zip(*case['predictions'])
        report['coupled_nms'] = {'pair_iou_fraction': str(pair), 'runs': []}
        for level in ['low', 'high']:
            threshold = case[level+'_threshold']
            picks = nms(starts, ends, case['scores'], threshold - 0.05)
            correct = upstream_query(case, case['k'], threshold)
            item = {'level': level, 'evaluation_threshold': threshold, 'nms_threshold': threshold - 0.05,
                    'picks': picks, 'correct': correct}
            item['passed'] = picks == case['expected_'+level+'_picks'] and correct == case['expected_'+level+'_correct']
            report['coupled_nms']['runs'].append(item)
            assert item['passed'], item
        case = frozen['zero_length_upstream']
        try:
            iou(case['gt'], case['prediction'])
        except ZeroDivisionError as exc:
            report['zero_length_upstream'] = {'exception': type(exc).__name__, 'message': str(exc), 'passed': True}
        else:
            raise AssertionError('Expected zero-length original input to divide by zero')
        assert identity(SOURCE) == report['source'] and identity(CASES) == report['cases']
        assert frozen['actual_results'] is None
        report['passed'] = True
    except Exception as exc:
        report['error'] = repr(exc)
        raise
    finally:
        report['finished_at'] = datetime.now(timezone.utc).isoformat()
        with (DEST / 'report.json').open('xb') as f:
            f.write((json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode('utf-8'))
    print(json.dumps({'passed': True, 'iou': 6, 'project_rejections': 4, 'ranking': 2,
                      'mean_iou': 1, 'coupled_nms': 2, 'zero_length_observation': 1,
                      'full_CTRL_or_TensorFlow_execution': False}))


if __name__ == '__main__':
    main()
