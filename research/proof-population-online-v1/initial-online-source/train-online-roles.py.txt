import argparse
from online_training import train
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--corpus',required=True);p.add_argument('--stage',choices=['PATCH','RANK'],required=True);p.add_argument('--source',required=True);p.add_argument('--updates',type=int,default=1000);p.add_argument('--global-batch',type=int,default=16);p.add_argument('--seed',type=int,default=144);p.add_argument('--stop-after',type=int);p.add_argument('--resume');p.add_argument('--out',required=True);train(p.parse_args())
if __name__=='__main__':main()
