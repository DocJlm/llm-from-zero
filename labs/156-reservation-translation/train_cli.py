import argparse
from reservation_train import run_training

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--mode',choices=['teacher','sft','doff','don'],required=True)
    p.add_argument('--data',required=True);p.add_argument('--vocabulary',required=True);p.add_argument('--out',required=True)
    p.add_argument('--steps',type=int,default=12);p.add_argument('--until',type=int);p.add_argument('--batch-size',type=int,default=2)
    p.add_argument('--microbatch',type=int,default=1);p.add_argument('--threads',type=int,default=2);p.add_argument('--seed',type=int,default=17)
    p.add_argument('--eval-every',type=int,default=12);p.add_argument('--rollout-tokens',type=int,default=16)
    p.add_argument('--eval-batch-size',type=int,default=8);p.add_argument('--warmup',type=int,default=2)
    p.add_argument('--teacher');p.add_argument('--diagnostic-teacher',action='store_true');p.add_argument('--resume',action='store_true')
    a=p.parse_args();a.until=a.steps if a.until is None else a.until;run_training(a)
