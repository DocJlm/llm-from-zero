from pathlib import Path
import subprocess,shutil,json,re,hashlib,difflib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-turbos-primary-v1'
pdf=C/'TurboS/report-arxiv-v2.pdf';out=pdf.with_suffix('');out.mkdir(exist_ok=False);meta=subprocess.check_output([shutil.which('pdfinfo'),str(pdf)]).decode('utf8',errors='replace');(out/'pdfinfo.txt').write_text(meta,encoding='utf8');n=int(re.search(r'^Pages:\s+(\d+)',meta,re.M)[1]);pages=[]
for p in range(1,n+1):
 target=out/f'page-{p:02}.txt';subprocess.run([shutil.which('pdftotext'),'-layout','-enc','UTF-8','-f',str(p),'-l',str(p),str(pdf),str(target)],check=True);pages.append({'page':p,'path':target.relative_to(R).as_posix(),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
def words(rows):return re.findall(r'\S+','\n'.join((R/x['path']).read_text(encoding='utf8') for x in rows).replace('\u00ad',''))
base=json.loads((D/'extraction.json').read_bytes())[0];a=words(base['page_texts']);b=words(pages);m=difflib.SequenceMatcher(None,a,b,autojunk=False);diffs=[{'op':op,'base_word_range':[i,j],'other_word_range':[k,l],'base':' '.join(a[i:j]),'other':' '.join(b[k:l])} for op,i,j,k,l in m.get_opcodes() if op!='equal']
(D/'v2-extraction.json').write_text(json.dumps({'path':pdf.relative_to(R).as_posix(),'pages':n,'page_texts':pages,'differences':diffs,'ratio':m.ratio(),'reading':'extracted_not_yet_read'},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'pages':n,'diffs':diffs},ensure_ascii=False))
