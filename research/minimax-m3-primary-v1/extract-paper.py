import os as _book_tool_os
from pathlib import Path
import subprocess,hashlib,json,concurrent.futures
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m3-primary-v1/paper';O=C/'v2';assert not O.exists();O.mkdir()
extract='C:/Program Files/Git/mingw64/bin/pdftotext.exe';render=(_book_tool_os.environ.get('LLM_BOOK_PDFTOPPM') or _book_tool_os.path.expanduser('~').replace('\\', '/') + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin/pdftoppm.exe')
p=subprocess.run([extract,'-layout','-enc','UTF-8',str(C/'msa-v2.pdf'),str(O/'layout-raw.txt')],capture_output=True);(O/'extract.stderr').write_bytes(p.stderr);assert p.returncode==0
raw=(O/'layout-raw.txt').read_bytes();s=raw.decode('utf8','surrogatepass');parts=[];bad=[];pairs=0;i=0
while i<len(s):
 code=ord(s[i])
 if 0xd800<=code<=0xdbff and i+1<len(s) and 0xdc00<=ord(s[i+1])<=0xdfff:parts.append(chr(0x10000+(code-0xd800)*1024+ord(s[i+1])-0xdc00));pairs+=1;i+=2;continue
 if 0xd800<=code<=0xdfff:bad.append({'index':i,'codepoint':hex(code)});parts.append('[UNMAPPED_'+hex(code)+']')
 else:parts.append(s[i])
 i+=1
text=''.join(parts);(O/'layout-normalized.txt').write_bytes(text.encode());pages=text.split('\f')
if not pages[-1].strip():pages.pop()
for i,t in enumerate(pages,1):(O/f'page-{i:02d}.txt').write_bytes(t.encode())
record={'pages':len(pages),'extractor':extract,'exit_code':p.returncode,'raw_sha256':hashlib.sha256(raw).hexdigest(),'normalized_sha256':hashlib.sha256(text.encode()).hexdigest(),'joined_surrogates':pairs,'unresolved':bad,'replacement_chars':text.count('\ufffd'),'state':'extracted_not_read'}
(D/'paper-extraction.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(record),flush=True)
def draw(n):
 out=O/f'view-{n:02d}';p=subprocess.run([render,'-f',str(n),'-singlefile','-r','125','-png',str(C/'msa-v2.pdf'),str(out)],capture_output=True);out.with_suffix('.stderr').write_bytes(p.stderr);assert p.returncode==0
 png=out.with_suffix('.png');return {'page':n,'path':png.relative_to(R).as_posix(),'sha256':hashlib.sha256(png.read_bytes()).hexdigest(),'state':'rendered_not_viewed'}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(draw,range(1,len(pages)+1)))
(D/'paper-render.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'rendered':len(rows)}),flush=True)
