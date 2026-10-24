from pathlib import Path
import hashlib,json,sys
R=Path(__file__).resolve().parents[2];C=R/'.references/hunyuan-audio-primary-v1/papers'
paper=sys.argv[1];notes=json.loads(Path(sys.argv[2]).read_text(encoding='utf8'));out=R/'research/reading'/f'hunyuan-{paper}-pages.jsonl'
prior=[json.loads(x) for x in out.read_text(encoding='utf8').splitlines()] if out.exists() else []
seen={r['page'] for r in prior};rows=[]
for key,note in notes.items():
 n=int(key);assert n not in seen and len(note)>30
 p=C/f'{paper}-pages'/f'{n:03d}.txt';raw=p.read_bytes()
 rows.append({'paper':paper,'page':n,'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(raw).hexdigest(),'status':'page_text_read','observation':note,'original_page_visual_check':'separate visual ledger','cited_works_not_inherited_as_read':True})
with out.open('a',encoding='utf8',newline='\n') as f:
 for row in rows:f.write(json.dumps(row,ensure_ascii=False)+'\n')
print({'paper':paper,'new_pages':[r['page'] for r in rows],'total_text_pages':len(prior)+len(rows)})
