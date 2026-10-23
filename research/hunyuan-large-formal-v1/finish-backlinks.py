from pathlib import Path
import ast,json,re,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
tree=ast.parse((D/'integrate.py').read_text(encoding='utf8'));node=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='notes' for t in n.targets));notes=ast.literal_eval(node.value);rows=[]
for name,note in notes.items():
 p=R/'docs/zh-cn'/name;original=(D/'before'/p.relative_to(R)).read_bytes();s=original.decode();match=re.search(r'\r?\n<ContentDirectory' if name.endswith('/index.md') else r'\r?\n## 练习',s);assert match,name;nl='\r\n' if match.group().startswith('\r') else '\n';addition=nl+note+nl;new=(s[:match.start()]+addition+s[match.start():]).encode()
 if name.endswith('/index.md'):assert p.read_bytes()==new,'Existing insertion mismatch'
 else:assert p.read_bytes()==original;p.write_bytes(new)
 assert new.decode().replace(addition,'',1).encode()==original;rows.append({'path':p.relative_to(R).as_posix(),'addition':addition,'old_sha256':hashlib.sha256(original).hexdigest()})
(D/'backlink-insertions.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8');(D/'integration-recovery.json').write_text(json.dumps({'original_exit_code':1,'reason':'Existing course chapters use unnumbered exercise headings; numbered section8 anchor was absent','pages_and_assets_created_before_failure':True,'navigation_insertions_preserved_exactly':3,'remaining_course_insertions':3,'old_bytes_recoverable_by_removing_one_insertion':True,'original_script_and_log_retained':True},indent=2)+'\n',encoding='utf8');print({'passed':True,'backlink_pages':6})
