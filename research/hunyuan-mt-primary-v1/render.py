from pathlib import Path
import concurrent.futures,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/hunyuan-mt-primary-v1'
def render(p):
    out=C/'rendered'/p.stem;out.mkdir(parents=True,exist_ok=False)
    subprocess.run(['pdftoppm','-scale-to','1800','-png',str(p),str(out/'page')],check=True,capture_output=True)
    rows=[{'path':q.relative_to(R).as_posix(),'sha256':hashlib.sha256(q.read_bytes()).hexdigest(),'bytes':q.stat().st_size} for q in sorted(out.glob('*.png'))]
    print(json.dumps({'version':p.stem,'pages_rendered':len(rows),'visual_reading_credit':0}),flush=True)
    return {'version':p.stem,'images':rows,'visual_reading_credit_at_render':0}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(render,sorted((C/'papers').glob('*.pdf'))))
(D/'rendering.json').write_text(json.dumps({'papers':rows,'scope':'Rendering only, visual inspection recorded separately'},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
