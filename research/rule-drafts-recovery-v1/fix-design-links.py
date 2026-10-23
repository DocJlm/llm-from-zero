from pathlib import Path
import re,os,json
D=Path(__file__).resolve().parent;R=D.parents[1];L=R/'labs/148-rule-drafts';p=D/'experiment-design.md';s=p.read_text(encoding='utf8');before=D/'experiment-design-links-v1.md';assert not before.exists();before.write_bytes(p.read_bytes());changes=[]
def link(m):
 href=m[1]
 if re.match(r'https?://',href):return m[0]
 path,sep,anchor=href.partition('#');target=(L/path).resolve();assert target.exists(),href;new=Path(os.path.relpath(target,D)).as_posix()+(sep+anchor if sep else '');changes.append({'before':href,'after':new});return ']('+new+')'
s=re.sub(r'\]\(([^)]+)\)',link,s);p.write_text(s,encoding='utf8',newline='\n');(D/'design-link-repair.json').write_text(json.dumps({'cause':'Lab design copied to research candidate without rebasing relative links','changes':changes},ensure_ascii=False,indent=2)+'\n',encoding='utf8');print({'repaired_links':len(changes)})
