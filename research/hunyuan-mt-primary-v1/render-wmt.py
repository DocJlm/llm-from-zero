from pathlib import Path
import concurrent.futures,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/hunyuan-mt-primary-v1'
jobs=[(v,n) for v,ns in [('2025.wmt-1.22',[12,14,18,19,20]),('2025.wmt-1.36',[2,4,5])] for n in ns]
def run(job):
    v,n=job;out=C/'rendered'/v;out.mkdir(parents=True,exist_ok=True);p=out/f'page-{n:02d}.png'
    assert not p.exists()
    subprocess.run(['pdftoppm','-f',str(n),'-l',str(n),'-singlefile','-scale-to','2100','-png',str(C/'papers'/f'{v}.pdf'),str(p.with_suffix(''))],check=True,capture_output=True)
    return {'version':v,'page':n,'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'visual_credit_at_render':0}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(run,jobs))
(D/'wmt-rendering.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'rendered':len(rows),'visual_credit_at_render':0}))
