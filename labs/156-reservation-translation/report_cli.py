from pathlib import Path
import argparse,json
from reservation_report import build_report,aggregate_seeds
if __name__=='__main__':
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='command',required=True)
    score=sub.add_parser('score')
    for key in ['inputs','truth','responses','out']:score.add_argument('--'+key,required=True)
    score.add_argument('--queue');score.add_argument('--pairs')
    agg=sub.add_parser('aggregate');agg.add_argument('--reports',nargs='+',required=True);agg.add_argument('--out',required=True)
    a=p.parse_args()
    result=build_report(a.inputs,a.truth,a.responses,a.queue,a.pairs) if a.command=='score' else aggregate_seeds([json.loads(Path(x).read_text('utf8')) for x in a.reports])
    with Path(a.out).open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps(result['summary'] if a.command=='score' else result,ensure_ascii=False))
