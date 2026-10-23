import argparse,copy
from common import require,load_file,digest,new_dir,write_json
from oracle import solve
from scoring import score
import codec
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);a=p.parse_args();public,_=load_file(a.data,'public-problems.jsonl');answers,_=load_file(a.data,'answers.jsonl');selected=[r for r in public if r['split']=='test'][:6];rows=[]
 for row in selected:
  truth=solve(row['prompt'])
  for mode in ['fast','trace']:rows.append({'id':row['id'],'request_id':row['id']+'/'+mode,'mode':mode,'prompt_sha256':digest(row['prompt']),'tokens':codec.target(mode,truth['answer'],truth['certificate']),'trusted_prefix':[],'termination':'eos'})
 payload={'kind':'fixture146-v1','origin':'controlled_protocol_fixture','complete':True,'settings':{'split':'test','limit':6,'modes':'both','prefill':'none','max_new':128},'rows':rows};perfect=score(payload,public,answers,True);require(perfect['correct']==12 and perfect['by_mode']['fast']['certificate_valid'] is None and perfect['by_mode']['trace']['certificate_valid']==6,'Reference scoring')
 altered=copy.deepcopy(payload);altered['rows'][0]['tokens']=[codec.EOS];one=score(altered,public,answers,True);require(one['correct']==11 and one['total_requests']==12 and one['paired']['questions']==6 and one['paired']['accuracy_difference_trace_minus_fast']==1/6,'Malformed output changed denominator')
 badcert=copy.deepcopy(payload);badcert['rows'][1]['tokens']=codec.target('trace',solve(selected[0]['prompt'])['answer'],'r=999');separate=score(badcert,public,answers,True);require(separate['correct']==12 and separate['by_mode']['trace']['certificate_valid']==5,'Answer/certificate conflated')
 rejections=[]
 for name,mutate in [('missing_output',lambda x:x['rows'].pop()),('duplicate_request',lambda x:x['rows'].__setitem__(1,x['rows'][0])),('untrusted_prefill',lambda x:x['rows'][0].update(trusted_prefix=[codec.ANSWER_OPEN])),('incomplete_run',lambda x:x.update(complete=False))]:
  b=copy.deepcopy(payload);mutate(b)
  try:score(b,public,answers,True);raise AssertionError(name)
  except ValueError as e:rejections.append({'case':name,'error':str(e)})
 try:score(payload,public,answers);raise AssertionError('Fixture accepted as model result')
 except ValueError:pass
 out=new_dir(a.out);r={'passed':True,'controlled_fixture_perfect':perfect,'one_invalid_output':one,'answer_certificate_separation':separate,'rejections':rejections,'fixture_requires_explicit_test_flag':True,'models_run':0};write_json(out/'results.json',r);print({'passed':True,'fixtures_are_not_neural_outputs':True})
if __name__=='__main__':main()
