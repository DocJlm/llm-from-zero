from pathlib import Path
import ast,hashlib,json,re,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/140-sparse-blocks'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for p in L.glob('*.py'):ast.parse(p.read_text(encoding='utf8'))
for name in ['README.md','training-design.md']:
    text=(L/name).read_text(encoding='utf8');assert len(re.findall(r'^## ',text,re.M))==8
    if name=='README.md':assert text.count('<details>')==6
    for target in re.findall(r'\]\(([^)]+)\)',text):
        if not target.startswith(('http://','https://','#')):assert (L/target.split('#')[0]).is_file()
assert read(L/'data-check-v2/results.json')['passed'] and len(read(L/'data-check-v2/results.json')['corruption_rejections'])==13
assert read(L/'reference-v2/results.json')['passed'] and len(read(L/'reference-v2/results.json')['corruption_rejections'])==9
assert read(L/'model-check-v3/results.json')['passed']
model=read(L/'model-check-v3/results.json')
for name,h in model['source_sha256'].items():assert sha(L/name)==h
assert read(L/'control-v1/summary.json')['cases']==27648
dirs=['data-v1','data-check-v2','reference-v2','control-v1','budget-v1','model-check-v3']
files=sorted([p for p in L.iterdir() if p.is_file() and p.name!='MANIFEST.json']+[p for d in dirs for p in (L/d).rglob('*') if p.is_file()])
assert all(p.suffix not in {'.pt','.pyc','.safetensors'} for p in files)
rows=[{'path':p.relative_to(L).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in files]
manifest={'schema':'lab140-package-v1','root':'140-sparse-blocks','worlds':512,'requests':1024,'files':rows,'scope':'Original CPU math/program/gradient diagnostic andfulltrainingdesign;no fulltraining/GPU/modelweights','reference_versions':dirs}
(L/'MANIFEST.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
archive=D/'lab140-sparse-blocks-v2.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for p in files+[L/'MANIFEST.json']:
        info=zipfile.ZipInfo('140-sparse-blocks/'+p.relative_to(L).as_posix(),date_time=(2026,10,23,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(info,p.read_bytes())
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None and len(z.namelist())==len(files)+1
    for row in rows:assert hashlib.sha256(z.read('140-sparse-blocks/'+row['path'])).hexdigest()==row['sha256']
result={'passed':True,'path':archive.relative_to(R).as_posix(),'bytes':archive.stat().st_size,'sha256':sha(archive),'members':len(files)+1,'manifest_members':len(files),'uncompressed_bytes':sum(p.stat().st_size for p in files),'no_upstream_weights_dependencies_credentials':True}
(D/'package.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps(result))
