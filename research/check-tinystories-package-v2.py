"""Exercise the actual reader ZIP outside the repository; no model operations."""
import copy,hashlib,json,shutil,subprocess,sys,tempfile,zipfile
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'research/tinystories-formal-v1/package-check-v2';O.mkdir(exist_ok=False)
(O/Path(__file__).name).write_bytes(Path(__file__).read_bytes())
sha=lambda b:hashlib.sha256(b).hexdigest()
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
archive=R/'docs/public/labs/125-tinystories-audit/tinystories-audit-v2.zip'
parent=Path(tempfile.gettempdir()).resolve();temporary=Path(tempfile.mkdtemp(prefix='llm-ts-reader-')).resolve()
assert temporary.is_relative_to(parent) and temporary!=parent
work=temporary/'中文读者包';work.mkdir()
runs=[]
try:
    with zipfile.ZipFile(archive) as z:
        names=z.namelist();assert len(names)==21 and len(set(names))==21
        for name in names:
            dest=(work/name).resolve();assert dest.is_relative_to(work) and not Path(name).is_absolute()
            assert not name.startswith(('.references/','.venv','node_modules/'))
        z.extractall(work)
    manifest=read(work/'MANIFEST.json')
    assert {x['path'] for x in manifest['files']}==set(names)-{'MANIFEST.json'}
    for item in manifest['files']:
        data=(work/item['path']).read_bytes();assert len(data)==item['bytes'] and sha(data)==item['sha256']
    for name in ['LICENSE.md','THIRD_PARTY_NOTICES.md']:
        assert (work/name).read_bytes()==(R/name).read_bytes()
    lab=work/'labs/125-tinystories-audit'
    source=R/'labs/125-tinystories-audit'
    baseline=read(source/'results/cpu-v1/report.json')
    # README's clickable relative Markdown companions all exist in this archive.
    for name in ['models/tinystories.md','papers/tinystories.md','labs/tinystories-audit.md']:
        assert (work/'docs/zh-cn'/name).is_file()
    def run(label,extra,expected=0):
        cmd=[sys.executable,'-B','-X','utf8',str(lab/'audit.py'),*extra]
        r=subprocess.run(cmd,cwd=temporary,capture_output=True,text=True,encoding='utf-8',timeout=30)
        runs.append({'label':label,'exit_code':r.returncode,'stdout':r.stdout,'stderr':r.stderr})
        assert r.returncode==expected,runs[-1]
    run('default',['--out','default'])
    assert read(temporary/'default/report.json')==baseline
    (O/'default-report.json').write_bytes((temporary/'default/report.json').read_bytes())
    before=sha((temporary/'default/report.json').read_bytes())
    run('existing_output_refused',['--out','default'],2)
    assert sha((temporary/'default/report.json').read_bytes())==before
    examples=read(lab/'examples-v1.json')
    for label in ['overlap','zero-denominator','greedy','all-missing-prompt']:
        altered=copy.deepcopy(examples)
        if label=='overlap':altered['overlap']['reference']='red boat red boat'
        elif label=='zero-denominator':altered['normalization']['new_maximum']=3
        elif label=='greedy':altered['greedy']['second']['B']={'x':'0.5','y':'0.5'}
        else:altered['missingness_example'][1]['scores']=[None,None]
        input_path=temporary/(label+'.json');input_path.write_text(json.dumps(altered),encoding='utf-8')
        run(label,['--examples',str(input_path),'--out',label])
        result=read(temporary/label/'report.json')
        if label=='overlap':assert [result['overlap'][k] for k in ['membership_matches','clipped_matches','candidate_ngram_positions']]==[3,3,3]
        elif label=='zero-denominator':assert result['normalization']['new_endpoint'] is None
        elif label=='greedy':assert result['greedy']['joint_best_path']==['A','x'] and result['greedy']['joint_best_probability']['exact']=='3/10'
        else:
            s=result['missing_scores'];assert s['missing_outputs']==2 and s['observed_prompt_weighted_mean']['exact']=='15/2' and s['prompts'][1]['observed_mean'] is None
        (O/(label+'-report.json')).write_bytes((temporary/label/'report.json').read_bytes())
    # Original six scientific files remain byte-for-byte fixed; README is the sole changed original lab file.
    originals=read(R/'research/tinystories-formal-v1/lab-before.json')
    changed=[item['path'] for item in originals if sha((R/item['path']).read_bytes())!=item['sha256']]
    assert changed==['labs/125-tinystories-audit/README.md'],changed
    assert (R/'docs/.vitepress/theme/data/tinystories-facts.json').read_bytes()==(source/'facts-v1.json').read_bytes()
finally:
    resolved=temporary.resolve();assert resolved==temporary and resolved.is_relative_to(parent) and resolved.name.startswith('llm-ts-reader-')
    shutil.rmtree(resolved)
report={'passed':True,'archive_sha256':sha(archive.read_bytes()),'members':len(names),'manifest_entries':len(manifest['files']),
        'cli_runs':runs,'successful_cpu_runs':5,'expected_refusals':1,'temporary_cleaned':not temporary.exists(),
        'scientific_originals_unchanged':len(originals)-1,'original_lab_changes':changed,
        'scope':'actual portable package and authored lesson mutations; no model construction, inference, training or paper reproduction'}
(O/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='cli_runs'},ensure_ascii=False))
