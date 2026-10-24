import argparse
from dataset import build
p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();print(build(a.out))
