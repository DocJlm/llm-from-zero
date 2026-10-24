import argparse
from pathlib import Path
from common import new_dir,read_rows,read_json,write_json,write_rows,require
from runtime_data import Data
import scoring,audit
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--predictions',required=True);p.add_argument('--requests');p.add_argument('--out',required=True);a=p.parse_args();out=new_dir(a.out);events=audit.enable(a.data,'score');data=Data(a.data);public={r['request_id']:r for r in data.public('test')};truth={r['request_id']:r for r in data.rows('private/test.jsonl')};predictions=read_rows(a.predictions);seen=set();normal={};rows=[]
requested=read_json(a.requests or Path(a.predictions).parent/'requests.json');require(type(requested) is list and requested and len(set(requested))==len(requested) and all(i in public for i in requested),'expected request selection')
for ref in truth.values():
    if ref['variant']=='normal':normal[(ref['world'],ref['style'])]=ref['cells']
by_id={}
for pred in predictions:
    ident=pred['request_id'];require(ident in requested and ident not in seen and pred['mode']==public[ident]['mode'],'prediction identity');seen.add(ident);by_id[ident]=pred
for ident in requested:
    pred=by_id.get(ident,{'tokens':[],'mode':public[ident]['mode']});ref=truth[ident]
    metrics=scoring.one(pred['tokens'],pred['mode'],ref,normal.get((ref['world'],ref['style'])))
    if ident not in by_id:metrics['failure']='missing_prediction'
    rows.append({'request_id':ident,'world':ref['world'],'variant':ref['variant'],'style':ref['style'],'mode':pred['mode'],'metrics':metrics})
require(rows,'no selected requests');write_rows(out/'per-request.jsonl',rows);result=scoring.summarize(rows);result.update(dataset_sha256=data.identity,selection_scope='Every requested ID is scored; missing/unfinished predictions remain failures',selected_requests=len(rows),missing_predictions=len(requested)-len(by_id));write_json(out/'result.json',result);write_json(out/'read-audit.json',events)
print({'requests':len(rows),'protocol_ok':result['all']['protocol_ok'],'card_correct':result['all']['card_correct'],'cell_correct':result['all']['cell_correct']})
