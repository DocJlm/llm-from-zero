import argparse
from common import new_output
from dataset import build
p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();print(build(new_output(a.out)))
