from pathlib import Path
import json,subprocess,sys,shutil,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=R/'labs/144-proof-population/neural';T=R/'tmp/proof144-neural-boundaries-v1';T.mkdir(exist_ok=False)
data=R/'labs/144-proof-population/data-v2';public=T/'public-only';public.mkdir()
for name in ['MANIFEST.json','problems.jsonl','metadata.jsonl']:shutil.copyfile(data/name,public/name)
guard='''import builtins,runpy,sys
real=builtins.__import__
def sealed(name,*args,**kwargs):
 if name.split('.')[0] in {'kernel','dataset','corpus'}:raise RuntimeError('Forbidden offline truth import')
 return real(name,*args,**kwargs)
builtins.__import__=sealed
sys.argv=['sample.py',*sys.argv[1:]]
runpy.run_path('sample.py',run_name='__main__')
'''
source=R/'tmp/proof144-neural-v2/g3/checkpoint.pt';args=['--data',str(public),'--source',str(source),'--split','test','--limit','2','--max-tokens','64','--out',str(T/'sample')]
p=subprocess.run([sys.executable,'-B','-X','utf8','-c',guard,*args],cwd=N,capture_output=True,text=True,encoding='utf8');(D/'sealed-sample.log').write_text(p.stdout+p.stderr,encoding='utf8');assert p.returncode==0,p.stderr
actual=(T/'sample/results.json').read_bytes();assert actual==(N/'sample-v1/results.json').read_bytes()
before={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in source.parent.glob('*')};cases=[]
base=[sys.executable,'-B','-X','utf8',str(N/'train.py'),'--data',str(data)]
for name,extra in [('overwrite',['--stage','G','--out',str(source.parent)]),('missing_source',['--stage','V','--out',str(T/'missing')]),('heldout_corpus_missing',['--stage','F','--source',str(source),'--verifier',str(R/'tmp/proof144-neural-v2/v3/checkpoint.pt'),'--out',str(T/'missing-corpus')])]:
 q=subprocess.run(base+extra,cwd=R,capture_output=True,text=True,encoding='utf8');assert q.returncode!=0;out=Path(extra[-1]);assert out==source.parent or not out.exists();cases.append({'case':name,'exit_code':q.returncode});(D/(name+'.log')).write_text(q.stdout+q.stderr,encoding='utf8')
assert before=={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in source.parent.glob('*')}
result={'passed':True,'actual_sealed_subprocess_exit':p.returncode,'private_reference_files_absent':True,'kernel_dataset_corpus_imports_blocked':True,'output_equal_to_original_sample':True,'rejections':cases,'existing_checkpoint_files_unchanged':True,'retained_scratch':str(T)}
(D/'boundary-check.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(result)
