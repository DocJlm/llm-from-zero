from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-vision-ocr-primary-v1';raw=C/'papers/ocr15-v3.layout-utf8.txt';b=raw.read_bytes();s=b.decode('utf8',errors='surrogatepass');bad=[i for i,ch in enumerate(s) if 0xd800<=ord(ch)<=0xdfff];assert len(bad)==2 and bad[1]==bad[0]+1 and ord(s[bad[0]])==0xd850 and ord(s[bad[1]])==0xdfa9
fixed=s.encode('utf-16-le',errors='surrogatepass').decode('utf-16-le');assert '\U000243a9' in fixed and not any(0xd800<=ord(ch)<=0xdfff for ch in fixed)
out=C/'papers/ocr15-v3.layout-unicode-v4.txt';assert not out.exists();out.write_text(fixed,encoding='utf8',newline='\n');pages=fixed.split('\f');pages=pages[:-1] if not pages[-1].strip() else pages;folder=C/'papers/ocr15-v3-pages';folder.mkdir(exist_ok=False)
for i,t in enumerate(pages,1):(folder/f'{i:03d}.txt').write_text(t,encoding='utf8',newline='\n')
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
records=[]
for name,expected in [('ocr10-v2',36),('ocr15-v3',41)]:
 ps=sorted((C/'papers'/(name+'-pages')).glob('*.txt'));assert len(ps)==expected
 for p in ps:p.read_text(encoding='utf8')
 records.append({'paper':name,'pdf':rec(C/'papers'/(name+'.pdf')),'pages':expected,'page_texts':[{'page':int(p.stem),**rec(p)} for p in ps],'reading':'extracted_not_read'})
result={'passed':True,'papers':records,'repair':{'raw_preserved':rec(raw),'derived':rec(out),'surrogate_pair':['D850','DFA9'],'unicode_scalar':'U+243A9','paper_page':s[:bad[0]].count('\f')+1,'scope':'Combine valid UTF16 surrogate pair emitted as separate UTF8 surrogate encodings; no guessed word substitutions'},'older_failures_retained':['supplements-v1.log','extraction-v2.log','extraction-v3.log'],'dependency_installs':0}
with (D/'paper-extraction-v4.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'pages':[36,41],'repaired_page':result['repair']['paper_page'],'new_paper_reading_credit':0})
