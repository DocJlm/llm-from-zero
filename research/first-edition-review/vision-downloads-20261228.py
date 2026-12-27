"""Three small reader archives, loaded from a pinned Git version. Run only our own examples."""
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import PIL
from part17_reader_zip import ROOT, read, write, digest

SELF=Path(__file__).resolve()
PIN='0f898e97d95b8bf86c5dfb1faf8493145c2bc773'
CASES={
    'seat-map-packing':(167,'34068f80627c1fdc39384a097859928fa94cb12aaf160dfcebb758ad3702fc53'),
    'document-blocks':(168,'69712e405b106ec635c864ec1afaa50fa967d043a317975cca9c635c4372c604'),
    'crop-coordinates':(181,'24ec383047661f48f081597f73ed193fe380e66b416a50896ec5b36033be7e34'),
}


def git(path):
    return subprocess.check_output(['git','show',PIN+':'+path],cwd=ROOT)


def sha(data):
    return sha256(data).hexdigest()


def unpack(directory,name):
    lab,checksum=CASES[name]
    data=git('docs/public/labs/'+name+'/'+name+'.zip')
    assert sha(data)==checksum
    files={}
    with ZipFile(BytesIO(data)) as archive:
        assert archive.testzip() is None
        for item in archive.infolist():
            assert item.filename.startswith(name+'/') and not item.is_dir()
            rel=item.filename[len(name)+1:]
            p=(directory/item.filename).resolve()
            assert p.is_relative_to(directory/name) and not p.exists()
            content=archive.read(item)
            if rel not in ('PACKAGE.json','LICENSE.md','THIRD_PARTY_NOTICES.md'):
                original=ROOT/'labs'/(str(lab)+'-'+name)/rel
                assert original.read_bytes()==content,rel
            p.parent.mkdir(parents=True,exist_ok=True)
            with p.open('xb') as f:f.write(content)
            files[rel]=sha(content)
    assert 'LICENSE.md' in files and 'THIRD_PARTY_NOTICES.md' in files
    return directory/name,dict(archive=checksum,files=files,bytes=len(data))


def run(folder,*args):
    result=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=folder,capture_output=True,timeout=45)
    if result.returncode:raise RuntimeError(result.stderr.decode('utf8','replace'))
    return result.stdout


def seats(folder):
    rows=json.loads(run(folder,'check.py','--emit'))
    assert rows==read(folder/'reference.json')
    assert (rows['scenarios'],rows['refused'],rows['fits'])==(24,8,16)
    swapped=json.loads(run(folder,'run.py','--order','BA','--first-error'))
    painted=json.loads(run(folder,'run.py','--repaint-b'))
    assert swapped['turns']==dict(reference=[1,5],first_reply=2,second_from_reference=5,second_from_own=6)
    assert painted['turns']==dict(reference=[2,2],first_reply=2,second_from_reference=2,second_from_own=2)
    assert len(painted['sequence'])==28 and painted['reserved_output']==4
    a=[i for i,v in enumerate(painted['owners']) if v=='A']
    assert len(a)==8 and all(painted['per_image_means'][i]==.5 and painted['unmasked_means'][i]==.25 for i in a)
    rejected=json.loads(run(folder,'run.py','--window','31'))
    assert rejected['required']==32 and 'turns' not in rejected and not rejected['fits']
    return dict(total=24,fit=16,rejected=8,swappedError=swapped['turns'],painted=painted['turns'])


def blocks(folder):
    scores=json.loads(run(folder,'score_words.py'))
    assert scores==read(folder/'windows-score.json')
    assert (scores['exact_regions'],scores['total_regions'])==(6,10)
    reference=read(folder/'reference.json')
    assert json.loads(run(folder,'run.py'))==reference
    assert json.loads(run(folder,'run.py','--case','lost_colspan'))==[reference[5]]
    assert reference[5]['errors']['table']==['0:table']
    # One wrong row can look like a successful search when text repeats.
    original=read(folder/'windows-observations.json')
    pages=read(folder/'pages/annotations.json')
    boundaries=[]
    locations=[]
    for page,obs in zip(pages,original['pages'],strict=True):
        for line in obs['lines']:
            for word in line['words']:
                l,t,r,b=word['box']
                x,y=Fraction(l+r,2),Fraction(t+b,2)
                hit=[v['key'] for v in page['blocks'] if v['box'][0]<=x<v['box'][2] and v['box'][1]<=y<v['box'][3]]
                assert len(hit)==1
                if word['text'] in ('18:00','20:00'):
                    assert hit==['table']
                    locations.append([page['index'],word['text'],word['box']])
    assert len(locations)==2
    for x,y in [(24,16),(455,43),(456,43),(455,44)]:
        observed=deepcopy(original)
        observed['pages'][0]['lines'][0]['words'][0]['box']=[x-1,y-1,x+1,y+1]
        write(folder/'boundary.json',observed)
        test=json.loads(run(folder,'score_words.py','boundary.json'))
        boundaries.append([x,y,test['exact_regions'],len(test['pages'][0]['unassigned_words'])])
    assert [x[2:] for x in boundaries]==[[6,0],[6,0],[5,1],[5,1]]
    return dict(cases=len(reference),times=locations,hits=6,total=10,boundaries=boundaries)


def live(folder):
    output=folder/'fresh.json'
    subprocess.run(['powershell.exe','-NoProfile','-File','./read-windows.ps1','-OutputFile',str(output)],
                   cwd=folder,check=True,timeout=90,capture_output=True)
    actual=read(output)
    previous=read(folder/'windows-observations.json')
    report=json.loads(run(folder,'score_words.py',str(output)))
    gold=[w for line in actual['pages'][1]['lines'] for w in line['words'] if w['text']=='GOLD']
    return dict(engine=actual['engine'],language=actual['language'],pages=len(actual['pages']),
                identicalWordsAndBoxes=actual['pages']==previous['pages'],gold=gold,
                regions=report['total_regions'],exact=report['exact_regions'],
                matchesArchivedScore=report==read(folder/'windows-score.json'),
                observations=sha(json.dumps(actual['pages'],sort_keys=True).encode()))


def plans(folder):
    path=folder/'plans.json'
    all_plans=read(path)
    result={}
    for version in ['original','changed']:
        if version=='changed':
            p=all_plans[3]['attempts'][3]['point']
            assert p==[500,600]
            p[1]=500
            write(path,all_plans)
        counts=[]
        for args in [[],['--include-far-edges']]:
            report=json.loads(run(folder,'run.py',*args))
            counts.append([sum(v['hits'] for v in report['plans']),report['mean_per_plan'],report['any_of_four']])
            if version=='changed':
                assert report['plans'][3]['points'][3]==dict(x='210',y='1155/2',inside=True)
        result[version]=counts
    assert result['original']==[[4,'1/4','3/4'],[6,'3/8','3/4']]
    assert result['changed']==[[5,'5/16','1'],[7,'7/16','1']]
    return result


def verify(use_windows):
    results={}
    with TemporaryDirectory(prefix='vision-labs-') as work:
        for name,inspect in zip(CASES,(seats,blocks,plans),strict=True):
            folder,report=unpack(Path(work).resolve(),name)
            report['control']=run(folder,'check.py').decode().strip()
            report['checked']=inspect(folder)
            if use_windows and name=='document-blocks':report['live']=live(folder)
            results[name]=report
    assert not Path(work).exists()
    return dict(source=PIN,script=digest(SELF),pages={k:sha(git(k)) for k in
                ['docs/zh-cn/labs/'+s+'.md' for s in CASES]},pillow=PIL.__version__,
                removed=True,packages=results)


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    assert sys.argv[1:] in [[],['--windows']]
    windows=bool(sys.argv[1:])
    proof=verify(windows)
    dest=SELF.with_suffix('.json')
    if not dest.exists() and windows:write(dest,proof)
    saved=read(dest)
    if not windows:del saved['packages']['document-blocks']['live']
    assert saved==proof
    print([(k,v['control']) for k,v in proof['packages'].items()])
    if windows:print(proof['packages']['document-blocks']['live'])
