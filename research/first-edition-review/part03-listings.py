"""Run the published Python listings and compare the numerical output printed in the text."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy

HERE = Path(__file__).resolve().parent
DOCS = HERE.parents[1] / 'docs/zh-cn/course/03-math-ml'
# Each tuple identifies a script followed by a printed result (some pages print
# more than the excerpt). Diagrams of axis alignment and raw input tables are excluded.
EXPECTED = {301: [(0,1),(3,4)], 302: [(2,3),(5,6),(8,9),(12,13),(14,15)],
            306: [(3,4)], 309: [(1,2)], 310: [(3,4)], 311: [(3,4)], 312: [(0,1)]}


def normalized(text):
    return re.sub(r'\s+', ' ', text).strip()


def replay():
    pages = []
    for path in sorted(DOCS.glob('*.md')):
        source = path.read_text('utf8')
        number = int(re.search(r'^order: (\d+)$',source,re.M)[1])
        blocks = re.findall(r'^`{3}([^\n]*)\n(.*?)^`{3}',source,re.M|re.S)
        runs = {}
        with TemporaryDirectory() as tmp:
            for i,(language,code) in enumerate(blocks):
                if language != 'python':
                    continue
                script = Path(tmp) / f'part{number}-{i}.py'
                script.write_text(code,encoding='utf8')
                result = subprocess.run([sys.executable,'-B','-X','utf8',script],cwd=tmp,
                                        env=dict(os.environ,PYTHONIOENCODING='utf-8'),capture_output=True,
                                        encoding='utf8',timeout=120)
                assert result.returncode == 0, (path.name,i,result.stderr)
                runs[i] = dict(stdout=result.stdout.strip(),stderr=result.stderr.strip())
        matches = []
        for i,j in EXPECTED.get(number,[]):
            assert blocks[j][0]=='text'
            expected = normalized(blocks[j][1])
            actual = normalized(runs[i]['stdout'])
            assert expected in actual, (number,i,expected,actual)
            matches.append(dict(code=i,printed_example=j))
        pages.append(dict(number=number,chapter=path.stem,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                          runs=runs,printed_examples=matches))
    assert len(pages) == 14
    return sorted(pages,key=lambda p:p['number'])


if __name__ == '__main__':
    pages = replay()
    evidence = dict(python=sys.version.split()[0],numpy=numpy.__version__,pages=pages)
    (HERE/'part03-listings.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(len(pages),sum(len(p['runs']) for p in pages),sum(len(p['printed_examples']) for p in pages))
