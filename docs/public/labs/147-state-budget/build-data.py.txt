import argparse
from common import new_dir,write_json,write_jsonl,file_sha,SCHEMA
from dataset import worlds,examples,paired,SPLITS
import codec
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',required=True);p.add_argument('--seed',type=int,default=147);a=p.parse_args();out=new_dir(a.out);ws=worlds(a.seed);public=[];answers=[];train=[];validation=[];lengths=[];targets=[]
 for w in ws:
  for row,label in examples(w):
   public.append(row);answers.append(label)
   for record in paired(row,label):
    pack=codec.supervised(record['prompt'],record['mode'],record['answer'],record['certificate'],record['teacher_mode']);lengths.append(len(pack['x']));targets.append(pack['targets'])
    if w['split']=='train':train.append(record)
    elif w['split']=='validation':validation.append(record)
 files={'worlds.jsonl':ws,'public-problems.jsonl':public,'answers.jsonl':answers,'train.jsonl':train,'validation.jsonl':validation}
 for name,rows in files.items():write_jsonl(out/name,rows)
 manifest={'schema':SCHEMA,'seed':a.seed,'split_worlds':SPLITS,'worlds':len(ws),'problems':len(public),'all_mode_samples':len(lengths),'train_samples':len(train),'validation_samples':len(validation),'files':{n:file_sha(out/n) for n in files},'codec_sha256':codec.IDENTITY,'max_supervised_input_tokens':max(lengths),'max_target_tokens':max(targets),'context':512,'teacher_rule':'history/first-error/cross-ledger -> trace; other tasks -> short','mode_labels_from_model':False,'ledger_names_do_not_reset_model_state':True}
 write_json(out/'MANIFEST.json',manifest);print(manifest)
if __name__=='__main__':main()
