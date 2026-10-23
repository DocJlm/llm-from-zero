import argparse
from common import new_dir,write_json,write_jsonl,file_sha,SCHEMA
from dataset import worlds,examples,paired,SPLITS
import codec
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',required=True);p.add_argument('--seed',type=int,default=146);a=p.parse_args();ws=worlds(a.seed);public=[];answers=[];train=[];validation=[];maximum=0
 for w in ws:
  for row,answer in examples(w):
   public.append(row);answers.append(answer)
   for sample in paired(row,answer):
    ex=codec.supervised(sample['prompt'],sample['mode'],sample['answer'],sample['certificate']);maximum=max(maximum,len(ex['x']))
    if row['split']=='train':train.append(sample)
    if row['split']=='validation':validation.append(sample)
 out=new_dir(a.out);files={'worlds.jsonl':ws,'public-problems.jsonl':public,'answers.jsonl':answers,'train.jsonl':train,'validation.jsonl':validation}
 for name,rows in files.items():write_jsonl(out/name,rows)
 m={'schema':SCHEMA,'seed':a.seed,'worlds':1024,'problems':len(public),'mode_samples':2*len(public),'world_splits':SPLITS,'max_supervised_input_tokens':maximum,'codec_sha256':codec.IDENTITY,'files':{name:file_sha(out/name) for name in files}};write_json(out/'MANIFEST.json',m);print(m)
if __name__=='__main__':main()
