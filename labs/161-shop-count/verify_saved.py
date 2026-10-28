"""Independent saved-corpus/rule verification; does not import corpus/rules/mechanisms."""
import argparse,sys
from pathlib import Path
from common import ROOT,SOURCE_FILES,OUTPUT_FILES,BASELINES,require,read,rows,identity,digest,keys,integer,same,canonical
from oracle import interpret,answer
CONFIG={'schema':'shop-count-config-v1','seed':161,'vocab_size':33,'predicates':['open','parcel','both','xor'],
 'splits':[{'name':name,'N':ns,'worlds_per_cell':n} for name,ns,n in [('train',[4,8],256),('validation',[4,8],32),('test',[4,8],32),('OOD',[12,16],32)]],
 'changes':['relevant','irrelevant']}
MEMBERS=[{2,3},{1,3},{3},{1,2}]
def verify(out,freeze=True):
 require(__debug__,'optimized Python is unsupported');require(out.is_dir(),'output directory missing')
 same(sorted(p.name for p in out.iterdir()),sorted(OUTPUT_FILES+['manifest.json']),'exact output files')
 require(all(p.is_file() and not p.is_symlink() for p in out.iterdir()),'output file type')
 m=read(out/'manifest.json');keys(m,['schema','sources','outputs','environment','scope'],'manifest')
 same(m['schema'],'shop-count-run-v1','schema');same(m['sources'],{n:identity(ROOT/n) for n in SOURCE_FILES},'sources')
 same(m['outputs'],{n:identity(out/n) for n in OUTPUT_FILES},'outputs')
 keys(m['environment'],['python','implementation','device'],'environment')
 require(all(type(x) is str and x for x in m['environment'].values()),'environment values');same(m['environment']['device'],'cpu','device')
 same(m['scope'],{'trained_model_calls':0,'training_steps':0,'GPU_calls':0,'network_calls':0,'toy_SwiGLU_formula_evaluations':4},'scope')
 same(read(ROOT/'config.json'),CONFIG,'fixed configuration')
 problems=rows(out/'problems.jsonl');answers=rows(out/'answers.jsonl');worlds=rows(out/'worlds.jsonl');predictions=rows(out/'predictions.jsonl')
 same([len(problems),len(answers),len(worlds),len(predictions)],[5632,5632,2816,22528],'record counts')
 schedule=[(s['name'],n,p,c,q) for s in CONFIG['splits'] for n in s['N'] for p in range(4) for c in CONFIG['changes'] for q in range(2) for _ in range(s['worlds_per_cell']//4)]
 seen=set();seen_pairs=set();truth={};parsed={};membership={}
 for wi,(w,(split,n,pred,change,query)) in enumerate(zip(worlds,schedule)):
  wid=f'w{wi:04d}';ids=[wid+'-0',wid+'-1'];changed_zone=query if change=='relevant' else 1-query
  keys(w,['id','split','N','predicate','change','query_zone','changed_zone','changed_shop','ids','pair_sha256'],'world')
  integer(w['changed_shop'],0,n-1,'changed shop')
  same(w,{'id':wid,'split':split,'N':n,'predicate':pred,'change':change,'query_zone':query,'changed_zone':changed_zone,
    'changed_shop':w['changed_shop'],'ids':ids,'pair_sha256':w['pair_sha256']},'world schedule')
  pair=problems[2*wi:2*wi+2];hashes=[]
  for v,(p,sid) in enumerate(zip(pair,ids)):
   keys(p,['id','world','split','variant','tokens','input_sha256'],'problem')
   same({k:p[k] for k in ['id','world','split','variant']},{'id':sid,'world':wid,'split':split,'variant':v},'membership')
   parsed[sid]=interpret(p['tokens']);actual=parsed[sid]
   same([actual['N'],actual['query_zone'],actual['predicate']],[n,query,pred],'question contract')
   h=digest(p['tokens']);same(p['input_sha256'],h,'input hash');require(h not in seen,'duplicate input');seen.add(h);hashes.append(h)
   same(answers[2*wi+v],{'id':sid,**answer(p['tokens'])},'independent answer');truth[sid]=actual['answer_token'];membership[sid]=w
  delta=[i for i,(a,b) in enumerate(zip(pair[0]['tokens'],pair[1]['tokens'])) if a!=b]
  same(delta,[parsed[ids[0]]['flag_positions'][changed_zone][w['changed_shop']]],'single controlled flag change')
  if change=='relevant':require(abs(truth[ids[0]]-truth[ids[1]])==1,'relevant answer change')
  else:same(truth[ids[0]],truth[ids[1]],'irrelevant answer invariance')
  h=digest(sorted(hashes));same(w['pair_sha256'],h,'pair hash');require(h not in seen_pairs,'duplicate pair');seen_pairs.add(h)
 values={}
 for i,p in enumerate(predictions):
  name=BASELINES[i//len(problems)];sid=problems[i%len(problems)]['id'];x=parsed[sid]
  keys(p,['id','baseline','prediction'],'prediction');same([p['id'],p['baseline']],[sid,name],'prediction order')
  integer(p['prediction'],16,32,'prediction count token')
  query=x['query_zone'];pred=x['predicate'];selected=x['zones'][1-query if name=='wrong-zone' else query]
  if name=='first-half':selected=selected[:x['N']//2]
  if name=='always-open':pred=0
  expected=16+len([value for value in selected if value in MEMBERS[pred]])
  same(p['prediction'],expected,'independent rule outcome');values[name,sid]=expected
 metrics=[]
 groups=[('all',None,None,None)]+[(s['name'],n,p,c) for s in CONFIG['splits'] for n in s['N'] for p in range(4) for c in CONFIG['changes']]
 for name in BASELINES:
  for split,n,pred,change in groups:
   chosen=[w for w in worlds if split=='all' or (w['split'],w['N'],w['predicate'],w['change'])==(split,n,pred,change)]
   ids=[sid for w in chosen for sid in w['ids']];correct=sum(values[name,sid]==truth[sid] for sid in ids)
   both=sum(all(values[name,sid]==truth[sid] for sid in w['ids']) for w in chosen)
   stable=sum(values[name,w['ids'][0]]==values[name,w['ids'][1]] for w in chosen)
   metrics.append({'baseline':name,'split':split,'N':n,'predicate':pred,'change':change,'examples':len(ids),'correct':correct,'wrong':len(ids)-correct,
    'accuracy':correct/len(ids),'worlds':len(chosen),'pairs_correct':both,'pair_accuracy':both/len(chosen),'same_prediction_pairs':stable})
 same(read(out/'scores.json'),{'kind':'deterministic_rules_not_neural_scores','rows':metrics},'all score fields')
 full=next(x for x in metrics if x['baseline']=='full' and x['split']=='all');require(full['correct']==5632 and full['pairs_correct']==2816,'exact oracle baseline')
 generation=read(out/'generation.json');keys(generation,['seed','attempts','duplicate_attempts','worlds','examples'],'generation')
 integer(generation['attempts'],2816,100000,'attempts');same(generation,{'seed':161,'attempts':generation['attempts'],'duplicate_attempts':generation['attempts']-2816,'worlds':2816,'examples':5632},'generation accounting')
 expected=read(ROOT/'expected.json')
 if freeze:
  keys(expected,['schema','data_files','mechanisms'],'expected fixture');same(expected['schema'],'shop-count-expected-v1','expected schema')
  same({n:identity(out/n) for n in ['problems.jsonl','answers.jsonl','worlds.jsonl','generation.json']},expected['data_files'],'frozen data identity')
  same(read(out/'mechanisms.json'),expected['mechanisms'],'frozen mechanism contract')
 return {'passed':True,'worlds':2816,'independent_answers':5632,'independent_rule_predictions':22528,'score_rows':len(metrics),
  'frozen_checked':freeze,'source_files':len(SOURCE_FILES),'totals':[x for x in metrics if x['split']=='all']}
if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('output',type=Path)
 try:print(canonical(verify(parser.parse_args().output)))
 except (ValueError,OSError,KeyError,TypeError,IndexError) as e:print('REJECTED:',e,file=sys.stderr);sys.exit(1)
