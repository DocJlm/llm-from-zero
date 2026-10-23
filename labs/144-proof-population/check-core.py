"""Meaningful falsification cases and end-to-end recovery. Standard library only."""
import argparse,ast,builtins,copy,json,random,shutil,subprocess,sys
from pathlib import Path
from fractions import Fraction
from common import canonical,digest,read,read_lines,write,new_output,file_sha
from kernel import verify,poly,semantic_key
from proposal import construct,materialize,signature
from dataset import check,generate
from public_data import load_public
from providers import validate_judgment,aggregate,verify_sample
from search_engine import DEFAULT,run,envelope,validate_checkpoint
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);p.add_argument('--scratch',required=True);a=p.parse_args();out=new_output(a.out);scratch=new_output(a.scratch);data=Path(a.data)
report={'passed':False,'mode':'rules','groups':{}};groups=report['groups']
def reject(fn):
 try:fn()
 except (ValueError,KeyError,TypeError,IndexError):return True
 raise AssertionError('Invalid input accepted')
groups['dataset']=check(data);problems,metadata,identity=load_public(data)
def value(e,n):
 op=e[0]
 if op=='int':return e[1]
 if op=='var':return n
 if op=='add':return value(e[1],n)+value(e[2],n)
 if op=='mul':return value(e[1],n)*value(e[2],n)
 if op=='neg':return -value(e[1],n)
 return value(e[1],n+e[2] if op=='shift' else e[2])
evaluations=0
for task in problems:
 for n in [-2,0,1,3]:
  if task['kind']=='ring':assert value(task['left'],n)==value(task['right'],n)
  else:assert value(task['closed'],0)==task['base'] and value(task['closed'],n+1)-value(task['closed'],n)==value(task['increment'],n)
  evaluations+=1
groups['direct_integer_substitution']={'cases':evaluations,'scope':'Independent arithmetic crosscheck, not the proof decision'}
task=problems[0];cert=construct(task);assert verify(task,cert)['accepted'];negative=[]
def cert_bad(name,edit):
 c=copy.deepcopy(cert);edit(c);result=verify(task,c);assert not result['accepted'];negative.append({'name':name,'result':result})
cert_bad('boolean_coefficient',lambda c:c['steps'][0].update(coefficients=[[0,True]]))
cert_bad('duplicate_degree',lambda c:c['steps'][0].update(coefficients=[[0,1],[0,2]]))
cert_bad('zero_coefficient_entry',lambda c:c['steps'][0].update(coefficients=[[0,0]]))
cert_bad('too_large_degree',lambda c:c['steps'][0].update(coefficients=[[9,1]]))
cert_bad('wrong_intermediate_correct_endpoints',lambda c:c.update(materialize(task,'wrong_coefficient')))
cert_bad('cycle',lambda c:c['steps'][0].update(inputs=['s0']))
cert_bad('future_reference',lambda c:next(s for s in c['steps'] if s['inputs']).update(inputs=['z999','z998']))
cert_bad('duplicate_id',lambda c:c['steps'][1].update(id=c['steps'][0]['id']))
cert_bad('empty_steps',lambda c:c.update(steps=[]))
cert_bad('unknown_rule',lambda c:c['steps'][0].update(rule='divide'))
cert_bad('missing_conclusion',lambda c:c.update(conclusions={'kind':'ring'}))
cert_bad('different_problem',lambda c:c.update(problem_sha256='0'*64))
cert_bad('wrong_conclusion_kind',lambda c:c['conclusions'].update(kind='induction'))
cert_bad('extra_schema_field',lambda c:c.update(trusted=True))
cert_bad('overlong_style',lambda c:c.update(style='x'*4097))
false={'id':'P9998','kind':'ring','domain':'Z','left':['int',1],'right':['int',2]};assert not verify(false,construct(false))['accepted']
trap=['int',1]
for k in range(4):trap=['mul',trap,['add',['var'],['int',-k]]]
sample_trap={'id':'P9997','kind':'ring','domain':'Z','left':trap,'right':['int',0]}
assert all(value(trap,n)==0 for n in range(4)) and value(trap,4)==24 and not verify(sample_trap,construct(sample_trap))['accepted']
ind=next(p for p in problems if p['kind']=='induction');badind=copy.deepcopy(ind);badind['base']=1;assert not verify(badind,construct(badind))['accepted']
bad_domain=copy.deepcopy(ind);bad_domain['domain']='Z';assert not verify(bad_domain,construct(bad_domain))['accepted']
groups['kernel_rejections']={'certificate_cases':negative,'false_statement':True,'finite_sampling_trap':True,'bad_induction_base':True,'induction_domain_restriction':True}
same=copy.deepcopy(cert);same['style']='Verified. '*100
for s in same['steps']:
 s['id']='x'+s['id'][1:];s['inputs']=['x'+x[1:] for x in s['inputs']]
same['conclusions']={k:('x'+v[1:] if k!='kind' else v) for k,v in same['conclusions'].items()};assert verify(task,same)['accepted'] and signature(same)==signature(cert)
padding=copy.deepcopy(cert);padding['steps'].append({'id':'z999','rule':'int','inputs':[],'expression':['int',0],'coefficients':[]});assert verify(task,padding)['accepted'] and signature(padding)==signature(cert)
expanded=construct(task,True);assert verify(task,expanded)['accepted'] and signature(expanded)!=signature(cert)
groups['proof_identity']={'rename_style_and_unused_padding_deduplicated':True,'expanded_route_distinct':True,'distinct_does_not_mean_independent':True}
good=verify_sample(task,cert,'endpoint','J0',random.Random(144));assert good['score']==1
judgment_cases=[]
for label,x in [('nan',float('nan')),('inf',float('inf')),('bool',True),('below',-0.1),('above',1.1)]:
 j=copy.deepcopy(good);j['score']=x;reject(lambda:validate_judgment(j));judgment_cases.append(label)
reject(lambda:aggregate([],'min'));reject(lambda:aggregate([good,good],'min'))
j=copy.deepcopy(good);j['verdict']='has_errors';reject(lambda:validate_judgment(j))
low=copy.deepcopy(good);low.update(judge_id='J1',score=.25,verdict='has_errors',errors=[{'step':0,'code':'coefficient','reason':'low teacher'}]);ag=aggregate([good,low],'min');assert ag['critique']==low and ag['fitness']==.25
tie=copy.deepcopy(low);tie['judge_id']='J2';assert aggregate([low,tie],'min')['critique']['judge_id']=='J1'
groups['judge_contracts']={'rejected_scores':judgment_cases,'empty_duplicate_and_contradictory_rejected':True,'paired_min_critique_and_stable_tie':True}
# Dataset hash alone is insufficient: regenerate semantics after adversarial rehash.
mut=scratch/'rehash-data';shutil.copytree(data,mut);rows=read_lines(mut/'metadata.jsonl');rows[0]['split']='test';(mut/'metadata.jsonl').write_text(''.join(canonical(x)+'\n' for x in rows),encoding='utf8');manifest=read(mut/'MANIFEST.json');manifest['files']['metadata.jsonl']=file_sha(mut/'metadata.jsonl');(mut/'MANIFEST.json').write_text(canonical(manifest),encoding='utf8');reject(lambda:check(mut));groups['rehash_does_not_bypass_split_contract']=True
# Freeze configuration for a nontrivial two-round recovery run.
chosen=[p for p,m in zip(problems,metadata) if m['split']=='test'][:4];config=copy.deepcopy(DEFAULT);config.update(early_stop=False,profiles=['length','keyword'])
full=run(chosen,identity,config);paused=run(chosen,identity,config,stop_after_round=1);resumed=run(chosen,identity,config,checkpoint=copy.deepcopy(paused));assert canonical(full)==canonical(resumed)
assert paused['payload']['phase']=='paused' and full['payload']['phase']=='finished' and any(t['rounds'] for t in full['payload']['problems'])
write(out/'full-checkpoint.json',full);write(out/'paused-checkpoint.json',paused);write(out/'resumed-checkpoint.json',resumed);write(out/'resume-config.json',config)
groups['round_boundary_recovery']={'byte_canonical_equal':True,'calls':len(full['payload']['requests']),'candidates':sum(len(t['archive']) for t in full['payload']['problems']),'units':full['payload']['spent_units'],'no_mid_request_resume_claim':True}
bad_states=[]
def badcp(name,edit,rehash=True):
 cp=copy.deepcopy(paused);edit(cp['payload'])
 if rehash:cp=envelope(cp['payload'])
 reject(lambda:validate_checkpoint(cp,chosen,identity,config));bad_states.append(name)
badcp('payload_digest',lambda s:s.update(spent_units=s['spent_units']+1),False)
badcp('changed_source',lambda s:s.update(source_sha256='0'*64))
badcp('changed_dataset',lambda s:s.update(data_identity='0'*64))
badcp('changed_config',lambda s:s['config'].update(initial=True))
badcp('missing_rng',lambda s:s.pop('rng_state'))
badcp('bad_rng',lambda s:s.update(rng_state=[0,[],None]))
badcp('pending_midrequest',lambda s:s.update(pending=['x']))
badcp('changed_units',lambda s:s.update(spent_units=1))
badcp('duplicate_request',lambda s:s['requests'].append(copy.deepcopy(s['requests'][0])))
badcp('changed_output',lambda s:s['requests'][0]['output'].update(style='tampered'))
badcp('changed_candidate',lambda s:s['problems'][0]['archive'][0]['certificate'].update(style='tampered'))
badcp('self_parent',lambda s:s['problems'][0]['archive'][0].update(parent=s['problems'][0]['archive'][0]['id']))
badcp('changed_selected',lambda s:s['problems'][0].update(selected='absent'))
badcp('changed_fitness',lambda s:s['problems'][0]['archive'][0].update(fitness=.123))
badcp('missing_verify',lambda s:s['problems'][0]['archive'][0]['verification_requests'].pop())
reject(lambda:run(chosen,identity,config,checkpoint=full));bad_states.append('resume_terminal')
groups['bad_checkpoints']={'cases':bad_states,'count':len(bad_states),'scope':'Integrity and structural checks, not authentication of an adversarially rewritten entire history'}
small=copy.deepcopy(config);small['token_budget']=1;budget=run(chosen[:1],identity,small);assert len(budget['payload']['requests'])==1 and budget['payload']['spent_units']>1 and budget['payload']['problems'][0]['selected'] is None
groups['budget']={'last_completed_request_charged':True,'no_fake_complete_candidate':True,'overshoot_units':budget['payload']['spent_units']-1}
variants=[]
for selection in ['paper_top4_always','blog_perfect_else_top4']:
 for aggregation in ['single','mean','min']:
  conf=copy.deepcopy(DEFAULT);conf.update(selection=selection,aggregate=aggregation,profiles=['endpoint','endpoint']);s=run(chosen[:1],identity,conf);validate_checkpoint(s,chosen[:1],identity,conf);variants.append({'selection':selection,'aggregate':aggregation,'phase':s['payload']['phase'],'calls':len(s['payload']['requests'])})
groups['protocol_variants']=variants
# Seal private modules and remove private data files for actual subprocess execution.
public=scratch/'public-only';public.mkdir()
for name in ['problems.jsonl','metadata.jsonl','MANIFEST.json']:shutil.copyfile(data/name,public/name)
guard="""import builtins,sys,json
real=builtins.__import__
def sealed(name,*args,**kw):
 if name.split('.')[0] in {'kernel','dataset'}:raise RuntimeError('oracle module access')
 return real(name,*args,**kw)
builtins.__import__=sealed
from public_data import load_public
from search_engine import run,DEFAULT
p,m,i=load_public(sys.argv[1]);r=run(p[:1],i,DEFAULT);print(r['payload']['phase'])
"""
process=subprocess.run([sys.executable,'-B','-X','utf8','-c',guard,str(public.resolve())],cwd=Path(__file__).parent,capture_output=True,text=True);assert process.returncode==0 and 'finished' in process.stdout
groups['oracle_separation']={'private_files_absent':True,'kernel_and_dataset_imports_blocked':True,'subprocess_exit':process.returncode,'stdout':process.stdout.strip()}
report['passed']=True;report['neural_model_runs']=0;report['generation_API_calls']=0;write(out/'results.json',report);print({k:v for k,v in report.items() if k!='groups'})
