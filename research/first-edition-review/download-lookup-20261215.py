"""Validate actual download identities and exercise the interactive lookup with offline reader files."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

from part17_reader_zip import ROOT,HERE,digest,read,write

cli=import_module('kimi-sparse')
preview=import_module('physical-http-20261214')
PUBLIC=ROOT/'docs/public'
LOADER='docs/.vitepress/theme/data/lab-downloads.data.js'
CORE='docs/.vitepress/theme/utils/lab-downloads.mjs'
UI='docs/.vitepress/theme/components/LabDownloadCheck.vue'
PAGE='docs/zh-cn/resources/index.md'
REVISION=read(HERE/'lab122-reader-revision-20261214.json')
BOOK=read(HERE/'reader-paths-20261214.json')


def compile_lookup():
    cmd=f"""import loader from './{LOADER}'
import {{identifyDownload}} from './{CORE}'
const packs=loader.load(), output=[]
for (const pkg of packs){{
  for(const hash of [pkg.hash,pkg.original,...pkg.older.map(v=>v.hash),...pkg.inside.map(v=>v.hash)].filter(Boolean)){{
    const result=identifyDownload(packs,hash.toUpperCase(),'renamed.tmp')
    if (!result.renamed || result.pkg.name!==pkg.name) throw new Error(pkg.name)
    output.push([hash,result.kind,result.name,result.pkg.name,result.member?.retired])
  }}
}}
console.log(JSON.stringify(output))
"""
    records=json.loads(subprocess.check_output(['node','--input-type=module','-e',cmd],cwd=ROOT))
    table={sha:fields for sha,*fields in records}
    assert len(table)==len(records)
    return table


def prepare(work):
    assert __debug__ and not work.is_relative_to(ROOT)
    fixture=work/'samples'
    fixture.mkdir()
    def save(key,filename,data):
        path=fixture/key/filename
        path.parent.mkdir()
        with path.open('xb') as f:
            f.write(data)
        return path
    current={}
    inputs={}
    def select(key,p):
        inputs[key]=dict(path=p.as_posix(),hash=digest(p),name=p.name)
    db=compile_lookup()
    checked=set()
    totals=Counter()
    for row in (PUBLIC/'labs/archive-checksums.txt').read_text('utf8').splitlines():
        h,path=row.split('  ')
        file=PUBLIC/path
        assert db[h]==['current',file.name,file.name,None] and digest(file)==h
        current[path]=h
        checked.add(h)
        totals['active']+=1
        with ZipFile(file) as z:
            for inner in z.namelist():
                if not inner.endswith(('.zip','.tar.gz','.whl')):
                    continue
                data=z.read(inner)
                key=sha256(data).hexdigest()
                assert db[key][:3]==['member',Path(inner).name,file.name],inner
                totals['members']+=1
                checked.add(key)
                if inner.endswith('.whl'):
                    label='extension' if 'llm_evidence_assistant' in inner else 'base15' if '/dist/' in inner else 'base16'
                    select(label,save(label,Path(inner).name,data))
                if inner.endswith('two-counter-score-v2.zip'):
                    select('bundled',save('bundled',Path(inner).name,data))
        if file.name=='answer-windows.zip':
            original=file.read_bytes()
            select('small',file)
            select('rename',save('renamed','复习材料 (1).zip',original))
            altered=bytearray(original)
            altered[len(altered)//2]^=1
            select('alter',save('altered',file.name,altered))
            assert inputs['alter']['hash'] not in db
        if file.name=='capability-project-v2.zip':
            select('corrected',file)
    select('largest',max((PUBLIC/k for k in current),key=lambda p:p.stat().st_size))
    for row in read(ROOT/'scripts/pages-downloads.json')['history']:
        file=PUBLIC/row['path']
        h=digest(file)
        assert h==row['sha256'] and db[h][1]==file.name
        if h in checked:
            assert db[h][0]=='member' and db[h][3]
            totals['also_embedded']+=1
        else:
            assert db[h][0]=='retired'
            checked.add(h)
        totals['retired']+=1
        if file.name=='small-lm-project-v1.zip':
            select('retired',file)
    originals={k:(BOOK['revision'],v['original']) for k,v in BOOK['archives'].items()}
    originals['labs/122-capability-project/capability-project-v2.zip']=(REVISION['revision'],REVISION['source'])
    for path,(ref,h) in originals.items():
        data=subprocess.check_output(['git','--no-optional-locks','show',ref+':docs/public/'+path],cwd=ROOT)
        assert sha256(data).hexdigest()==h and db[h][0]=='original' and h!=current[path]
        assert db[h][1]==db[h][2]==Path(path).name
        checked.add(h)
        totals['original']+=1
        if path.endswith('/capability-project-v2.zip'):
            select('old',save('old',Path(path).name,data))
    assert set(db)==checked
    assert totals==dict(active=198,original=16,retired=20,members=12,also_embedded=3)
    data=dict(files=inputs,counts=totals,distinct=len(checked),largest=Path(inputs['largest']['path']).stat().st_size)
    write(work/'cases.json',data)
    print(totals,len(checked),list(inputs))

def browser(work,tool,stage=None):
    cases=read(work/'cases.json')
    assert all(digest(Path(item['path']))==item['hash'] for item in cases['files'].values())
    port=preview.PORT if stage else 4388
    mode='stage' if stage else 'dev'
    config=dict(inputs=cases['files'],work=work.as_posix(),base=f'http://127.0.0.1:{port}/llm-from-zero/',mode=mode)
    js=Path(__file__).with_suffix('.js')
    run=work/'reader.js'
    run.write_text(js.read_text('utf8').replace('__CONFIG__',json.dumps(config)),encoding='utf8')
    if stage:
        folder,=stage.glob('pages-*')
        stamp=read(stage/'build.json')
        assert digest(folder/'manifest.json')==stamp['manifest'] and not stamp['uploaded']
        with preview.serve(work,folder/'pages'):
            report=cli.exercise(str(tool),run)
    else:
        report=cli.exercise(str(tool),run)
    assert not report['errors'],report['errors']
    for row in report['runs']:
        row['shots']={k:digest(work/k) for k in row['shots']}
    print([(v['width'],len(v['checked'])) for v in report['runs']],flush=True)
    result=dict(script=digest(Path(__file__)),browser=digest(js),mode=mode,
                pages={p:digest(ROOT/p) for p in (PAGE,LOADER,CORE,UI)},
                cases={k:v for k,v in cases.items() if k!='files'},
                samples={k:v['hash'] for k,v in cases['files'].items()},report=report)
    if stage:
        result['build']=stamp
    write(work/(mode+'-result.json'),result)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    command=sys.argv[1]
    paths=[Path(name).resolve(strict=True) for name in sys.argv[2:]]
    if command=='prepare':
        prepare(*paths)
    elif command=='browser':
        browser(*paths)
    else:
        raise ValueError(command)
