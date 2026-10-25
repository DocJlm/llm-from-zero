from pathlib import Path
import argparse,json
from reservation_score import score_dataset,summarize,group_bootstrap
def read(p):return [json.loads(s) for s in Path(p).read_text('utf8').splitlines() if s.strip()]
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--inputs',required=True);p.add_argument('--truth',required=True);p.add_argument('--responses',required=True);p.add_argument('--out',required=True);a=p.parse_args()
    rows=score_dataset(read(a.inputs),read(a.truth),read(a.responses));out=Path(a.out);out.mkdir(parents=True,exist_ok=False)
    with (out/'details.jsonl').open('x',encoding='utf8',newline='\n') as f:
        for r in rows:f.write(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n')
    result={'summary':summarize(rows),'bootstrap':group_bootstrap(rows)};(out/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps(result,ensure_ascii=False))
