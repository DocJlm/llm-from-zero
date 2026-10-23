"""Controlled protocol tests only; synthetic role outputs never count as neural evidence."""
import argparse,copy,math
from pathlib import Path
from runtime import read,write,new_output,digest,require
from public_data import load_public
from proposal import construct,materialize
from kernel import verify
from online_common import envelope,online_identity
from online_engine import DEFAULT,run,validate_checkpoint
import online_contracts as contract
import codec
class Fixture:
 def __init__(self,all_accept=False):
  self.metadata={'mode':'controlled_fixture','all_accept':all_accept,'notice':'Oracle-driven test double; zero neural calls'};self.all_accept=all_accept
 def run(self,request):
  inp=request['input'];role=request['role'];prefix=request['prefix_tokens'];problem=inp['problem']
  if role=='rank':
   left=contract.SCORES[verify(problem,inp['left'])['verdict']];right=contract.SCORES[verify(problem,inp['right'])['verdict']];label=0 if left>right else 1 if right>left else 2;scores=[-2.,-2.,-2.];scores[label]=-.1;m=max(scores);probs=[math.exp(v-m) for v in scores];probs=[v/sum(probs) for v in probs]
   return {'kind':'three_label_sequence_likelihood','label_logprobs':scores,'label_probabilities':probs,'label':label,'input_tokens':len(prefix)*3,'output_tokens':6,'transformer_input_tokens':3*(min(256,len(prefix))+min(256,len(prefix)+1)),'tokenizer_sha256':codec.IDENTITY}
  if role=='generate':
   i=int(request['id'].split('/init/')[1].split('/')[0]);target=materialize(problem,['correct','expanded','wrong_coefficient','missing_conclusion'][i%4]);stage='G'
  elif role=='verify':
   truth=verify(problem,inp['candidate']);target={'verdict':'no_errors','errors':[]} if self.all_accept else {'verdict':truth['verdict'],'errors':truth['errors']};stage='V'
  elif role=='rewrite':target=construct(problem,expanded=True);stage='F'
  else:
   edits=inp['allowed_edits'];gold=construct(problem);edit=edits[0] if edits else {'field':'unauthorized','step':None};i=edit['step'];field=edit['field'];value=gold[field] if i is None and field in gold else gold['steps'][i][field] if i is not None else None;target={**edit,'value':value};stage='F'
  tokens,_=codec.response(target,stage);return {'tokens':tokens,'old_logprobs':[-1.]*len(tokens),'input_tokens':len(prefix),'output_tokens':len(tokens),'transformer_input_tokens':sum(min(256,len(prefix)+i) for i in range(len(tokens))),'terminated':True,'tokenizer_sha256':codec.IDENTITY,'context_policy':'last256tokens; full output retained'}
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);a=p.parse_args();problems,meta,identity=load_public(a.data);chosen=[p for p,m in zip(problems,meta) if m['split']=='test'][:1];problem=chosen[0];groups={}
 # One exact repair; modifying any other field, step, binding or boolean index is rejected.
 parent=materialize(problem,'wrong_coefficient');truth=verify(problem,parent);critique={'decoded':{'verdict':truth['verdict'],'errors':truth['errors']},'score':.25,'status':'parsed','error':None};edit=contract.allowed_edits(parent,critique)[0];gold=construct(problem);operation={**edit,'value':gold['steps'][edit['step']][edit['field']]};before=copy.deepcopy(parent);fixed=contract.patch(parent,operation,critique,problem);assert verify(problem,fixed)['accepted'] and parent==before
 rejections=[]
 def reject(name,fn):
  try:fn()
  except (ValueError,TypeError,KeyError,IndexError):rejections.append(name)
  else:raise AssertionError('Accepted '+name)
 reject('wrong_field',lambda:contract.patch(parent,{**operation,'field':'style'},critique,problem))
 reject('wrong_step',lambda:contract.patch(parent,{**operation,'step':edit['step']+1},critique,problem))
 reject('boolean_step',lambda:contract.patch(parent,{**operation,'step':False},critique,problem))
 reject('boolean_coefficient',lambda:contract.patch(parent,{**operation,'value':[[0,True]]},critique,problem))
 reject('extra_operation',lambda:contract.patch(parent,{**operation,'extra':1},critique,problem))
 reject('missing_parent',lambda:contract.patch(None,operation,critique,problem))
 reject('unparsed_judge',lambda:contract.patch(parent,operation,{'decoded':None},problem))
 reject('binding_change',lambda:contract.patch(parent,{'field':'problem_sha256','step':None,'value':'0'*64},{'decoded':{'errors':[{'code':'goal','step':None}]}},problem))
 assert parent==before;groups['transactional_PATCH']={'rejections':rejections.copy(),'exact_checked_teacher_repair':True,'parent_unchanged':True}
 deep={'tokens':codec.encode_text('['*1500+'0'+']'*1500)+[codec.EOS]}
 assert len(deep['tokens'])<=4096 and contract.parse_certificate(deep,problem)['status']=='rejected' and contract.parse_judge(deep)['status']=='rejected' and contract.parse_patch(deep,parent,critique,problem)['status']=='rejected'
 groups['deep_JSON']={'nesting':1500,'tokens':len(deep['tokens']),'G_V_PATCH_rejected_without_crash':True}
 # Surface changes and dependency IDs do not create independent proof identities.
 cert=construct(problem);renamed=copy.deepcopy(cert);mapping={s['id']:'renamed'+str(i) for i,s in enumerate(cert['steps'])}
 for step in renamed['steps']:step['id']=mapping[step['id']];step['inputs']=[mapping[x] for x in step['inputs']]
 renamed['conclusions']={k:v if k=='kind' else mapping[v] for k,v in renamed['conclusions'].items()};renamed['style']='arbitrary text'
 assert contract.proof_signature(cert,[])==contract.proof_signature(renamed,[]);groups['proof_identity']={'renaming_and_style_ignored':True}
 # Balance long candidates so a suffix-only window cannot remove the left side.
 rank_input={'problem':problem,'left':{'head':'LEFTSTART','body':'x'*3000,'tail':'LEFTEND'},'right':{'head':'RIGHTSTART','body':'y'*3000,'tail':'RIGHTEND'}}
 prefix=contract.prompt('rank',rank_input);decoded=codec.decode(prefix[1:-1]);assert len(prefix)<=256 and 'LEFT:' in decoded and 'RIGHT:' in decoded and 'LEFTEND' in decoded and 'RIGHTEND' in decoded
 groups['rank_context']={'tokens':len(prefix),'both_sides_head_tail_represented':True,'limitation':'Middle content is intentionally omitted, full input kept in ledger'}
 config=copy.deepcopy(DEFAULT);config.update(generation_tokens=4096,verifier_tokens=4096,refine_tokens=4096,early_stop=False,token_budget=10**8)
 full=run(chosen,identity,config,Fixture());paused=run(chosen,identity,config,Fixture(),stop_after_round=1);resumed=run(chosen,identity,config,Fixture(),paused);assert resumed==full;validate_checkpoint(full,chosen,identity,config,Fixture().metadata)
 initial=run(chosen,identity,config,Fixture(),stop_after_round=0);assert run(chosen,identity,config,Fixture(),initial)==full
 groups['round_recovery']={'round1_plus_resume_exact':True,'initialization_plus_resume_exact':True,'requests':len(full['payload']['requests']),'scope':'Controlled fixture; neural execution separately checked'}
 out=new_output(a.out);write(out/'fixture-full.json',full);write(out/'fixture-paused.json',paused)
 cases=[]
 def bad(name,mutate,rehash=True):
  cp=copy.deepcopy(paused);mutate(cp['payload'])
  if rehash:cp=envelope(cp['payload'])
  before_count=len(rejections);reject(name,lambda:validate_checkpoint(cp,chosen,identity,config,Fixture().metadata));assert len(rejections)==before_count+1;cases.append(name)
 bad('digest',lambda s:s.update(spent_tokens=0),False)
 bad('source',lambda s:s.update(online_source_sha256='0'*64));bad('data',lambda s:s.update(data_identity='0'*64));bad('config',lambda s:s['config'].update(seed=0));bad('model_dependency',lambda s:s['provider'].update(all_accept=True));bad('statement',lambda s:s['problems'][0].update(domain='N0'));bad('pending',lambda s:s.update(pending=['midrequest']));bad('duplicate_request',lambda s:s['requests'].append(copy.deepcopy(s['requests'][0])));bad('request_seed',lambda s:s['requests'][0]['request'].update(seed=1));bad('prefix',lambda s:s['requests'][0]['request']['prefix_tokens'].append(5));bad('raw_budget',lambda s:s['requests'][0]['raw'].update(input_tokens=1));bad('nonfinite_score',lambda s:s['requests'][0]['raw']['old_logprobs'].__setitem__(0,True));bad('early_EOS',lambda s:s['requests'][0]['raw']['tokens'].__setitem__(0,codec.EOS));bad('candidate_parent',lambda s:s['tasks'][0]['archive'][0].update(parent='self'));bad('candidate_proof',lambda s:s['tasks'][0]['archive'][0]['certificate'].update(style='tampered'));bad('fitness',lambda s:s['tasks'][0]['archive'][0].update(fitness=.123));bad('critique',lambda s:s['tasks'][0]['archive'][0].update(critique_index=99));bad('summary',lambda s:s['tasks'][0]['archive'][0]['summary'].update(steps=999));bad('round_snapshot',lambda s:s['tasks'][0]['rounds'][0]['frozen_summaries'].pop());bad('counter',lambda s:s.update(output_tokens=0));bad('phase',lambda s:s.update(phase='initializing'))
 groups['checkpoint_rejections']={'count':len(cases),'cases':cases,'scope':'Integrity/contracts; not authentication against fully reauthored history'}
 tiny=copy.deepcopy(config);tiny['token_budget']=1;budget=run(chosen,identity,tiny,Fixture());validate_checkpoint(budget,chosen,identity,tiny);assert len(budget['payload']['requests'])==1 and budget['payload']['spent_tokens']>1 and budget['payload']['tasks'][0]['archive']==[];groups['budget']={'charged_last_completed_call':True,'no_fake_completed_candidate':True,'overshoot':budget['payload']['spent_tokens']-1}
 variants=[]
 for selection in ['paper_top4_always','blog_perfect_else_top4']:
  for aggregation in ['single','mean','min']:
   c=copy.deepcopy(config);c.update(selection=selection,aggregate=aggregation,early_stop=True);r=run(chosen,identity,c,Fixture(True));validate_checkpoint(r,chosen,identity,c);variants.append({'selection':selection,'aggregate':aggregation,'stop':r['payload']['tasks'][0]['stop_reason'],'candidates':len(r['payload']['tasks'][0]['archive'])});assert r['payload']['tasks'][0]['stop_reason']=='two_distinct_perfect'
 groups['protocol_variants']=variants
 assert all(all(call['shown_left']!=call['shown_right'] for call in m['calls']) for m in full['payload']['tasks'][0]['tournament'])
 groups['rank_order_swap']={'matches':len(full['payload']['tasks'][0]['tournament']),'odd_votes':config['rank_votes'],'alternating_left_right':True}
 write(out/'results.json',{'passed':True,'groups':groups,'source_sha256':online_identity(),'neural_model_calls':0,'scope':'Controlled protocol fixtures and exact teacher check, not neural output evidence'});print({'passed':True,'groups':len(groups),'bad_checkpoints':len(cases)})
if __name__=='__main__':main()
