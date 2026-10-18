"""Build an internal packet or check a saved raw candidate; no model execution."""
from pathlib import Path
import argparse,json
from build_bundle_v1 import new_output
from evidence_v1 import EvidenceError,need,sha
from packet_v2 import strict_json,make_bundle,build_packet,check_candidate

def read(path,limit):
    with Path(path).open('rb') as f:data=f.read(limit+1)
    need(len(data)<=limit,'json_too_large');return data

def save(folder,name,value):
    (folder/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['build','check'])
    for option in ['bundle','catalog-sha256','state','output']:p.add_argument('--'+option,required=True)
    p.add_argument('--plan');p.add_argument('--derivations');p.add_argument('--packet');p.add_argument('--expected-packet-sha256');p.add_argument('--candidate')
    args=p.parse_args()
    try:
        if args.action=='build':need(args.plan is not None and args.derivations is not None,'missing_arguments')
        else:need(args.packet is not None and args.expected_packet_sha256 is not None and args.candidate is not None,'missing_arguments')
        output=new_output(args.output)
        # Persist the exact raw candidate before attempting packet/state/JSON validation.
        raw=None
        if args.action=='check':
            raw=read(args.candidate,1024*1024);(output/'candidate.raw').write_bytes(raw)
        state=strict_json(read(args.state,65536),65536)
        bundle=make_bundle(args.bundle,args.catalog_sha256,state)
        if args.action=='build':
            plan=strict_json(read(args.plan,65536),65536);derivations=strict_json(read(args.derivations,131072),131072)
            packet=build_packet(bundle,args.catalog_sha256,state,plan,derivations)
            save(output,'packet.json',packet);save(output,'plan.json',plan);save(output,'derivations.json',derivations)
            result={'status':'built','packet_sha256':packet['packet_sha256'],'usage':packet['usage'],'dropped':packet['dropped'],'model_runs':0}
        else:
            packet=strict_json(read(args.packet,48*1024*1024),48*1024*1024)
            result=check_candidate(bundle,packet,args.expected_packet_sha256,raw);save(output,'check.json',result)
        save(output,'operation.json',result);print(json.dumps(result,ensure_ascii=False))
        return 0 if args.action=='build' or result['mechanical_status']=='passed' else 2
    except (EvidenceError,OSError) as exc:
        result={'status':'failed','code':exc.code if isinstance(exc,EvidenceError) else 'file_io','error_type':type(exc).__name__}
        if 'output' in locals():save(output,'operation.json',result)
        print(json.dumps(result));return 2

if __name__=='__main__':raise SystemExit(main())
