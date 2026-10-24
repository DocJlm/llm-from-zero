"""Synthetic scorer controls, explicitly separate from model quality results."""
import argparse,copy
from pathlib import Path
import codec,oracle,scoring
from dataset import public_rows,requests
from common import new_dir,write_json,require

def main():
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);a=p.parse_args();out=new_dir(a.out)
 public,_=public_rows(a.data,'test');wanted=requests(public,6,'all');qs={r['id']:r for r in public};gold=[];checks=[]
 for r in wanted:
  q=qs[r['question_id']];g=oracle.solve(q['dsl'],q['query']);gold.append({k:v for k,v in r.items() if k!='prefix'}|{'output_ids':codec.target(g['certificates'][r['mode']],g['answer'],r['mode']),'complete':True,'parse':{'valid':False,'answer':'deliberately wrong cached parse'}})
 def evaluate(name,rows):
  path=out/(name+'-samples.json');write_json(path,rows);score=scoring.evaluate(a.data,path,'test',6,'all');write_json(out/(name+'-scores.json'),score);checks.append({'name':name,'overall':score['overall'],'missing':score['missing_outputs'],'incomplete':score['incomplete_outputs']});return score
 s=evaluate('synthetic-gold',gold);require(s['overall']['joint_correct']==18 and s['overall']['certificate_correct']==12,'Golden independent scorer')
 rows=copy.deepcopy(gold);r=rows[0];parsed=codec.parse(r['output_ids'],r['mode']);r['output_ids']=codec.target('', '0' if parsed['answer']!='0' else '1','direct');s=evaluate('wrong-answer',rows);require(s['overall']['parseable']==18 and s['overall']['answer_correct']==17,'Wrong answer')
 rows=copy.deepcopy(gold);r=rows[1];parsed=codec.parse(r['output_ids'],r['mode']);r['output_ids']=codec.target('U=-' if parsed['certificate']!='U=-' else 'U=e1',parsed['answer'],'brief');s=evaluate('wrong-certificate',rows);require(s['overall']['answer_correct']==18 and s['overall']['joint_correct']==17 and s['overall']['certificate_correct']==11,'Certificate separate')
 rows=copy.deepcopy(gold);rows[0]['output_ids']=[True];rows[1]['output_ids'][-1:]=[];rows[2]['complete']=False;rows.pop(3);s=evaluate('failures-retained',rows);require(s['overall']['requests']==18 and s['overall']['joint_correct']==14 and s['missing_outputs']==1 and s['incomplete_outputs']==1,'Failure denominator')
 rejected=[]
 for name,rows in [('duplicate',gold+[gold[0]]),('unknown-id',copy.deepcopy(gold)),('metadata',copy.deepcopy(gold))]:
  if name=='unknown-id':rows[0]['id']='unrequested'
  if name=='metadata':rows[0]['world_id']='w0000'
  path=out/(name+'-samples.json');write_json(path,rows)
  try:scoring.evaluate(a.data,path,'test',6,'all')
  except ValueError as e:rejected.append({'name':name,'error':str(e)})
  else:raise AssertionError('Scorer accepted '+name)
 result={'passed':True,'controls':checks,'rejected':rejected,'neural_forwards':0,'optimizer_updates':0,'synthetic_controls_only':True,'scope':'Golden outputs constructed by independent oracle to test scorer; not learned model outputs'};write_json(out/'results.json',result);print({'passed':True,'controls':len(checks),'rejected':len(rejected)})
if __name__=='__main__':main()
