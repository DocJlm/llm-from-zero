"""Bounded CPU probe of reviewed POPE source, not a model benchmark.

Source: RUCAIBox/POPE, commit 08d957b917e5a378a2f99d35b6293c536a66298b.
The original source stays in ignored .references/. We execute its parser loop,
question function and evaluator; only the two input-path assignments are changed
for full evaluator runs. Upstream MIT notice is preserved in UPSTREAM_LICENSE.
"""
from pathlib import Path
import ast
import contextlib
import hashlib
import io
import json
import platform

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / '.references/multimodal-evidence/POPE/08d957b917e5a378a2f99d35b6293c536a66298b'


def identity(path):
    raw = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def main():
    expected = {
        'evaluate.py': 'f0371dcec5f1bdbde017d1a02f5a9a04c53cb561a2874f3fb8f0718ce3d87036',
        'utils.py': '276596e284d748101f43f8acbc0f7544a582fb16444cd630b03ac88138796842',
    }
    for name, digest in expected.items():
        assert identity(SOURCE / name)['sha256'] == digest, name
    assert identity(HERE / 'author-cases.json')['sha256'] == 'b458b641f93fb866d070011def442405a7238fecaf8f88edd17ba4f6a05cd49e'
    cases = json.loads((HERE / 'author-cases.json').read_text(encoding='utf-8'))
    out = HERE / 'results'
    out.mkdir(exist_ok=False)
    original = (SOURCE / 'evaluate.py').read_text(encoding='utf-8')
    tree = ast.parse(original)
    parser = next(n for n in tree.body if isinstance(n, ast.For) and isinstance(n.target, ast.Name) and n.target.id == 'answer')
    parser_code = compile(ast.Module(body=[parser], type_ignores=[]), str(SOURCE / 'evaluate.py'), 'exec')
    results = []
    for case in cases['parser_cases']:
        env = {'answers': [{'answer': case['text']}]}
        exec(parser_code, env)
        actual = env['answers'][0]['answer']
        results.append(dict(id=case['id'], actual=actual, expected_legacy=case['expected_legacy'], reference_class=case['reference_class'], passed=actual == case['expected_legacy']))

    for case in cases['evaluation_cases']:
        labels = [dict(question_id='q' + str(i + 1), label=x) for i, x in enumerate(case['labels'])]
        ids = case.get('answer_ids', ['q' + str(i + 1) for i in range(len(case['answers']))])
        answers = [dict(question_id=key, answer=value) for key, value in zip(ids, case['answers'])]
        label_file = out / (case['id'] + '-labels.jsonl')
        answer_file = out / (case['id'] + '-answers.jsonl')
        for path, rows in [(label_file, labels), (answer_file, answers)]:
            path.write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf-8')
        patched = ast.parse(original)
        changed = []
        for node in patched.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                key = node.targets[0].id
                if key in ('ans_file', 'label_file'):
                    assert isinstance(node.value, ast.Constant) and node.value.value == ''
                    node.value = ast.Constant(str(answer_file if key == 'ans_file' else label_file))
                    changed.append(key)
        assert changed == ['ans_file', 'label_file']
        ast.fix_missing_locations(patched)
        env = {}
        buf = io.StringIO()
        error = None
        try:
            with contextlib.redirect_stdout(buf):
                exec(compile(patched, str(SOURCE / 'evaluate.py'), 'exec'), env)
        except Exception as exc:
            error = dict(type=type(exc).__name__, message=str(exc))
        actual = {key: env[key] for key in ['TP', 'TN', 'FP', 'FN', 'acc', 'precision', 'recall', 'f1', 'yes_ratio'] if key in env}
        if 'expected_error' in case:
            passed = error is not None and error['type'] == case['expected_error']
        else:
            passed = error is None and all(abs(actual[k] - v) < 1e-12 for k, v in case['expected'].items())
        (out / (case['id'] + '-stdout.txt')).write_text(buf.getvalue(), encoding='utf-8')
        results.append(dict(id=case['id'], registered=len(labels), predictions=len(answers), actual=actual, error=error, passed=passed))

    utility_tree = ast.parse((SOURCE / 'utils.py').read_text(encoding='utf-8'))
    function = next(n for n in utility_tree.body if isinstance(n, ast.FunctionDef) and n.name == 'create_question')
    env = {}
    exec(compile(ast.Module(body=[function], type_ignores=[]), str(SOURCE / 'utils.py'), 'exec'), env)
    for case in cases['question_cases']:
        value = env['create_question'](1, 'author-image', case['object'], 'yes', case['template'])
        results.append(dict(id=case['id'], actual=value['text'], expected=case['expected'], passed=value['text'] == case['expected']))

    # Arithmetic checks of explicitly identified printed values, not repaired model scores.
    arithmetic = {
        'pope_table5_instructblip_random_f1_from_printed_p_r': 2 * 80.74 * 96.13 / (80.74 + 96.13),
        'pope_table5_printed_f1': 89.29,
        'balanced_all_yes': dict(accuracy=0.5, precision=0.5, recall=1, f1=2 / 3, yes_ratio=1),
    }
    report = dict(scope='24 authored mechanism cases; expected legacy defects are observations, not accepted behavior for Lab103. No model/image/SEEM execution.', python=platform.python_version(), sources=[identity(SOURCE / name) for name in expected], author_cases=identity(HERE / 'author-cases.json'), probe=identity(Path(__file__)), results=results, passed=sum(x['passed'] for x in results), total=len(results), arithmetic=arithmetic)
    save(out / 'report.json', report)
    print(json.dumps(dict(passed=report['passed'], total=report['total'], report=identity(out / 'report.json')), ensure_ascii=False))
    if not all(x['passed'] for x in results):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
