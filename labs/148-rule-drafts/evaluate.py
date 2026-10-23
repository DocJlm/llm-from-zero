import argparse
from scoring import run
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--samples',required=True);p.add_argument('--out',required=True);p.add_argument('--split',choices=['validation','test','heldout_wrapper'],default='test');p.add_argument('--limit',type=int,default=6);p.add_argument('--modes',choices=['all','direct','brief','audit'],default='all');run(p.parse_args())
