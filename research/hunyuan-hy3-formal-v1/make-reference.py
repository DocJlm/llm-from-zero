from pathlib import Path
from fractions import Fraction as F
import json,sys,itertools,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/148-rule-drafts';sys.path.insert(0,str(L));import codec,oracle
def put(name,v):
 with (D/name).open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
lines=['e1 SET D0 F 1 1','e2 SET D1 F 2 0','e3 SET D0 F 1 -2','e4 REVOKE e3','e5 SET D0 G -1 4','e6 REVOKE e1'];rules=[]
for cut,x,key,scope,mode in itertools.product(range(1,7),[-2,0,3],['F','G'],['D0','D1','pair'],['direct','brief','audit']):
 dsl='\n'.join(lines[:cut]);query=f'PAIR {key} {x} {cut}' if scope=='pair' else f'CURRENT {scope} {key} {x} {cut}';answer=oracle.solve(dsl,query);events=oracle.parse_world(dsl);active={k:None if v=='-' else int(v[1:]) for k,v in [s.split(':') for s in answer['certificates']['audit'].split(';')[0][2:].split(',')]};revoked=[e[1] for e in events if e[0]=='revoke'];selected=[f'D0.{key}',f'D1.{key}'] if scope=='pair' else [f'{scope}.{key}'];rows=[]
 for k in selected:
  ident=active[k];e=events[ident-1] if ident else None;rows.append({'key':k,'event':ident,'a':e[2] if e else None,'b':e[3] if e else None,'value':e[2]*x+e[3] if e else None})
 status=[]
 for i in range(1,7):
  if i>cut:s='future'
  else:
   e=events[i-1];s='revoke' if e[0]=='revoke' else 'revoked' if i in revoked else 'active' if active[e[1]]==i else 'shadowed'
  status.append({'id':i,'status':s})
 expected={'rows':rows,'answer':answer['answer'],'certificate':answer['certificates'][mode],'tokens':codec.target(answer['certificates'][mode],answer['answer'],mode),'active':active,'revoked':revoked,'events':status};rules.append({'input':dict(cut=cut,x=x,key=key,scope=scope,mode=mode),'expected':expected})
T=['A','B','EOS'];drafts=[]
def floats(v):return [float(x) for x in v] if v is not None else None
for scenario,depth,budget,u in itertools.product(['first','second','all','eos'],[1,2],[2,3,4],[F(1,10),F(8,10)]):
 proposed=(['EOS'] if scenario=='eos' else ['B','A'])[:min(depth,budget-1)];checks=[];accepted=[];extra=None;reason=None
 for i,t in enumerate(proposed):
  if scenario=='eos':pv=qv=[2,2,6]
  elif scenario=='first' and i==0:pv=[6,1,3];qv=[2,6,2]
  elif scenario=='second' and i==1:pv=[1,6,3];qv=[6,2,2]
  else:pv=qv=[4,4,2]
  p=[F(v,10) for v in pv];q=[F(v,10) for v in qv];a=min(F(1),p[T.index(t)]/q[T.index(t)]);ok=u<a;positive=[max(pp-qq,F(0)) for pp,qq in zip(p,q)];den=sum(positive);residual=[v/den for v in positive] if den else None;checks.append(dict(index=i+1,token=t,p=floats(p),q=floats(q),acceptProbability=float(a),u=float(u),accepted=ok,residual=floats(residual)))
  if not ok:
   lower=F(0)
   for token,mass in zip(T,residual):
    if lower<=F(1,4)<lower+mass:extra=token;break
    lower+=mass
   reason='rejected';break
  accepted.append(t)
  if t=='EOS':reason='accepted_eos';break
 committed=['X']+accepted
 if reason is None:reason='bonus' if len(committed)<budget else 'budget';extra='B' if reason=='bonus' else None
 if extra:committed.append(extra)
 expected=dict(anchor='X',proposed=proposed,checks=checks,accepted=len(accepted),extra=extra,reason=reason,emitted=committed,verificationCache=['历史','X']+proposed,retainedCache=['历史','X']+accepted,discarded=proposed[len(accepted):],finalCache=['历史']+committed,mtpRefresh=[t for t in committed if t!='EOS'],targetVerifyCalls=1)
 stages=[dict(expected,stage=s,visibleCommitted=[] if s<2 else committed,targetCache=['历史'] if s==0 else expected['verificationCache'] if s==1 else expected['finalCache'],proposalInputs=['X']+proposed[:-1]) for s in range(3)]
 drafts.append({'input':dict(scenario=scenario,depth=depth,budget=budget,u=float(u)),'expected':expected,'stages':stages})
put('interactive-reference.json',{'scope':'Original teaching controls; Lab148 independent Python DSL/codec and exact Fraction candidate verification; no neural execution','rule_cases':len(rules),'rules':rules,'draft_cases':len(drafts),'draft_stage_cases':3*len(drafts),'drafts':drafts,'dsl_lines':lines,'source_files':{n:hashlib.sha256((L/n).read_bytes()).hexdigest() for n in ['oracle.py','codec.py','common.py']}})
put('documentation-scope.json',{'date':'2026-10-24','source':'https://vuejs.org/api/composition-api-helpers#useid','retrieval':'Context7 resolve/query','scope':'useId in setup, stable IDs across SSR/hydration; not inside computed','full_documentation_read':False,'dependency_versions_changed':False})
print({'rule_cases':len(rules),'draft_cases':len(drafts),'draft_stage_cases':3*len(drafts),'neural_forwards':0})
