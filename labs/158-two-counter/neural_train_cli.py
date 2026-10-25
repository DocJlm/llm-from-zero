import argparse,json
from pathlib import Path
from neural_train import train

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--config',required=True);p.add_argument('--data',required=True);p.add_argument('--out',required=True);p.add_argument('--until',type=int);p.add_argument('--resume',action='store_true')
    a=p.parse_args();result=train(json.loads(Path(a.config).read_text(encoding='utf8')),a.data,a.out,a.until,a.resume);print(json.dumps(result,ensure_ascii=False,indent=2))
