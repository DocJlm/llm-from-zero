from pathlib import Path
import subprocess,shutil,json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-vision-ocr-primary-v1';extractor=Path(shutil.which('pdftotext'));assert extractor.is_file();rows=[]
for name in ['ocr10-v2','ocr15-v3']:
 p=C/'papers'/(name+'.pdf');out=C/'papers'/(name+'.layout-utf8.txt');assert p.is_file() and not out.exists();subprocess.run([str(extractor),'-enc','UTF-8','-layout',str(p),str(out)],check=True)
 pages=out.read_text(encoding='utf8').split('\f');pages=pages[:-1] if not pages[-1].strip() else pages;folder=C/'papers'/(name+'-pages');folder.mkdir(exist_ok=False)
 for i,s in enumerate(pages,1):(folder/f'{i:03d}.txt').write_text(s,encoding='utf8',newline='\n')
 rows.append({'paper':name,'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'extractor':str(extractor),'text_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'pages':len(pages),'text_chars':sum(map(len,pages)),'replacement_characters':sum(s.count('\ufffd') for s in pages),'reading':'extracted_not_yet_read'});print(rows[-1])
with (D/'paper-extraction-v3.json').open('x',encoding='utf8') as f:json.dump({'passed':True,'papers':rows,'previous_failure':'Default Git pdftotext produced a nonUTF8 text file; original bytes and failed log retained. The bundled native directory has pdftoppm only, so v2 adjacent-extractor discovery failed before writing. V3 uses the existing Git pdftotext with explicit UTF8; downloaded PDFs not fetched again.'},f,ensure_ascii=False,indent=2);f.write('\n')
