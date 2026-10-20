"""Verify archive/extracted bytes and run two finite CLI checks outside the repository."""
from pathlib import Path,PurePosixPath
import json,os,shutil,subprocess,sys,tempfile,time,zipfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'labs/123-assistant-research'))
from common_v1 import new_output,read,require,sha,write
OUT=new_output(ROOT/'research/assistant-research-package-v2')
TEMP=Path(tempfile.gettempdir()).resolve();WORK=Path(tempfile.mkdtemp(prefix='lab123-reader-')).resolve()
require(WORK.parent==TEMP and not WORK.is_relative_to(ROOT),'outside repo workspace')
ARCHIVE=ROOT/'docs/public/labs/123-assistant-research/assistant-research-v1.zip'
PY=ROOT/'.venv-resolution/Scripts/python.exe'
commands=[]
def execute(name,args):
    argv=[str(PY),'-B','-X','utf8',*map(str,args)]
    env=os.environ.copy();env.pop('PYTHONPATH',None)
    started=time.perf_counter()
    with (OUT/(name+'.stdout')).open('xb') as stdout,(OUT/(name+'.stderr')).open('xb') as stderr:
        result=subprocess.run(argv,cwd=WORK,env=env,stdout=stdout,stderr=stderr,timeout=180)
    record=dict(name=name,argv=argv,cwd=str(WORK),exit_code=result.returncode,seconds=time.perf_counter()-started)
    commands.append(record);print(json.dumps(record),flush=True)
    require(result.returncode==0,'reader CLI failed '+name)
try:
    with zipfile.ZipFile(ARCHIVE) as z:
        names=z.namelist();require(len(names)==len(set(names))==len({n.casefold() for n in names}),'duplicate archive paths')
        for name in names:
            p=PurePosixPath(name)
            require(not p.is_absolute() and '..' not in p.parts and '\\' not in name and ':' not in name,'unsafe archive path')
            require((WORK/name).resolve().is_relative_to(WORK) and ((z.getinfo(name).external_attr>>16)&0o170000)!=0o120000,'archive link/path escape')
        manifest=json.loads(z.read('MANIFEST.json'))
        require(set(names)=={e['path'] for e in manifest['files']}|{'MANIFEST.json'},'archive manifest coverage')
        for entry in manifest['files']:
            raw=z.read(entry['path']);require(len(raw)==entry['bytes'] and sha(raw)==entry['sha256'],'archive byte digest')
            if entry['source']:require(raw==(ROOT/entry['source']).read_bytes(),'archive source differs')
        z.extractall(WORK)
    lab=WORK/'labs/123-assistant-research'
    import re
    for target in re.findall(r'\]\(([^)]+)\)',(lab/'README.md').read_text(encoding='utf-8')):
        if not target.startswith(('https:', 'http:', '#', '/')):
            require((lab/target.split('#')[0]).resolve().is_file(),'portable README link missing '+target)
    execute('data-audit',[lab/'audit_data_v1.py','--prepared',lab/'prepared-v2','--output',lab/'results/reader-data-audit'])
    execute('reader-check',[lab/'reader_check_v1.py','--output',WORK/'labs/runs/reader-check'])
    result=read(WORK/'labs/runs/reader-check/report.json')
    require(result['passed'] and len(result['commands'])==5 and result['counts']['note']==2,'finite reader checks')
    write(OUT/'reader-result.json',result)
    for entry in manifest['files']:
        require(sha((WORK/entry['path']).read_bytes())==entry['sha256'],'extracted original changed')
    report=dict(passed=True,archive_sha256=sha(ARCHIVE.read_bytes()),members=len(names),commands=commands,
                reader_worker_processes=5,notes=2,actual_model_forward_calls=0,new_tokenization_calls=0,
                original_extracted_files_unchanged=True,temporary_directory=str(WORK),temp_cleanup_verified=False)
except Exception as exc:
    write(OUT/'failure.json',dict(error=repr(exc),commands=commands,retained_temp_directory=str(WORK)))
    raise
else:
    require(WORK.resolve()==WORK and WORK.parent==TEMP and WORK.name.startswith('lab123-reader-')
            and WORK!=ROOT and not ROOT.is_relative_to(WORK),'cleanup target outside intended temp')
    shutil.rmtree(WORK);require(not WORK.exists(),'temp cleanup')
    report['temp_cleanup_verified']=True;write(OUT/'validation.json',report)
    print(json.dumps(dict(passed=True,members=len(names),reader_processes=5,model_forward_calls=0)),flush=True)
