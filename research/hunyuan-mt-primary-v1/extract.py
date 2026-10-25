from pathlib import Path
import hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/hunyuan-mt-primary-v1'
records=[]
for p in sorted((C/'papers').glob('*.pdf')):
    out=C/'extracted'/p.stem;out.mkdir(parents=True,exist_ok=False)
    subprocess.run(['pdftotext','-layout','-enc','UTF-8',str(p),str(out/'all.txt')],check=True)
    pages=(out/'all.txt').read_text('utf8').split('\f')
    if not pages[-1].strip():pages.pop()
    for i,text in enumerate(pages,1):(out/f'page-{i:03d}.txt').write_text(text,'utf8')
    records.append({'version':p.stem,'pages':len(pages),'characters':sum(map(len,pages)),'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
                    'text_files':[{'path':(out/f'page-{i:03d}.txt').relative_to(R).as_posix(),'sha256':hashlib.sha256((out/f'page-{i:03d}.txt').read_bytes()).hexdigest()} for i in range(1,len(pages)+1)],
                    'reading_credit_at_extraction':0})
(D/'extraction.json').write_text(json.dumps({'papers':records,'full_reading_credit':0},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps([{k:r[k] for k in ['version','pages','characters']} for r in records]))
