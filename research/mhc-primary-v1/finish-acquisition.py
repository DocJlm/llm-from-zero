from pathlib import Path
import concurrent.futures,hashlib,json,subprocess,urllib.request
R=Path(__file__).resolve().parents[2];C=R/'.references/mhc-primary-v1';D=Path(__file__).resolve().parent
raw=(C/'layout-utf8.txt').read_bytes()
s=raw.decode('utf-8','surrogatepass')
surrogates=[{'character_index':i,'codepoint':hex(ord(c))} for i,c in enumerate(s) if 0xd800<=ord(c)<=0xdfff]
# Join valid pairs; explicitly mark lone code units for visual review, never guess a formula symbol.
parts=[];unresolved=[];i=0
while i<len(s):
 code=ord(s[i])
 if 0xd800<=code<=0xdbff and i+1<len(s) and 0xdc00<=ord(s[i+1])<=0xdfff:
  parts.append(chr(0x10000+(code-0xd800)*1024+ord(s[i+1])-0xdc00));i+=2;continue
 if 0xd800<=code<=0xdfff:
  unresolved.append({'character_index':i,'codepoint':hex(code),'context_ascii':ascii(s[max(0,i-25):i+26])})
  parts.append('[UNMAPPED_'+hex(code)+']')
 else:parts.append(s[i])
 i+=1
fixed=''.join(parts)
normalized=C/'layout-normalized-utf8.txt';assert not normalized.exists();normalized.write_bytes(fixed.encode('utf-8'))
pages=fixed.split('\f');pages=pages[:-1] if not pages[-1].strip() else pages
for i,t in enumerate(pages,1):(C/f'page-{i:02d}.txt').write_bytes(t.encode())
def head(pair):
 name,url=pair
 with urllib.request.urlopen(urllib.request.Request(url,method='HEAD'),timeout=45) as r:status=r.status;final=r.url
 p=C/name;return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'status_verification':'HEAD after original successful body retrieval; original bytes preserved','bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'state_when_acquired':'not_read'}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
 rows=list(pool.map(head,[('abstract.html','https://arxiv.org/abs/2512.24880v2'),('paper.pdf','https://arxiv.org/pdf/2512.24880v2'),('paper.html','https://arxiv.org/html/2512.24880v2')]))
report={'original_extraction_exit_code':0,'original_utf8_strict_decode_failed':True,'raw_bytes':len(raw),'raw_sha256':hashlib.sha256(raw).hexdigest(),'surrogate_code_units':len(surrogates),'surrogates':surrogates,'normalized_sha256':hashlib.sha256(normalized.read_bytes()).hexdigest(),'normalization':'combine valid surrogate pairs; mark unmatched code units for PDF visual reading; no guessed symbols','unresolved_code_units':unresolved,'replacement_characters_added':0}
(D/'extraction-normalization.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
manifest={'date':'2026-10-22','parent_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),'paper_version':'2512.24880v2','sources':rows,'pages':len(pages),'extraction_report':'mhc-primary-v1/extraction-normalization.json','read_status':'not_read','upstream_execution':False}
(R/'research/manifests/mhc-primary-v1.json').write_bytes((json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'pages':len(pages),'surrogate_code_units':len(surrogates),'unresolved':unresolved,'sources':rows}))
