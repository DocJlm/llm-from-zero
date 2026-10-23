"""Offline supervised data only. Inference never imports this module."""
from pathlib import Path
import random
from runtime import require,read,read_lines,file_sha,digest
from public_data import load_public
import codec
def data_bundle(path):
 from dataset import check
 check(path);problems,metadata,identity=load_public(path);manifest=read(Path(path)/'MANIFEST.json')
 require(file_sha(Path(path)/'reference-certificates.jsonl')==manifest['files']['reference-certificates.jsonl'],'Reference SHA mismatch')
 refs={r['problem_id']:r['certificate'] for r in read_lines(Path(path)/'reference-certificates.jsonl')}
 return problems,metadata,refs,identity
def example(pid,split,origin,prefix,target,stage,extra=None):
 tokens,groups=codec.response(target,stage)
 return {'problem_id':pid,'split':split,'origin':origin,'prefix':prefix,'target':tokens,'groups':groups,'extra':extra or {}}
def g_examples(problems,metadata,refs):
 return [example(p['id'],m['split'],'private_reference_SFT',codec.prompt('G',p),refs[p['id']],'G') for p,m in zip(problems,metadata) if m['split'] in ['train','dev']]
def load_corpus(path,stage,data_identity):
 path=Path(path);manifest=read(path/'MANIFEST.json');require(manifest['stage']==stage and manifest['data_identity']==data_identity and manifest['tokenizer_sha256']==codec.IDENTITY,'Corpus stage/data/tokenizer mismatch')
 require(file_sha(path/'examples.jsonl')==manifest['examples_sha256'],'Corpus SHA mismatch');rows=read_lines(path/'examples.jsonl');require(len(rows)==manifest['examples'],'Corpus count mismatch')
 for row in rows:
  require(row['split'] in ['train','dev'],'Held-out evaluation data cannot enter training corpus')
  require(len(row['target'])==len(row['groups']) and row['target'][-1]==codec.EOS,'Malformed training sequence')
 return rows,manifest
def expand(rows,split,problem_to_split):
 result=[]
 for index,row in enumerate(rows):
  require(problem_to_split.get(row['problem_id'])==row['split'],'Corpus split differs from authoritative dataset')
  if row['split']!=split:continue
  for window in codec.windows(row['prefix'],row['target'],row['groups']):result.append({**window,'example_index':index,'problem_id':row['problem_id'],'origin':row['origin']})
 return result
def indices(step,batch,size,seed):
 require(size>0,'No training windows');result=[]
 for j in range(batch):
  epoch,index=divmod(step*batch+j,size);order=list(range(size));random.Random(seed+epoch).shuffle(order);result.append(order[index])
 return result
