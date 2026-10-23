from pathlib import Path
import shutil,subprocess,json,hashlib,concurrent.futures,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-dense-a13b-intake-v1/Hunyuan-A13B'
extract=shutil.which('pdftotext');render=shutil.which('pdftoppm');info=shutil.which('pdfinfo');assert all([extract,render,info]);reports=[];renderjobs=[]
for variant,filename in [('github','report-github.pdf'),('arxiv','report-arxiv-v1.pdf')]:
 pdf=C/filename;assert pdf.read_bytes().startswith(b'%PDF');out=C/variant;out.mkdir(exist_ok=False)
 result=subprocess.run([info,str(pdf)],capture_output=True);(out/'pdfinfo.txt').write_bytes(result.stdout);(out/'pdfinfo.stderr').write_bytes(result.stderr);assert result.returncode==0;count=int(re.search(rb'Pages:\s*(\d+)',result.stdout)[1])
 result=subprocess.run([extract,'-layout','-enc','UTF-8',str(pdf),str(out/'layout-raw.txt')],capture_output=True);(out/'extract.stderr').write_bytes(result.stderr);assert result.returncode==0
 raw=(out/'layout-raw.txt').read_bytes();s=raw.decode('utf8','surrogatepass');normalized=[];unmapped=[];paired=0;i=0
 while i<len(s):
  c=ord(s[i])
  if 0xd800<=c<=0xdbff and i+1<len(s) and 0xdc00<=ord(s[i+1])<=0xdfff:normalized.append(chr(0x10000+(c-0xd800)*1024+ord(s[i+1])-0xdc00));i+=2;paired+=1;continue
  if 0xd800<=c<=0xdfff:unmapped.append({'index':i,'codepoint':hex(c)});normalized.append('[UNMAPPED_'+hex(c)+']')
  else:normalized.append(s[i])
  i+=1
 text=''.join(normalized);(out/'layout-normalized.txt').write_text(text,encoding='utf8',newline='\n');pages=text.split('\f')
 if not pages[-1].strip():pages.pop()
 assert len(pages)==count
 for n,body in enumerate(pages,1):(out/f'page-{n:02d}.txt').write_text(body,encoding='utf8',newline='\n');renderjobs.append((variant,n,pdf,out))
 reports.append({'variant':variant,'pages':count,'pdf_sha256':hashlib.sha256(pdf.read_bytes()).hexdigest(),'normalized_text_sha256':hashlib.sha256(text.encode()).hexdigest(),'joined_surrogate_pairs':paired,'unmapped_surrogates':unmapped,'replacement_chars':text.count('\ufffd'),'state':'extracted_not_read'})
 print(json.dumps(reports[-1]),flush=True)
def image(job):
 variant,n,pdf,out=job;target=out/f'view-{n:02d}';p=subprocess.run([render,'-f',str(n),'-singlefile','-r','128','-png',str(pdf),str(target)],capture_output=True);target.with_suffix('.stderr').write_bytes(p.stderr);assert p.returncode==0;path=target.with_suffix('.png');return {'variant':variant,'page':n,'path':path.relative_to(R).as_posix(),'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'state':'rendered_not_viewed'}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:images=list(pool.map(image,renderjobs))
for name,value in [('extraction.json',reports),('render-v1.json',images)]:
 with (D/name).open('x',encoding='utf8') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')
print({'rendered':len(images),'new_reading_credit':0})
