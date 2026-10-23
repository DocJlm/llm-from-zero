import argparse
from pathlib import Path
from common import read_json,new_dir,write_json
from resources import resources
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',required=True);p.add_argument('--config',default=str(Path(__file__).parent/'configs/hybrid.json'));p.add_argument('--batch',type=int,default=1);p.add_argument('--tokens',type=int,default=256);a=p.parse_args();result=resources(read_json(a.config),a.batch,a.tokens);out=new_dir(a.out);write_json(out/'estimates.json',result);print(result)
