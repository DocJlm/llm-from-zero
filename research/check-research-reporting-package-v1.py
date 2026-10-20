"""Verify archive member provenance, all local Markdown links and the real CLI."""
import hashlib,json,os,re,shutil,subprocess,sys,tempfile,time,zipfile
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/research-reporting-package-v1';OUT.mkdir(exist_ok=False)
WORK=Path(tempfile.mkdtemp(prefix='lab124-reader-')).resolve()
TEMP=Path(tempfile.gettempdir()).resolve()
assert WORK.parent==TEMP and not WORK.is_relative_to(ROOT)
ARCHIVE=ROOT/'docs/public/labs/124-research-reporting/research-reporting-v1.zip'
def sha(b):return hashlib.sha256(b).hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
commands=[]
def run(name,args,expected):
    argv=[sys.executable,'-B','-X','utf8',*map(str,args)]
    env=os.environ.copy();env.pop('PYTHONPATH',None)
    start=time.perf_counter()
    p=subprocess.run(argv,cwd=WORK,env=env,capture_output=True,timeout=30)
    (OUT/(name+'.stdout')).write_bytes(p.stdout);(OUT/(name+'.stderr')).write_bytes(p.stderr)
    commands.append({'name':name,'argv':argv,'cwd':str(WORK),'exit_code':p.returncode,'seconds':time.perf_counter()-start})
    assert p.returncode==expected,(name,p.stderr.decode())
try:
    with zipfile.ZipFile(ARCHIVE) as z:
        names=z.namelist();assert len(names)==len(set(names))==len({n.casefold() for n in names})
        for n in names:
            path=PurePosixPath(n)
            assert not path.is_absolute() and '..' not in path.parts and ':' not in n and '\\' not in n
            assert (WORK/n).resolve().is_relative_to(WORK) and ((z.getinfo(n).external_attr>>16)&0o170000)!=0o120000
        m=json.loads(z.read('MANIFEST.json'));assert set(names)=={e['path'] for e in m['files']}|{'MANIFEST.json'}
        for e in m['files']:
            b=z.read(e['path']);assert len(b)==e['bytes'] and sha(b)==e['sha256']
            if e['source']:assert b==(ROOT/e['source']).read_bytes()
        z.extractall(WORK)
    links=[]
    for n in names:
        if not n.endswith('.md'):continue
        p=WORK/n
        for url in re.findall(r'\]\(([^)]+)\)',p.read_text('utf-8')):
            if url.startswith(('http:','https:','#','/')):continue
            target=(p.parent/url.split('#')[0]).resolve()
            assert target.is_relative_to(WORK) and target.is_file(),(n,url)
            links.append({'from':n,'to':target.relative_to(WORK).as_posix()})
    lab=WORK/'labs/124-research-reporting'
    output=WORK/'labs/runs/reader-check'
    run('reader-check',[lab/'reporting_v1.py','--out',output],0)
    b=(output/'report.json').read_bytes();r=json.loads(b)
    assert r['source_files_verified']==9 and len(r['claims'])==13
    assert [x['id'] for x in r['claims'] if x['numeric_status']=='mismatch']==['C07','C10']
    assert sum(x['numeric_status']=='matched' for x in r['claims'])==10
    assert all(x['semantic_status']=='not_evaluated' for x in r['claims'])
    (OUT/'reader-result.json').write_bytes(b)
    run('existing-output-refused',[lab/'reporting_v1.py','--out',output],2)
    assert b==(output/'report.json').read_bytes()
    for e in m['files']:assert sha((WORK/e['path']).read_bytes())==e['sha256']
    result={'passed':True,'archive_sha256':sha(ARCHIVE.read_bytes()),'members':len(names),'commands':commands,
            'relative_markdown_links_verified':links,'original_extracted_files_unchanged':True,
            'model_calls':0,'temporary_directory':str(WORK),'temporary_directory_removed':False}
except Exception as e:
    write(OUT/'failure.json',{'error':repr(e),'commands':commands,'retained_temp_directory':str(WORK)})
    raise
else:
    assert WORK.parent==TEMP and WORK.name.startswith('lab124-reader-') and not ROOT.is_relative_to(WORK)
    shutil.rmtree(WORK);assert not WORK.exists();result['temporary_directory_removed']=True
    write(OUT/'validation.json',result)
    print(json.dumps({'passed':True,'members':len(names),'relative_links':len(links),'cli_processes':len(commands),'model_calls':0}))
