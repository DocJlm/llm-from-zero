import argparse
from common import load_file,read_json,new_dir,write_json,require,file_sha
from scoring import score
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--samples',required=True);p.add_argument('--out',required=True);a=p.parse_args();public,identity=load_file(a.data,'public-problems.jsonl');answers,_=load_file(a.data,'answers.jsonl');payload=read_json(a.samples);require(payload['dataset_sha256']==identity,'Scoring dataset identity');result=score(payload,public,answers);result.update(dataset_sha256=identity,samples_sha256=file_sha(a.samples));out=new_dir(a.out);write_json(out/'results.json',result);print({k:result[k] for k in ['total_requests','correct','parseable','by_mode','paired']})
