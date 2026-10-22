from pathlib import Path
import argparse,hashlib,json,sys,time
from task_data import VOCAB,worlds,prompt,teacher,json_bytes
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);args=ap.parse_args();out=Path(args.out)
    if out.exists():raise SystemExit('output already exists; no overwrite')
    start=time.perf_counter();rows=worlds();examples=[]
    for row in rows:
        if row['split']=='SFT':
            for long in [False,True]:examples.append({'example_id':row['world_id']+('-long' if long else '-short'),'world_id':row['world_id'],'prompt_ids':prompt(row['a'],row['b']),'response_ids':teacher(row['a'],row['b'],long),'response_origin':'synthetic_teacher'})
    payloads={'worlds.jsonl':b''.join(json_bytes(r) for r in rows),'sft-examples.jsonl':b''.join(json_bytes(r) for r in examples),'vocabulary.json':json_bytes(VOCAB)}
    manifest={'status':'synthetic_arithmetic_data_not_model_results','worlds':len(rows),'split_counts':{s:sum(r['split']==s for r in rows) for s in ['SFT','RL','validation','test']},'SFT_examples':len(examples),'source_seed':137,'split_before_order_variants':True,'max_teacher_response_tokens':max(len(x['response_ids']) for x in examples),'files':[{'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()} for name,data in payloads.items()]}
    out.mkdir(parents=True)
    for name,data in payloads.items():(out/name).write_bytes(data)
    (out/'MANIFEST.json').write_bytes(json_bytes(manifest))
    provenance={'python':sys.version,'duration_seconds':time.perf_counter()-start,'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'task_data_sha256':hashlib.sha256(Path(__file__).with_name('task_data.py').read_bytes()).hexdigest(),'manifest_sha256':hashlib.sha256((out/'MANIFEST.json').read_bytes()).hexdigest(),'command':['python','-B','-X','utf8','build-data.py','--out',str(out)]}
    (out/'provenance.json').write_bytes(json_bytes(provenance));print(json.dumps(manifest,ensure_ascii=False))
if __name__=='__main__':main()
