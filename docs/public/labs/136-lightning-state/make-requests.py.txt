"""Export stable IDs and messages, without adding the dataset label field to generation requests."""
from pathlib import Path
import argparse,hashlib,importlib.util,json

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--dataset',required=True);ap.add_argument('--out',required=True);args=ap.parse_args();out=Path(args.out)
    if out.exists():raise SystemExit('output already exists; no overwrite')
    spec=importlib.util.spec_from_file_location('scoring_adapter',Path(__file__).with_name('score-responses.py'));ad=importlib.util.module_from_spec(spec);spec.loader.exec_module(ad)
    rows=ad.jsonl(args.dataset);requests=[{'case_id':ad.case_id(row),'messages':row['messages']} for row in rows]
    if len({x['case_id'] for x in requests})!=len(requests):raise SystemExit('duplicate dataset case_id')
    payload=''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in requests).encode();out.mkdir(parents=True);(out/'requests.jsonl').write_bytes(payload)
    meta={'cases':len(rows),'dataset_sha256':hashlib.sha256(Path(args.dataset).read_bytes()).hexdigest(),'requests_sha256':hashlib.sha256(payload).hexdigest(),'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'model_calls':0,'fields':['case_id','messages'],'note':'The target response remains in historical messages by benchmark design. No separate label field is appended to the request.'}
    (out/'provenance.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'cases':len(rows),'model_calls':0}))
