"""Run five independent prose examples and the Lab34 checks, without site build."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
DRAFT=ROOT/'research/reading/data-pipeline-drafts'
FINAL=ROOT/'docs/zh-cn/course/08-data-pretraining'
NAMES=['data-provenance.md','data-cleaning-dedup.md']


def verify():
    outputs=[];links=[]
    known_ids=set()
    for file in (ROOT/'docs/zh-cn').rglob('*.md'):
        match=re.search(r'^id:\s*(\S+)',file.read_text(encoding='utf-8'),re.M)
        if match:known_ids.add(match.group(1))
    known_ids.update(['course-data-provenance','course-data-cleaning-dedup'])
    with tempfile.TemporaryDirectory() as tmp:
        for name in NAMES:
            page=DRAFT/name if (DRAFT/name).exists() else FINAL/name
            text=page.read_text(encoding='utf-8')
            assert text.count('<details>')==text.count('</details>')==6
            assert len(re.findall(r'^# ',text,re.M))==1
            for number,source in enumerate(re.findall(r'```python\s*\n(.*?)\n```',text,re.S),1):
                path=Path(tmp)/f'{page.stem}-{number}.py';path.write_text(source,encoding='utf-8')
                result=subprocess.run([sys.executable,'-X','utf8',str(path)],cwd=tmp,capture_output=True,text=True,encoding='utf-8',check=True)
                outputs.append({'page':name,'block':number,'stdout':result.stdout,'stderr':result.stderr})
            for rid in re.findall(r'^\s+- (course-[\w-]+|model-[\w-]+)\s*$',text,re.M):assert rid in known_ids,rid
            urls=re.findall(r'\]\((/zh-cn/[^)#]+|\.\.?/[^)#]+)(?:#[^)]*)?\)',text)
            urls+=re.findall(r'^\s+link:\s+(/zh-cn/\S+|\.\.?/\S+)',text,re.M)
            for url in urls:
                if url.startswith('/zh-cn/'):
                    target=ROOT/'docs'/(url.lstrip('/')+'.md')
                elif url.startswith('./') and url[2:]+'.md' in NAMES:
                    target=DRAFT/(url[2:]+'.md')
                    if not target.exists():target=FINAL/(url[2:]+'.md')
                else:target=(FINAL/(url+'.md')).resolve()
                assert target.is_file(),(page,url,target)
                links.append({'page':name,'url':url})
    assert len(outputs)==5
    tests=subprocess.run([sys.executable,'-X','utf8',str(ROOT/'labs/34-data-pipeline/check_examples.py')],
                         cwd=ROOT,capture_output=True,text=True,encoding='utf-8',check=True)
    independent=ROOT/'research/reading/data-pipeline-independent-validation.json'
    evidence=json.loads(independent.read_text(encoding='utf-8'))
    formal=ROOT/'labs/34-data-pipeline/outputs/formal-20260920/report.json'
    assert evidence['status']=='passed' and evidence['report_sha256']==hashlib.sha256(formal.read_bytes()).hexdigest()
    return {'status':'passed','date':'2026-09-20','python_examples':outputs,'links':links,
            'tests_stdout':tests.stdout,'tests_stderr':tests.stderr,
            'independent_sha256':hashlib.sha256(independent.read_bytes()).hexdigest(),
            'answers':'12 details containers; author separately read and manually checked all answers',
            'scope':'standard-library text pipeline only; no model training, third-party corpus download, dependency changes or site build'}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path)
    args=parser.parse_args();result=verify()
    if args.output:
        with args.output.open('x',encoding='utf-8',newline='\n') as stream:json.dump(result,stream,ensure_ascii=False,indent=2);stream.write('\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))
