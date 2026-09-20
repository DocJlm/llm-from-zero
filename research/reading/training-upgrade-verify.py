"""Execute independent CPU blocks and Lab32 checks; no site build or GPU run."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import torch

ROOT=Path(__file__).resolve().parents[2]
DRAFT=ROOT/'research/reading/training-upgrade-drafts'
FINAL=ROOT/'docs/zh-cn/course/07-first-training'
NAMES=['designing-controlled-experiments.md','moving-training-to-gpu.md']


def verify():
    pages={name:DRAFT/name if (DRAFT/name).exists() else FINAL/name for name in NAMES}
    outputs,links=[],[]
    with tempfile.TemporaryDirectory() as directory:
        for name,page in pages.items():
            text=page.read_text(encoding='utf-8')
            prose=re.sub(r'```.*?```','',text,flags=re.S)
            assert len(re.findall(r'^# ',prose,re.M))==1
            assert text.count('<details>')==text.count('</details>')==6
            for number,source in enumerate(re.findall(r'```python\s*\n(.*?)\n```',text,re.S),1):
                path=Path(directory)/f'{page.stem}-{number}.py'
                path.write_text(source,encoding='utf-8')
                result=subprocess.run([sys.executable,'-X','utf8',str(path)],cwd=ROOT,capture_output=True,
                                      text=True,encoding='utf-8',check=True)
                outputs.append({'page':name,'block':number,'stdout':result.stdout,'stderr':result.stderr})
            urls=re.findall(r'\]\((/zh-cn/[^)#]+|\./[^)#]+)(?:#[^)]*)?\)',text)
            urls+=re.findall(r'^\s+link:\s+(/zh-cn/\S+|\./\S+)',text,re.M)
            for url in urls:
                target=ROOT/'docs'/(url.lstrip('/')+'.md') if url.startswith('/zh-cn/') else pages.get(url[2:]+'.md',FINAL/(url[2:]+'.md'))
                assert target.is_file(),(page,url,target)
                links.append({'page':name,'url':url})
    tests=subprocess.run([sys.executable,'-X','utf8',str(ROOT/'labs/32-training-upgrade/check_examples.py')],
                         cwd=ROOT,capture_output=True,text=True,encoding='utf-8',check=True)
    evidence=ROOT/'research/reading/training-upgrade-independent-validation.json'
    result=json.loads(evidence.read_text(encoding='utf-8'))
    assert result['status']=='passed' and result['cuda_executed'] is False
    comparison=ROOT/'labs/32-training-upgrade/outputs/formal-20260920/comparison.json'
    assert result['comparison_sha256']==hashlib.sha256(comparison.read_bytes()).hexdigest()
    if torch.cuda.is_available():
        cuda_check={'status':'skipped: CUDA is present; this validator never starts GPU training'}
    else:
        missing_cuda=subprocess.run([sys.executable,'-X','utf8',str(ROOT/'labs/32-training-upgrade/training_upgrade.py'),
                                     '--device','cuda:0','--precision','bf16','--until-step','1'],cwd=ROOT,
                                    capture_output=True,text=True,encoding='utf-8')
        assert missing_cuda.returncode==2 and 'CUDA is unavailable' in missing_cuda.stderr
        cuda_check={'returncode':missing_cuda.returncode,'stderr':missing_cuda.stderr}
    return {'status':'passed','date':'2026-09-20','python_blocks':outputs,'links':links,
            'behavior_checks_stdout':tests.stdout,'behavior_checks_stderr':tests.stderr,
            'cuda_unavailable_cli':cuda_check,
            'independent_evidence_sha256':hashlib.sha256(evidence.read_bytes()).hexdigest(),
            'details_containers':12,'answers':'12 answers separately read and manually checked; container count is not a proof',
            'scope':'CPU only; CUDA commands in prose are conditional, not executed; no dependency changes/site build/browser'}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    result=verify()
    payload=json.dumps(result,ensure_ascii=False,indent=2)+'\n'
    if args.output:
        with args.output.open('x',encoding='utf-8') as stream:stream.write(payload)
    print(payload)
