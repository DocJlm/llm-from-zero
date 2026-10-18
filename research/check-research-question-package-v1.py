from pathlib import Path
import hashlib,json,subprocess,sys,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'research/research-question-package-v1';out.mkdir(exist_ok=False)
archive=ROOT/'docs/public/labs/115-research-question/research-question-v1.zip';manifest=json.loads((ROOT/'research/research-question-formal-v1/downloads.json').read_text(encoding='utf-8'))[0]
assert hashlib.sha256(archive.read_bytes()).hexdigest()==manifest['sha256']
workspace=Path(tempfile.mkdtemp(prefix='lab115-reader-')).resolve()
with zipfile.ZipFile(archive) as z:
    assert set(z.namelist())==set(manifest['members'])|{'START.txt'}
    for name in z.namelist():
        target=(workspace/name).resolve();assert target.is_relative_to(workspace)
        if name in manifest['members']:assert z.read(name)==(ROOT/name).read_bytes()
    z.extractall(workspace)
cmd=[sys.executable,'-I','-X','utf8','labs/115-research-question/summarize_v1.py','--input','labs/115-research-question/author-cases-v1.json','--output','labs/115-research-question/results/my-count']
r=subprocess.run(cmd,cwd=workspace,capture_output=True,timeout=20);(out/'stdout.txt').write_bytes(r.stdout);(out/'stderr.txt').write_bytes(r.stderr);assert r.returncode==0,r.stderr
report_path=workspace/'labs/115-research-question/results/my-count/report.json';data=json.loads(report_path.read_text(encoding='utf-8'));assert data['question_weighted_difference']=='3/8' and data['equal_parent_difference']=='1/3' and data['model_execution'] is False
(out/'reader-report.json').write_bytes(report_path.read_bytes());(out/'validation.json').write_text(json.dumps({'passed':True,'scope':'exact public ZIP members and one real CLI from a new folder outside checkout; no model, no old test rerun','archive_sha256':manifest['sha256'],'member_count':9,'workspace':str(workspace),'argv':cmd,'exit_code':r.returncode,'retained':True,'python':sys.version},ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps({'passed':True,'members':9,'cli':1,'model_execution':False}))
