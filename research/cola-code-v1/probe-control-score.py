"""Execute reviewed upstream function bodies with explicit CPU test doubles.

The generation tests use fixed drift/logits, NOT a neural language model.
Scoring uses only original synthetic fixtures, never upstream benchmark files.
"""
from pathlib import Path
import ast
import contextlib
import csv
import difflib
import hashlib
import io
import json
import math
import os
import re
import shutil
import sys
import tempfile
import types
import warnings

R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
O=D/'control-score-v2';O.mkdir(exist_ok=False)
sys.path.insert(0,str(R/'.venv-dense/Lib/site-packages'))
os.environ['CUDA_VISIBLE_DEVICES']=''
import torch
import torch.nn.functional as F
torch.set_num_threads(1)
sources=[]
def functions(rel,names,env):
    path=R/'.references/cola-code-v1/repo'/rel;b=path.read_bytes();tree=ast.parse(b)
    selected=[x for x in tree.body if isinstance(x,ast.FunctionDef) and (names is None or x.name in names)]
    if names is not None:assert {x.name for x in selected}==set(names)
    future=ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0)
    module=ast.fix_missing_locations(ast.Module(body=[future]+selected,type_ignores=[]))
    exec(compile(module,str(path),'exec'),env)
    sources.append({'path':path.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
                    'functions':[{'name':x.name,'start':x.lineno,'end':x.end_lineno} for x in selected]})
    return tree

g={'torch':torch,'F':F,'os':os}
functions('cola_dlm/inference.py',['apply_prompt_template','sample_with_strategies','_shape_tensor','generate_task_repaint_inference'],g)

class TokenizerDouble:
    def encode(self,text):return types.SimpleNamespace(ids=[int(x) for x in text.split()] if text else [])
    def decode_batch(self,ids,**kwargs):return [' '.join(map(str,x)) for x in ids]

class BlockDouble:
    def __init__(self,owner):self.owner=owner
    def set_kv_cache(self,flag):self.owner.flag=flag;self.owner.cache=None

class DiTDouble:
    def __init__(self,block=4,raise_at=None):
        self.block_size=block;self.blocks=[BlockDouble(self)];self.trace=[];self.flag=False;self.cache=None;self.raise_at=raise_at
    def eval(self):return self
    def __call__(self,txt,txt_shape,txt_q_shape,timestep,update_kv=False,use_kv_cache=False):
        K=txt_shape.flatten().tolist();Q=txt_q_shape.flatten().tolist()
        row={'K':K,'Q':Q,'update_kv':update_kv,'use_kv_cache':use_kv_cache,
             'timestep':timestep.float().tolist(),'input':txt.float().tolist()}
        self.trace.append(row)
        if len(self.trace)==self.raise_at:raise RuntimeError('original fixture: injected DiT failure')
        if update_kv or use_kv_cache:
            old=self.cache if self.cache is not None else [0]*len(K)
            assert [a+b for a,b in zip(old,Q)]==K,('cache contract',old,Q,K)
            if update_kv:self.cache=K
        else:assert K==Q
        # Deliberately different fixed branches to expose arithmetic, not neural semantics.
        value=.5 if use_kv_cache else .25
        return types.SimpleNamespace(txt_sample=torch.full_like(txt,value))

class VAEDouble:
    def __init__(self,lengths,patch,block,token_plan=None):
        self.patch_size=patch;self.scaling_factor=1.;self.shifting_factor=0.
        self.flag=False;self.cache=None;self.encode_count=0;self.trace=[];self.generation_decodes=[]
        latent_lengths=[math.ceil(P/patch) for P in lengths]
        self.prefix=[(L//block)*block for L in latent_lengths]
        self.prefix_pending=any(self.prefix);self.token_plan=token_plan or {}
    def eval(self):return self
    def set_kv_cache(self,flag):self.flag=flag;self.cache=None
    def encode(self,ids):
        self.encode_count+=1
        result=[]
        for tokens in ids:
            grouped=tokens.float().reshape(-1,self.patch_size)
            result.append(torch.stack([grouped.mean(dim=1),torch.arange(len(grouped),dtype=torch.float32)],dim=-1))
        return types.SimpleNamespace(latents_list=result)
    def decode(self,z,txt_shape,txt_q_shape,update_kv=False):
        K=txt_shape.flatten().tolist();Q=txt_q_shape.flatten().tolist()
        old=self.cache if self.cache is not None else [0]*len(K)
        assert [a+b for a,b in zip(old,Q)]==K
        if update_kv:self.cache=K
        prefill=self.prefix_pending
        self.prefix_pending=False
        row={'K':K,'Q':Q,'prefill':prefill,'update_kv':update_kv,'input':z.float().tolist()}
        self.trace.append(row)
        if not prefill:self.generation_decodes.append(row)
        step=len(self.generation_decodes)-1
        logits=torch.full((1,sum(Q)*self.patch_size,32),-8.)
        cursor=0
        for sample,q in enumerate(Q):
            count=q*self.patch_size
            plan=self.token_plan.get(step,{}).get(sample,[5]*count) if not prefill else [5]*count
            assert len(plan)==count
            for i,token in enumerate(plan):logits[0,cursor+i,token]=8.
            cursor+=count
        return logits

cases=[]
def run_case(name,lengths,budget,patch=1,steps=2,T=1000.,ids=None,plan=None,eos=None,raise_at=None):
    dit=DiTDouble(4,raise_at);vae=VAEDouble(lengths,patch,4,plan)
    prompts=[{'id':(ids or list(range(len(lengths))))[i],
              'question':' '.join(str(x) for x in range(2,2+P)), 'ground_truth':'fixture-only'} for i,P in enumerate(lengths)]
    stream=io.StringIO();record={'name':name,'lengths':lengths,'budget':budget,'patch':patch,'steps':steps,'T':T}
    os.environ['COLA_INFER_PER_SAMPLE_NOISE_SEED']='66'
    with warnings.catch_warnings(record=True) as caught,contextlib.redirect_stdout(stream):
        warnings.simplefilter('always')
        try:
            output=g['generate_task_repaint_inference'](dit,vae,TokenizerDouble(),prompts,
                device=torch.device('cpu'),max_new_tokens=budget,timestep_num=steps,T=T,
                guidance_scale=7,temperature=0,repetition_penalty=1.,pad_token_id=0,eos_token_id=eos)
            generated=[[int(x) for x in r['generate'].split()] if r['generate'] else [] for r in output]
            record.update(status='returned',output=output,generated_ids=generated,lengths_returned=list(map(len,generated)))
        except Exception as exc:
            record.update(status='exception',exception={'type':type(exc).__name__,'message':str(exc)})
    record.update(dit_calls=len(dit.trace),vae_encode_calls=vae.encode_count,vae_decode_calls=len(vae.trace),
        blocks=len(vae.generation_decodes),dit_cache_flag=dit.flag,vae_cache_flag=vae.flag,
        dit_trace=dit.trace,vae_trace=vae.trace,warnings=sorted({str(x.message) for x in caught}),stdout=stream.getvalue())
    cases.append(record);return record

for P in [1,3,4,5]:
    for N in [1,4,5]:
        r=run_case(f'normal-P{P}-N{N}',[P],N)
        B=math.ceil(N/4);trim=P%4;prefix=(P//4)*4
        assert r['status']=='returned' and r['lengths_returned']==[4*B-trim]
        assert r['dit_calls']==int(prefix>0)+B*5
        assert r['vae_decode_calls']==int(prefix>0)+B
        assert not r['dit_cache_flag'] and not r['vae_cache_flag']
for P in [1,2,7,8,9]:
    r=run_case(f'patch2-P{P}-N5',[P],5,patch=2)
    L=math.ceil(P/2);trim=P-(L//4)*8 if L%4 else 0
    assert r['status']=='returned' and r['lengths_returned']==[8-trim]
zero=run_case('zero_budget',[4],0);assert zero['lengths_returned']==[4]
negative=run_case('negative_budget',[4],-1);assert negative['lengths_returned']==[4]
zero_steps=run_case('zero_denoising_steps',[4],4,steps=0)
assert zero_steps['dit_calls']==2 and zero_steps['lengths_returned']==[4]
fractional=run_case('fractional_T_below_one',[4],4,T=.5)
assert all(all(t==0 for t in row['timestep']) for row in fractional['dit_trace'])
single_eos=run_case('EOS_not_trimmed',[4],12,eos=1,plan={0:{0:[5,1,6,7]}})
assert single_eos['generated_ids']==[[5,1,6,7]] and single_eos['blocks']==1
batch_eos=run_case('finished_row_still_generated',[4,4],12,eos=1,
    plan={0:{0:[1,5,5,5],1:[5,5,5,5]},1:{0:[6,6,6,6],1:[1,7,7,7]}})
assert batch_eos['lengths_returned']==[8,8] and batch_eos['blocks']==2
trimmed_eos=run_case('EOS_in_removed_prompt_slice',[3],12,eos=1,plan={0:{0:[1,2,3,5]}})
assert trimmed_eos['generated_ids']==[[5]] and trimmed_eos['blocks']==1
failed=run_case('injected_failure_cache_left_enabled',[4],4,raise_at=2)
assert failed['status']=='exception' and failed['dit_cache_flag'] and failed['vae_cache_flag']
seed_a=run_case('seed-collision-id10000-step0',[4],4,ids=[10000])
seed_b=run_case('seed-collision-id0-step1',[4],8,ids=[0])
def initial_rows(row):
    return [r['input'] for r in row['dit_trace'] if not r['update_kv'] and r['use_kv_cache'] and all(t==1000 for t in r['timestep'])]
assert initial_rows(seed_a)[0]==initial_rows(seed_b)[1]

# Original prompt fixtures; demonstrations are upstream template text, not ours.
template_results=[]
shots={'lambada':0,'squad':1,'mmlu':2,'obqa':2,'hellaswag':2,'race':1,'siqa':2,'story_cloze':2}
for task,expected in shots.items():
    text=g['apply_prompt_template'](task,'ORIGINAL_CONTEXT_731','ORIGINAL_QUESTION_419','HIDDEN_GOLD_827',['violet door','amber key','silver box','blue jar'])
    anchor='End:' if task=='story_cloze' else 'Answer:'
    observed=sum(1 for line in text.splitlines() if line.startswith(anchor) and line[len(anchor):].strip())
    assert observed==expected and 'HIDDEN_GOLD_827' not in text
    if task in ['race','siqa','squad']:assert 'ORIGINAL_CONTEXT_731' in text
    template_results.append({'task':task,'shots':observed,'gold_not_in_prompt':True,'rendered':text})

sample=g['sample_with_strategies'];sampling=[]
for name,logits,ids,kwargs,expected in [
    ('greedy',[[1.,3.,2.]],None,{'temperature':0},[1]),
    ('positive_repetition_penalty',[[6.,5.,0.]],[[0]],{'temperature':0,'repetition_penalty':2.},[1]),
    ('negative_repetition_penalty',[[-1.,-1.5,-3.]],[[0]],{'temperature':0,'repetition_penalty':2.},[1]),
    ('topk_one',[[1.,3.,2.]],None,{'temperature':.8,'top_k':1},[1]),
    ('negative_temperature_is_greedy',[[1.,3.,2.]],None,{'temperature':-1},[1]),
    ('sanitize_nonfinite',[[float('nan'),float('inf'),-1.]],None,{'temperature':0},[1]),
]:
    original=torch.tensor(logits);tensor=original.clone();gen=None if ids is None else torch.tensor(ids)
    torch.manual_seed(17);out=sample(tensor,generated_ids=gen,**kwargs).tolist();assert out==expected
    sampling.append({'case':name,'output':out,'input_modified':not torch.allclose(tensor,original,equal_nan=True)})
out=sample(torch.tensor([[[2.,0.],[0.,2.]],[[1.,3.],[4.,1.]]]),temperature=0).tolist()
assert out==[[0,1],[1,0]];sampling.append({'case':'3d_shape','output':out})

# Run complete upstream file scoring only in new original-fixture directories.
s={'csv':csv,'difflib':difflib,'json':json,'os':os,'re':re,'shutil':shutil,'sys':sys,'tempfile':tempfile}
tree=functions('scripts/acc_calc.py',None,s)
s['TASK_CONFIG']=ast.literal_eval(next(x.value for x in tree.body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='TASK_CONFIG' for t in x.targets)))
fixture_values=[('amber key','amber key'),('B','amber key'),('amber ke','amber key'),
                ('not amber key','amber key'),('violet door','amber key'),('',''),
                ('uncertain\nAnswer: B','amber key'),('\n\nB\nignored','amber key')]
scores=[];scoring_log=io.StringIO()
for task in shots:
    folder=O/'score-fixtures'/task;folder.mkdir(parents=True)
    path=folder/f'{task}.jsonl'
    rows=[{'id':i,'prompt':f'original scene {i}','generate':gen,'ground_truth':gt,
           'choices':['violet door','amber key','silver box']} for i,(gen,gt) in enumerate(fixture_values)]
    raw=''.join(json.dumps(x)+'\n' for x in rows)+'{MALFORMED_ORIGINAL_FIXTURE\n'
    (folder/'input-before.txt').write_text(raw,encoding='utf-8',newline='\n')
    path.write_text(raw,encoding='utf-8',newline='\n')
    with contextlib.redirect_stdout(scoring_log):
        stats,rem,idmap,idrem=s['process_single_file'](str(path),1.,write_detail_files=True)
    expected=6 if task in ['mmlu','obqa','race','siqa'] else (3 if task=='lambada' else 2)
    assert stats['total']==8 and stats['correct']==expected
    after=path.read_text('utf-8');assert len(after.splitlines())==8 and 'MALFORMED' not in after
    scores.append({'task':task,'valid_rows':8,'original_invalid_rows':1,'correct':stats['correct'],
        'accuracy':stats['accuracy'],'id_results':idmap,'input_was_overwritten':after!=raw,
        'scope':'Original synthetic scorer fixtures, not benchmark scores'})
with contextlib.redirect_stdout(scoring_log):
    s['write_summary_csv'](str(O/'missing-task-summary.csv'),{'one_task':{'mmlu.jsonl':50.}}, {})
assert list(csv.reader((O/'missing-task-summary.csv').read_text().splitlines()))[-1]==['tasks_average','50.00']
(O/'scoring-raw.log').write_text(scoring_log.getvalue(),encoding='utf-8',newline='\n')
payload={'status':'passed','torch':torch.__version__,'generation_cases':len(cases),'generation':cases,
    'templates':template_results,'sampling':sampling,'scoring_fixtures':scores,'source_functions':sources,
    'missing_task_average_uses_only_present_tasks':True,'seed_collision_confirmed':True,
    'neural_forward_calls':0,'upstream_benchmark_records_processed':0,
    'scope':'Selected unchanged function bodies, fixed drift/logits/cache doubles, original scorer inputs only.'}
(O/'results.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
print(json.dumps({'status':'passed','generation_cases':len(cases),'template_tasks':len(template_results),
    'sampling_cases':len(sampling),'scoring_valid_fixtures':len(scores)*8,'malformed_fixture_rows':len(scores),
    'neural_forward_calls':0}))
