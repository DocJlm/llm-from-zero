from pathlib import Path
import ast,json,re,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
tree=ast.parse((D/'integrate.py').read_text(encoding='utf8'));node=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='notes' for t in n.targets));notes=ast.literal_eval(node.value);rows=[]
for name,note in notes.items():
 p=R/'docs/zh-cn'/name;original=(D/'before'/p.relative_to(R)).read_bytes();s=original.decode()
 anchor=r'\r?\n<ContentDirectory' if name.endswith('/index.md') else r'\r?\n## 练习' if name.startswith('course/') else r'\r?\n## 8\.'
 m=re.search(anchor,s);assert m,name;nl='\r\n' if m.group().startswith('\r') else '\n';add=nl+note+nl;new=(s[:m.start()]+add+s[m.start():]).encode()
 if name.startswith('course/'):assert p.read_bytes()==original;p.write_bytes(new)
 else:assert p.read_bytes()==new,'Existing insertion mismatch'
 assert new.decode().replace(add,'',1).encode()==original;rows.append({'path':p.relative_to(R).as_posix(),'addition':add,'old_sha256':hashlib.sha256(original).hexdigest()})
(D/'backlink-insertions.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
(D/'backlink-recovery.json').write_text(json.dumps({'error':'Two course pages use unnumbered exercise headings','four_existing_insertions_preserved':True,'remaining_insertions':2,'old_bytes_exact_after_removing_one_insertion':True,'original_script_and_failure_log_retained':True},indent=2)+'\n',encoding='utf8');print({'passed':True,'backlinks':6})
