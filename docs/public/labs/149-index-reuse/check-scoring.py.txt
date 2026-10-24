"""Synthetic scorer controls, never reported as model-generated task results."""
from pathlib import Path
import argparse,copy,json,hashlib,types
import codec,oracle,runtime_data,scoring
from common import require,output_dir,write_json,canonical
def main(data,out):
 out=output_dir(out);public,data_id=runtime_data.public(data);answers,_=runtime_data.load(data,'answers');rows=runtime_data.select(public,'test',0,'standard',1,'all');preds=[];gold={}
 for row in rows:
  g=oracle.solve(row['prompt']);gold[row['id']]=g;tokens=codec.target(g['answer'],g['evidence'],row['mode']);prefix=len(codec.prompt(row['prompt'],row['mode']));record_hits=[3+g['record_spans'][eid][0] for eid in g['evidence']];selected=record_hits+[i for i in range(prefix) if i not in record_hits];selected=selected[:16]
  preds.append({k:row[k] for k in ['id','world_id','split','kind','length','style','mode']}|{'output_ids':tokens,'finish_reason':'eos','trace':[{'output_index':n,'input_length':prefix+n,'token':token,'selected':[selected[:] for _ in range(6)]} for n,token in enumerate(tokens)],'raw_text':'SYNTHETIC SCORING CONTROL','pad_sampling_excluded':True})
 checks=[]
 def score(ps):return scoring.score_rows(public,answers,ps)
 def set_tokens(p,tokens):
  old=p['trace'][0];prefix=old['input_length'];p['output_ids']=tokens;p['trace']=[{'output_index':n,'input_length':prefix+n,'token':t,'selected':copy.deepcopy(old['selected'])} for n,t in enumerate(tokens)];p['finish_reason']='eos' if tokens and tokens[-1]==codec.EOS else 'limit'
 r=score(preds);require(r['overall']['answer_correct']==12 and r['overall']['format_valid']==12 and r['overall']['evidence_exact']==6 and r['overall']['NA_true_positive']==2,'Correct fixtures');checks.append('all12correct/sixproofs/twoNA')
 require(all(x['union_all_records_hit'] is True for x in r['items'] if x['union_all_records_hit'] is not None),'Evidence span offset');checks.append('record positions map with three-token prefix')
 # Correct answer with altered evidence remains answer-correct but certificate-wrong.
 evidence_index=next(i for i,p in enumerate(preds) if p['mode']=='evidence' and gold[p['id']]['evidence']);p=copy.deepcopy(preds);g=gold[p[evidence_index]['id']];set_tokens(p[evidence_index],codec.target(g['answer'],[],p[evidence_index]['mode']));r=score(p);require(r['overall']['answer_correct']==12 and r['overall']['evidence_exact']==5,'Missing proof control');checks.append('answer and proof separate')
 proof_index=next(i for i,p in enumerate(preds) if p['mode']=='evidence' and len(gold[p['id']]['evidence'])>=2);p=copy.deepcopy(preds);g=gold[p[proof_index]['id']];set_tokens(p[proof_index],codec.target(g['answer'],list(reversed(g['evidence'])),p[proof_index]['mode']));r=score(p);require(r['overall']['evidence_exact']==5 and r['items'][proof_index]['evidence_completeness']==1,'Evidence order');checks.append('order exactness differs from set completeness')
 p=copy.deepcopy(preds);bad_index=next(i for i,p in enumerate(p) if p['mode']=='direct' and gold[p['id']]['answer']!='NA');set_tokens(p[bad_index],codec.target('NA',[],p[bad_index]['mode']));r=score(p);require(r['overall']['answer_correct']==11 and r['overall']['NA_predicted']==3 and r['overall']['NA_true_positive']==2,'Wrong answer control');checks.append('wrong NA counts false positive')
 p=copy.deepcopy(preds);set_tokens(p[0],p[0]['output_ids'][:-1]);r=score(p);require(r['overall']['requests']==12 and r['overall']['format_valid']==11 and r['overall']['answer_correct']==11,'EOS denominator');checks.append('no EOS retained in denominator')
 p=copy.deepcopy(preds);set_tokens(p[0],[codec.ANSWER,255,codec.EOS]);r=score(p);require(r['overall']['format_valid']==11,'Invalid UTF8');checks.append('invalid UTF8 is format failure')
 p=copy.deepcopy(preds);p[0]['raw_text']='wrong preview ignored';require(score(p)['overall']['answer_correct']==12,'Raw text used for scoring');checks.append('score IDs not preview')
 p=copy.deepcopy(preds);p[-1]=copy.deepcopy(p[0])
 try:score(p)
 except ValueError:checks.append('duplicate prediction IDs rejected')
 else:raise AssertionError('Duplicate accepted')
 direct=[p for p in preds if p['mode']=='direct'];r=score(direct);require(r['overall']['evidence_requests']==0 and r['overall']['evidence_exact_rate'] is None,'N/A evidence denominator');checks.append('direct evidence not applicable')
 # Real CLI boundary refuses missing requests even after a valid output hash is recomputed.
 fixture=out/'incomplete-control';fixture.mkdir();content=''.join(canonical(p)+'\n' for p in preds[:-1]);(fixture/'outputs.jsonl').write_text(content,encoding='utf8',newline='\n');write_json(fixture/'summary.json',{'completed':True,'request_ids':[p['id'] for p in preds],'completed_requests':len(preds),'outputs_sha256':hashlib.sha256(content.encode()).hexdigest(),'dataset_sha256':data_id,'model_sha256':'synthetic','training_payload_sha256':'synthetic'})
 try:scoring.run(types.SimpleNamespace(run=str(fixture),data=data,out=str(out/'must-not-exist')))
 except ValueError:require(not (out/'must-not-exist').exists(),'Invalid run wrote output');checks.append('CLI refuses missing denominator before output creation')
 else:raise AssertionError('Incomplete request set accepted')
 result={'passed':True,'checks':checks,'check_count':len(checks),'fixture_origin':'Explicit synthetic scorer controls generated from independent oracle; NOT neural outputs or quality evidence','neural_calls':0,'optimizer_updates':0};write_json(out/'results.json',result);print(result)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);a=p.parse_args();main(a.data,a.out)
