"""Execute six independent prose blocks; validate metadata and existing links."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import yaml

ROOT=Path(__file__).resolve().parents[2]
DRAFT=ROOT/'research/reading/attention-positions-drafts'
FINAL=ROOT/'docs/zh-cn/course/09-modern-architectures'


def verify():
    known={}
    for folder in (ROOT/'docs/zh-cn',ROOT/'research/reading/architecture-scaling-drafts',DRAFT):
        for path in folder.rglob('*.md'):
            match=re.search(r'^id:\s*(\S+)',path.read_text(encoding='utf-8'),re.M)
            if match:known[match.group(1)]=path

    def resolve(url):
        path=ROOT/'docs'/(url.lstrip('/')+'.md')
        if path.parent==FINAL:
            for draft in (DRAFT,ROOT/'research/reading/architecture-scaling-drafts'):
                candidate=draft/path.name
                if candidate.exists():return candidate
        return path

    blocks,metadata,links=[],[],[]
    with tempfile.TemporaryDirectory(prefix='lab43-prose-') as temporary:
        for name,order in [('shared-key-values.md',903),('rotary-and-long-context.md',904)]:
            path=DRAFT/name
            text=path.read_text(encoding='utf-8')
            meta=yaml.safe_load(text.split('---',2)[1])
            assert meta['kind']=='course' and meta['order']==order
            assert len(re.findall(r'^# ',text,re.M))==1
            assert text.count('<details>')==text.count('</details>')==6
            assert text.count('<summary>')==text.count('</summary>')==6
            for key in meta['related']+[p['id'] for p in meta['prerequisites']]:
                assert key in known,(name,key)
            for prerequisite in meta['prerequisites']:
                target=resolve(prerequisite['link'])
                assert target.is_file(),(name,target)
                tid=re.search(r'^id:\s*(\S+)',target.read_text(encoding='utf-8'),re.M).group(1)
                assert tid==prerequisite['id'],(name,tid)
            for url in re.findall(r'\]\((/zh-cn/[^)#]+)(?:#[^)]*)?\)',text):
                target=resolve(url)
                assert target.is_file(),(name,url)
                links.append(dict(page=name,url=url,actual_source=str(target.relative_to(ROOT))))
            for index,code in enumerate(re.findall(r'```python\s*\n(.*?)\n```',text,re.S),1):
                file=Path(temporary)/f'{path.stem}-{index}.py'
                file.write_text(code,encoding='utf-8')
                result=subprocess.run([sys.executable,'-X','utf8',str(file)],cwd=temporary,capture_output=True,text=True,encoding='utf-8',check=True)
                assert not result.stderr,result.stderr
                blocks.append(dict(page=name,block=index,stdout=result.stdout))
            metadata.append(dict(page=name,id=meta['id'],order=order,answer_containers=6,
                                 sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        assert len(blocks)==6
        assert blocks[0]['stdout'].splitlines()==['1 [0, 0, 0, 0]','2 [0, 0, 1, 1]','4 [0, 1, 2, 3]']
        lab=ROOT/'labs/43-attention-positions'
        check=subprocess.run([sys.executable,'-X','utf8',str(lab/'check_examples.py')],cwd=temporary,capture_output=True,text=True,encoding='utf-8',check=True)
        saved=subprocess.run([sys.executable,'-X','utf8',str(lab/'verify_saved.py')],cwd=temporary,capture_output=True,text=True,encoding='utf-8',check=True)
    return dict(status='passed',date='2026-09-20',metadata=metadata,links=links,python_blocks=blocks,
                checks_stdout=check.stdout,checks_stderr=check.stderr,
                independent_saved_recalculation=json.loads(saved.stdout),
                answers='12 answer containers counted; author separately read/recalculated all12 answers. Container counting does not prove answer correctness.',
                scope='6 independent Python blocks,31behaviour checks,independent standard-library verification from other cwd; no site build/browser/GPU/task training')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path)
    args=p.parse_args()
    result=verify()
    if args.output:
        with args.output.open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
    print(json.dumps(result,ensure_ascii=False,indent=2))
