from pathlib import Path
import hashlib,json,urllib.request
from PIL import Image

R=Path(__file__).resolve().parents[2]
D=Path(__file__).resolve().parent
C=R/'.references/minimax-m3-primary-v1'
p=C/'m3/release-image-05.gif'
url='https://filecdn.minimax.chat/public/m3-posttrain-bench.gif'
if not p.exists():
    req=urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading/1.0'})
    with urllib.request.urlopen(req,timeout=45) as r:
        data=r.read(32*1024*1024+1)
        row={'url':url,'status':r.status,'content_length':r.headers.get('Content-Length'),'limit_bytes':32*1024*1024,'received_bytes':len(data),'prior_attempt':'8MiB bounded acquisition failed, no partial file'}
    if len(data)<=32*1024*1024:
        p.write_bytes(data)
        row.update(path=p.relative_to(R).as_posix(),sha256=hashlib.sha256(data).hexdigest(),state='acquired_not_viewed')
    else: row['state']='over_limit_not_saved'
    (D/'gif05-bounded-retry.json').write_text(json.dumps(row,indent=2)+'\n',encoding='utf8')
rows=[]
for p in sorted(C.rglob('*')):
    if p.suffix.lower() not in {'.png','.jpg','.jpeg','.webp','.gif'} or 'paper/v2' in p.as_posix(): continue
    with Image.open(p) as im:
        frames=getattr(im,'n_frames',1)
        durations=[]
        for i in range(frames):
            im.seek(i);durations.append(im.info.get('duration',0))
        row={'path':p.relative_to(R).as_posix(),'size':im.size,'frames':frames,'duration_ms':sum(durations),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'state':'metadata_only_not_viewed'}
        if frames>1:
            picks=sorted({0,frames//4,frames//2,3*frames//4,frames-1})
            row['selected_frames']=picks;row['selected_frame_paths']=[]
            for i in picks:
                im.seek(i)
                dst=C/'media-frames'/f'{p.stem}-{i:04d}.png';dst.parent.mkdir(exist_ok=True)
                im.convert('RGB').save(dst)
                row['selected_frame_paths'].append(dst.relative_to(R).as_posix())
        rows.append(row)
(D/'media-metadata.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(rows,ensure_ascii=False))
