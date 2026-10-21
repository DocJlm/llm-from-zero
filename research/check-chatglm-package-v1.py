"""Run the delivered ZIP outside the repo; compare unchanged scientific source/results."""
from pathlib import Path
import hashlib,json,re,shutil,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[1];O=R/'research/chatglm-formal-v1/package-check-v1';O.mkdir(exist_ok=False)
(O/Path(__file__).name).write_bytes(Path(__file__).read_bytes())
read=lambda p:json.loads(p.read_bytes());sha=lambda b:hashlib.sha256(b).hexdigest()
archive=R/'docs/public/labs/128-chatglm-context-budget/chatglm-context-budget-v1.zip'
parent=Path(tempfile.gettempdir()).resolve();temporary=Path(tempfile.mkdtemp(prefix='llm-context-reader-')).resolve();assert temporary.is_relative_to(parent) and temporary!=parent
work=temporary/'中文读者包';work.mkdir();runs=[];links=[]
try:
    with zipfile.ZipFile(archive) as z:
        names=z.namelist();assert len(set(names))==len(names)
        for name in names:
            assert (work/name).resolve().is_relative_to(work) and not Path(name).is_absolute()
            assert not name.startswith(('.references/','.venv','node_modules/'))
        z.extractall(work)
    manifest=read(work/'MANIFEST.json');assert {x['path'] for x in manifest['files']}==set(names)-{'MANIFEST.json'}
    for x in manifest['files']:
        b=(work/x['path']).read_bytes();assert len(b)==x['bytes'] and sha(b)==x['sha256']
    for name in ['LICENSE.md','THIRD_PARTY_NOTICES.md']:assert (work/name).read_bytes()==(R/name).read_bytes()
    for p in work.rglob('*.md'):
        for link in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf-8')):
            if link.startswith(('http:','https:','#','/')):continue
            assert (p.parent/link.split('#')[0]).resolve().is_file(),(p,link);links.append({'from':p.relative_to(work).as_posix(),'link':link})
    lab=work/'labs/128-chatglm-context-budget';baseline=read(lab/'results/cpu-v2/report.json')
    def run(label,args,expected=0):
        v=subprocess.run([sys.executable,'-B','-X','utf8',str(lab/'inspect_cache.py'),*args],cwd=work,capture_output=True,text=True,encoding='utf-8',timeout=30)
        runs.append({'label':label,'exit_code':v.returncode,'stdout':v.stdout,'stderr':v.stderr});assert v.returncode==expected,runs[-1]
    run('default',['--out','labs/runs/my-cache-check']);p=work/'labs/runs/my-cache-check/report.json';assert read(p)==baseline
    (O/'default-report.json').write_bytes(p.read_bytes());before=sha(p.read_bytes());run('existing-output-refused',['--out','labs/runs/my-cache-check'],2);assert sha(p.read_bytes())==before
    c=read(lab/'case-v1.json');c['comparison_tokens']=1024;(work/'case-short.json').write_bytes((json.dumps(c,indent=2)+'\n').encode())
    run('short',['--case','case-short.json','--out','labs/runs/my-short-comparison']);p=work/'labs/runs/my-short-comparison/report.json';short=read(p)
    for a,b in zip(short['release_ledgers'],baseline['release_ledgers']):assert a['at_comparison_tokens_KV_bytes']*2==b['at_comparison_tokens_KV_bytes'] and a['full_declared_window_KV_bytes']==b['full_declared_window_KV_bytes']
    (O/'short-report.json').write_bytes(p.read_bytes())
    (work/'Report.JSON').write_bytes((lab/'case-v1.json').read_bytes());run('reserved-name-refused',['--case','Report.JSON','--out','labs/runs/reserved'],2);assert not (work/'labs/runs/reserved').exists()
    originals=read(R/'research/chatglm-formal-v1/lab-before.json');changed=[x['path'] for x in originals if sha((R/x['path']).read_bytes())!=x['sha256']]
    assert changed==['labs/128-chatglm-context-budget/README.md'],changed
    assert (R/'docs/.vitepress/theme/data/chatglm-context-case.json').read_bytes()==(lab/'case-v1.json').read_bytes()
finally:
    resolved=temporary.resolve();assert resolved==temporary and resolved.is_relative_to(parent) and resolved.name.startswith('llm-context-reader-');shutil.rmtree(resolved)
report={'passed':True,'archive_sha256':sha(archive.read_bytes()),'members':len(names),'manifest_entries':len(manifest['files']),'local_markdown_links':links,
 'cli_runs':runs,'successful_CPU_runs':2,'expected_refusals':2,'named_uint16_buffers_per_run':8,'model_forwards':0,'GPU_runs':0,'temporary_cleaned':not temporary.exists(),
 'scientific_originals_unchanged':len(originals)-1,'original_lab_changes':changed,'scope':'portable integer accounting and tiny placeholder buffers; not model cache profiling'}
(O/'report.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode());print(json.dumps({k:v for k,v in report.items() if k not in ['cli_runs','local_markdown_links']}))
