from pathlib import Path
import datetime,hashlib,json,subprocess,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/hunyuan-world-revisions-v1'
url='https://arxiv.org/abs/2602.09022v1';p=C/'worldcompass-v1-abstract.html';assert not p.exists()
opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}))
with opener.open(url,timeout=60) as response:raw=response.read(2*1024*1024+1);status=response.status
assert status==200 and len(raw)<=2*1024*1024 and b'WorldCompass' in raw and b'2602.09022' in raw
p.write_bytes(raw)
meta=C/'world15-tech.pdfinfo.txt';assert not meta.exists()
result=subprocess.run(['pdfinfo','-isodates',str(R/'.references/hunyuan-world-history-v1/papers/world15-tech.pdf')],capture_output=True,check=True)
meta.write_bytes(result.stdout)
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
record={'checked_on':'2026-10-25','fetched_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'source':{**lock(p),'url':url,'status':status},'reading':'title, abstract, submission history only',
        'paper':'WorldCompass: Reinforcement Learning for Long-Horizon World Models','arxiv':'2602.09022v1',
        'submitted':'2026-02-09','full_paper_read':False,'full_paper_downloaded':False,
        'code_release_notice':'2026-03-08; pinned HY-WorldPlay README lines1-78 read in previous batch',
        'report_metadata':lock(meta),'pdf_creation_metadata':'2025-12-14T15:04:41Z',
        'identity_rule':'PDF creation metadata and reference year do not prove first public release or historical content; retain dated arXiv submission and separate code news.'}
with (D/'identity-check.json').open('x',encoding='utf8') as f:json.dump(record,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'new_HTML_source':1,'new_PDF_downloads':0,'full_reading_credit':0}))
