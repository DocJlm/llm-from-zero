from pathlib import Path
import re,difflib,json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-dense-a13b-intake-v1/Hunyuan-A13B';rows=[];diff=[]
def words(text):
 text=re.sub(r'(?<=[A-Za-z])-\s*\n\s*(?=[a-z])','',text);return text.split()
for n in range(1,15):
 a=(C/f'github/page-{n:02d}.txt').read_text(encoding='utf8');b=(C/f'arxiv/page-{n:02d}.txt').read_text(encoding='utf8');aw=words(a);bw=words(b);matcher=difflib.SequenceMatcher(None,aw,bw,autojunk=False);edits=[]
 for tag,i,j,k,l in matcher.get_opcodes():
  if tag!='equal':edits.append({'tag':tag,'github_words':[i,j],'arxiv_words':[k,l],'github':' '.join(aw[i:j]),'arxiv':' '.join(bw[k:l])})
 rows.append({'page':n,'github_words':len(aw),'arxiv_words':len(bw),'word_sequence_equal':aw==bw,'ratio':matcher.ratio(),'edits':edits})
 diff.append(f'PAGE {n}\n'+json.dumps(edits,ensure_ascii=False,indent=2))
with (D/'report-diff.json').open('x',encoding='utf8') as f:json.dump(rows,f,ensure_ascii=False,indent=2);f.write('\n')
(D/'report-diff.txt').write_text('\n\n'.join(diff),encoding='utf8');print([{'page':r['page'],'ratio':r['ratio'],'edits':len(r['edits'])} for r in rows])
