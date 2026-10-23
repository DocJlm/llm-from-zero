import argparse
from training import run
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);p.add_argument('--updates',type=int,default=1000);p.add_argument('--batch-questions',type=int,default=32);p.add_argument('--seed',type=int,default=148);p.add_argument('--lr',type=float,default=3e-4);p.add_argument('--aux',type=float,default=.1);p.add_argument('--threads',type=int,default=2);p.add_argument('--validate-every',type=int,default=100);p.add_argument('--validation-questions',type=int,default=0);p.add_argument('--resume');p.add_argument('--stop-after',type=int);run(p.parse_args())
