import argparse,json
from reservation_queue import run_queue
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--model',required=True);p.add_argument('--inputs',required=True);p.add_argument('--out',required=True)
    p.add_argument('--batch-size',type=int,default=8);p.add_argument('--max-new-tokens',type=int,default=127);p.add_argument('--threads',type=int,default=2);p.add_argument('--max-batches',type=int)
    a=p.parse_args();print(json.dumps(run_queue(a.model,a.inputs,a.out,a.batch_size,a.max_new_tokens,a.threads,a.max_batches),ensure_ascii=False))
