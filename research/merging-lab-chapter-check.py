"""Execute the chapter's one small code fence and verify preserved formal inputs.

The six arithmetic exercises and every table row are checked by the separate
independent review; this script does not repeat model scoring or training.
"""
import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
CHAPTER = ROOT / 'research/reading/merging-drafts/combining-adapted-models.md'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    raw = CHAPTER.read_text(encoding='utf-8')
    blocks = re.findall(r'^```python\n(.*?)^```', raw, re.M | re.S)
    assert len(blocks) == 1
    tree = ast.parse(blocks[0])
    imports = [n for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))]
    assert len(imports) == 1 and isinstance(imports[0], ast.ImportFrom) and imports[0].module == 'fractions'
    assert not any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                   and n.func.id in {'open', 'exec', 'eval', '__import__'} for n in ast.walk(tree))
    # This is the exact complete authored block, rather than a mirrored example.
    result = subprocess.run([sys.executable, '-B', '-X', 'utf8', '-c', blocks[0]],
                            cwd=ROOT.parent, capture_output=True, text=True,
                            encoding='utf-8', check=False)
    assert result.returncode == 0 and result.stdout.strip() == '(Fraction(5, 1),)' and not result.stderr
    plan_path = ROOT / 'research/reading/merging-lab-formal-run-plan.json'
    plan = json.loads(plan_path.read_text(encoding='utf-8'))
    inputs = []
    for entry in plan['inputs']:
        current = digest(ROOT / entry['path'])
        assert current == entry['sha256'], entry['path']
        inputs.append({'path': entry['path'], 'sha256': current})
    lab = ROOT / 'labs/57-model-merging'
    assert (lab / 'fixture.json').read_bytes() == (ROOT / 'research/reading/merging-lab-design-fixture.json').read_bytes()
    saved = lab / 'results/reference-v1'
    assert (saved / 'validation/selection.json').read_bytes() == (saved / 'holdout/selection.json').read_bytes()
    expected = {
        'validation/selection.json':'51f2533ba3b674bab9a9a428f00299153d189c828f31be047e270b19f978dd53',
        'holdout/started.json':'114df3dd242f8a0e993ab7a974475f17c7eb3548dc8033552753bbb5eac7d84d',
        'holdout/holdout.json':'86b5ab291cab69b99f356b8cb35ac9d62aa2c90f5a7fed51fb5751f939d73de4',
    }
    for name, value in expected.items():
        assert digest(saved / name) == value, name
    payload = {
        'status':'passed', 'chapter_sha256':digest(CHAPTER), 'script_sha256':digest(Path(__file__)),
        'code_fences_executed':1, 'code_block_stdout':result.stdout,
        'code_block_stderr':result.stderr, 'code_block_returncode':result.returncode,
        'formal_inputs_unchanged':inputs, 'formal_run_plan_sha256':digest(plan_path),
        'report_hashes_unchanged':expected, 'design_fixture_exact_copy':True,
        'selection_saved_copy_exact':True,
        'scope':'One standalone Fraction code fence executed in a subprocess from another cwd; identity preservation only. Six exercises/tables are covered by independent review; no Lab scoring replay, tuning or new model run.'
    }
    with args.output.open('x', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(json.dumps({'status':'passed', 'code_blocks':1, 'unchanged_inputs':len(inputs),
                      'chapter_sha256':payload['chapter_sha256']}))


if __name__ == '__main__':
    main()
