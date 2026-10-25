import argparse,json
from reservation_data import build
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);p.add_argument('--profile',choices=['full','diagnostic'],default='full');p.add_argument('--seed',type=int,default=17);a=p.parse_args()
    r=build(a.out,a.profile,a.seed);print(json.dumps({'profile':a.profile,'counts':{k:v['count'] for k,v in r['splits'].items()},'source':'original deterministic renderer, no model'},ensure_ascii=False))
