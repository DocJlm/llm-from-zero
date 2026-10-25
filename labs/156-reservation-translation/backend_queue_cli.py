import argparse,json
from reservation_backend_queue import run_backend_queue
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--backend',choices=['base','fusion','ptq-base','ptq-fusion'],required=True)
    for name in ['model','inputs','out']:p.add_argument('--'+name,required=True)
    p.add_argument('--candidates');p.add_argument('--batch-size',type=int,default=4);p.add_argument('--max-new-tokens',type=int,default=127);p.add_argument('--threads',type=int,default=2);p.add_argument('--max-batches',type=int)
    a=p.parse_args();print(json.dumps(run_backend_queue(a.backend,a.model,a.inputs,a.out,a.candidates,a.batch_size,a.max_new_tokens,a.threads,a.max_batches),ensure_ascii=False))
