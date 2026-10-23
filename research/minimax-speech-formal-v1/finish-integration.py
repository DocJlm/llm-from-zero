from pathlib import Path
import ast,re,json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;tree=ast.parse((D/'integrate.py').read_text(encoding='utf8'));notes=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='notes' for t in n.targets));records=[]
for rel,note in notes.items():
 p=R/'docs/zh-cn'/rel;before=(D/'before'/p.relative_to(R)).read_bytes();after=p.read_bytes();s=after.decode()
 if note in s:
  nl='\r\n' if b'\r\n' in before else '\n';addition=(nl+note+nl).encode();assert after.count(addition)==1 and after.replace(addition,b'',1)==before
 else:
  assert after==before;match=re.search(r'\r?\n<ContentDirectory' if rel.endswith('/index.md') else r'\r?\n## 8\.',s);assert match;nl='\r\n' if match.group().startswith('\r') else '\n';addition=(nl+note+nl).encode();after=(s[:match.start()]+addition.decode()+s[match.start():]).encode();assert after.replace(addition,b'',1)==before;p.write_bytes(after)
 records.append({'path':p.relative_to(R).as_posix(),'addition':addition.decode(),'original_bytes_preserved':True,'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':hashlib.sha256(after).hexdigest()})
(D/'backlink-insertions.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print({'links':len(records),'all_original_bytes_preserved':True})
