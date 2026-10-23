from acquire import *
import difflib
pairs=[]
for n,base in [('Hy3-preview','Hy3-preview'),('Hy3-preview-Base','Hy3-preview'),('Hy3','Hy3'),('Hy3-FP8','Hy3')]:pairs.append((C/base/'README.md',C/'hf'/n/'README.md'))
pairs.extend([(C/'hf/Hy3/chat_template.jinja',C/'hf/Hy3-preview/chat_template.jinja'),(C/'hf/Hy3/chat_template.jinja',C/'hf/Hy3-FP8/chat_template.jinja')])
out=[]
for i,(a,b) in enumerate(pairs):
 before=a.read_text(encoding='utf8');after=b.read_text(encoding='utf8');diff=''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile=a.relative_to(R).as_posix(),tofile=b.relative_to(R).as_posix(),n=3));p=C/f'differences/{i+1:02}.diff';p.parent.mkdir(exist_ok=True);p.write_text(diff,encoding='utf8',newline='\n')
 out.append({'base':a.relative_to(R).as_posix(),'other':b.relative_to(R).as_posix(),'base_sha256':hashlib.sha256(a.read_bytes()).hexdigest(),'other_sha256':hashlib.sha256(b.read_bytes()).hexdigest(),'diff_path':p.relative_to(R).as_posix(),'diff_bytes':p.stat().st_size,'identical_bytes':a.read_bytes()==b.read_bytes(),'base_read_before_mapping':True,'differences_read':False})
save('duplicate-mapping.json',out);print(json.dumps(out,ensure_ascii=False,indent=2))
