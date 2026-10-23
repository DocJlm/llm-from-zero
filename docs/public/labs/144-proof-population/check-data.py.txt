import argparse
from common import new_output,write
from dataset import check
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);a=p.parse_args();result=check(a.data);out=new_output(a.out);write(out/'results.json',result);print(result)
