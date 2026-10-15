"""Execute only reviewed pure HallusionBench metric functions on authored rows.

No upstream module import, API call, credential read, image/model evaluation or
benchmark score reproduction. Upstream source remains in ignored .references.
See UPSTREAM_LICENSE for the original BSD-3-Clause notice.
"""
from pathlib import Path
from collections import Counter, defaultdict
import ast
import copy
import hashlib
import json
import platform

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / '.references/multimodal-evidence/hallusionbench-cvpr2024/code'


def identity(p):
    raw = p.read_bytes()
    return dict(path=p.relative_to(ROOT).as_posix(), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def main():
    source = SOURCE / 'utils.py'
    assert identity(source)['sha256'] == '535734ad70c8ea14253131ea59e4d2df6af4fae5341f044d226a8e78eaeb9c30'
    author = HERE / 'author-cases.json'
    assert identity(author)['sha256'] == '3132c197321ffdbb6f844200947ba3d371734807f707ce93ff66f98643542f81'
    cases = json.loads(author.read_text(encoding='utf-8'))['cases']
    names = {'assign_correctness', 'get_eval_pair_all', 'get_eval_pair_easy', 'get_eval_fig', 'yes_ratio_stats'}
    nodes = [n for n in ast.parse(source.read_text(encoding='utf-8')).body if isinstance(n, ast.FunctionDef) and n.name in names]
    assert {n.name for n in nodes} == names
    env = {}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(source), 'exec'), env)
    out = HERE / 'results'
    out.mkdir(exist_ok=False)
    results = []
    for case in cases:
        rows = copy.deepcopy(case['rows'])
        env['assign_correctness'](rows, 'judge')
        name = case['function']
        actual = None
        error = None
        try:
            if name == 'assign_correctness':
                actual = [r['correct'] for r in rows]
            elif name == 'get_eval_pair_all':
                actual = env[name](rows, 'judge')
            else:
                actual = env[name](rows)
        except Exception as exc:
            error = dict(type=type(exc).__name__, message=str(exc))
        if 'expected_error' in case:
            passed = error is not None and error['type'] == case['expected_error']
        elif name == 'assign_correctness':
            passed = error is None and actual == case['expected_correct']
        else:
            passed = error is None and all(abs(actual[k] - v) < 1e-12 for k, v in case['expected'].items())
        results.append(dict(id=case['id'], actual=actual, error=error, passed=passed))

    data_path = SOURCE / 'HallusionBench.json'
    assert identity(data_path)['sha256'] == 'ca6e0fb677dd56e5fb0e2700d06c58d01f8a6ae66e0f1773b2ac48c0a095d051'
    data = json.loads(data_path.read_text(encoding='utf-8'))
    groups = defaultdict(list)
    for row in data:
        key = tuple(str(row[k]) for k in ['category', 'subcategory', 'set_id', 'question_id'])
        groups[key].append(row)
    stats = dict(scope='Mechanical metadata enumeration; only VS/chart/set3/question0 three rows manually read, not dataset/image annotation acceptance.', rows=len(data), category_counts=dict(Counter(r['category'] for r in data)), visual_counts=dict(Counter(str(r['visual_input']) for r in data)), question_groups=len(groups), group_size_counts=dict(Counter(len(v) for v in groups.values())), figures=len({tuple(str(r[k]) for k in ['category', 'subcategory', 'set_id', 'figure_id']) for r in data if int(r['visual_input']) != 0}))
    for label, predicate in [('easy', lambda r: str(r['visual_input']) != '2'), ('hard', lambda r: str(r['visual_input']) == '2')]:
        subset = [r for r in data if predicate(r)]
        stats[label] = dict(rows=len(subset), question_groups=len({tuple(str(r[k]) for k in ['category', 'subcategory', 'set_id', 'question_id']) for r in subset}))
    report = dict(scope='Eight authored pure-function behavior probes, not benchmark/model results.', python=platform.python_version(), source=identity(source), author_cases=identity(author), probe=identity(Path(__file__)), extracted_functions=sorted(names), results=results, passed=sum(r['passed'] for r in results), total=len(results), dataset=identity(data_path), metadata=stats)
    p = out / 'report.json'
    p.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps(dict(report=identity(p), passed=report['passed'], total=report['total'], metadata=stats), ensure_ascii=False))
    if not all(r['passed'] for r in results):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
