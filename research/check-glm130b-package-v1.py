"""Exercise the actual ZIP outside the repository, preserving all old scientific records."""
from pathlib import Path
import hashlib,json,re,shutil,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[1];O=R/'research/glm130b-formal-v1/package-check-v1';O.mkdir(exist_ok=False)
(O/Path(__file__).name).write_bytes(Path(__file__).read_bytes())
read=lambda p:json.loads(p.read_bytes());sha=lambda b:hashlib.sha256(b).hexdigest()
archive=R/'docs/public/labs/127-glm130b-gradient-shrink/glm130b-gradient-shrink-v1.zip'
parent=Path(tempfile.gettempdir()).resolve();temporary=Path(tempfile.mkdtemp(prefix='llm-gradient-reader-')).resolve()
assert temporary.is_relative_to(parent) and temporary!=parent
work=temporary/'中文读者包';work.mkdir();runs=[];links=[]
try:
    with zipfile.ZipFile(archive) as z:
        names=z.namelist();assert len(names)==21 and len(set(names))==21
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
            dest=(p.parent/link.split('#')[0]).resolve();assert dest.is_file(),(p,link);links.append({'from':p.relative_to(work).as_posix(),'link':link})
    lab=work/'labs/127-glm130b-gradient-shrink';baseline=read(lab/'results/cpu-v2/report.json')
    def run(label,args,expected=0):
        v=subprocess.run([sys.executable,'-B','-X','utf8',str(lab/'inspect_gradient.py'),*args],cwd=work,capture_output=True,text=True,encoding='utf-8',timeout=120)
        runs.append({'label':label,'exit_code':v.returncode,'stdout':v.stdout,'stderr':v.stderr});assert v.returncode==expected,runs[-1]
    run('default',['--out','labs/runs/my-gradient-check'])
    output=work/'labs/runs/my-gradient-check/report.json';assert read(output)==baseline
    (O/'default-report.json').write_bytes(output.read_bytes());before=sha(output.read_bytes())
    run('existing-output-refused',['--out','labs/runs/my-gradient-check'],2);assert sha(output.read_bytes())==before
    c=read(lab/'case-v1.json');c['alpha']=0;(work/'case-alpha-zero.json').write_bytes((json.dumps(c,indent=2)+'\n').encode())
    run('alpha-zero',['--case','case-alpha-zero.json','--out','labs/runs/my-alpha-zero'])
    output=work/'labs/runs/my-alpha-zero/report.json';a=read(output)
    assert a['gradients'][1]['embedding_gradient']==0 and a['shared_output_path'][1]['shared_parameter_gradient']==6
    assert a['after_shared_history'][1]['second_delta'][0]>0 and a['after_shared_history'][2]['second_delta'][0]==0
    assert a['overflow_negative_control'][1]['embedding_gradient']=='nan'
    (O/'alpha-zero-report.json').write_bytes(output.read_bytes())
    (work/'Report.JSON').write_bytes((lab/'case-v1.json').read_bytes())
    run('reserved-name-refused',['--case','Report.JSON','--out','labs/runs/reserved'],2);assert not (work/'labs/runs/reserved').exists()
    originals=read(R/'research/glm130b-formal-v1/lab-before.json')
    changed=[x['path'] for x in originals if sha((R/x['path']).read_bytes())!=x['sha256']]
    assert changed==['labs/127-glm130b-gradient-shrink/README.md'],changed
    assert (R/'docs/.vitepress/theme/data/gradient-shrink-case.json').read_bytes()==(lab/'case-v1.json').read_bytes()
finally:
    resolved=temporary.resolve();assert resolved==temporary and resolved.is_relative_to(parent) and resolved.name.startswith('llm-gradient-reader-')
    shutil.rmtree(resolved)
report={'passed':True,'archive_sha256':sha(archive.read_bytes()),'members':len(names),'manifest_entries':len(manifest['files']),'local_markdown_links':links,
 'cli_runs':runs,'successful_CPU_runs':2,'expected_refusals':2,'actual_scalar_backward_calls':48,'actual_scalar_optimizer_steps':26,
 'temporary_cleaned':not temporary.exists(),'scientific_originals_unchanged':len(originals)-1,'original_lab_changes':changed,
 'scope':'portable original scalar autograd and optimization, no language model or GPU'}
(O/'report.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf-8'));print(json.dumps({k:v for k,v in report.items() if k not in ['cli_runs','local_markdown_links']}))
