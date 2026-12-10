"""Replay the packaged audit CLI and the original teaching notebook in two fresh kernels."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import nbformat
from nbclient import NotebookClient
from importlib.metadata import version

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STARTER = ROOT / 'docs/public/labs/first-four-labs/first-four-labs.zip'
NOTEBOOK = ROOT / 'labs/06-notebook-state/practice-notebook.ipynb'
EXPECTED = dict(record_count=4, total_correct=28, total_questions=40, met_count=2, accuracy=0.7)


def command(args, cwd, expected_code=0):
    result = subprocess.run(
        [sys.executable, '-B', '-X', 'utf8', *map(str, args)],
        cwd=cwd, capture_output=True, encoding='utf8', timeout=90,
    )
    assert result.returncode == expected_code, (args, result.stdout, result.stderr)
    return result


def streams(cell):
    assert all(o.output_type == 'stream' and o.name == 'stdout' for o in cell.outputs)
    return ''.join(o.text for o in cell.outputs)


def run(starter=STARTER):
    checks = []
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        with ZipFile(starter) as bundle:
            bundle.extractall(work)
        project = work / starter.stem
        audit = project / 'labs/04-practice-audit'
        entry = audit / 'audit.py'
        for flags, expected in [
            ([], EXPECTED),
            (['--learner', '小林'], dict(record_count=2, total_correct=18, total_questions=20, met_count=2, accuracy=0.9)),
            (['--learner', '无此人'], dict(record_count=0, total_correct=0, total_questions=0, met_count=0, accuracy=None)),
            (['--target-rate', '0'], dict(EXPECTED, met_count=4)),
        ]:
            report = json.loads(command([entry, *flags], work).stdout)
            assert report['input_record_count'] == 4 and report['summary'] == expected
            checks.append(dict(args=flags, summary=report['summary']))
        for name in ['duplicate-id.jsonl', 'invalid-type.jsonl']:
            failure = command([entry, '--input', audit / 'data' / name], work, 1)
            assert '处理失败' in failure.stderr
            checks.append(dict(invalid=name, exit=failure.returncode, message=failure.stderr.strip()))
        output = work / '核对 结果.json'
        saved = command([entry, '--output', output], work)
        saved_bytes = output.read_bytes()
        assert json.loads(saved_bytes) == json.loads(saved.stdout)
        repeat = command([entry, '--target-rate', '0', '--output', output], work, 1)
        assert output.read_bytes() == saved_bytes and '处理失败' in repeat.stderr
        tests = command(['-m', 'unittest', 'discover'], audit)
        assert 'OK' in tests.stderr and 'Ran 0 tests' not in tests.stderr

        lab = project / 'labs/06-notebook-state'
        if starter == STARTER:
            shutil.copytree(NOTEBOOK.parent, lab)
        assert (lab / NOTEBOOK.name).read_bytes() == NOTEBOOK.read_bytes()
        script_report = json.loads(command([lab / 'report_from_script.py'], work).stdout)
        assert script_report == EXPECTED

        # Give both kernels their own temporary spec and isolate their history.
        spec_root = work / 'jupyter'
        spec = spec_root / 'kernels/book-review'
        spec.mkdir(parents=True)
        (spec / 'kernel.json').write_text(json.dumps(dict(
            argv=[sys.executable, '-m', 'ipykernel_launcher', '-f', '{connection_file}'],
            display_name='Book review', language='python',
        )), 'utf8')
        os.environ['JUPYTER_PATH'] = str(spec_root)
        os.environ['IPYTHONDIR'] = str(work / 'ipython')
        os.environ['JUPYTER_RUNTIME_DIR'] = str(work / 'runtime')
        notebook_checks = []
        for cwd in (project, lab):
            nb = nbformat.read(lab / NOTEBOOK.name, as_version=4)
            nbformat.validate(nb)
            cells = [c for c in nb.cells if c.cell_type == 'code']
            saved_streams = [streams(c) for c in cells]
            for cell in cells:
                cell.outputs = []
                cell.execution_count = None
            NotebookClient(nb, kernel_name='book-review', timeout=60).execute(cwd=str(cwd))
            outputs = [streams(c) for c in cells]
            assert outputs == saved_streams and len(outputs) == 10
            assert [c.execution_count for c in cells] == list(range(1, 11))
            assert json.loads(outputs[7]) == script_report
            notebook_checks.append(dict(
                cwd=cwd.relative_to(project).as_posix(), matched_saved_outputs=len(outputs),
                execution_counts=[c.execution_count for c in cells], outputs=outputs,
            ))
    return dict(
        python=sys.version.split()[0],
        versions={p: version(p) for p in ['nbformat','nbclient','ipykernel']},
        input_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (starter, NOTEBOOK)},
        cli=checks, overwrite_attempt_exit=repeat.returncode, preserved_first_report=True,
        packaged_tests=tests.stderr.strip().splitlines()[-3:], script=script_report,
        kernels=notebook_checks,
    )


if __name__ == '__main__':
    result = run()
    (HERE / 'part02-labs.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', 'utf8')
    print(result['packaged_tests'], len(result['kernels']), result['script'])
