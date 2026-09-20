"""Execute each prose Python block separately; validate metadata and links."""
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
DRAFT=ROOT/'research/reading/data-mixture-packing-drafts'
FINAL=ROOT/'docs/zh-cn/course/08-data-pretraining'
NAMES=['data-mixtures.md','sequence-packing.md']


def verify():
    known_ids=set()
    for path in (ROOT/'docs/zh-cn').rglob('*.md'):
        found=re.search(r'^id:\s*(\S+)',path.read_text(encoding='utf8'),re.M)
        if found:known_ids.add(found.group(1))
    known_ids.update(['course-data-mixtures','course-sequence-packing'])
    blocks=[];links=[];metadata=[]
    with tempfile.TemporaryDirectory() as tmp:
        for name in NAMES:
            path=DRAFT/name
            if not path.exists():path=FINAL/name
            text=path.read_text(encoding='utf8');meta=yaml.safe_load(text.split('---',2)[1])
            assert meta['id'] in known_ids and meta['kind']=='course'
            assert meta['order'] in [803,804]
            prose=re.sub(r'```.*?```','',text,flags=re.S)
            assert len(re.findall(r'^# ',prose,re.M))==1
            assert text.count('<details>')==text.count('</details>')==6
            assert text.count('<summary>')==text.count('</summary>')==6
            metadata.append(dict(page=name,id=meta['id'],order=meta['order'],answer_containers=6))
            for rid in meta['related']+[p['id'] for p in meta['prerequisites']]:assert rid in known_ids,rid
            urls=re.findall(r'\]\((/zh-cn/[^)#]+|\.\.?/[^)#]+)(?:#[^)]*)?\)',text)
            urls += [p['link'] for p in meta['prerequisites']]
            for url in urls:
                if url.startswith('/zh-cn/'):
                    target=ROOT/'docs'/(url.lstrip('/')+'.md')
                elif url.startswith('./') and url[2:]+'.md' in NAMES:
                    target=DRAFT/(url[2:]+'.md')
                else:target=(FINAL/(url+'.md')).resolve()
                assert target.is_file(),(name,url,target)
                links.append(dict(page=name,url=url))
            for number,source in enumerate(re.findall(r'```python\s*\n(.*?)\n```',text,re.S),1):
                code=Path(tmp)/f'{path.stem}-{number}.py';code.write_text(source,encoding='utf8')
                result=subprocess.run([sys.executable,'-X','utf8',str(code)],cwd=tmp,capture_output=True,text=True,encoding='utf8',check=True)
                blocks.append(dict(page=name,block=number,stdout=result.stdout,stderr=result.stderr))
    assert len(blocks)==5
    assert blocks[0]['stdout'].splitlines()==['concept 3 34 37','code 3 69 72','qa 3 82 85']
    assert '[0.678154, 0.174248, 0.147598]' in blocks[1]['stdout']
    assert blocks[2]['stdout'].splitlines()[-1]=='5'
    assert blocks[3]['stdout'].splitlines()==['[0]','[0, 1]','[0, 1, 2]','[3]','[3, 4]','[3, 4, 5]','[6]','[7]']
    assert blocks[4]['stdout'].splitlines()==['2 1.386294','[0.0, 0.0, 0.0, 0.0]']
    results={}
    for script in ['check_examples.py','verify_saved.py']:
        p=ROOT/'labs/37-data-mixture-packing'/script
        result=subprocess.run([sys.executable,'-X','utf8',str(p)],cwd=ROOT,capture_output=True,text=True,encoding='utf8',check=True)
        results[script]=json.loads(result.stdout)
        assert not result.stderr,result.stderr
    report=ROOT/'labs/37-data-mixture-packing/outputs/cpu-float64-20260920/report.json'
    return dict(status='passed',date='2026-09-20',python_blocks=blocks,links=links,metadata=metadata,
                lab_checks=results,formal_report_sha256=hashlib.sha256(report.read_bytes()).hexdigest(),
                answers='12 details containers checked structurally; author separately reviewed and recalculated 12 answers, not proven correct by this counter',
                scope='CPU float64 teaching computations; no training, GPU, network API, dependency edits or shared site build')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path)
    args=parser.parse_args();result=verify()
    if args.output:
        with args.output.open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))
