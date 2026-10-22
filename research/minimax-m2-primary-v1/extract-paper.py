import os as _book_tool_os
from pathlib import Path
import concurrent.futures,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m2-primary-v1'
extract=Path('C:/Program Files/Git/mingw64/bin/pdftotext.exe');render=Path((_book_tool_os.environ.get('LLM_BOOK_PDFTOPPM') or _book_tool_os.path.expanduser('~').replace('\\', '/') + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin/pdftoppm.exe'))
records=[]
for version in ['v1','v2']:
 out=C/('series-'+version);out.mkdir();p=subprocess.run([str(extract),'-layout','-enc','UTF-8',str(C/('series-'+version+'.pdf')),str(out/'layout-raw.txt')],capture_output=True);(out/'extract.stderr').write_bytes(p.stderr);assert p.returncode==0
 raw=(out/'layout-raw.txt').read_bytes();s=raw.decode('utf8','surrogatepass');parts=[];bad=[];pairs=0;i=0
 while i<len(s):
  code=ord(s[i])
  if 0xd800<=code<=0xdbff and i+1<len(s) and 0xdc00<=ord(s[i+1])<=0xdfff:parts.append(chr(0x10000+(code-0xd800)*1024+ord(s[i+1])-0xdc00));pairs+=1;i+=2;continue
  if 0xd800<=code<=0xdfff:bad.append({'index':i,'codepoint':hex(code)});parts.append('[UNMAPPED_'+hex(code)+']')
  else:parts.append(s[i])
  i+=1
 text=''.join(parts);(out/'layout-normalized.txt').write_bytes(text.encode());pages=text.split('\f')
 if not pages[-1].strip():pages.pop()
 for i,t in enumerate(pages,1):(out/f'page-{i:02d}.txt').write_bytes(t.encode())
 records.append({'version':version,'pages':len(pages),'extractor':str(extract),'exit_code':p.returncode,'raw_sha256':hashlib.sha256(raw).hexdigest(),'normalized_sha256':hashlib.sha256(text.encode()).hexdigest(),'joined_surrogate_pairs':pairs,'unresolved_surrogates':bad,'replacement_chars':text.count('\ufffd'),'state':'extracted_not_read'})
(D/'extraction.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(records),flush=True)
def draw(n):
 out=C/'series-v2'/f'view-{n:02d}';p=subprocess.run([str(render),'-f',str(n),'-singlefile','-r','125','-png',str(C/'series-v2.pdf'),str(out)],capture_output=True);out.with_suffix('.stderr').write_bytes(p.stderr);assert p.returncode==0
 png=out.with_suffix('.png');return {'page':n,'path':png.relative_to(R).as_posix(),'bytes':png.stat().st_size,'sha256':hashlib.sha256(png.read_bytes()).hexdigest(),'state':'rendered_not_viewed'}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(draw,range(1,records[1]['pages']+1)))
(D/'render-v2.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'rendered':len(rows)}),flush=True)
