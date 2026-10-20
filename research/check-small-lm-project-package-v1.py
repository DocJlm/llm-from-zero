from pathlib import Path,PurePosixPath
import hashlib,json,os,shutil,subprocess,tempfile,time,zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/small-lm-project-package-v1';OUT.mkdir(exist_ok=False)
ARCHIVE=ROOT/'docs/public/labs/121-small-lm-project/small-lm-project-v1.zip'
PY=ROOT/'.venv-dense/Scripts/python.exe'
TEMP_ROOT=Path(tempfile.gettempdir()).resolve()
WORK=Path(tempfile.mkdtemp(prefix='lab121-reader-')).resolve()
assert WORK.parent==TEMP_ROOT and WORK.name.startswith('lab121-reader-') and WORK!=TEMP_ROOT
def sha(b):return hashlib.sha256(b).hexdigest()
def write(name,value):
    with (OUT/name).open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')
commands=[]
def execute(name,args):
    argv=[str(PY),'-X','utf8',*map(str,args)]
    env=os.environ.copy();env.pop('PYTHONPATH',None)
    started=time.perf_counter()
    with (OUT/(name+'.stdout')).open('xb') as out,(OUT/(name+'.stderr')).open('xb') as err:
        r=subprocess.run(argv,cwd=WORK,env=env,stdout=out,stderr=err)
    row={'name':name,'argv':argv,'cwd':str(WORK),'exit_code':r.returncode,'process_seconds':time.perf_counter()-started}
    commands.append(row);print(json.dumps(row),flush=True)
    assert r.returncode==0,row
try:
    with zipfile.ZipFile(ARCHIVE) as z:
        names=z.namelist()
        assert len(names)==len(set(names))==len({n.casefold() for n in names})
        for name in names:
            p=PurePosixPath(name)
            assert not p.is_absolute() and '..' not in p.parts and '\\' not in name and ':' not in name
            assert (WORK/name).resolve().is_relative_to(WORK)
            info=z.getinfo(name);assert ((info.external_attr>>16)&0o170000)!=0o120000
        manifest=json.loads(z.read('MANIFEST.json'))
        assert set(names)=={r['path'] for r in manifest['files']}|{'MANIFEST.json'}
        for row in manifest['files']:
            raw=z.read(row['path'])
            assert len(raw)==row['bytes'] and sha(raw)==row['sha256']
            if row['source'] is not None:assert raw==(ROOT/row['source']).read_bytes()
        z.extractall(WORK)
    for row in manifest['files']:
        assert sha((WORK/row['path']).read_bytes())==row['sha256']
    lab=WORK/'labs/121-small-lm-project'
    reference=ROOT/'labs/121-small-lm-project/results/data-stage-v2/prepared'
    old_before={p.relative_to(reference).as_posix():sha(p.read_bytes()) for p in reference.rglob('*') if p.is_file()}
    execute('prepare',['-I',lab/'prepare_v1.py','--index',lab/'data/author-v1/records.jsonl','--output',lab/'results/reader-data'])
    execute('independent',['-I',lab/'verify_prepared_v1.py','--index',lab/'data/author-v1/records.jsonl','--prepared',lab/'results/reader-data','--output',lab/'results/reader-data-audit.json'])
    new_data=lab/'results/reader-data'
    assert set(old_before)=={p.relative_to(new_data).as_posix() for p in new_data.rglob('*') if p.is_file()}
    assert all((new_data/name).read_bytes()==(reference/name).read_bytes() for name in old_before)
    execute('generation',[lab/'generate_v1.py','--checkpoint',lab/'results/cpu-stage-v1/continuous/checkpoint-000012.pt',
                          '--expected-sha256','1fedfb9a0b2e81d8d361932f814acdf53a5a5b8516b58cb159bd85c5e3f0ab26',
                          '--plan',lab/'generation-plan-v1.json','--output',lab/'results/reader-generation'])
    generation_ref=ROOT/'labs/121-small-lm-project/results/generation-v1/retain'
    generated=lab/'results/reader-generation'
    reference_files=sorted(p.name for p in generation_ref.iterdir() if p.is_file())
    assert reference_files==sorted(p.name for p in generated.iterdir() if p.is_file())
    assert all((generation_ref/n).read_bytes()==(generated/n).read_bytes() for n in reference_files)
    assert old_before=={p.relative_to(reference).as_posix():sha(p.read_bytes()) for p in reference.rglob('*') if p.is_file()}
    report={'passed':True,'scope':'fresh extraction outside repository; exact members and three actual CLIs, no optimizer updates or public corpus download',
            'archive_sha256':sha(ARCHIVE.read_bytes()),'members':len(names),'commands':commands,
            'prepared_files_match_reference':len(old_before),'generated_files_match_reference':len(reference_files),
            'old_prepared_reference_unchanged':True,'temp_directory':str(WORK),'temp_cleanup_verified':False}
except Exception as error:
    write('failure.json',{'error':str(error),'type':type(error).__name__,'commands':commands,'retained_temp_directory':str(WORK)})
    raise
else:
    # Exact directory created by this process; never delete a computed parent or workspace.
    assert WORK.resolve()==WORK and WORK.parent==TEMP_ROOT and WORK.name.startswith('lab121-reader-')
    assert WORK!=ROOT and not ROOT.is_relative_to(WORK)
    shutil.rmtree(WORK)
    assert not WORK.exists()
    report['temp_cleanup_verified']=True
    write('validation.json',report)
    print(json.dumps({'passed':True,'members':len(names),'data_files':len(old_before),'generation_files':len(reference_files),'temp_removed':True}),flush=True)
