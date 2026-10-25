from pathlib import Path
import hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/hunyuan-world-history-v1/papers'
url='https://3d-models.hunyuan.tencent.com/world/world1_5/HYWorld_1.5_Tech_Report.pdf'
opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}))
with opener.open(url,timeout=90) as response:raw=response.read(96*1024*1024+1)
assert len(raw)<=96*1024*1024 and raw.startswith(b'%PDF')
p=C/'world15-tech.pdf';assert not p.exists();p.write_bytes(raw)
row={'path':p.relative_to(R).as_posix(),'url':url,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
 'git_blob':None,'reading':'downloaded_not_read','transport_note':'web tool failed on content-length limit, not access denial; official public PDF fetched with96MiB guard',
 'same_bytes_as_play_v1':raw==(C/'play-v1.pdf').read_bytes()}
with (D/'acquisition-report-v1.json').open('x',encoding='utf8') as f:json.dump(row,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'bytes':len(raw),'same_bytes_as_play_v1':row['same_bytes_as_play_v1'],'reading_credit':0}))
