"""Standard-library scoring of frozen outputs; never import torch or regenerate answers."""
import argparse,re
from common import require,read_json,load_file,new_dir,write_json,digest
def score(data,samples):
 x=read_json(samples);require(x.get('kind')=='generated145-v1' and x['complete'],'Only complete frozen runs can be scored');public,data_id=load_file(data,'public-problems.jsonl');answers,_=load_file(data,'answers.jsonl');require(x['dataset_sha256']==data_id,'Dataset identity');pm={r['id']:r for r in public};am={r['id']:r['answer'] for r in answers};seen=set();rows=[]
 for r in x['rows']:
  require(r['id'] in pm and r['id'] not in seen,'Unknown/duplicate prediction');seen.add(r['id']);p=pm[r['id']];require(r['split']==x['settings']['split']==p['split'] and r['prompt_sha256']==digest(p['prompt']),'Prediction prompt/split');parsed=bool(r['valid_utf8'] and re.fullmatch(r'(?:0|[1-9][0-9]{0,3}|NA)',r['text']));answer=am[r['id']];rows.append({'id':r['id'],'task':p['task'],'parsed':parsed,'correct':parsed and r['text']==answer,'gold_absent':answer=='NA','refused':parsed and r['text']=='NA'})
 expected=[r['id'] for r in public if r['split']==x['settings']['split']][:x['settings']['limit']];require([r['id'] for r in x['rows']]==expected,'Requested selection coverage');n=len(rows);require(n>0,'No predictions');absent=[r for r in rows if r['gold_absent']];return {'passed':True,'scope':'Frozen actual model outputs; no regeneration','requests':n,'correct':sum(r['correct'] for r in rows),'accuracy':sum(r['correct'] for r in rows)/n,'parsed':sum(r['parsed'] for r in rows),'parse_rate':sum(r['parsed'] for r in rows)/n,'unanswerable_requests':len(absent),'refusal_accuracy':sum(r['correct'] for r in absent)/len(absent) if absent else None,'rows':rows,'all_failures_in_denominator':True}
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--samples',required=True);p.add_argument('--out',required=True);a=p.parse_args();r=score(a.data,a.samples);out=new_dir(a.out);write_json(out/'results.json',r);print(r)
if __name__=='__main__':main()
