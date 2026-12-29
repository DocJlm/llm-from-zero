"""Run the three original numerical labs from the private reader package. No weights or inference."""
from pathlib import Path
from part11_proof import ROOT,HERE,digest,sha,read
from importlib.metadata import version
import os,json,re

SELF=Path(__file__).resolve()
if not __debug__:raise ValueError('Enable assertions')

from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import sys,subprocess
PIN='e69af488fd279aabfb754b76b01ba0d296512c6b'
NAME='vision-alignment'
PATH=f'docs/public/labs/{NAME}/{NAME}.zip'
from part11_proof import git
raw=git(PIN,PATH)
archive=dict(path=PATH,sha256=sha(raw),bytes=len(raw))
assert archive['sha256']+'  '+PATH[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(raw)) as z:
    names=z.namelist()
    assert len(raw)==3785619 and len(names)==len(set(names))==747 and z.testzip() is None
    assert all(n.startswith(NAME+'/') and '..' not in n and re.fullmatch('[A-Za-z0-9_./-]+',n) and '//' not in n for n in names)
    assert sum(i.file_size for i in z.infolist())==11659994
    files={n[len(NAME)+1:]:z.read(n) for n in names if n.startswith((NAME+'/labs/',NAME+'/research/'))}
sources={k:sha(b) for k,b in files.items()}
def checked(top,*args):
    p=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=top,capture_output=True,encoding='utf8',timeout=720)
    if p.returncode:raise RuntimeError((p.stdout+p.stderr)[-1200:])
    return p.stdout,p.stderr

def inventory(root,base,label):
    report=read(root/'report.json')
    assert report['status']=='passed' and report['full_matrix']
    rows=read(root/'manifest.json')['files'] if label==99 else report['artifacts']
    spec={}
    for row in rows:
        key=row['path']
        assert key not in spec and re.fullmatch('[A-Za-z0-9_./-]+',key) and '..' not in key
        item=root/key
        assert item.stat().st_size==row['bytes'] and digest(item)==row['sha256'],key
        spec[key]=row['sha256']
    if label==99:
        assert spec.pop('report.json')==digest(root/'report.json')
    assert set(spec)=={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}-({'manifest.json','report.json'} if label==99 else {'report.json'})
    return report,spec

def supplementary(rows):
    from copy import deepcopy
    rows=deepcopy(rows)
    target,=[row for row in rows if row['name']=='unexpected_failure_keeps_stage_and_is_not_rejection']
    trace=target['detail']['trace']
    assert target['passed'] and trace['stage']=='projection' and trace['status']=='error'
    assert trace['exception_type']=='RuntimeError' and trace['error_detail']=='author-injected contraction failure'
    lines=trace['traceback'].splitlines(keepends=True)
    frames=[]
    for index,line in enumerate(lines):
        if line.startswith('  File "'):
            start,path,end=line.split('"',2)
            rel=path.replace('\\','/')
            suffix,=[p for p in ('labs/98-visual-sequence/pipeline.py','Lib/unittest/mock.py') if rel.endswith('/'+p)]
            frames.append(suffix)
            lines[index]=start+'"'+suffix+'"'+end
    assert frames==['labs/98-visual-sequence/pipeline.py']*2+['Lib/unittest/mock.py']*3
    trace['traceback']=''.join(lines)
    return rows

def compare(top,lab,label):
    history='development-v1' if label==99 else 'reference-v1'
    prefix=lab+'/results/'+history+'/'
    ref=json.loads(files[prefix+'report.json'])
    old=json.loads(files[prefix+'manifest.json'])['files'] if label==99 else ref['artifacts']
    saved={row['path']:row['sha256'] for row in old}
    for row in old:
        k=prefix+row['path']
        assert sources[k]==row['sha256'] and len(files[k])==row['bytes']
    if label==99:assert saved.pop('report.json')==sources[prefix+'report.json']
    report,spec=inventory(top/lab/'results/my-run',lab,label)
    assert len(spec)=={97:190,98:232,99:118}[label] and saved.keys()==spec.keys()
    changed=[k for k in spec if saved[k]!=spec[k]]
    for key in changed:
        if label==98 and key=='supplementary.json':
            assert supplementary(read(top/lab/'results/my-run'/key))==supplementary(json.loads(files[prefix+key]))
            continue
        assert (label,key)==(97,'cases/N01/trace.json'),(label,len(changed),changed[:6])
        def checked_bytes(b):
            obj=json.loads(b)
            assert obj['error_code']=='invalid_image' and obj['status']=='rejected' and obj['stage']=='identify'
            assert re.fullmatch(r'UnidentifiedImageError: cannot identify image file <_io.BytesIO object at 0x[0-9a-fA-F]+>',obj['error_detail'])
            return b.replace(obj['error_detail'].encode(),b'UnidentifiedImageError')
        assert checked_bytes(files[prefix+key])==checked_bytes((top/lab/'results/my-run'/key).read_bytes())
    assert report.keys()==ref.keys()
    for key,value in report.items():
        if key in ('elapsed_seconds','created_utc','artifacts'):continue
        if key=='environment':
            for name in value:
                if name!='platform':assert value[name]==ref[key][name]
        elif key=='supplementary' and label==98:
            assert supplementary(value)==supplementary(ref[key])
        elif key=='phases':
            assert [dict(x,at=None) for x in value]==[dict(x,at=None) for x in ref[key]]
        else:assert value==ref[key],(label,key)
    if label==99:
        assert report['passed']==report['selected']==65 and report['supplementary_passed']==116
        ok,rejected=report['actual_status_counts']['complete'],report['actual_status_counts']['rejected']
        extra=report['supplementary_passed']
    else:
        assert report['case_count']==report['cases_passed']=={97:44,98:63}[label] and report['original_inputs_unchanged']
        ok,rejected=report['actual_completed'],report['actual_rejected']
        check=report['supplemental_checks' if label==97 else 'supplementary']
        assert all(x['passed'] for x in check)
        extra=len(check)
    return dict(reference=sources[prefix+'report.json'],identical=len(spec)-len(changed),location_only=changed,completed=ok,rejected=rejected,checks=extra,history=history)

def main():
    assert version('pillow')=='12.3.0' and version('numpy')=='2.3.5'
    os.environ.update(PYTHONHASHSEED='0',PYTHONDONTWRITEBYTECODE='1',HF_HUB_OFFLINE='1',PIP_NO_INDEX='1')
    os.environ.pop('PYTHONPATH',None)
    results={}
    with TemporaryDirectory(dir=ROOT,prefix='vision97-') as work:
        top=Path(work).resolve(strict=True)
        assert top.parent==ROOT
        for k,b in files.items():
            if '/results/' in k:continue
            dest=top/k
            assert dest.resolve().is_relative_to(top)
            dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open('xb') as f:f.write(b)
        for n,key in enumerate(('97-image-inputs','98-visual-sequence','99-image-text-alignment'),97):
            lab='labs/'+key
            out='results/my-run'
            opts=['--expectation-revision','v2'] if n==97 else []
            checked(top,lab+'/run.py','--output',out if n==99 else lab+'/'+out,*opts)
            results[str(n)]=compare(top,lab,n)
            print(n,results[str(n)],flush=True)
        scores=json.loads(checked(top,'research/first-edition-review/part16-score-check.py')[0])
        assert scores
        for k in files:
            if '/results/' not in k:assert digest(top/k)==sources[k]
    assert not top.exists()
    evidence=dict(driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),pin=PIN,archive=archive,
          python=sys.version.split()[0],pillow=version('pillow'),numpy=version('numpy'),
          labs=results,scores=scores,pretrained_forward=False,released=True)
    p=SELF.with_suffix('.json')
    if p.exists():assert read(p)==evidence
    else:
        with p.open('x',encoding='utf8',newline='\n') as out:out.write(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n')
    print('checked stored embeddings, released temporary directory')
if __name__=='__main__':main()
