from pathlib import Path
import difflib,json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-image-primary-v1';rows=[];chunks=[]
for model,reference in [('HunyuanImage-2.1','image21/README.md'),('HunyuanImage-3.0','image30/README.md'),('HunyuanImage-3.0-Instruct','image30/README.md'),('HunyuanImage-3.0-Instruct-Distil','image30/README.md')]:
    target=C/'hf'/model/'README.md';source=C/reference;a=source.read_text(encoding='utf8').splitlines();b=target.read_text(encoding='utf8').splitlines()
    mapping=[];novel=[]
    for tag,i,j,k,l in difflib.SequenceMatcher(a=a,b=b,autojunk=False).get_opcodes():
        if k==l:continue
        if tag=='equal':mapping.append({'source_lines':[i+1,j],'target_lines':[k+1,l],'length':j-i})
        else:novel.append({'target_lines':[k+1,l],'text':'\n'.join(b[k:l])})
    assert sum(x['length'] for x in mapping)+sum(x['target_lines'][1]-x['target_lines'][0]+1 for x in novel)==len(b)
    rows.append({'model':model,'source':source.relative_to(R).as_posix(),'target':target.relative_to(R).as_posix(),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'target_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'target_lines':len(b),'identical_line_blocks':mapping,'unmatched_ranges':[x['target_lines'] for x in novel],'unmatched_lines':sum(x['target_lines'][1]-x['target_lines'][0]+1 for x in novel),'status':'mapped_to_read_source; unmatched_lines_not_yet_read'})
    chunks.append('\nMODEL '+model+'\n'+'\n'.join('LINES '+str(x['target_lines'])+'\n'+x['text'] for x in novel))
with (D/'card-duplicate-map.json').open('x',encoding='utf8') as f:json.dump(rows,f,ensure_ascii=False,indent=2);f.write('\n')
p=C/'hf/card-unmatched-text.txt';assert not p.exists();p.write_text('\n'.join(chunks),encoding='utf8',newline='\n')
print([{'model':r['model'],'total':r['target_lines'],'unmatched':r['unmatched_lines']} for r in rows])
