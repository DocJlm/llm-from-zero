"""Run the fourth part's Python listings as scripts with the pinned CPU packages."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy
import torch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def check_pages():
    pages = []
    with TemporaryDirectory() as tmp:
        project = Path(tmp) / '教材 副本'
        dependency = Path('labs/16-validation-checkpoints')
        shutil.copytree(ROOT/dependency,project/dependency,ignore=shutil.ignore_patterns('__pycache__'))
        for path in sorted((ROOT/'docs/zh-cn/course/04-neural-networks').glob('*.md')):
            source = path.read_text('utf8')
            blocks = re.findall(r'^`{3}([^\n]*)\n(.*?)^`{3}',source,re.M|re.S)
            number = int(re.search(r'^order: (\d+)$',source,re.M)[1])
            runs = []
            for i,(lang,code) in enumerate(blocks):
                if lang != 'python':
                    continue
                script = project / f'lesson{number}-{i}.py'
                script.write_text(code,encoding='utf8')
                proc = subprocess.run([sys.executable,'-B','-X','utf8',script],cwd=project,
                                      env=dict(os.environ,PYTHONIOENCODING='utf8',OMP_NUM_THREADS='1',
                                               MKL_NUM_THREADS='1'),
                                      encoding='utf8',capture_output=True,timeout=90)
                assert proc.returncode == 0,(path.stem,i,proc.stderr)
                runs.append(dict(fence=i,stdout=proc.stdout.strip(),stderr=proc.stderr.strip()))
            pages.append(dict(number=number,chapter=path.stem,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),runs=runs))
    return sorted(pages,key=lambda p:p['number'])


if __name__ == '__main__':
    assert sys.version_info[:2] == (3,12) and torch.__version__ == '2.8.0+cpu' and numpy.__version__ == '2.5.3'
    pages = check_pages()
    assert len(pages)==13
    out = dict(python=sys.version.split()[0],numpy=numpy.__version__,torch=torch.__version__,
               device=str(torch.tensor([1.0]).device),threads=1,pages=pages)
    (HERE/'part04-cpu.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print(len(pages),sum(len(p['runs']) for p in pages))
