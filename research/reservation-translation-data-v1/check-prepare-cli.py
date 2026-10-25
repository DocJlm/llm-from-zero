from pathlib import Path
import hashlib,json,subprocess,sys,tempfile

R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation'
outside=Path(tempfile.mkdtemp(prefix='llm-zero-translation156-prep-'))
checks=[]
for profile in ['full','diagnostic']:
    cmd=[sys.executable,'-B','-X','utf8',str(L/'prepare_cli.py'),'--data',str(L/'data-v2'/profile),'--out',str(outside/profile)]
    proc=subprocess.run(cmd,cwd=outside,capture_output=True)
    (D/f'prepare-{profile}-outside.log').write_bytes(proc.stdout+proc.stderr)
    assert proc.returncode==0,proc.stderr.decode('utf8','replace')
    for name in ['vocabulary.json','lengths.json']:
        p=outside/profile/name
        assert p.read_bytes()==(L/'prepared-v2'/profile/name).read_bytes()
        checks.append({'profile':profile,'file':name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
result={'passed':True,'outside':str(outside),'exact_files':checks,'model_forward':0,'autograd':0,'updates':0}
(D/'prepare-cli-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps({'passed':True,'identical_files':len(checks),'outside':str(outside)}))
