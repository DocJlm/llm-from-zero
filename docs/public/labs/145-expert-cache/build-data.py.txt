import argparse
from common import SCHEMA,new_dir,write_jsonl,write_json,file_sha
from dataset import world,examples
import codec
def run():
 p=argparse.ArgumentParser();p.add_argument('--worlds',type=int,default=512);p.add_argument('--out',required=True);a=p.parse_args();world(0,a.worlds)
 worlds=[world(i,a.worlds) for i in range(a.worlds)];rows=[r for w in worlds for r in examples(w)]
 for r in rows:codec.supervised(r['prompt'],r['answer'])
 out=new_dir(a.out);write_jsonl(out/'worlds.jsonl',worlds);write_jsonl(out/'public-problems.jsonl',[{k:v for k,v in r.items() if k not in ['answer','certificate']} for r in rows]);write_jsonl(out/'train.jsonl',[r for r in rows if r['split']=='train']);write_jsonl(out/'validation.jsonl',[r for r in rows if r['split']=='validation']);write_jsonl(out/'answers.jsonl',[{'id':r['id'],'world_id':r['world_id'],'answer':r['answer'],'certificate':r['certificate']} for r in rows])
 names=['worlds.jsonl','public-problems.jsonl','train.jsonl','validation.jsonl','answers.jsonl'];m={'schema':SCHEMA,'worlds':a.worlds,'problems':len(rows),'codec_sha256':codec.IDENTITY,'split_worlds':{s:sum(w['split']==s for w in worlds) for s in ['train','validation','test','unseen']},'max_training_sequence':max(len(codec.supervised(r['prompt'],r['answer'])['x']) for r in rows),'files':{n:file_sha(out/n) for n in names}};write_json(out/'MANIFEST.json',m);print(m)
if __name__=='__main__':run()
