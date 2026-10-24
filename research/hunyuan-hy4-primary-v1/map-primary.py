from acquire import *
import difflib
pairs=[('git/README.md','hf/Hy4-preview/README.md'),('hf/Hy4-preview/README.md','hf/Hy4-preview-FP8/README.md'),('hf/Hy4-preview/chat_template.jinja','hf/Hy4-preview-FP8/chat_template.jinja'),('hf/Hy4-preview/tokenizer_config.json','hf/Hy4-preview-FP8/tokenizer_config.json'),('hf/Hy4-preview/generation_config.json','hf/Hy4-preview-FP8/generation_config.json')];rows=[];(C/'differences').mkdir(exist_ok=False)
for i,(a,b) in enumerate(pairs,1):
 x=(C/a).read_bytes();y=(C/b).read_bytes();p=C/'differences'/f'{i:02d}.diff';diff=''.join(difflib.unified_diff(x.decode().splitlines(keepends=True),y.decode().splitlines(keepends=True),fromfile=a,tofile=b));p.write_text(diff,encoding='utf8',newline='\n');rows.append({'base':(C/a).relative_to(R).as_posix(),'variant':(C/b).relative_to(R).as_posix(),'base_sha256':hashlib.sha256(x).hexdigest(),'variant_sha256':hashlib.sha256(y).hexdigest(),'identical_bytes':x==y,'diff_path':p.relative_to(R).as_posix(),'diff_chars':len(diff),'actual_diff_read':False})
save('primary-duplicate-map.json',rows)
old=R/'.references/hunyuan-hy3-primary-v1/Hy4-preview';identity=[]
for name in ['README.md','README_CN.md','LICENSE','tree.json']:
 identity.append({'old':(old/name).relative_to(R).as_posix(),'new':(C/'git'/name).relative_to(R).as_posix(),'same_bytes':(old/name).read_bytes()==(C/'git'/name).read_bytes(),'reading_credit':'Old files architecture-excerpt/metadata only; new full reading explicitly recorded by scope, no duplicate credit'})
save('prior-hy4-reconciliation.json',identity)
for n in ['Hy4-preview','Hy4-preview-FP8']:
 obj=json.loads((C/'hf'/n/'metadata.json').read_bytes());print({'name':n,'revision':obj['sha'],'files':len(obj['siblings'])})
print({'diffs':[{k:r[k] for k in ['diff_path','diff_chars','identical_bytes']} for r in rows]})
