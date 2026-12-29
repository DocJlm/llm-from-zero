"""Check the frozen evidence and run the relevant Node suites without expanding the author checkout."""
from pathlib import Path
import json
import hashlib
import os
import re
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PREFIX='part02-goals-20261229'
REVISION='8d1d479506c720f9230d6db7b6bd7a24a56ce47e'


def read(suffix):
    return json.loads((HERE/(PREFIX+suffix+'.json')).read_bytes())


def verify():
    source=(HERE/(PREFIX+'.md')).read_text('utf8')
    rows=re.findall(r'^\| \[(\d+\.\d+)\]\(([^)]+)\) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|$',source,re.M)
    catalog=json.loads((ROOT/'docs/.vitepress/theme/data/catalog.json').read_bytes())
    expected=[]
    site=read('-site')
    for chapter in sorted((c for c in catalog if c['kind']=='course' and 201<=c['order']<=210),key=lambda c:c['order']):
        path='docs/zh-cn/'+chapter['slug']+'.md'
        assert path in site['inputs']
        text=(ROOT/path).read_text('utf8')
        goals=text.split('goals:\n')[1].split('\nsources:')[0].splitlines()
        assert goals==['  - '+g for g in chapter['goals']]
        expected.extend((str(chapter['order'])+'.'+str(i+1),'../../'+path) for i in range(len(goals)))
    assert len(rows)==49 and [(k,p) for k,p,*_ in rows]==expected
    for key,path,phrase,task,check in rows:
        assert phrase in (HERE/path).read_text('utf8') and len(task)>7 and len(check)>15,key
    for link in re.findall(r'\]\(([^)]+)\)',source):
        assert link.startswith('https://') or (HERE/link.split('#')[0]).is_file(),link
    for path,digest in site['inputs'].items():
        assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest,path
    assert 'docs/zh-cn/labs/practice-audit.md' in site['inputs']
    for path in sorted(HERE.glob(PREFIX+'*')):
        if path.suffix=='.md' or path==Path(__file__).resolve(): continue
        name=path.relative_to(ROOT).as_posix()
        assert subprocess.check_output(['git','show',REVISION+':'+name],cwd=ROOT)==path.read_bytes(),name
    assert site['released'] and not site['errors'] and not site['uploaded']
    assert len(site['visits'])==44 and len(site['states'])==16 and len(site['links'])==16
    assert all(row[-1]<=1 for row in site['visits'])
    assert sum(isinstance(r[2],str) for r in site['links'])==8
    first=read('')
    assert [s['bom'] for s in first['files']]==[True,False,False]
    assert len(first['examples'])==14 and first['programs']['pdb']==['0','0','0.6']
    assert first['git']['final_clean'] and [r['exit'] for r in first['architecture']]==[0,0,0,1,0,0]
    cases=read('-cases')
    assert len(cases['retries'])==7 and len(cases['practice']['checks'])==5
    assert len(cases['practice']['events'])==4 and cases['practice']['separateReports']
    for name,info in cases['packages'].items():
        raw=subprocess.check_output(['git','show',f'HEAD:docs/public/labs/{name}/{name}.zip'],cwd=ROOT)
        assert hashlib.sha256(raw).hexdigest()==info['sha256'] and len(info['tests'])==12
    kernels=read('-kernels')
    assert len(kernels['kernels'])==2 and all(r['matched_saved_outputs']==10 for r in kernels['kernels'])
    assert kernels['added']['uninitialized']=='NameError'
    assert [r['printed'][-1] for r in kernels['added']['histories']]==['8.5','8.0']
    interface=read('-jupyter')
    assert [x['cell'] for x in interface['moved']]==[1,2,3,2]
    assert interface['moved'][-1]['output'].endswith('0.9') and interface['fresh']['output'].endswith('0.8')
    assert interface['counts']==[f'[{n}]:' for n in range(1,11)]
    assert '28/40=0.7' in interface['summary']['output']
    print('10 chapters, 49 goals, Lab04, both archives, six kernels, JupyterLab and local VitePress evidence')


def node():
    # Preserve the download tests unchanged. Only their two ZIPs and exact inputs are needed.
    from tempfile import TemporaryDirectory
    base=HERE.relative_to(ROOT)
    starter=base/'notebook-order-20261226-package.json'
    meta=json.loads(starter.read_bytes())
    lesson='docs/zh-cn/course/02-computer-python/notebooks-and-scripts.md'
    with TemporaryDirectory() as folder:
     work=Path(folder)
     sources=['tests/notebook-order.test.mjs','docs/.vitepress/theme/utils/notebook-order.mjs',lesson,base/'notebook-state-pack.py',*base.glob('notebook-order-20261226-kernel.*'),starter,starter.with_suffix('.py'),'labs/06-notebook-state/practice-notebook.ipynb','labs/06-notebook-state/requirements.txt','docs/public/labs/archive-checksums.txt','docs/public/notices/experiment-packages.txt',*meta['contents']['shared'],*('docs/public/'+k for k in meta['downloads'])]
     for name in sources:
      src=Path(name)
      dest=work/src
      dest.parent.mkdir(exist_ok=True,parents=True)
      dest.write_bytes(src.read_bytes() if src.exists() else subprocess.check_output(['git','show','HEAD:'+src.as_posix()]))
     proc=subprocess.run(['node','--test','tests/part02-practice.test.mjs','tests/git-versions.test.mjs','tests/reverse-records.test.mjs',str(work/'tests/notebook-order.test.mjs')],capture_output=True)
     r=proc.stdout.decode('utf8','replace')
     print('\n'.join(s for s in r.splitlines() if s.startswith(('not ok','# pass','# fail')) or 'error:' in s)[-760:])
     assert proc.returncode==0 and '# pass 19' in r
    assert not work.exists()
    print('released two ZIPs in test fixture')


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    os.chdir(ROOT)
    verify()
    if '--node' in sys.argv: node()
