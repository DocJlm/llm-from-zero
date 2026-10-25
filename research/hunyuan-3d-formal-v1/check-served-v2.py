from pathlib import Path
import hashlib,json,urllib.request,concurrent.futures
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;A=R/'docs/public/labs/154-star-surface'
def check(p):
    rel=p.relative_to(A).as_posix();expected=hashlib.sha256(p.read_bytes()).hexdigest()
    with urllib.request.urlopen('http://127.0.0.1:4214/llm-from-zero/labs/154-star-surface/'+rel,timeout=30) as r:
        data=r.read();status=r.status
    actual=hashlib.sha256(data).hexdigest();assert status==200 and actual==expected,rel
    return dict(path=rel,status=status,bytes=len(data),sha256=actual)
paths=sorted(p for p in A.rglob('*') if p.is_file() and p.suffix!='.zip')
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(check,paths))
assert len(rows)==440
result={'passed':True,'http_assets':len(rows),'zip_separately_browser_download_verified':'download-check.json','rows':rows}
(D/'served-check-v2.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({k:v for k,v in result.items() if k!='rows'}))
