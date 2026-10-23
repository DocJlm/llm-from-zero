from pathlib import Path
from fractions import Fraction as F
import json,sys,itertools,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/147-state-budget';sys.path.insert(0,str(L))
import codec
from oracle import interpret
from sampling import cap
def put(name,v):
 with (D/name).open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
def run(h,q,start,cut,boundary):
 rows=[]
 for i,x in enumerate([2,-1,3,1][start:],start):
  event=boundary if i==cut else 'continue';before={'h':float(h),'q':float(q)}
  if event=='reset':h=F(x);q=F(x)
  elif event!='padding':h=(h+q)/2+x;q=F(x)
  rows.append({'position':i+1,'x':x,'event':event,'before':before,'after':{'h':float(h),'q':float(q)}})
 return {'rows':rows,'final':{'h':float(h),'q':float(q)},'nextH':float((h+q)/2)}
states=[]
for initial,cut,boundary,recovery in itertools.product([-2,0,2],[1,2,3],['continue','reset','padding'],['both','ssm','counter']):
 reference=run(F(initial),F(0),0,cut,boundary);snapshot=reference['rows'][cut-1]['after'];restored=snapshot.copy() if recovery=='both' else {'h':snapshot['h'],'q':0} if recovery=='ssm' else reference['final'].copy();resumed=run(F(restored['h']),F(restored['q']),cut,cut,boundary)
 states.append({'input':{'initial':initial,'cut':cut,'boundary':boundary,'recovery':recovery},'expected':{'reference':reference,'snapshot':snapshot,'restored':restored,'resumed':resumed,'sameH':reference['final']['h']==resumed['final']['h'],'sameQ':reference['final']['q']==resumed['final']['q'],'sameState':reference['final']==resumed['final'],'sameNext':reference['nextH']==resumed['nextH']}})
prompt='Ledgers\nD0:1,2|A,A,3|T,A,B,2|C,B,9\nD1:0,0|S,B,5|A,A,4\nQ:S,D0';truth=interpret(prompt);assert truth['answer']=='11';budgets=[];prefixes=0
for mode in ['short','trace','auto']:
 for choice in (['short','trace'] if mode=='auto' else ['short']):
  for scenario,policy,maxnew in itertools.product(['right','wrong','bad_trace','mode_position','no_eos'],['equal','split'],[8,16,32,160]):
   chosen=choice if mode=='auto' else mode;answer='12' if scenario=='wrong' else truth['answer'];certificate=truth['certificate'].replace('2,9','2,8') if scenario=='bad_trace' else truth['certificate'];tokens=codec.target(mode,answer,certificate,chosen)
   if scenario=='bad_trace' and chosen=='short':i=tokens.index(codec.THINK_OPEN)+1;tokens=tokens[:i]+codec.encode(certificate)+tokens[i:]
   if scenario=='mode_position':tokens=tokens[1:] if mode=='auto' else [codec.MODES[chosen]]+tokens
   if scenario=='no_eos':tokens=tokens[:-1]
   limit=cap({'mode':mode},tokens,{'budget_policy':policy,'short_max':min(32,maxnew),'max_new':maxnew});visible=tokens[:limit];expected=[]
   for n in range(len(visible)+1):
    parser=codec.Parser(mode).feed(visible[:n]);result=parser.finish();state=parser.state();expected.append({'count':n,'state':state,'result':result,'correct':bool(result['parseable'] and result['answer']=='11'),'certificateValid':bool(result['parseable'] and result['certificate']==truth['certificate']) if parser.mode=='trace' else None});prefixes+=1
   budgets.append({'input':{'mode':mode,'choice':choice,'scenario':scenario,'policy':policy,'maxNew':maxnew},'tokens':tokens,'cap':limit,'visible':visible,'prefixTokens':len(codec.prefix(prompt,mode)),'expected':expected})
put('interactive-reference.json',{'scope':'Original controlled examples, exact Fraction state reference and independently invoked Lab147 Python codec/oracle; no model execution','state':states,'budget':budgets,'state_cases':len(states),'budget_configurations':len(budgets),'budget_prefix_states':prefixes,'prompt':prompt,'answer':truth['answer'],'certificate':truth['certificate'],'codec_sha256':codec.IDENTITY,'source_files':{name:hashlib.sha256((L/name).read_bytes()).hexdigest() for name in ['codec.py','oracle.py','sampling.py','common.py','resources.py']}})
put('documentation-scope.json',{'date':'2026-10-24','source':'https://vuejs.org/api/composition-api-helpers#useid','retrieval':'Context7','scope':'useId stable per-application SSR/client accessibility identifiers; called in setup, not inside computed','full_documentation_read':False,'dependency_versions_changed':False})
print({'state_cases':len(states),'budget_configurations':len(budgets),'budget_prefix_states':prefixes,'neural_calls':0})
