import argparse,json
from views import make_view
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--output',required=True);p.add_argument('--family',choices=['G','E'],required=True);p.add_argument('--split',choices=['train','dev','test'],required=True);p.add_argument('--smoke',action='store_true');p.add_argument('--targets',action='store_true');a=p.parse_args();print(json.dumps(make_view(a.data,a.output,a.family,a.split,a.smoke,a.targets)))
