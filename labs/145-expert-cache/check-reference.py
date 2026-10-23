"""Small independent reference route; standard library only."""
import argparse
from common import new_dir,write_json,require
import codec
from estimate import estimates

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();cases=0
 for text in ['', '汉字🙂', '<extra0>eos</extra0>', 'A=1;B=2\n']:
  require(codec.decode(codec.encode(text))==text,'Byte roundtrip');cases+=1
 row=codec.supervised('<extra0>eos<answer>','12');x,y=row['x'],row['y']
 require(sum(t!=-100 for t in y)==3,'Structured target mask');require(len(x)==len(y),'Shifted lengths')
 e=estimates(1,256);require(e['parameters']==550880,'Parameter algebra');require(e['duplicate_KV_FP32_bytes']==2*e['shared_KV_FP32_bytes'],'Owner storage ratio')
 out=new_dir(a.out);write_json(out/'results.json',{'passed':True,'codec_roundtrips':cases,'answer_targets':3,'parameters':550880,'torch_imported':False,'scope':'Codec and resource algebra; full routing and generated-world audit have separate CLI commands'});print('Reference checks passed')
if __name__=='__main__':main()
