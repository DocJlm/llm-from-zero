from pathlib import Path
import hashlib,json,zipfile,ast,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/139-workflow-selection'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
archive=D/'lab139-workflow-selection-v1.zip';assert not archive.exists() and not (L/'MANIFEST.json').exists()
files=[p for p in L.iterdir() if p.is_file()]
for name in ['data-v1','data-check-v1','probability-v1','control-v1','requests-train-v1','model-check-v2','budget-v1']:files+=list((L/name).rglob('*'))
files=sorted(p for p in files if p.is_file());assert not any(p.suffix in ['.pyc','.pt','.safetensors'] for p in files)
for p in files:
    if p.suffix=='.py':ast.parse(p.read_text(encoding='utf8'))
assert len(re.findall(r'^## ',(L/'README.md').read_text(encoding='utf8'),re.M))==8
assert (L/'README.md').read_text(encoding='utf8').count('<details>')==6
assert len(re.findall(r'^## ',(L/'training-design.md').read_text(encoding='utf8'),re.M))==8
manifest={'schema':1,'status':'Original scriptedworkflow controls andboundedCPU diagnostics;fullSFT andmodelgeneration pending',
          'reference_model':'model-check-v2/results.json','excluded':['previousmodel-check-v1','upstream','weights/checkpoints','dependencies','environments','credentials'],
          'files':[{'path':p.relative_to(L).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in files]}
(L/'MANIFEST.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8');files.append(L/'MANIFEST.json')
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for p in sorted(files):
        name=p.relative_to(L).as_posix();info=zipfile.ZipInfo(name,(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o644<<16;z.writestr(info,p.read_bytes())
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None and len(z.namelist())==len(files)
    for p in files:assert z.read(p.relative_to(L).as_posix())==p.read_bytes()
result={'path':archive.relative_to(R).as_posix(),'bytes':archive.stat().st_size,'sha256':sha(archive),'members':len(files),'manifest_entries':len(manifest['files']),'all_member_bytes_verified':True}
(D/'package.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(result))
