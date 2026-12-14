"""Run the reader exercise and compare all states with fixed Python results."""
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
import time
from part17_reader_zip import HERE, ROOT, digest, read, write


def cases():
    from fractions import Fraction
    from importlib.util import spec_from_file_location,module_from_spec
    spec=spec_from_file_location('lab63',ROOT/'labs/63-answer-verifiers/checker.py')
    checker=module_from_spec(spec)
    spec.loader.exec_module(checker)
    fixture=read(ROOT/'labs/63-answer-verifiers/fixtures.json')
    task,=[v for v in fixture['tasks'] if v['id']=='sum']
    proof=read(ROOT/'research/manifests/self-qwen3-checks-20261214.json')
    rows=[t for t in proof['evidence']['rewards']['illustrative_sums'] if t['gold']=='4']
    def score(row):
        result=checker.grade(task,'答案：'+row['field'],fixture['contract'])['reward']
        return [float(Fraction(result[k])) for k in ('format','correctness','total')]
    for row in rows[1:]:
        pair=[rows[0],row]
        yield dict(field=row['field'],first=row['numeric_capture'],
                   lab=[score(t) for t in pair],parts=[[*t['parts'],t['sum']] for t in pair])


def run(work,kind,port,cli):
    assert kind in ['normal','pages'] and __debug__
    full=(work/(kind+'-preview.json')).exists()
    build=read(work/(kind+('-preview' if full else '')+'.json'))
    assert build['kind']==kind and not build['deployable'] and not build['uploaded']
    if full:
        engine=import_module('joined-book')
        engine.HEAD=build['commit']
        assert build['driver']==digest(HERE/'local-book-preview.mjs')
    else:
        assert build['driver']==digest(HERE/'fraction-preview.mjs') and not build['completeSite']
        for path,expected in build['hashes'].items():
            assert digest(work/kind/path)==expected
    query=read(HERE/'fractions-search-cases.json')['targets'][-1]['query']
    data=dict(work=work.as_posix(),kind=kind,query=query,cases=list(cases()),
              base=f'http://127.0.0.1:{int(port)}/llm-from-zero/')
    program=HERE/'fraction-ui.js'
    js=work/(kind+'-browser.js')
    js.write_text(program.read_text('utf8').replace('__CONFIG__',json.dumps(data)),encoding='utf8')
    if full:
        with engine.local(work,kind,port):
            report=import_module('kimi-sparse').exercise(cli,js)
    else:
        report=partial(work,kind,port,cli,js)
    assert not report['errors'],report['errors'][:5]
    assert [r['width'] for r in report['results']]==[320,1280]
    for entry in report['results']:
        assert entry['dark']==(entry['width']==320) and entry['rank']==1
        assert entry['checked']==[dict(px=size,states=14) for size in (17,22)]
        entry['shots']={name:digest(work/name) for name in entry['shots']}
        assert len(entry['shots'])==4
        print(kind,entry['width'],entry['math'],entry['returnTo'],entry['checked'])
    label='full' if full else 'partial'
    source=build['commit'] if full else build['revision']
    write(HERE/f'fractions-ui-{label}-{kind}.json',dict(
        revision=source,stamp=digest(work/(kind+('-preview' if full else '')+'.json')),
        report=report,script=digest(program),runner=digest(Path(__file__)),kind=kind,
        cases=len(data['cases']),full=full,uploaded=False))


def partial(work,kind,port,cli,js):
    serve="""import { preview } from 'vite'
    const server=await preview({configFile:'preview.config.mjs',preview:{
      host:'127.0.0.1',port:Number(process.argv[2]),strictPort:true,open:false},
      build:{outDir:process.argv[1]}})
    process.stdin.once('end',()=>server.httpServer.close(()=>process.exit(0)))
    process.stdin.resume()
    console.log('fraction-ready')"""
    log=work/(kind+'-server.log')
    with log.open('wb') as stream:
        proc=subprocess.Popen(['node','--input-type=module','-e',serve,str(work/kind),port],
                              stdin=subprocess.PIPE,stdout=stream,stderr=subprocess.STDOUT,cwd=ROOT)
        try:
            start=time.monotonic()
            while b'fraction-ready' not in log.read_bytes():
                if proc.poll() is not None or time.monotonic()-start>90:
                    raise RuntimeError(log.read_text('utf8','replace')[-600:])
                time.sleep(.4)
            return import_module('kimi-sparse').exercise(cli,js)
        finally:
            proc.stdin.close()
            proc.wait(timeout=50)


if __name__=='__main__':
    run(Path(sys.argv[1]).resolve(strict=True),*sys.argv[2:])
