"""Check actual browser downloads and displayed counts against the independently staged reader."""
from hashlib import sha256
from importlib import import_module
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import os
import runpy
import subprocess
import sys

from part17_reader_zip import HERE, ROOT, read, write, digest

SELF=Path(__file__).resolve()
JS=SELF.with_name(SELF.stem.removesuffix('-site')+'-browser.js')
browser=import_module('reader-pairs-20261228-reader')
study=import_module('audio-boundaries-20261228')
proof=read(study.SELF.with_suffix('.json'))


def trial(work,cli,dest,site):
    script=dest/'audio.js'
    http=browser.http
    args=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=dest.as_posix())
    script.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(args)),'utf8')
    with http.serve(work,site/'pages'):
        result=http.cli_run.exercise(str(cli),script)
    assert not result['errors'],result['errors']
    assert [len(result[k]) for k in ('saved','chime','people','frames')]==[72,16,20,2]
    for idx,name in study.LABS.items():
        pack=site/'pages/labs'/name/(name+'.zip')
        assert digest(pack)==proof['packages'][str(idx)]['archive']
        with ZipFile(pack) as z:
            if idx==171:
                for path in ('run.py','read_payload.py'):
                    raw=z.read(name+'/'+path)
                    assert raw==study.blob('labs/171-codec-packing/'+path)
                    (dest/path).write_bytes(raw)
            if idx==169:
                observations=json.loads(z.read(name+'/processor-results.json'))['cases']
            if idx==172:
                assignments=json.loads(z.read(name+'/reference.json'))
    files={}
    cli_reads={}
    unpack=runpy.run_path(str(dest/'run.py'))['unpack']
    for row in result['saved']:
        n=row['n']
        mode=row['mode']
        value=row['value']
        width=172 if mode=='rank' else 193
        path=dest/row['file']
        raw=path.read_bytes()
        assert row['payload']==[n,width,n*width,(-n*width)%8,len(raw)] and len(raw)==(n*width+7)//8
        assert row['prefix']==(raw[:12].hex(' ') or '空')
        first={None:None,0.01:10,0.02:10,0.2:12,-0.02:10,-0.2:8}[value]
        assert row['first']==first
        desired=[[7919*t%8192,*[first if t==j==0 else (j+3*t)%21 for j in range(36)]] for t in range(n)]
        assert unpack(raw,n,mode)==desired
        key=(mode,n,value)
        assert key not in files
        files[key]=digest(path)
        if n==25 and value in (0.02,0.2):
            output=subprocess.check_output([sys.executable,'-B','-S','read_payload.py',path.name,
                    '--frames',str(n),'--mode',mode],cwd=dest,env={k:v for k,v in os.environ.items() if k!='PYTHONPATH'})
            assert output.decode().splitlines()==['25 frames',f'First semantic ID: 0; first acoustic ID: {first}']
            cli_reads[f'{mode} {value}']=dict(sha256=digest(path),first=first,bytes=len(raw))
    assert len(cli_reads)==4
    for mode in ('rank','fields'):
        assert files[mode,0,None]==sha256(b'').hexdigest()
        for n in (1,2,7,8,13,25,125):
            assert files[mode,n,0.01]==files[mode,n,0.02]==files[mode,n,-0.02]
            assert len({files[mode,n,x] for x in (0.01,0.2,-0.2)})==3
    waves=set()
    for i,r in enumerate(result['chime']):
        ref=observations[i//2]
        assert (r['key'],r['mode'])==(ref['case'],('chat','transcribe')[i%2])
        stream=ref['transcription_per_file'] if i%2 else [ref['chat']]
        assert r['requests']==[[j+1,*t['shape'],t['audio_positions'],len(t['non_audio_ids']),t['input_length']]
                              for j,t in enumerate(stream)]
        for name,h in zip(r['wav'],ref['wav_sha256'],strict=True):
            assert name==h[:16]+'.wav' and digest(site/'pages/labs/chime-blocks'/name)==h
            waves.add(h)
    index=0
    for ref in assignments:
        matrix=ref['cost_matrix']
        for j,cols in enumerate(permutations(range(len(matrix)))):
            row=result['people'][index]
            assert [row['key'],row['j']]==[ref['case'],j]
            assert row['cells']==[matrix[i][col] for i,col in enumerate(cols)]
            assert row['result']==[sum(row['cells']),ref['speaker_errors'],ref['tied_best'],ref['plain_errors'],8,
                                  ref['speaker_errors'],8,len(ref['target_types_recalled']),2]
            index+=1
    assert [r['samples'] for r in result['frames']]==[[15759,16000,400,160],[15760,16000,400,160]]
    assert [r['totals'] for r in result['frames']]==[[96,159,12],[97,0,13]]
    assert [r['range'] for r in result['frames']]==[[12,89,96,14080,15600],[13,97,15360,15760]]
    return dict(cli=cli_reads,frames=sum(k[1] for k in files),payloads=len(files),different=len(set(files.values())),
                bytes=sum((dest/r['file']).stat().st_size for r in result['saved']),waves=len(waves),
                chime=len(result['chime']),assignments=index,phi=result['frames'],
                browserResult=sha256(json.dumps(result,sort_keys=True).encode()).hexdigest())


def main(work,cli):
    build,site=browser.locate(work)
    reader,_=browser.project.locate(work)
    assert build['private']==proof['author']==study.PIN and proof['program']==digest(study.SELF)
    for path,stamp in proof['pages'].items():assert digest(reader/path)==stamp
    with TemporaryDirectory(dir=work,prefix='download-') as w:
        value=trial(work,cli,Path(w),site)
    assert not Path(w).exists()
    result=dict(program=digest(SELF),script=digest(JS),source=build['source'],manifest=build['manifest'],
                materials=digest(study.SELF.with_suffix('.json')),released=True,uploaded=False,**value)
    write(work/'audio-compared.json',result)
    print('read back',value['payloads'],value['frames'],value['different'],value['bytes'],value['waves'])


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    main(*(Path(v).resolve(strict=True) for v in sys.argv[1:]))
