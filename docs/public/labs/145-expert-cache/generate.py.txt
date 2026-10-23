import argparse
from generation import run
def main():
 p=argparse.ArgumentParser();p.add_argument('--checkpoint',required=True);p.add_argument('--data',required=True);p.add_argument('--split',choices=['validation','test','unseen'],default='test');p.add_argument('--limit',type=int,default=6);p.add_argument('--max-new',type=int,default=8);p.add_argument('--temperature',type=float,default=1.);p.add_argument('--seed',type=int,default=145);p.add_argument('--storage',choices=['shared','duplicate'],default='shared');p.add_argument('--device',choices=['cpu','cuda'],default='cpu');p.add_argument('--threads',type=int,default=1);p.add_argument('--resume');p.add_argument('--stop-after',type=int);p.add_argument('--out',required=True);run(p.parse_args())
if __name__=='__main__':main()
