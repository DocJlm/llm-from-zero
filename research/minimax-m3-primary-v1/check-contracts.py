"""Bounded CPU arithmetic/template checks; no weights, tokenizer, GPU or API calls."""
from pathlib import Path
import ast,hashlib,json,math,random,sys
from jinja2.sandbox import SandboxedEnvironment

R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m3-primary-v1'
checks=[];examples={};renders=[]
def check(name,condition,detail=None):
    row={'name':name,'passed':bool(condition)}
    if detail is not None: row['detail']=detail
    checks.append(row)
def close(a,b,tol=1e-10): return abs(a-b)<tol
def softmax(x):
    m=max(x);e=[math.exp(v-m) for v in x];z=sum(e)
    return [v/z for v in e]
def attn(scores,values,indices):
    s=[scores[i] for i in indices];p=softmax(s)
    return sum(w*values[i] for w,i in zip(p,indices)),max(s)+math.log(sum(math.exp(x-max(s)) for x in s))
def select(scores,q,bk,k):
    if type(k) is not int or k<1 or type(bk) is not int or bk<1 or not 0<=q<len(scores):
        raise ValueError('invalid selection geometry')
    if not all(math.isfinite(x) for x in scores): raise ValueError('nonfinite score')
    local=q//bk
    bs=[max(scores[b*bk:min((b+1)*bk,q+1)]) for b in range(local+1)]
    others=sorted(range(local),key=lambda b:(-bs[b],b))
    return sorted([local]+others[:min(k,len(bs))-1])

# A future token with a huge score must not enter an early query's output.
scores=[1.,0.,8.,2.,3.,4.,1000.];values=[-2.,1.,6.,0.,3.,-1.,900.]
for q in range(len(scores)):
    for bk in [1,2,3]:
        for k in [1,2,4,8]:
            blocks=select(scores,q,bk,k)
            ids=[i for b in blocks for i in range(b*bk,min((b+1)*bk,q+1))]
            check(f'causal-local-budget-q{q}-b{bk}-k{k}',
                  q//bk in blocks and len(blocks)==min(k,q//bk+1)
                  and len(ids)==len(set(ids)) and max(ids)<=q)
            if k>=q//bk+1:
                out,_=attn(scores,values,ids);dense,_=attn(scores,values,list(range(q+1)))
                check(f'all-blocks-dense-q{q}-b{bk}-k{k}',close(out,dense))
check('max-vs-mean-counterexample',max([10,0])>max([6,6]) and sum([10,0])<sum([6,6]))
check('group-selection-differs',select([9.,8.,0.,0.,1.],4,2,2)!=select([0.,0.,9.,8.,1.],4,2,2))
for label,args in [('zero-k',([0.],0,1,0)),('zero-block',([0.],0,0,1)),('nan',([math.nan],0,1,1)),('bad-query',([0.],1,1,1))]:
    try: select(*args);ok=False
    except ValueError:ok=True
    check(label,ok)

rng=random.Random(20261023)
for n in range(2,34):
    x=[rng.uniform(-20,20) for _ in range(n)];v=[rng.uniform(-3,3) for _ in range(n)]
    p=softmax(x)
    check(f'exp-free-ranking-{n}',sorted(range(n),key=lambda i:x[i])==sorted(range(n),key=lambda i:p[i]))
    full,lse=attn(x,v,list(range(n)))
    parts=[list(range(0,n//2)),list(range(n//2,n))]
    partial=[attn(x,v,ids) for ids in parts]
    merged=sum(o*math.exp(z-lse) for o,z in partial)
    check(f'weighted-partition-combine-{n}',close(full,merged,1e-12))

p=[(.9+.2)/2,(.1+.8)/2]
wrong=softmax([(math.log(.9)+math.log(.2))/2,(math.log(.1)+math.log(.8))/2])
check('probability-average-not-logit-average',close(p[0],.55) and close(wrong[0],.6))
teacher_selected=[(.8/.9+.1/.3)/2,(.1/.9+.2/.3)/2]
wrong_selected=[(.8+.1)/(.8+.1+.1+.2),(.1+.2)/(.8+.1+.1+.2)]
check('normalize-each-head-before-averaging',close(teacher_selected[0],11/18) and close(wrong_selected[0],.75))
logits=[-.4,.2];student=softmax(logits)
def kl(z): return sum(t*math.log(t/s) for t,s in zip(p,softmax(z)))
finite=[]
for i in range(2):
    a=logits.copy();b=logits.copy();a[i]+=1e-6;b[i]-=1e-6
    derivative=(kl(a)-kl(b))/2e-6;finite.append(derivative)
    check(f'kl-student-gradient-{i}',close(derivative,student[i]-p[i],1e-8))
relative_recall=.2/.2;absolute_mass=.2
check('relative-recall-not-absolute-mass',relative_recall==1 and absolute_mass<.3)
o1,z1=attn([0.,math.log(9.)],[0.,10.],[0]);o2,z2=attn([0.,math.log(9.)],[0.,10.],[1])
out,z=attn([0.,math.log(9.)],[0.,10.],[0,1])
check('unweighted-combine-counterexample',close(out,9) and close((o1+o2)/2,5))
examples.update(teacher_probability_mean=p,wrong_logit_mean=wrong,teacher_selected=teacher_selected,
                wrong_selected=wrong_selected,finite_difference_gradient=finite,
                relative_recall=relative_recall,absolute_mass=absolute_mass,
                correct_combine=out,wrong_unweighted_combine=(o1+o2)/2)
flops=[]
for n in [32768,131072,524288,1048576]:
    dense=2*64*128*n*n;index=4*128*n*n;main=4*64*128*n*16*128
    flops.append({'N':n,'dense_attention_flops':dense,'index_flops':index,'main_flops':main,'ratio':dense/(index+main)})
check('attention-only-ratio-at-1M',close(flops[-1]['ratio'],256/9))
examples['formula_estimates_not_measurements']=flops
examples['assumptions']='Eq12; Hq64 Hkv4 dh128 didx128 Bk128 k16; excludes non-attention and runtime overhead'

# Render only reviewed fixed templates with synthetic inert messages.
env=SandboxedEnvironment(trim_blocks=True,lstrip_blocks=True,autoescape=False)
env.filters['tojson']=lambda value,ensure_ascii=True,**kw:json.dumps(value,ensure_ascii=ensure_ascii,**kw)
def fail(message): raise ValueError(message)
env.globals['raise_exception']=fail
templates={m:env.from_string((C/f'{m}/hf/chat_template.jinja').read_text(encoding='utf8')) for m in ['m3','m31']}
def render(model,messages=None,**kw):
    s=templates[model].render(messages=messages or [{'role':'user','content':'SYNTHETIC_QUESTION'}],tools=[],add_generation_prompt=True,**kw)
    renders.append({'model':model,'case_number':len(renders)+1,'sha256':hashlib.sha256(s.encode()).hexdigest(),'tail':s[-180:]})
    return s
for mode,suffix in [('enabled','<mm:think>'),('disabled','</mm:think>'),('adaptive',']~b]ai\n')]:
    check('m3-thinking-'+mode,render('m3',thinking_mode=mode).endswith(suffix))
baseline=render('m31')
for mode in ['enabled','disabled','adaptive']:
    check('m31-ignores-legacy-thinking-'+mode,render('m31',thinking_mode=mode)==baseline)
for effort in ['low','medium','high','xhigh','max']:
    s=render('m31',reasoning_effort=effort)
    check('m31-effort-'+effort,f'<effort>{effort}</effort>' in s and s.endswith(']~b]ai\n'))
check('effort-precedence','<effort>high</effort>' in render('m31',reasoning_effort='high',effort='low'))
check('effort-alias','<effort>low</effort>' in render('m31',effort='low'))
check('template-does-not-validate-effort','<effort>INVALID_VALUE</effort>' in render('m31',reasoning_effort='INVALID_VALUE'))
msgs=[{'role':'user','content':'U'},{'role':'system','content':'MID_ONLY_SENTINEL'},{'role':'user','content':'U2'}]
check('m3-omits-middle-system','MID_ONLY_SENTINEL' not in render('m3',msgs))
check('m31-preserves-middle-system',']~b]developer\nMID_ONLY_SENTINEL' in render('m31',msgs))
root=[{'role':'root','content':'ROOT_ONLY_SENTINEL','current_date':'2026-10-23','current_location':'SYNTHETIC_PLACE'},
      {'role':'system','content':'DEV_ONLY_SENTINEL'},{'role':'user','content':'U'}]
for m in templates:
    s=render(m,root)
    check(m+'-role-mapping',']~b]system\nROOT_ONLY_SENTINEL' in s and ']~b]developer\nDEV_ONLY_SENTINEL' in s)
check('m31-root-date','Current date: 2026-10-23' in render('m31',root))
mult=[{'role':'user','content':[{'type':'image'},{'type':'text','text':'CAPTION'},{'type':'video'}]}]
check('media-placeholders',']<]image[>[CAPTION]<]video[>[' in render('m31',mult))
call=[{'role':'assistant','content':'','tool_calls':[{'id':'SYNTHETIC_CALL_ID','function':{'name':'f','arguments':{'keep':True,'omit':None,'list':[1,None]}}}]},
      {'role':'tool','tool_call_id':'SYNTHETIC_CALL_ID','content':'SYNTHETIC_RESULT'}]
for m in templates:
    s=render(m,call)
    check(m+'-tool-mapping-None','<keep>true' in s and '<omit>' not in s and '<item>]<]minimax[>[</item>' in s)
    check(m+'-tool-id-not-serialized','SYNTHETIC_CALL_ID' not in s and '<response>SYNTHETIC_RESULT</response>' in s)
    try:render(m,[{'role':'tool','content':'ORPHAN'}]);ok=False
    except ValueError:ok=True
    check(m+'-orphan-tool-rejected',ok)
bad=[{'role':'assistant','content':'','tool_calls':[{'function':{'name':'f','arguments':'{"a": 1}'}}]}]
for m in templates:
    try:render(m,bad);ok=False
    except Exception as e:ok=True;error=type(e).__name__
    check(m+'-string-arguments-rejected',ok,{'exception_type':error if ok else None})

# Execute only the four already-read pure resizing functions; no upstream module imports.
src=C/'m3/hf/image_processor.py';tree=ast.parse(src.read_text(encoding='utf8'))
names={'round_by_factor','ceil_by_factor','floor_by_factor','smart_resize'}
nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
assert len(nodes)==4
ns={'math':math,'MAX_RATIO':200};exec(compile(ast.Module(body=nodes,type_ignores=[]),str(src),'exec'),ns)
resized=[]
for h,w in [(672,672),(1008,1008),(1080,1920),(29,57),(56,56)]:
    hh,ww=ns['smart_resize'](h,w);patches=(hh//14)*(ww//14);tokens=patches//4
    check(f'image-grid-{h}-{w}',hh%28==0 and ww%28==0 and hh*ww<=451584 and patches%4==0)
    resized.append({'input':[h,w],'resized':[hh,ww],'unmerged_patches':patches,'merged_image_tokens':tokens})
check('672-image-576-tokens',resized[0]['unmerged_patches']==2304 and resized[0]['merged_image_tokens']==576)
try:ns['smart_resize'](1,201);ok=False
except ValueError:ok=True
check('extreme-ratio-rejected',ok)
examples['resize_pure_function_only']=resized
examples['odd_video_padding_design']={'sampled_frames':5,'temporal_patch_size':2,'padded_frames':6,'grid_t':3,'not_new_observations':True}
report={'scope':'CPU formula/reference arithmetic + sandboxed template rendering + extracted pure smart_resize; no model calls or GPU execution',
        'python':sys.version,'checks':checks,'check_count':len(checks),'passed':all(x['passed'] for x in checks),'examples':examples,'render_count':len(renders),'renders':renders,
        'sources':[{'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in [src,C/'m3/hf/chat_template.jinja',C/'m31/hf/chat_template.jinja']]}
(D/'contract-checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'checks':len(checks),'renders':len(renders),'passed':report['passed'],'failed':[x for x in checks if not x['passed']]},ensure_ascii=False))
if not report['passed']:raise SystemExit(1)
