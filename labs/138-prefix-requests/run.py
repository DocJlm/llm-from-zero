"""Original deterministic arithmetic, not MiniMax training or measured hardware time."""
from pathlib import Path
from fractions import Fraction as F
import argparse,hashlib,itertools,json,platform,sys

def finite_schedule(durations,window):
 if not durations or any(type(x) is not int or x<1 for x in durations):raise ValueError('positive integer synthetic durations required')
 if type(window) is not int or not 1<=window<=len(durations):raise ValueError('bad window')
 pending=set(range(len(durations)));time=0;rows=[]
 while pending:
  head=min(pending);eligible=[i for i in pending if i<head+window];ready=[i for i in eligible if durations[i]<=time]
  if not ready:time=min(durations[i] for i in eligible);ready=[i for i in eligible if durations[i]<=time]
  selected=min(ready,key=lambda i:(durations[i],i));rows.append({'id':selected,'virtual_time':time,'oldest':head,'offset':selected-head});pending.remove(selected)
 return rows

def replacement_queue(n,window,limit,slow_duration):
 """N slots; one consumption means one version increment; fresh version at dispatch."""
 if type(n) is not int or n<1 or window is not None and (type(window) is not int or not 1<=window<=n):raise ValueError('bad queue')
 active={i:{'ready':slow_duration if i==n-1 else 1,'version':0} for i in range(n)};next_id=n;time=0;rows=[]
 for version in range(limit):
  head=min(active);eligible=[i for i in active if window is None or i<head+window];ready=[i for i in eligible if active[i]['ready']<=time]
  if not ready:time=min(active[i]['ready'] for i in eligible);ready=[i for i in eligible if active[i]['ready']<=time]
  selected=min(ready,key=lambda i:(active[i]['ready'],i));old=active.pop(selected)
  rows.append({'id':selected,'virtual_time':time,'oldest':head,'offset':selected-head,'version_before_update':version,'rollout_version':old['version'],'lag':version-old['version']})
  active[next_id]={'ready':time+1,'version':version+1};next_id+=1
 return rows,active

def attention_feature(prefix):
 # One-dimensional causal uniform attention: q=k=0, v=token scalar; no learned model.
 return sum(map(F,prefix))/len(prefix)

def sample_terms(paths,prompt_length=2):
 terms=[]
 for sample_id,path in enumerate(paths):
  for t in range(prompt_length,len(path)):
   terms.append({'sample':sample_id,'prefix':tuple(path[:t]),'target':F(path[t]),'weight':F(1,len(paths)*(len(path)-prompt_length))})
 return terms

def loss_grad(terms,theta,features):
 loss=F(0);gradient=F(0)
 for r in terms:
  feature=features(r['prefix']);error=theta*feature-r['target'];loss+=r['weight']*error*error/2;gradient+=r['weight']*error*feature
 return loss,gradient

def check():
 # Exhaust all durations1..3 for five fixed tasks and all five windows.
 finite=[]
 for durations in itertools.product([1,2,3],repeat=5):
  for w in range(1,6):
   rows=finite_schedule(durations,w);ids=[r['id'] for r in rows]
   assert sorted(ids)==list(range(5)) and len(set(ids))==5
   assert all(0<=r['offset']<w and r['virtual_time']>=durations[r['id']] for r in rows)
   assert [r['virtual_time'] for r in rows]==sorted(r['virtual_time'] for r in rows)
   if w==1:assert ids==list(range(5))
   if w==5:assert ids==sorted(range(5),key=lambda i:(durations[i],i))
   finite.append({'durations':durations,'window':w,'order':ids,'times':[r['virtual_time'] for r in rows]})
 example=[9,1,9,1,9,1,9,1];samples=[]
 for w in [1,2,4,8]:
  rows=finite_schedule(example,w);first=rows[:4];samples.append({'window':w,'rows':rows,'first_four_short_fraction':str(F(sum(example[r['id']]==1 for r in first),4)),'first_batch_ready_virtual_time':first[-1]['virtual_time']})
 assert [r['first_four_short_fraction'] for r in samples]==['1/2','1/2','3/4','1']
 # Bound is conditional on this explicitly defined replacement/update model.
 lag_cases=[]
 for n in range(1,10):
  for w in range(1,n+1):
   rows,_=replacement_queue(n,w,4*n+4,10000);held=next(r for r in rows if r['id']==n-1)
   assert held['lag']==n+w-2 and max(r['lag'] for r in rows)<=n+w-2
   assert max(r['offset'] for r in rows)<=w-1
   lag_cases.append({'slots':n,'window':w,'bound_n_plus_w_minus_2':n+w-2,'held_job':held,'max_lag':max(r['lag'] for r in rows)})
 greedy,active=replacement_queue(8,None,50,10000);assert 7 in active and len(greedy)==50 and all(r['id']!=7 for r in greedy)
 # Exact per-sample objective comparison, including identical prefixes with distinct targets/weights.
 tree_cases=[]
 for a,b,c,d in [(2,3,7,11),(1,4,6,8),(3,2,9,5),(2,8,4,13)]:
  paths=[(a,b,5),(a,b,c),(a,b,c,d),(a,13,c)]
  terms=sample_terms(paths);cache={r['prefix']:attention_feature(r['prefix']) for r in terms}
  for theta in [F(-1),F(0),F(1,2),F(2)]:
   reference=loss_grad(terms,theta,attention_feature);shared=loss_grad(terms,theta,cache.__getitem__);assert reference==shared
   eps=F(1,10000);fd=(loss_grad(terms,theta+eps,cache.__getitem__)[0]-loss_grad(terms,theta-eps,cache.__getitem__)[0])/(2*eps);assert fd==reference[1]
   unique={}
   for r in terms:unique.setdefault((r['prefix'],r['target']),r)
   dedup=loss_grad(list(unique.values()),theta,cache.__getitem__);assert dedup!=reference
   # A flat causal concatenation leaks sibling nodes into a later branch.
   polluted=dict(cache);polluted[(a,b,c)]=attention_feature((a,b,5,c))
   wrong_mask=loss_grad(terms,theta,polluted.__getitem__)
   if theta!=0:assert wrong_mask!=reference
   tree_cases.append({'paths':paths,'theta':str(theta),'terms':len(terms),'distinct_loss_prefixes':len(cache),'reference_loss':str(reference[0]),'reference_gradient':str(reference[1]),'shared_exact':True,'finite_difference_exact':True,'wrong_dedup_loss':str(dedup[0]),'wrong_dedup_gradient':str(dedup[1]),'wrong_branch_mask_loss':str(wrong_mask[0]),'wrong_branch_mask_gradient':str(wrong_mask[1])})
 rewards=[F(1),F(0),F(2)];returns={}
 for gamma in [F(1),F(1,2),F(0)]:returns[str(gamma)]=[str(sum(gamma**(j-t)*rewards[j] for j in range(t,3))) for t in range(3)]
 assert returns['1/2']==['3/2','1','2'] and returns['1']==['3','2','2'] and returns['0']==['1','0','2']
 return {'passed':True,'scope':'Original exact/synthetic arithmetic. Virtual schedule times are inputs, not measured durations. No model, optimizer, distributed runtime or author Forge implementation.','finite_configurations':len(finite),'finite_rows':finite,'distribution_example':samples,'closed_loop_lag_cases':lag_cases,'unrestricted_greedy':{'consumed':50,'held_job_id':7,'held_rollout_version':0,'pending_lag_after50':50,'held_not_consumed':True,'rows':greedy},'tree_cases':tree_cases,'tree_scope':'Exact scalar uniform causal-attention features and per-sample squared loss/analytic derivative, not a neural-network training benchmark. Same context/position/mask/parameters/no stochasticity required.','reward_to_go':returns,'actual_model_forwards':0,'backward_calls':0,'optimizer_steps':0,'GPU_calls':0}

def main():
 if not __debug__:raise RuntimeError('run without -O')
 parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);args=parser.parse_args();assert not args.out.exists(),'output already exists'
 from queue_state import check_queue
 report=check();report['resumable_queue']=check_queue();args.out.mkdir(parents=True);data=(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode();(args.out/'results.json').write_bytes(data)
 provenance={'command':sys.orig_argv,'python':platform.python_version(),'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'results_sha256':hashlib.sha256(data).hexdigest(),'no_upstream_execution':True};(args.out/'provenance.json').write_text(json.dumps(provenance,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'passed':True,'finite_configurations':len(report['finite_rows']),'lag_cases':len(report['closed_loop_lag_cases']),'tree_cases':len(report['tree_cases']),'results_sha256':provenance['results_sha256']}))
if __name__=='__main__':main()
