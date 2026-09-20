"""Check the author's complete chapter snippets and bounded arithmetic; no Lab training."""
import argparse
import ast
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
CHAPTER = ROOT / 'research/reading/distillation-drafts/learning-from-a-teacher.md'
REPORT = ROOT / 'labs/56-distillation/outputs/cpu-formal-v1/report.json'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.output and args.output.exists():
        raise FileExistsError('Preserve the earlier author check')
    text = CHAPTER.read_text(encoding='utf-8')
    report = json.loads(REPORT.read_text(encoding='utf-8'))
    checks = []

    def check(name, condition, detail=None):
        if not condition:
            raise AssertionError(name)
        checks.append({'name': name, 'passed': True, 'detail': detail})

    blocks = re.findall(r'^```python\n(.*?)^```', text, flags=re.M | re.S)
    check('exactly_two_complete_python_blocks', len(blocks) == 2)
    captures, namespaces = [], []
    for index, code in enumerate(blocks):
        tree = ast.parse(code)
        imports = [node for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom))]
        check(f'block_{index}_imports_math_only', all(isinstance(n, ast.Import)
              and all(a.name == 'math' for a in n.names) for n in imports))
        check(f'block_{index}_no_io_calls', not any(isinstance(n, ast.Call)
              and isinstance(n.func, ast.Name) and n.func.id in {'open', 'eval', 'exec', '__import__'}
              for n in ast.walk(tree)))
        capture, namespace = io.StringIO(), {}
        with redirect_stdout(capture):
            exec(compile(tree, f'<chapter-python-{index}>', 'exec'), namespace)
        captures.append(capture.getvalue())
        namespaces.append(namespace)
    sf = namespaces[0]['distribution']
    p, q = [.7, .2, .1], [.2, .3, .5]
    entropy = lambda ps: -math.fsum(v * math.log(v) for v in ps)
    ce = -math.fsum(a * math.log(b) for a, b in zip(p, q))
    kl = math.fsum(a * math.log(a / b) for a, b in zip(p, q))
    check('intro_soft_CE_entropy_KL', abs(ce - entropy(p) - kl) < 1e-14
          and abs(ce - 1.43672) < 5e-6, {'CE': ce, 'H': entropy(p), 'KL': kl})
    check('intro_hard_NLL_and_gradients', abs(-math.log(.2) - 1.60944) < 5e-6
          and max(abs(a - b) for a, b in zip([v - t for v, t in zip(q, p)], [-.5, .1, .4])) < 1e-14)
    teachers = [2., 0., -1.]
    students = [.3, -.2, .1]
    for t, expected in [(1., -.43146805), (2., -.51180650), (100., -.47977275)]:
        pt, qt = sf(teachers, t), sf(students, t)
        grad = t * (qt[0] - pt[0])
        check(f'exercise2_T{t}_gradient', abs(grad - expected) < 5e-9, grad)
        shifted = sf([v + 7 for v in teachers], t)
        check(f'exercise2_T{t}_teacher_shift', max(abs(a - b) for a, b in zip(pt, shifted)) < 1e-14)
    mean_z, mean_v = math.fsum(students) / 3, math.fsum(teachers) / 3
    limit = [((z - mean_z) - (v - mean_v)) / 3 for z, v in zip(students, teachers)]
    check('exercise2_centered_limit', abs(mean_z - 1 / 15) < 1e-14
          and max(abs(a - b) for a, b in zip(limit, [-.47777778, .02222222, .45555556])) < 5e-9, limit)
    ns = namespaces[1]
    check('exercise3_four_joint_probabilities', max(abs(a - b) for a, b in zip(ns['p'], [.33, .27, .02, .38])) < 1e-14)
    check('sequence_three_objectives', all(abs(ns[k] - v) < 5e-9 for k, v in
          [('full_sequence', 1.28742149), ('hard_mode', .79850770), ('fixed_aa_prefix', 1.54012319)]), captures[1].strip())
    ha, hb = entropy([.55, .45]), entropy([.05, .95])
    check('exercise5_nonconstant_teacher_entropy', abs(ha - .68813881) < 5e-9
          and abs(hb - .19851524) < 5e-9 and abs(ha - hb - .48962357) < 5e-9,
          {'H_A': ha, 'H_B': hb, 'difference': ha - hb})
    check('exercise6_denominators_and_parameter_storage', 2 * 2 == 4 and 2 * 3 * 2 == 12
          and 5 * 4 + 4 + 4 * 2 + 2 == 34 and 34 * 8 == 272)
    check('exercise6_logits_storage', 8 * 1024 * 32768 * 2 == 536870912
          and 536870912 / 2**30 == .5)
    check('engineering_cost_different_offline_numerators', abs(1.5e21 / 1.66e20 - 9.036) < .0005
          and abs(4.9e21 / 1.66e20 - 29.518) < .0005)
    check('six_exercises_and_six_answers', len(re.findall(r'^### [1-6]\. ', text, flags=re.M)) == 6
          and text.count('<summary>展开解答</summary>') == 6)
    check('details_balanced_with_one_deeper_box', text.count('<details>') == text.count('</details>') == 7)
    check('frontmatter_prerequisites_exist', all(token in text for token in ['course-chat-templates-labels', 'course-direct-preference-optimization'])
          and 'id: course-chat-templates-labels' in (ROOT / 'docs/zh-cn/course/10-finetuning/chat-templates-and-labels.md').read_text(encoding='utf-8'))
    check('formal_report_counts_used_correctly', report['counts']['FD_coordinates'] == 448
          and report['counts']['independent_updates'] == 6 and len(report['checks']) == 45
          and all(v['passed'] for v in report['checks']))
    check('formal_report_gradient_bound', abs(max(r['maximum_absolute_error'] for r in report['finite_differences'].values()) - 4.130261688217729e-10) < 1e-20)

    # These CLI paths reject an existing output BEFORE run(); no optimizer work occurs.
    before = sha256(REPORT.read_bytes()).hexdigest()
    commands = [
        [str(ROOT / 'labs/56-distillation/run_lab.py'), '--output', str(REPORT.parent)],
        [str(ROOT / 'labs/56-distillation/checks.py'), '--record', str(ROOT / 'research/reading/distillation-lab-behavior-checks.json')],
        [str(ROOT / 'labs/56-distillation/verify_saved.py'), '--record', str(ROOT / 'research/reading/distillation-lab-saved-verification.json')],
    ]
    refusals = []
    for index, command in enumerate(commands):
        result = subprocess.run([sys.executable, '-B', '-X', 'utf8', *command],
                                cwd=ROOT.parent, capture_output=True, text=True, encoding='utf-8', check=False)
        check(f'existing_output_cli_{index}_refused_from_other_cwd', result.returncode != 0
              and 'FileExistsError' in result.stderr)
        refusals.append({'command': command, 'returncode': result.returncode, 'last_stderr_line': result.stderr.strip().splitlines()[-1]})
    check('formal_report_preserved_by_cli_checks', sha256(REPORT.read_bytes()).hexdigest() == before)
    payload = {'status': 'passed', 'checks': checks, 'check_count': len(checks),
               'chapter_sha256': sha256(CHAPTER.read_bytes()).hexdigest(),
               'script_sha256': sha256(Path(__file__).read_bytes()).hexdigest(),
               'formal_report_sha256': before, 'python_block_outputs': captures, 'CLI_refusals': refusals,
               'scope': 'Two standard-library chapter code blocks, arithmetic and existing-output rejection. No new Lab optimizer run, model/API/GPU execution; not a website review.'}
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': payload['status'], 'checks': len(checks), 'code_blocks': len(blocks),
                      'chapter_sha256': payload['chapter_sha256']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
