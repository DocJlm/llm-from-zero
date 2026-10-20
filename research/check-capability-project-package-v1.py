from pathlib import Path,PurePosixPath
import json,hashlib,os,shutil,subprocess,tempfile,time,zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/capability-project-package-v1';OUT.mkdir(exist_ok=False)
ARCHIVE=ROOT/'docs/public/labs/122-capability-project/capability-project-v1.zip'
TEMP=Path(tempfile.gettempdir()).resolve()
WORK=Path(tempfile.mkdtemp(prefix='lab122-reader-')).resolve()
assert WORK.parent==TEMP and WORK.name.startswith('lab122-reader-') and not ROOT.is_relative_to(WORK)
PY=ROOT/'.venv-dense/Scripts/python.exe'
def sha(b):return hashlib.sha256(b).hexdigest()
def write(name,value):
    with (OUT/name).open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')
commands=[]
def execute(name,args):
    argv=[str(PY),'-B','-X','utf8',*map(str,args)]
    env=os.environ.copy();env.pop('PYTHONPATH',None)
    t=time.perf_counter()
    with (OUT/(name+'.stdout')).open('xb') as stdout,(OUT/(name+'.stderr')).open('xb') as stderr:
        p=subprocess.run(argv,cwd=WORK,env=env,stdout=stdout,stderr=stderr)
    row={'name':name,'argv':argv,'cwd':str(WORK),'exit_code':p.returncode,'seconds':time.perf_counter()-t}
    commands.append(row);print(json.dumps(row),flush=True);assert p.returncode==0
try:
    with zipfile.ZipFile(ARCHIVE) as z:
        names=z.namelist();assert len(names)==len(set(names))==len({n.casefold() for n in names})
        for name in names:
            p=PurePosixPath(name)
            assert not p.is_absolute() and '..' not in p.parts and '\\' not in name and ':' not in name
            assert (WORK/name).resolve().is_relative_to(WORK)
            assert ((z.getinfo(name).external_attr>>16)&0o170000)!=0o120000
        manifest=json.loads(z.read('MANIFEST.json'))
        assert set(names)=={r['path'] for r in manifest['files']}|{'MANIFEST.json'}
        for row in manifest['files']:
            raw=z.read(row['path'])
            assert len(raw)==row['bytes'] and sha(raw)==row['sha256']
            if row['source'] is not None:assert raw==(ROOT/row['source']).read_bytes()
        z.extractall(WORK)
    for row in manifest['files']:assert sha((WORK/row['path']).read_bytes())==row['sha256']
    lab=WORK/'labs/122-capability-project'
    execute('prepare',[lab/'prepare_v1.py','--output',lab/'results/reader-data'])
    execute('independent',['-I',lab/'audit_data_v1.py','--prepared',lab/'results/reader-data','--output',lab/'results/reader-data-audit.json'])
    ref=ROOT/'labs/122-capability-project/results/data-stage-v1/prepared'
    expected={p.name:p.read_bytes() for p in ref.iterdir() if p.is_file()}
    assert set(expected)=={p.name for p in (lab/'results/reader-data').iterdir()}
    assert all((lab/'results/reader-data'/n).read_bytes()==b for n,b in expected.items())
    execute('reader-check',[lab/'reader_check_v1.py','--output',lab/'results/reader-check'])
    reader=json.loads((lab/'results/reader-check/report.json').read_bytes())
    assert reader['passed'] and reader['generated_attempts']==16 and reader['optimizer_updates']==0
    write('reader-result.json',reader)
    for row in manifest['files']:assert sha((WORK/row['path']).read_bytes())==row['sha256'],row['path']
    report={'passed':True,'scope':'fresh outside-repository extraction, exact members, data/independent CLI and bounded CPU inference',
        'archive_sha256':sha(ARCHIVE.read_bytes()),'members':len(names),'commands':commands,
        'prepared_reference_files_equal':len(expected),'reader':reader,'original_extracted_files_unchanged':True,
        'temporary_directory':str(WORK),'temp_cleanup_verified':False}
except Exception as error:
    write('failure.json',{'error':repr(error),'commands':commands,'retained_temp_directory':str(WORK)})
    raise
else:
    assert WORK.resolve()==WORK and WORK.parent==TEMP and WORK.name.startswith('lab122-reader-')
    assert WORK!=ROOT and not ROOT.is_relative_to(WORK)
    shutil.rmtree(WORK)
    assert not WORK.exists()
    report['temp_cleanup_verified']=True
    write('validation.json',report)
    print(json.dumps({'passed':True,'members':len(names),'prepared_files':len(expected),'inference_rows':16,'optimizer_updates':0}),flush=True)
