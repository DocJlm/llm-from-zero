"""Exercise single downloads outside a checkout, compare the standard library calculation and archived records."""
from collections import Counter, defaultdict
from hashlib import sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image
from part17_reader_zip import ROOT,HERE,read,digest

SELF=Path(__file__).resolve()
PIN='104a5b8d307168551a438c54386fe2dfca67bb43'
sys.path.insert(0,str(ROOT/'scripts'))
cli=import_module('verify-sample-origins')
PROGRAM=Path(cli.__file__).resolve()
VOICE=HERE/'voice-files-20261227.json'
C=HERE/'part16-c-native'


def sha(data):return sha256(data).hexdigest()


def git(path):
    return subprocess.check_output(['git','--no-optional-locks','cat-file','blob',PIN+':'+path],cwd=ROOT)


def image_rows(raw):
    sizes=defaultdict(list)
    final_checks=[]
    with ZipFile(BytesIO(raw)) as archive:
        def get(p):return archive.read(cli.CHAIN+'/'+cli.REVIEW+'part16-c-native/'+p)
        lesson=json.loads(get('lesson.json'))
        assert lesson==read(C/'lesson.json')
        for route,slots in lesson['routes'].items():
            for row in slots:
                i=row['slot']
                name=f'samples/C02-{route}/slot-{i:02d}/'
                with np.load(BytesIO(get(name+'states.npz')),allow_pickle=False) as arr:
                    for field,e in row['frames'].items():
                        x=arr[field]
                        assert x.shape==(1,3,32,32) and x.dtype==np.float32
                        units=np.clip(x/2+.5,0,1).transpose(0,2,3,1)
                        rgb=np.rint(units*255).astype('uint8').tobytes()
                        assert cli.display_bytes(x.tobytes())==rgb
                        body=git(cli.PUBLIC+'cifar-chains/'+e['file'])
                        with Image.open(BytesIO(body)) as pic:
                            assert pic.size==(32,32) and pic.mode=='RGB' and pic.tobytes()==rgb
                        sizes[sha(rgb)].append(e['file'])
                        if field=='final':
                            png=get(name+'image.png')
                            with Image.open(BytesIO(png)) as pic:
                                assert pic.convert('RGB').tobytes()==rgb
                            if i==0:
                                run=read(C/('pipeline-'+route+'.json'))
                                assert run['final_display_sha256']==sha(units.tobytes())
                                assert run['matching_input_states']==row_steps[route] and run['matching_final_rng']
                                assert run['seed']==row['seed']
                                final_checks.append(dict(route=route,slot=i,raw=sha(x.tobytes()),
                                    displayed=sha(units.tobytes()),rgb=sha(rgb),file=sha(png),sameWebFile=png==body))
    assert len(final_checks)==3
    pairs={frozenset(names) for names in sizes.values() if len(names)>1}
    expected=set()
    for i in range(4):
        for prefix in ('state','clean'):
            expected.add(frozenset(f'{s}-{i}-{prefix}_999.png' for s in row_steps))
        for route,step in (('ddpm1000',0),('ddim100',9),('ddim50',19)):
            expected.add(frozenset((f'{route}-{i}-clean_{step}.png',f'{route}-{i}-final.png')))
    assert pairs==expected and len(sizes)==128
    return final_checks,sorted(sorted(p) for p in pairs)


def voice_rows(raw):
    existing=read(VOICE)['selected']
    with ZipFile(BytesIO(raw)) as archive:
        lesson=cli.SPEECH+'/'+cli.REVIEW+'part16-voice-record/lesson.json'
        assert json.loads(archive.read(lesson))==read(HERE/'part16-voice-record/lesson.json')
        for filename,e in existing.items():
            pos=cli.PUBLIC+'generated-speech/'+filename
            assert sha(archive.read(cli.SPEECH+'/'+pos))==e['flac']==sha(git(pos))
    return existing


row_steps={'ddpm1000':1000,'ddim100':100,'ddim50':50}


def exercise(work,command,downloads,expected):
    calls=[]
    env=dict(os.environ, PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1')
    def run(args,ok=True,checkout=False):
        source=PROGRAM if checkout else work/PROGRAM.name
        p=subprocess.run([*command,'-I','-S','-B','-X','utf8',str(source),*args],env=env,
                         cwd=work,capture_output=True,timeout=120)
        assert (p.returncode==0)==ok,(args,p.returncode,p.stderr[:250])
        if ok:assert not p.stderr
        else:assert not p.stdout and '核对未完成' in p.stderr.decode('utf8') and b'Traceback' not in p.stderr
        calls.append(dict(mode='git' if checkout else 'file',args=args,code=p.returncode,stdout=sha(p.stdout)))
        return p.stdout.decode('utf8')
    info=subprocess.check_output([*command,'-I','-S','-B','-c',
        "import sys,struct;print(sys.version.split()[0],struct.calcsize('P')*8)"]).decode().strip()
    command_result=run([],checkout=True)
    assert command_result==run(downloads)
    assert command_result==''.join(run([name]) for name in downloads)
    assert json.loads(run(['--json'],checkout=True))==expected
    assert json.loads(run([*downloads,'--json']))==expected
    assert json.loads(run([*downloads[::-1],'--json']))==expected[::-1]
    assert json.loads(run([downloads[1],downloads[1],'--json']))==[expected[1],expected[1]]
    for bad in ['empty.zip','truncated.zip','same-length.zip','missing.zip','folder']:
        run([bad],False)
    run([downloads[0],'same-length.zip','--json'],False)
    print(info,len(calls),flush=True)
    return dict(python=info,calls=calls,lines=command_result.splitlines())


def check():
    downloads=['声线 样例.zip','另一份实验.zip']
    names=[cli.SPEECH,cli.CHAIN]
    manifest={}
    expected=[]
    with TemporaryDirectory(prefix='sample-') as tmp:
        work=Path(tmp)
        (work/PROGRAM.name).write_bytes(PROGRAM.read_bytes())
        (work/'folder').mkdir()
        for key,name in zip(names,downloads,strict=True):
            raw=git(cli.PUBLIC+key+'/'+key+'.zip')
            manifest[key]=sha(raw)
            (work/name).write_bytes(raw)
            with ZipFile(BytesIO(raw)) as z:
                assert z.testzip() is None
                for doc in ('LICENSE.md','THIRD_PARTY_NOTICES.md'):
                    assert z.read(key+'/'+doc)==git(doc)
            data=json.loads(json.dumps(cli.verify(raw)))
            if key==cli.SPEECH:
                voices=voice_rows(raw)
                assert len(voices)==len(data['files'])==29
                for k,v in data['files'].items():
                    assert voices[k]['runs']==v['wav_requests'] and voices[k]['voice']==v['voice']
                assert data['files']['D03-0011.flac']['samples']==94800
            else:
                print('checking saved images',flush=True)
                rows,pairs=image_rows(raw)
                assert data['same_pixels']==pairs and data['same_rgb_different_arrays']==0
                assert data['trace_steps']==4600 and data['group_sizes']=={'1':108,'2':12,'3':8}
            expected.append(data)
        (work/'empty.zip').touch()
        (work/'truncated.zip').write_bytes(raw[:-17])
        (work/'same-length.zip').write_bytes(raw[:90]+bytes([raw[90]^1])+raw[91:])
        def state():
            return {p.name:digest(p) for p in work.iterdir() if p.is_file()}
        before=state()
        a=exercise(work,[sys.executable],downloads,expected)
        b=exercise(work,['py','-3.12-32'],downloads,expected)
        assert a['lines']==b['lines'] and a['calls']==b['calls'] and state()==before
        assert {t.name for t in work.iterdir() if t.is_dir()}=={'folder'}
    assert not work.exists()
    return dict(base=PIN,script=digest(SELF),reader=digest(PROGRAM),references=digest(VOICE),downloads=manifest,
                native=rows,voiceFiles=len(voices),rgbPositions=sum(len(x['frames']) for v in read(C/'lesson.json')['routes'].values() for x in v),
                comparison=expected[1]['group_sizes'],timesteps=expected[1]['trace_steps'],executions=[a,b],
                released=True,generated=False)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    report=check()
    out=SELF.with_suffix('.json')
    if out.exists():assert read(out)==report
    else:
        with out.open('x',encoding='utf8') as f:
            json.dump(report,f,ensure_ascii=False,indent=2)
            f.write('\n')
