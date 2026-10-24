import argparse
from scoring import run
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--run',required=True);p.add_argument('--out',required=True);run(p.parse_args())
