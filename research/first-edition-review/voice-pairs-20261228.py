"""Audit Lab143 metadata and standard-library exercises, without rendering audio."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import ROOT,read,write,digest

SELF=Path(__file__).resolve()
PIN='cdb543c659a3873c0c9b27baf4449cd37a8b656b'
TOP='143-reference-voice'
PAGE='docs/zh-cn/labs/reference-voice.md'


def blob(name):
    return subprocess.check_output(['git','--no-replace-objects','show',PIN+':'+name],cwd=ROOT)


def investigate(work):
    path='labs/'+TOP+'/reference-voice-v1.zip'
    raw=blob('docs/public/'+path)
    h=sha256(raw).hexdigest()
    assert h+'  '+path in blob('docs/public/labs/archive-checksums.txt').decode().splitlines()
    folder=work/TOP
    with ZipFile(BytesIO(raw)) as z:
        assert z.testzip() is None and len(set(z.namelist()))==len(z.namelist())==57
        for name in z.namelist():
            dst=(work/name).resolve()
            assert dst.is_relative_to(folder)
            if dst.suffix not in {'.py','.json','.jsonl'}:continue
            buf=z.read(name)
            if dst.suffix=='.py':assert buf==(ROOT/'labs'/name).read_bytes()
            dst.parent.mkdir(parents=True,exist_ok=True)
            with dst.open('xb') as f:f.write(buf)
    phases={}
    for stage,script,old in [('data','build-data','data-v1'),('check','check-data','data-check-v1'),
                             ('math','run-reference','reference-v1'),('budget','resource-budget','budget-v1')]:
        args=['--data','data'] if stage=='check' else []
        subprocess.run([sys.executable,'-B','-S','-X','utf8',script+'.py',*args,'--output',stage],
                       check=True,cwd=folder,timeout=240,capture_output=True)
        use=lambda name:{f.name:digest(f) for f in (folder/name).iterdir()}
        phases[stage]=use(stage)
        assert phases[stage] and phases[stage]==use(old),(stage,phases[stage])
    check=read(folder/'check/results.json')
    theory=read(folder/'math/results.json')
    assert check['passed'] and len(check['negative_cases'])==14
    assert theory['case_count']==135 and len(theory['offline_document_contracts'])==32
    def records(which):
        rows=[json.loads(x) for x in (folder/('data/'+which+'.jsonl')).read_bytes().splitlines()]
        index={row['id']:row for row in rows}
        assert len(index)==len(rows)
        return index
    targets=records('targets')
    refs=records('references')
    queries=records('requests')
    assert (len(targets),len(refs),len(queries))==(1024,64,1024)
    assert {tuple(x['symbols']) for x in targets.values()}.isdisjoint(tuple(x['symbols']) for x in refs.values())
    assert Counter(q['target_id'] for q in queries.values())==Counter(targets.keys())
    use=Counter()
    cells=[[Counter() for _ in range(4)] for _ in range(2)]
    perSplit=Counter()
    balanced=Counter()
    recovered=0
    for q in queries.values():
        t=targets[q['target_id']]
        r=refs[q['reference_id']]
        assert t['voice']==q['voice']==r['voice'] and t['pace']==q['pace'] and t['split']==q['split']
        assert (t['content_sha256'],r['content_sha256'])==(q['target_sha256'],q['reference_sha256'])
        pos=r['index']%4
        pace=t['pace']
        assert pos==2*(r['sequence']-32)+r['pace']
        cells[pace][pos][t['sequence']]+=1
        use[r['id']]+=1
        perSplit[t['split']]+=1
        recovered+=int((pos-pace)%4==t['sequence']%4)
        for other in refs.values():
            if other['voice']==t['voice']:
                balanced[pace,other['index']%4,t['sequence']]+=1
    assert len(use)==64 and set(use.values())=={16} and recovered==1024
    assert len(balanced)==256 and set(balanced.values())=={16}
    for line in cells:
        for cell in line:assert len(cell)==8 and set(cell.values())=={16}
    return dict(archive=h,phases=phases,targets=len(targets),referenceUse=sorted(set(use.values())),
                matchedResidues=recovered,split=dict(perSplit),sequenceOptions=[[sorted(c) for c in line] for line in cells],
                crossed=dict(pairs=sum(balanced.values()),sequenceOptions=len(balanced)//8,frequency=16))


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    with TemporaryDirectory(prefix='control-pairs-') as temp:r=investigate(Path(temp).resolve())
    assert not Path(temp).exists()
    result=dict(author=PIN,program=digest(SELF),pages={PAGE:sha256(blob(PAGE)).hexdigest()},released=True,study=r)
    out=SELF.with_suffix('.json')
    if out.exists():assert result==read(out)
    else:write(out,result)
    print(r['matchedResidues'],r['crossed'],r['split'])
