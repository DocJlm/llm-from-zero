import argparse,copy
from common import require,new_dir,write_json,load_file,read_json,digest
from oracle import interpret
from sampling import requests,prompt_ids,cap
from resources import cache_bytes,resources
from scoring import score
import codec
from pathlib import Path
def fixture(public,identity,config,settings):
 selected=[r for r in public if r['split']==settings['split']];rows=[]
 for row in requests(selected,settings['limit'],settings['modes']):
  truth=interpret(row['prompt']);chosen='trace' if row['task'] in ['history','first-error','cross-ledger'] else 'short';tokens=codec.target(row['mode'],truth['answer'],truth['certificate'],chosen);p=codec.Parser(row['mode']).feed(tokens);length=len(prompt_ids(row))+len(tokens)-1;total=cache_bytes(config,length)['total_bytes'];rows.append({k:row[k] for k in ['id','world_id','split','task','mode','request_id']}|{'prompt_sha256':digest(row['prompt']),'tokens':tokens,'text':codec.display(tokens),'parse':p.finish(),'selected_mode':p.mode,'termination':'eos','input_tokens':len(prompt_ids(row)),'output_tokens':len(tokens),'output_cap':cap(row,tokens,settings),'cache':{'length':length,'cursor':length,'segment':0,'logical_bytes':total,'unique_storage_bytes':total,'unique_storages':8,'tensor_count':8,'nonempty_tensor_count':8}})
 return {'kind':'fixture147-v1','origin':'controlled_protocol_fixture','dataset_sha256':identity,'training_checkpoint_sha256':'fixture-not-model','model_sha256':'fixture-not-model','model_config':config,'settings':settings,'complete':True,'rows':rows}
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);a=p.parse_args();out=new_dir(a.out);public,identity=load_file(a.data,'public-problems.jsonl');answers,_=load_file(a.data,'answers.jsonl');config=read_json(Path(__file__).parent/'configs/hybrid.json');settings={'split':'test','limit':6,'modes':'all','max_new':160,'short_max':32,'budget_policy':'equal','seed':147,'temperature':.7,'device':'cpu','threads':1};payload=fixture(public,identity,config,settings);result=score(payload,public,answers,True);require(result['correct']==result['parseable']==18,'Positive fixture');require(result['by_mode']['short']['certificate_valid'] is None and result['by_mode']['auto']['selected_modes']=={'short':3,'trace':3},'Adaptive certificate denominator')
 errors=[]
 for name,change in [('incomplete',lambda p:p.update(complete=False)),('missing_row',lambda p:p['rows'].pop()),('duplicate_row',lambda p:p['rows'].__setitem__(1,p['rows'][0])),('wrong_prompt',lambda p:p['rows'][0].update(prompt_sha256='x')),('reported_parse_lie',lambda p:p['rows'][0]['parse'].update(answer='99')),('reported_tokens',lambda p:p['rows'][0].update(output_tokens=0)),('wrong_cap',lambda p:p['rows'][0].update(output_cap=10)),('fake_cache_bytes',lambda p:p['rows'][0]['cache'].update(logical_bytes=0))]:
  bad=copy.deepcopy(payload);change(bad)
  try:score(bad,public,answers,True)
  except ValueError as e:errors.append({'case':name,'error':str(e)})
  else:raise AssertionError('Bad fixture accepted: '+name)
 try:score(payload,public,answers)
 except ValueError:errors.append({'case':'fixture_without_opt_in','error':'rejected'})
 else:raise AssertionError('Fixture presented as real generation')
 def rewrite(p,index,tokens):
  row=requests([r for r in public if r['split']=='test'],6,'all')[index];sample=p['rows'][index];parser=codec.Parser(row['mode']).feed(tokens);length=len(prompt_ids(row))+len(tokens)-1;total=cache_bytes(config,length)['total_bytes'];sample.update(tokens=tokens,text=codec.display(tokens),parse=parser.finish(),selected_mode=parser.mode,output_tokens=len(tokens),termination='eos',cache={'length':length,'cursor':length,'segment':0,'logical_bytes':total,'unique_storage_bytes':total,'unique_storages':8,'tensor_count':8,'nonempty_tensor_count':8})
 bad_answer=copy.deepcopy(payload);rewrite(bad_answer,0,codec.target('short','99','x'));graded=score(bad_answer,public,answers,True);require(graded['correct']==17 and graded['parseable']==18,'Wrong answer must count in full denominator')
 bad_certificate=copy.deepcopy(payload);row=bad_certificate['rows'][1];rewrite(bad_certificate,1,codec.target('trace',row['parse']['answer'],'D0:0,0;D1:0,0'));graded=score(bad_certificate,public,answers,True);require(graded['correct']==18 and graded['by_mode']['trace']['certificate_valid']==5,'Correct answer does not validate a false certificate')
 malformed=copy.deepcopy(payload);rewrite(malformed,2,codec.encode('X')+malformed['rows'][2]['tokens'][1:]);graded=score(malformed,public,answers,True);require(graded['correct']==graded['parseable']==17 and graded['by_mode']['auto']['selected_modes']['invalid']==1,'Malformed auto must remain in denominator')
 # Split budget depends only on forced mode or the first generated auto token.
 split=copy.deepcopy(settings);split['budget_policy']='split';auto=requests([r for r in public if r['split']=='test'],1,'auto')[0]
 require(cap(auto,[codec.SHORT],split)==32 and cap(auto,[codec.TRACE],split)==160 and cap(auto,codec.encode('SHORT'),split)==160,'Visible auto selection budget')
 split_payload=fixture(public,identity,config,split);require(score(split_payload,public,answers,True)['correct']==18,'Split budget fixture')
 counts={}
 for p in sorted((Path(__file__).parent/'configs').glob('*.json')):
  c=read_json(p);r=resources(c,1,12);counts[p.stem]=r['parameters']
 require(counts=={'attention':732416,'dense-compute':296580,'dense-parameter':738948,'hybrid':740996,'state':743856},'Independent parameter arithmetic');require(cache_bytes(config,12)['total_bytes']==19968,'Cache arithmetic')
 report={'passed':True,'controlled_fixture_requests':18,'actual_model_calls':0,'strict_replay_refusals':errors,'negative_answer_certificate_protocol_fixtures':3,'adaptive_teacher_choices':{'short':3,'trace':3},'split_budget_from_visible_mode_only':True,'parameter_counts':counts,'world_bootstrap_scope':result['by_mode']['auto']['accuracy_world_interval']};write_json(out/'results.json',report);print(report)
if __name__=='__main__':main()
