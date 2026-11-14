"""Run the five course labs from temporary copies and resume Lab16's own checkpoint."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import torch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LABS = {
    '12-torch-basics':'torch_basics',
    '13-modules-and-training':'modules_training',
    '15-batches-loss-optimization':'batches_loss_optimization',
    '16-validation-checkpoints':'validation_checkpoints',
    '17-training-diagnostics':'training_diagnostics',
}


def call(script, *flags):
    result = subprocess.run([sys.executable,'-B','-X','utf8',script,*map(str,flags)],cwd=script.parent,
                            env=dict(os.environ,PYTHONIOENCODING='utf8',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1'),
                            encoding='utf8',capture_output=True,timeout=240)
    assert result.returncode == 0,(script.name,result.stdout[-500:],result.stderr[-800:])
    return result


def replay(folder,slug,stem):
    lab = folder/slug
    shutil.copytree(ROOT/'labs'/slug,lab,ignore=shutil.ignore_patterns('__pycache__'))
    cli = lab/(stem+'.py')
    output = folder/('运行 '+slug)
    default = call(cli)
    default_summary = json.loads(default.stdout)
    flags = '--output-dir' if slug[:2] in ('12','13','15') else '--output'
    call(cli,flags,output)
    report = json.loads((output/'report.json').read_bytes())
    test = call(lab/'check_examples.py')
    lines = test.stderr + '\n' + test.stdout
    matched = re.search(r'Ran (\d+) tests?',lines)
    if matched: assert test.stderr.strip().endswith('OK')
    else: matched = re.search(r'(\d+) focused checks passed',lines)
    assert matched,lines[-250:]
    row = dict(slug=slug,cli=cli.name,cli_sha256=hashlib.sha256(cli.read_bytes()).hexdigest(),
               checker_sha256=hashlib.sha256((lab/'check_examples.py').read_bytes()).hexdigest(),
               checks=int(matched[1]),outputs=sorted(p.name for p in output.iterdir()),
               summary_fields=sorted(default_summary),report_fields=sorted(report))
    if slug.startswith('16'):
        resumed = call(cli,'--resume',output/'checkpoint-step3.pt')
        row['resumed_summary'] = json.loads(resumed.stdout)
        assert row['resumed_summary']['resumed_steps'] == [4,5,6]
    return row


if __name__ == '__main__':
    assert torch.__version__=='2.8.0+cpu'
    with TemporaryDirectory() as tmp:
        rows = [replay(Path(tmp),slug,stem) for slug,stem in LABS.items()]
    result = dict(python=sys.version.split()[0],torch=torch.__version__,labs=rows)
    (HERE/'part04-labs.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print([(r['slug'],r['checks']) for r in rows])
