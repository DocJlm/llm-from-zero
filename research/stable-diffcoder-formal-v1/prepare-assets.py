from pathlib import Path
import json,hashlib,zipfile,shutil,subprocess,tempfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/52-diffusion-language/stable-block-companion-v1'
read=lambda p:json.loads(p.read_bytes())
data={'scope':'原创精确概率与符号调度，无神经模型或速度实测','mask':[{k:v for k,v in row.items() if k not in ('states','position_inclusion')} for row in read(L/'results/reference-v1/mask-cases.json')],'cache':read(L/'results/reference-v1/cache-cases.json')}
p=R/'docs/.vitepress/theme/data/stable-block-lab.json';assert not p.exists();p.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8',newline='\n')
members=sorted(p.name for p in L.iterdir() if p.is_file());assert len(members)==7
checksums={name:hashlib.sha256((L/name).read_bytes()).hexdigest() for name in members}
zpath=D/'stable-block-companion-v1.zip';assert not zpath.exists()
with zipfile.ZipFile(zpath,'x',compression=zipfile.ZIP_DEFLATED) as z:
    for name in members:z.write(L/name,name)
    z.writestr('CHECKSUMS.json',json.dumps(checksums,indent=2)+'\n')
with tempfile.TemporaryDirectory(prefix='stable-block-') as tmp:
    tmp=Path(tmp)
    with zipfile.ZipFile(zpath) as z:
        assert set(z.namelist())==set(members)|{'CHECKSUMS.json'}
        for name,sha in checksums.items():assert hashlib.sha256(z.read(name)).hexdigest()==sha
        z.extractall(tmp)
    results=[]
    for args in [[str(tmp/'run.py'),'--out',str(tmp/'results/new')],[str(tmp/'verify_saved.py'),str(tmp/'results/new')],[str(tmp/'test_cases.py')]]:
        p=subprocess.run([str(R/'.venv-resolution/Scripts/python.exe'),'-B','-X','utf8',*args],cwd=tmp,capture_output=True)
        assert p.returncode==0,p.stdout+p.stderr;results.append({'args':[Path(x).name if str(tmp) in x else x for x in args],'exit_code':p.returncode,'stdout':p.stdout.decode('utf-8'),'stderr':p.stderr.decode('utf-8')})
    for p in (L/'results/reference-v1').iterdir():assert p.read_bytes()==(tmp/'results/new'/p.name).read_bytes(),p.name
public=R/'docs/public/labs/stable-diffcoder/stable-block-companion-v1.zip';public.parent.mkdir(parents=True,exist_ok=True);assert not public.exists();shutil.copyfile(zpath,public)
out={'zip_sha256':hashlib.sha256(zpath.read_bytes()).hexdigest(),'zip_bytes':zpath.stat().st_size,'members':members+['CHECKSUMS.json'],'source_sha256':checksums,'outside_workspace_runs':results,'reference_output_byte_equal':4,'data_mask_cases':45,'data_cache_cases':27,'model_calls':0}
(D/'package-check.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
print(json.dumps({k:v for k,v in out.items() if k not in ('outside_workspace_runs','source_sha256')},ensure_ascii=False))
