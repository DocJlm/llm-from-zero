"""Read exact model scores alongside the original and retained text of four paired notices."""
import argparse
import json
import math
from pathlib import Path

HERE=Path(__file__).resolve().parent


def rank(model,question,layout,cap):
    cards=json.loads((HERE/'notices.json').read_bytes())
    query=next(q for q in cards['queries'] if q['id']==question)
    rows=[dict(row) for row in json.loads((HERE/'outputs.json').read_bytes())
          if (row['model'],row['question'],row['layout'],row['cap'])==(model,question,layout,cap)]
    notices={n['id']:n['text'] for n in cards['notices']}
    rows.sort(key=lambda r:(-r['logit'],r['notice']))
    for r in rows:
        r['decision']=notices[r['notice']]
        r['sigmoid']=1/(1+math.exp(-r['logit']))
        r['same_input']=[x['notice'] for x in rows if r['ids']==x['ids']]
    return dict(target=query['target'],question=query['text'],ranked=rows)


if __name__=='__main__':
    p=argparse.ArgumentParser(description='在两种重排器与两种截断长度下查看模型实际读到的公告')
    p.add_argument('--model',choices=('base','v2-m3'),default='v2-m3')
    p.add_argument('--question',choices=('Q1','Q2'),default='Q2')
    p.add_argument('--layout',choices=('tail','front'),default='tail')
    p.add_argument('--cap',choices=(48,256),type=int,default=48)
    a=p.parse_args()
    print(json.dumps(rank(a.model,a.question,a.layout,a.cap),ensure_ascii=False,indent=2))
