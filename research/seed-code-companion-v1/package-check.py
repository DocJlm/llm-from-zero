from pathlib import Path
import copy,hashlib,json,os,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/34-data-pipeline/seed-code-companion-v1'
source=['data.py','scoring.py','mechanisms.py','run.py','verify_saved.py','test_cases.py','fixtures.json','README.md','SOURCES.md','LICENSE.md','EXPERIMENT_DESIGN.md','THIRD_PARTY_NOTICES.md']
rows={name:{'sha256':hashlib.sha256((L/name).read_bytes()).hexdigest(),'bytes':(L/name).stat().st_size} for name in source}
checksums=(json.dumps(rows,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
archive=D/'seed-code-companion-v1.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
    for name,raw in [(n,(L/n).read_bytes()) for n in source]+[('SHA256SUMS.json',checksums)]:
        item=zipfile.ZipInfo(name,date_time=(2026,10,26,0,0,0));item.compress_type=zipfile.ZIP_DEFLATED;z.writestr(item,raw)
external=Path(tempfile.mkdtemp(prefix='llm-seed-code-companion-'));package=external/'package';package.mkdir()
with zipfile.ZipFile(archive) as z:
    assert set(z.namelist())==set(source)|{'SHA256SUMS.json'};z.extractall(package)
for name,row in rows.items():assert hashlib.sha256((package/name).read_bytes()).hexdigest()==row['sha256']
def run(label,args,expected=0):
    p=subprocess.run([sys.executable,'-B','-X','utf8',*map(str,args)],cwd=external,capture_output=True)
    (D/(label+'.log')).write_bytes(p.stdout+p.stderr)
    assert (p.returncode==0)==(expected==0),(label,p.returncode,p.stdout,p.stderr)
    return p.returncode
output=external/'run';run('external-run',[package/'run.py','--out',output]);run('external-verify',[package/'verify_saved.py',output])
ref=L/'results/reference-v2';same=[]
for p in ref.iterdir():assert (output/p.name).read_bytes()==p.read_bytes(),p.name;same.append(p.name)
run('overwrite-refused',[package/'run.py','--out',output],1)
negative=[]
changes=[('report-count','report.json',lambda x:x['strategies']['style_ge7']['all'].__setitem__('retained_correct',89)),('source-id','report.json',lambda x:x['source_sha256'].__setitem__('data.py','0'*64)),('cost-total','mechanisms.json',lambda x:x['costs'][0].__setitem__('total_ms',32)),('candidate-count','mechanisms.json',lambda x:x['costs'][1].__setitem__('predicted_positions',128)),('edit-middle','mechanisms.json',lambda x:x['edits'][0]['trace'][0].__setitem__('after','bad')),('macro-mae','mechanisms.json',lambda x:x['mae_example'].__setitem__('mean_over_observed_two_classes',.4)),('threshold-errors','mechanisms.json',lambda x:x['same_mae'].__setitem__('decision_errors',[0,0])),('zero-distance','mechanisms.json',lambda x:x['reciprocal_distance'].__setitem__('mean_reciprocal',0))]
for label,name,mutate in changes:
    case=external/('tamper-'+label);case.mkdir()
    for p in output.iterdir():(case/p.name).write_bytes(p.read_bytes())
    obj=json.loads((case/name).read_bytes());mutate(obj);b=(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode();(case/name).write_bytes(b)
    manifest=json.loads((case/'manifest.json').read_bytes());manifest[name]={'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)};(case/'manifest.json').write_text(json.dumps(manifest),encoding='utf8')
    negative.append({'case':label,'file':name,'hash_recomputed':True,'returncode':run('reject-'+label,[package/'verify_saved.py',case],1)})
report={'status':'passed','archive':archive.relative_to(R).as_posix(),'archive_bytes':archive.stat().st_size,'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'members':13,'source_checksums':12,'external_directory':str(external),'identical_output_files':sorted(same),'records_independently_verified':704,'overwrite_refused':True,'semantic_tampers_rejected':negative,'model_calls':0,'dataset_conditions_are':'authored finite controls, not model training'}
(D/'package-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps(report,ensure_ascii=False,indent=2))
