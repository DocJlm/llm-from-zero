"""Verify the actual portable archive in a Chinese directory outside the repo."""
import hashlib,json,re,shutil,subprocess,sys,tempfile,zipfile
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'research/glm-formal-v1/package-check-v1';O.mkdir(exist_ok=False)
(O/Path(__file__).name).write_bytes(Path(__file__).read_bytes())
sha=lambda b:hashlib.sha256(b).hexdigest();read=lambda p:json.loads(p.read_text(encoding='utf-8'))
archive=R/'docs/public/labs/126-glm-blank-infilling/glm-blank-infilling-v1.zip'
parent=Path(tempfile.gettempdir()).resolve();temporary=Path(tempfile.mkdtemp(prefix='llm-glm-reader-')).resolve()
assert temporary.is_relative_to(parent) and temporary!=parent
work=temporary/'中文读者包';work.mkdir();runs=[]
try:
    with zipfile.ZipFile(archive) as z:
        names=z.namelist();assert len(names)==21 and len(set(names))==21
        for name in names:
            dest=(work/name).resolve();assert dest.is_relative_to(work) and not Path(name).is_absolute()
            assert not name.startswith(('.references/','.venv','node_modules/'))
        z.extractall(work)
    manifest=read(work/'MANIFEST.json');assert {x['path'] for x in manifest['files']}==set(names)-{'MANIFEST.json'}
    for item in manifest['files']:
        data=(work/item['path']).read_bytes();assert len(data)==item['bytes'] and sha(data)==item['sha256']
    for name in ['LICENSE.md','THIRD_PARTY_NOTICES.md']:assert (work/name).read_bytes()==(R/name).read_bytes()
    lab=work/'labs/126-glm-blank-infilling';baseline=read(lab/'results/cpu-v2/report.json')
    for link in re.findall(r'\]\(([^)]+\.md)\)',(lab/'README.md').read_text(encoding='utf-8')):assert (lab/link).resolve().is_file(),link
    def run(label,args,expected=0):
        r=subprocess.run([sys.executable,'-B','-X','utf8',str(lab/'inspect_layout.py'),*args],cwd=work,capture_output=True,text=True,encoding='utf-8',timeout=30)
        runs.append({'label':label,'exit_code':r.returncode,'stdout':r.stdout,'stderr':r.stderr});assert r.returncode==expected,runs[-1]
    run('default',['--out','labs/runs/my-glm-layout'])
    output=work/'labs/runs/my-glm-layout/report.json';assert read(output)==baseline
    (O/'default-report.json').write_bytes(output.read_bytes());before=sha(output.read_bytes())
    run('existing-output-refused',['--out','labs/runs/my-glm-layout'],2);assert sha(output.read_bytes())==before
    case=read(lab/'case-v1.json');case['generation_order']=[0,1]
    (work/'case-forward.json').write_bytes((json.dumps(case,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    run('forward',['--case','case-forward.json','--out','labs/runs/my-glm-forward'])
    result=read(work/'labs/runs/my-glm-forward/report.json');expected=baseline['all_orders'][0]
    for key in ['inputs','targets','position_1','position_2','visible_edges']:assert result['layout'][key]==expected[key]
    (O/'forward-report.json').write_bytes((work/'labs/runs/my-glm-forward/report.json').read_bytes())
    originals=read(R/'research/glm-formal-v1/lab-before.json')
    changed=[item['path'] for item in originals if sha((R/item['path']).read_bytes())!=item['sha256']]
    assert changed==['labs/126-glm-blank-infilling/README.md'],changed
    assert (R/'docs/.vitepress/theme/data/glm-blank-case.json').read_bytes()==(lab/'case-v1.json').read_bytes()
finally:
    resolved=temporary.resolve();assert resolved==temporary and resolved.is_relative_to(parent) and resolved.name.startswith('llm-glm-reader-')
    shutil.rmtree(resolved)
report={'passed':True,'archive_sha256':sha(archive.read_bytes()),'members':len(names),'manifest_entries':len(manifest['files']),
 'cli_runs':runs,'successful_cpu_runs':2,'expected_refusals':1,'temporary_cleaned':not temporary.exists(),'scientific_originals_unchanged':len(originals)-1,'original_lab_changes':changed,
 'scope':'portable symbolic exercise, no model execution, training or GPU'}
(O/'report.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf-8'));print(json.dumps({k:v for k,v in report.items() if k!='cli_runs'}))
