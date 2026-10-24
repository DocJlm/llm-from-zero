import argparse
from generation import run
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);p.add_argument('--checkpoint');p.add_argument('--resume');p.add_argument('--split',default='test');p.add_argument('--length',type=int,default=0);p.add_argument('--style',default='standard');p.add_argument('--worlds',type=int,default=1);p.add_argument('--modes',default='all');p.add_argument('--seed',type=int,default=149);p.add_argument('--temperature',type=float,default=0.);p.add_argument('--max-tokens',type=int,default=128);p.add_argument('--threads',type=int,default=2);p.add_argument('--reverse',action='store_true');p.add_argument('--stop-after-tokens',type=int);run(p.parse_args())
