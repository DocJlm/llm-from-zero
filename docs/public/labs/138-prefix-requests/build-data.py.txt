from pathlib import Path
import argparse,hashlib,json,sys
from request_data import dataset_payloads,TEMPLATE_SHA

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    if a.out.exists():raise SystemExit('output exists; no overwrite')
    payloads=dataset_payloads()
    manifest={'status':'synthetic_teacher_requests_not_model_responses','worlds':128,'requests':512,'split':'first128SFTworlds_by_original_SHA_order','parent_split_counts':[1010,3030,505,505],'template_sha256':TEMPLATE_SHA,'files':[{'path':n,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()} for n,b in payloads.items()]}
    a.out.mkdir(parents=True)
    for n,b in payloads.items():(a.out/n).write_bytes(b)
    (a.out/'MANIFEST.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    (a.out/'provenance.json').write_text(json.dumps({'orig_argv':sys.orig_argv,'python':sys.version,'sources':{n:hashlib.sha256(Path(__file__).with_name(n).read_bytes()).hexdigest() for n in ['build-data.py','request_data.py','task_data.py']}},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'worlds':128,'requests':512,'template_sha256':TEMPLATE_SHA}))
if __name__=='__main__':main()
