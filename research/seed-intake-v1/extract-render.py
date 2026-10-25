from pathlib import Path
import concurrent.futures,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/seed-intake-v1'
papers=[('2504.13914v3',C/'papers/2504.13914v3.pdf'),('repository-thinking',C/'repos/Seed-Thinking-v1.5/seed-thinking-v1.5.pdf')]
records=[]
for name,p in papers:
 out=C/'extracted'/name;out.mkdir(parents=True,exist_ok=False)
 subprocess.run(['pdftotext','-layout','-enc','UTF-8',str(p),str(out/'all.txt')],check=True)
 pages=(out/'all.txt').read_text('utf8').split('\f')
 if not pages[-1].strip():pages.pop()
 for i,text in enumerate(pages,1):(out/f'page-{i:03d}.txt').write_text(text,encoding='utf8',newline='\n')
 records.append({'name':name,'source':p.relative_to(R).as_posix(),'pdf_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'pages':len(pages),'characters':sum(map(len,pages)),
 'text_files':[{'path':q.relative_to(R).as_posix(),'sha256':hashlib.sha256(q.read_bytes()).hexdigest()} for q in sorted(out.glob('page-*.txt'))],'reading_credit_at_extraction':0})
render=C/'rendered/2504.13914v3';render.mkdir(parents=True,exist_ok=False)
subprocess.run(['pdftoppm','-scale-to','1800','-png',str(papers[0][1]),str(render/'page')],check=True,capture_output=True)
images=[{'path':q.relative_to(R).as_posix(),'bytes':q.stat().st_size,'sha256':hashlib.sha256(q.read_bytes()).hexdigest()} for q in sorted(render.glob('*.png'))]
result={'papers':records,'rendered_images':images,'pdf_bytes_identical':papers[0][1].read_bytes()==papers[1][1].read_bytes(),'derived_text_identical':(C/'extracted/2504.13914v3/all.txt').read_bytes()==(C/'extracted/repository-thinking/all.txt').read_bytes(),'full_or_visual_reading_credit':0}
(D/'extraction.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps({'papers':[{k:x[k] for k in ['name','pages','characters','pdf_sha256']} for x in records],'rendered':len(images),'pdf_bytes_identical':result['pdf_bytes_identical'],'derived_text_identical':result['derived_text_identical']}))
