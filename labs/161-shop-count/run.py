"""Generate and score the fixed paired corpus; standard library only."""
import argparse,platform,sys
from pathlib import Path
from common import ROOT,SOURCE_FILES,OUTPUT_FILES,BASELINES,read,require,save,save_rows,identity,canonical
from corpus import generate
from oracle import answer
from rules import predict
from mechanisms import report
def run(out):
 require(__debug__,'optimized Python is unsupported');require(not out.exists(),'output already exists; choose a new directory')
 require(all((ROOT/n).is_file() for n in SOURCE_FILES),'source package incomplete')
 config=read(ROOT/'config.json');problems,worlds,generation=generate(config)
 answers=[{'id':p['id'],**answer(p['tokens'])} for p in problems]
 predictions=[{'id':p['id'],'baseline':name,'prediction':predict(p['tokens'],name)} for name in BASELINES for p in problems]
 truth={a['id']:a['answer_token'] for a in answers};values={(x['baseline'],x['id']):x['prediction'] for x in predictions}
 score=[]
 groups=[('all',None,None,None)]+[(s['name'],n,p,c) for s in config['splits'] for n in s['N'] for p in range(4) for c in config['changes']]
 for name in BASELINES:
  for split,n,pred,change in groups:
   chosen=[w for w in worlds if split=='all' or (w['split'],w['N'],w['predicate'],w['change'])==(split,n,pred,change)]
   ids=[sid for w in chosen for sid in w['ids']];right=sum(values[name,sid]==truth[sid] for sid in ids)
   both=sum(all(values[name,sid]==truth[sid] for sid in w['ids']) for w in chosen)
   stable=sum(values[name,w['ids'][0]]==values[name,w['ids'][1]] for w in chosen)
   score.append({'baseline':name,'split':split,'N':n,'predicate':pred,'change':change,'examples':len(ids),'correct':right,'wrong':len(ids)-right,
    'accuracy':right/len(ids),'worlds':len(chosen),'pairs_correct':both,'pair_accuracy':both/len(chosen),'same_prediction_pairs':stable})
 out.mkdir(parents=True)
 for name,data in [('problems',problems),('answers',answers),('worlds',worlds),('predictions',predictions)]:save_rows(out/(name+'.jsonl'),data)
 save(out/'scores.json',{'kind':'deterministic_rules_not_neural_scores','rows':score});save(out/'mechanisms.json',report());save(out/'generation.json',generation)
 manifest={'schema':'shop-count-run-v1','sources':{n:identity(ROOT/n) for n in SOURCE_FILES},'outputs':{n:identity(out/n) for n in OUTPUT_FILES},
  'environment':{'python':sys.version,'implementation':platform.python_implementation(),'device':'cpu'},
  'scope':{'trained_model_calls':0,'training_steps':0,'GPU_calls':0,'network_calls':0,'toy_SwiGLU_formula_evaluations':4}}
 save(out/'manifest.json',manifest)
 return {'output':str(out),'worlds':len(worlds),'examples':len(problems),'predictions':len(predictions),'score_rows':len(score),'generation':generation}
if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True)
 try:print(canonical(run(parser.parse_args().output)))
 except (ValueError,OSError,KeyError,TypeError) as e:print('REJECTED:',e,file=sys.stderr);sys.exit(1)
