from pathlib import Path
import json,hashlib,difflib,ast,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-dense-a13b-code-v1';OLD=R/'.references/hunyuan-intake-v1/large/repo';P=R/'.references/hunyuan-dense-a13b-intake-v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
source=R/'.venv-dense/Lib/site-packages/transformers/modeling_rope_utils.py';target=C/'transformers4.57.3/modeling_rope_utils.py';assert not target.exists();shutil.copyfile(source,target)
rows=[]
for tag,before,after in [('a13b-model',OLD/'models/modeling_hunyuan.py',P/'Hunyuan-A13B/models/modeling_hunyuan.py'),('a13b-tokenizer',OLD/'models/tokenization_hy.py',P/'Hunyuan-A13B/models/tokenization_hy.py'),('a13b-train',OLD/'train/train.py',P/'Hunyuan-A13B/train/train.py'),('0124-train',OLD/'train/train.py',P/'Tencent-Hunyuan-7B-0124/train/train.py'),('0124-model',OLD/'models/modeling_hunyuan.py',P/'hf-historical/Hunyuan-7B-Instruct-0124/modeling_hunyuan.py')]:
 a=before.read_text(encoding='utf8').splitlines();b=after.read_text(encoding='utf8').splitlines();changes=[]
 for kind,i,j,k,l in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
  if kind!='equal':changes.append({'kind':kind,'base_lines':[i+1,j],'new_lines':[k+1,l],'base_text':'\n'.join(a[i:j]),'new_text':'\n'.join(b[k:l])})
 p=D/(tag+'-diff.json');p.write_text(json.dumps(changes,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 rows.append({'tag':tag,'base':before.relative_to(R).as_posix(),'base_sha256':sha(before),'new':after.relative_to(R).as_posix(),'new_sha256':sha(after),'new_lines':len(b),'changed_blocks':len(changes),'new_changed_lines':sum(max(0,x['new_lines'][1]-x['new_lines'][0]+1) for x in changes),'reading':'difference_blocks_pending_read'})
(D/'legacy-mapping.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(rows,ensure_ascii=False,indent=2))
