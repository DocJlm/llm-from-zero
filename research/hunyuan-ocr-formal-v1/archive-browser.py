from pathlib import Path
import json,hashlib,shutil,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
out=D/'browser-series';out.mkdir(exist_ok=True)
images=[]
for name in ['pw-layout','pw-reading','pw-widgets','pw-search','pw-mobile-navigation','pw-edge-visual','pw-mask-layout','pw-edge-visual-v3']:
    result=read(D/(name+'.json'));assert result['passed'],name
    for s in result['screenshots']:
        p=R/s;dest=out/p.name;assert not dest.exists();shutil.copyfile(p,dest);images.append({'original':rec(p),'retained':rec(dest)})
download=read(D/'pw-links-copy-download.json')['download'];p=R/download['path']
accepted=read(D/'archive-check.json')['archive'];assert rec(p)['sha256']==accepted['sha256'] and p.stat().st_size==accepted['bytes']
with zipfile.ZipFile(p) as z:
    assert len(z.infolist())==4009 and z.testzip() is None
with (D/'browser-archive-check.json').open('x',encoding='utf8') as f:json.dump({'passed':True,'download':rec(p),'matches_original_and_public_copy':True,'members':4009,'all_zip_CRCs_valid':True,'PNG_retained_browser_series':len(images),'images':images,'preliminary_images':4,'superseded_failure_image':'draft-masks-mobile-dark-v1.png','viewed_status':'Recorded separately in visual-review.json by build; generation is not inspection'},f,ensure_ascii=False,indent=2)
print({'passed':True,'PNG_retained_browser_series':len(images),'download_bytes':p.stat().st_size,'members':4009})
