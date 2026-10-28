"""Map repeated file blocks to a read canonical file, preserving every changed line."""
from pathlib import Path
import difflib,hashlib,json,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;S=R/'.references'/D.name/'hf'
canonical,target,filename=sys.argv[1:]
a=S/canonical/filename;b=S/target/filename
al=a.read_text('utf8').splitlines(keepends=True);bl=b.read_text('utf8').splitlines(keepends=True)
ops=[];rebuilt=[]
for tag,i,j,k,l in difflib.SequenceMatcher(None,al,bl,autojunk=False).get_opcodes():
 if k==l:continue
 item={'kind':'shared' if tag=='equal' else 'changed','canonical_lines':[i+1,j],'target_lines':[k+1,l]}
 if tag=='equal':rebuilt.extend(al[i:j])
 else:
  rebuilt.extend(bl[k:l]);item['target_block_sha256']=hashlib.sha256(''.join(bl[k:l]).encode()).hexdigest()
  print(f'CHANGED {target}/{filename} {k+1}-{l}')
  for n,line in enumerate(bl[k:l],k+1):print(f'{n}: {line.rstrip()}')
 ops.append(item)
assert rebuilt==bl
out={'canonical':a.relative_to(R).as_posix(),'target':b.relative_to(R).as_posix(),
 'canonical_sha256':hashlib.sha256(a.read_bytes()).hexdigest(),'target_sha256':hashlib.sha256(b.read_bytes()).hexdigest(),
 'target_lines':len(bl),'shared_lines':sum(x['target_lines'][1]-x['target_lines'][0]+1 for x in ops if x['kind']=='shared'),
 'changed_lines':sum(x['target_lines'][1]-x['target_lines'][0]+1 for x in ops if x['kind']=='changed'),
 'full_reconstruction_equal':True,'ranges':ops,'reading_credit_from_mapping_alone':False}
dest=D/'shared-maps';dest.mkdir(exist_ok=True)
with (dest/(target+'-'+filename.replace('.','-')+'.json')).open('x',encoding='utf8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in out.items() if k!='ranges'},ensure_ascii=False))
