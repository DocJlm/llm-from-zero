import argparse
from common import read,write,new_output
from public_data import load_public
from search_engine import run
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--split',choices=['train','dev','test','unseen'],default='test');p.add_argument('--limit',type=int,default=4);p.add_argument('--config',required=True);p.add_argument('--resume');p.add_argument('--stop-after-round',type=int);p.add_argument('--out',required=True);a=p.parse_args()
problems,metadata,identity=load_public(a.data);selected=[p for p,m in zip(problems,metadata) if m['split']==a.split]
if not 1<=a.limit<=len(selected):raise ValueError('Invalid limit')
if a.stop_after_round is not None and not 1<=a.stop_after_round<read(a.config)['rounds']:raise ValueError('Pause must be an interior round boundary')
result=run(selected[:a.limit],identity,read(a.config),read(a.resume) if a.resume else None,a.stop_after_round);out=new_output(a.out);write(out/'checkpoint.json',result)
s=result['payload'];summary={'mode':'rules','phase':s['phase'],'problems':len(s['problems']),'candidates':sum(len(t['archive']) for t in s['problems']),'calls':len(s['requests']),'json_lexical_units':s['spent_units'],'unit_notice':'Protocol JSON lexical units, not model tokenizer tokens or billable tokens','selected':[t['selected'] for t in s['problems']]};write(out/'results.json',summary);print(summary)
