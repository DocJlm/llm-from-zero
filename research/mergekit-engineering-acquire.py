"""Fixed official mergekit source blobs for bounded read-only research."""
from pathlib import Path
import ast,hashlib,json,subprocess
R=Path(__file__).resolve().parents[1]
G=R/'.references/mergekit-engineering/git'
C='9eeb539892c6753b032ea164e818b44a8c7a401b'
assert subprocess.check_output(['git','-C',str(G),'rev-parse','HEAD'],text=True).strip()==C
names=['README.md','pyproject.toml','docs/merge_methods.md','docs/evolve.md','examples/ties.yml','examples/linear.yml','mergekit/config.py','mergekit/common.py','mergekit/options.py','mergekit/merge.py','mergekit/plan.py','mergekit/parameter_resolver.py','mergekit/merge_methods/registry.py','mergekit/merge_methods/generalized_task_arithmetic.py','mergekit/merge_methods/linear.py','mergekit/merge_methods/preprocessing.py','mergekit/merge_methods/dtype.py','mergekit/sparsify.py','mergekit/tokenizer/config.py','mergekit/tokenizer/build.py','mergekit/tokenizer/embed.py','mergekit/io/tensor_writer.py','mergekit/scripts/extract_lora.py','mergekit/evo/config.py','mergekit/evo/actors.py','mergekit/scripts/evolve.py','mergekit/_data/architectures/llama.json']
items=[]
for name in names:
    b=subprocess.check_output(['git','-C',str(G),'show',f'{C}:{name}'])
    blob=subprocess.check_output(['git','-C',str(G),'rev-parse',f'{C}:{name}'],text=True).strip()
    assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==blob
    p=R/'.references/mergekit-engineering/source'/C/name;p.parent.mkdir(parents=True,exist_ok=True);p.open('xb').write(b)
    item={'repo_path':name,'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(b).hexdigest(),'git_blob_sha1':blob,'bytes':len(b),'lines':len(b.decode().splitlines()),'reading_status_at_acquisition':'acquired_not_read'}
    if p.suffix=='.py':item['definitions']=[{'name':n.name,'start':n.lineno,'end':n.end_lineno} for n in ast.walk(ast.parse(b.decode())) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))]
    items.append(item)
with (R/'research/manifests/mergekit-engineering-source.json').open('x',encoding='utf-8') as f:json.dump({'repo':'https://github.com/arcee-ai/mergekit','commit':C,'commit_date':'2026-09-12T05:24:42+02:00','commit_title':'New merge method API (#706)','date':'2026-09-20','method':'shallow blob-filtered no-checkout git clone; explicit git show; no upstream import or execution','files':items},f,ensure_ascii=False,indent=2)
print(json.dumps([{'file':x['repo_path'],'lines':x['lines']} for x in items],ensure_ascii=False))
