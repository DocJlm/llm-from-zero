import argparse
from reservation_fusion_train import train_fusion
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ['data','vocabulary','train-candidates','validation-candidates','out']:p.add_argument('--'+name,required=True)
    p.add_argument('--origin',choices=['neural','synthetic_edits'],default='neural');p.add_argument('--steps',type=int,default=12);p.add_argument('--until',type=int)
    p.add_argument('--batch-size',type=int,default=2);p.add_argument('--microbatch',type=int,default=1);p.add_argument('--eval-batch-size',type=int,default=4)
    p.add_argument('--eval-every',type=int,default=12);p.add_argument('--warmup',type=int,default=2);p.add_argument('--seed',type=int,default=17);p.add_argument('--threads',type=int,default=2);p.add_argument('--resume',action='store_true')
    a=p.parse_args();a.until=a.steps if a.until is None else a.until;train_fusion(a)
