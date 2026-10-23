from pathlib import Path
import hashlib,json,subprocess,shutil,re,difflib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-turbos-primary-v1';extract=shutil.which('pdftotext');info=shutil.which('pdfinfo');assert extract and info
rows=[]
for relative in ['TurboS/report-github.pdf','TurboS3/report-github.pdf','TurboS/report-figures.pdf','TurboS/report-arxiv-v3.pdf','TurboS/report-arxiv-v1.pdf']:
 p=C/relative;target=p.with_suffix('');target.mkdir(exist_ok=False);meta=subprocess.check_output([info,str(p)]).decode('utf8',errors='replace');(target/'pdfinfo.txt').write_text(meta,encoding='utf8');pages=int(re.search(r'^Pages:\s+(\d+)',meta,re.M)[1]);page_rows=[]
 for page in range(1,pages+1):
  out=target/f'page-{page:02}.txt';subprocess.run([extract,'-layout','-enc','UTF-8','-f',str(page),'-l',str(page),str(p),str(out)],check=True);text=out.read_text(encoding='utf8');page_rows.append({'page':page,'path':out.relative_to(R).as_posix(),'characters':len(text),'sha256':hashlib.sha256(out.read_bytes()).hexdigest()})
 rows.append({'path':p.relative_to(R).as_posix(),'pages':pages,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'page_texts':page_rows,'reading':'extracted_not_read'});print(relative,pages,sum(x['characters'] for x in page_rows),flush=True)
with (D/'extraction.json').open('x',encoding='utf8') as f:json.dump(rows,f,ensure_ascii=False,indent=2);f.write('\n')
# Alignment is only a map for later reading, never reading credit.
base=rows[0];maps=[]
def words(record):return re.findall(r'\S+','\n'.join((R/x['path']).read_text(encoding='utf8') for x in record['page_texts']).replace('\u00ad',''))
for other in rows[1:]:
 a=words(base);b=words(other);m=difflib.SequenceMatcher(None,a,b,autojunk=False);diffs=[{'op':op,'base_word_range':[i,j],'other_word_range':[k,l],'base':' '.join(a[i:j]),'other':' '.join(b[k:l])} for op,i,j,k,l in m.get_opcodes() if op!='equal'];maps.append({'base':base['path'],'other':other['path'],'byte_equal':base['sha256']==other['sha256'],'base_words':len(a),'other_words':len(b),'ratio':m.ratio(),'differences':diffs,'reading':'not_read'})
with (D/'version-alignment.json').open('x',encoding='utf8') as f:json.dump(maps,f,ensure_ascii=False,indent=2);f.write('\n')
print({'alignments':[(x['other'],len(x['differences']),x['ratio']) for x in maps]})
