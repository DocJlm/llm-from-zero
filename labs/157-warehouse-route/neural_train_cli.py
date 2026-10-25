import argparse,json
from pathlib import Path
from neural_train import train

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--config',required=True);p.add_argument('--out',required=True)
    p.add_argument('--until',type=int,required=True);p.add_argument('--resume',action='store_true');p.add_argument('--initial')
    a=p.parse_args();c=json.loads(Path(a.config).read_text(encoding='utf8'))
    print(json.dumps(train(c,a.out,a.until,a.resume,a.initial),ensure_ascii=False))
