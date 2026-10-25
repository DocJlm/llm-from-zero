import argparse,json
from reservation_ptq_calibrate import calibrate
from reservation_quant_pack import write_pack
if __name__=='__main__':
    p=argparse.ArgumentParser();s=p.add_subparsers(dest='command',required=True)
    c=s.add_parser('calibrate')
    for name in ['model','data','out']:c.add_argument('--'+name,required=True)
    c.add_argument('--kind',choices=['base','fusion'],required=True);c.add_argument('--candidates');c.add_argument('--rows',type=int,default=8);c.add_argument('--group-size',type=int,default=64);c.add_argument('--threads',type=int,default=2)
    q=s.add_parser('pack');q.add_argument('--model',required=True);q.add_argument('--out',required=True);q.add_argument('--bits',type=int,choices=[4,8],required=True);q.add_argument('--group-size',type=int,default=64);q.add_argument('--clip',type=float,default=1.)
    a=p.parse_args()
    if a.command=='pack':print(json.dumps(write_pack(a.model,a.out,a.bits,a.group_size,a.clip)))
    else:
        result=calibrate(a.model,a.kind,a.data,a.out,a.candidates,a.rows,a.group_size,a.threads);print(json.dumps({'kind':a.kind,'selected':result['selected'],'updates':0}))
