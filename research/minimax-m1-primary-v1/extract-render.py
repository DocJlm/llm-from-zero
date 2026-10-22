import os as _book_tool_os
from pathlib import Path
import concurrent.futures,hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m1-primary-v1'
bin_dir=Path((_book_tool_os.environ.get('LLM_BOOK_POPPLER_BIN') or _book_tool_os.path.expanduser('~').replace('\\', '/') + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin'));extract=Path(r'C:/Program Files/Git/mingw64/bin/pdftotext.exe')
assert extract.exists()
args=[str(extract),'-layout','-enc','UTF-8',str(C/'paper.pdf'),str(C/'layout-raw.txt')]
p=subprocess.run(args,capture_output=True);(C/'extract.stdout').write_bytes(p.stdout);(C/'extract.stderr').write_bytes(p.stderr);assert p.returncode==0
raw=(C/'layout-raw.txt').read_bytes();s=raw.decode('utf-8','surrogatepass');parts=[];unresolved=[];pairs=0;i=0
while i<len(s):
 code=ord(s[i])
 if 0xd800<=code<=0xdbff and i+1<len(s) and 0xdc00<=ord(s[i+1])<=0xdfff:
  parts.append(chr(0x10000+(code-0xd800)*1024+ord(s[i+1])-0xdc00));pairs+=1;i+=2;continue
 if 0xd800<=code<=0xdfff:
  unresolved.append({'character_index':i,'codepoint':hex(code),'context_ascii':ascii(s[max(0,i-20):i+21])});parts.append('[UNMAPPED_'+hex(code)+']')
 else:parts.append(s[i])
 i+=1
text=''.join(parts);(C/'layout-normalized.txt').write_bytes(text.encode());pages=text.split('\f')
if not pages[-1].strip():pages.pop()
for i,t in enumerate(pages,1):(C/f'page-{i:02d}.txt').write_bytes(t.encode())
report={'pages':len(pages),'extractor':str(extract),'exit_code':p.returncode,'raw_sha256':hashlib.sha256(raw).hexdigest(),'normalized_sha256':hashlib.sha256(text.encode()).hexdigest(),'joined_surrogate_pairs':pairs,'unresolved_surrogates':unresolved,'replacement_chars':text.count('\ufffd'),'read_status':'extracted_not_read'}
(D/'extraction.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode());print(json.dumps(report),flush=True)
def render(n):
 out=C/f'view-{n:02d}';args=[str(bin_dir/'pdftoppm.exe'),'-f',str(n),'-singlefile','-r','128','-png',str(C/'paper.pdf'),str(out)]
 p=subprocess.run(args,capture_output=True);out.with_suffix('.stderr').write_bytes(p.stderr);assert p.returncode==0,(n,p.stderr)
 png=out.with_suffix('.png');return {'page':n,'path':png.relative_to(R).as_posix(),'bytes':png.stat().st_size,'sha256':hashlib.sha256(png.read_bytes()).hexdigest(),'exit_code':p.returncode,'state':'rendered_not_viewed'}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 rows=[]
 for row in pool.map(render,range(1,len(pages)+1)):
  rows.append(row)
  if len(rows)%12==0:print(json.dumps({'rendered':len(rows),'total':len(pages)}),flush=True)
(D/'render-v1.json').write_bytes((json.dumps(rows,ensure_ascii=False,indent=2)+'\n').encode());print(json.dumps({'render_complete':len(rows)}),flush=True)
