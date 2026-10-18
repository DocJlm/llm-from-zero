"""Check actual read-only CLI and new-output guards without repeating locator cases."""
from pathlib import Path
import hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[1];LAB=ROOT/'labs/114-multimodal-evidence'
out=LAB/'results/cli-first-v1';out.mkdir(parents=True,exist_ok=False)
base=[sys.executable,'-X','utf8',str(LAB/'resolve_v1.py'),'--bundle',str(LAB/'results/bundle-v1'),
      '--catalog-sha256','703d527116d3e3abe834d97eac55f72f0971e6020651b940fdb8fa9fa2e66df2','--state',str(LAB/'examples/operator-state.json')]
checks=[]
before={p.relative_to(LAB/'results/bundle-v1').as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (LAB/'results/bundle-v1').rglob('*') if p.is_file()}
def run(name,command,expected_exit,expected):
    r=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,encoding='utf-8',timeout=30)
    (out/(name+'.stdout.txt')).write_text(r.stdout,encoding='utf-8')
    (out/(name+'.stderr.txt')).write_text(r.stderr,encoding='utf-8')
    try:value=json.loads(r.stdout)
    except ValueError:value={}
    ok=r.returncode==expected_exit and all(value.get(k)==v for k,v in expected.items())
    checks.append({'id':name,'passed':ok,'command':command,'exit_code':r.returncode,'actual':value,'expected':expected})
for kind,expected in [('image',{'source_pixel_cover':[240,440,480,640]}),('audio',{'source_sample_frames':[9600,11200]})]:
    run(kind,base+['--candidate',str(LAB/('examples/candidate-'+kind+'.json'))],0,expected)
bad=[('duplicate',b'{"view_id":"a","view_id":"b"}','duplicate_key'),('nan',b'{"x":NaN}','nonfinite_json'),
     ('overflow',b'{"x":1e400}','nonfinite_json'),('invalid-utf8',b'\xff','invalid_json'),
     ('surrogate',b'{"x":"\\ud800"}','invalid_unicode'),('too-large',b' '*65537,'json_too_large'),
     ('too-deep',b'['*18+b'0'+b']'*18,'json_too_deep')]
for name,data,error in bad:
    path=out/(name+'.input');path.write_bytes(data)
    run(name,base+['--candidate',str(path)],2,{'status':'rejected','code':error})
for name,path in [('existing-output',LAB/'results/bundle-v1'),('outside-output',ROOT/'tmp/forbidden-evidence-output-v1')]:
    r=subprocess.run([sys.executable,'-X','utf8',str(LAB/'build_bundle_v1.py'),'--output',str(path)],cwd=ROOT,capture_output=True,text=True,encoding='utf-8',timeout=30)
    (out/(name+'.stdout.txt')).write_text(r.stdout,encoding='utf-8');(out/(name+'.stderr.txt')).write_text(r.stderr,encoding='utf-8')
    checks.append({'id':name,'passed':r.returncode!=0 and 'output_not_new_lab_directory' in r.stderr,'exit_code':r.returncode})
after={p.relative_to(LAB/'results/bundle-v1').as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (LAB/'results/bundle-v1').rglob('*') if p.is_file()}
checks.append({'id':'bundle-unchanged','passed':after==before})
report={'passed':all(x['passed'] for x in checks),'checks':checks,'count':len(checks),'model_runs':0,'bundle_files':before}
(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'passed':report['passed'],'checks':len(checks),'failed':[c['id'] for c in checks if not c['passed']]}))
raise SystemExit(0 if report['passed'] else 1)
