from pathlib import Path
import argparse,json
from reservation_backend_report import backend_report,aggregate_backend_seeds
if __name__=='__main__':
    p=argparse.ArgumentParser();s=p.add_subparsers(dest='command',required=True);score=s.add_parser('score')
    for name in ['inputs','truth','responses','queue','out']:score.add_argument('--'+name,required=True)
    score.add_argument('--pairs');agg=s.add_parser('aggregate');agg.add_argument('--reports',nargs='+',required=True);agg.add_argument('--out',required=True)
    a=p.parse_args();report=backend_report(a.inputs,a.truth,a.responses,a.queue,a.pairs) if a.command=='score' else aggregate_backend_seeds([json.loads(Path(path).read_text('utf8')) for path in a.reports])
    with Path(a.out).open('x',encoding='utf8',newline='\n') as f:json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps(report['summary'] if a.command=='score' else report,ensure_ascii=False))
