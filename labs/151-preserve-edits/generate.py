from pathlib import Path
import argparse,json,time,io
from PIL import Image
import torch
from spec import canonical,digest,image_digest
from runtime_data import Data
import checkpoint as ck
import training,generation
def export(out,state):
    (out/'images').mkdir();(out/'raw').mkdir();rows=[]
    for row in state['completed']:
        rid=row['id'];a=generation.pixels(row['raw']);im=Image.fromarray(a);ip=out/'images'/(rid+'.png');im.save(ip);rp=out/'raw'/(rid+'.pt')
        torch.save({'id':rid,'pixels':row['raw'],'raw_sha256':row['raw_sha256']},rp)
        rows.append({k:row[k] for k in row if k!='raw'}|{'image':'images/'+rid+'.png','png_sha256':digest(ip.read_bytes()),'pixel_sha256':image_digest(a.tobytes()),'raw_file':'raw/'+rid+'.pt','raw_file_sha256':digest(rp.read_bytes())})
    (out/'predictions.jsonl').write_bytes(b''.join(canonical(r)+b'\n' for r in rows));return rows
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,required=True);ap.add_argument('--views',type=Path,required=True);ap.add_argument('--checkpoint',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--resume',type=Path);ap.add_argument('--stop-after',type=int)
    for k,v in generation.DEFAULTS.items():ap.add_argument('--'+k.replace('_','-'),type=type(v),default=v)
    a=ap.parse_args();s={k:getattr(a,k) for k in generation.DEFAULTS};a.out.mkdir(parents=True,exist_ok=False);ck.setup(s['seed'],s['threads']);data=Data(a.data,a.views);teacher=ck.load(a.checkpoint,'training151-v1');training.validate_state(teacher,data.identity);generation.validate_settings(s,teacher['settings']['arm'])
    expected,_=generation.select(data,s);manifest={'schema':'preserve-edits-predictions-v1','dataset_sha256':data.identity,'teacher_payload_sha256':teacher['payload_sha256'],'model_sha256':teacher['best']['model_sha256'],'arm':teacher['settings']['arm'],'settings':s,'expected':expected,'source_sha256':ck.source_identity('generation151-v1')};(a.out/'run-manifest.json').write_bytes(canonical(manifest)+b'\n')
    resume=ck.load(a.resume,'generation151-v1') if a.resume else None;start=time.perf_counter();state,physical=generation.run(data,teacher,s,a.stop_after,resume);elapsed=time.perf_counter()-start
    # Rebuilding a saved active cache is separately accounted as validation work.
    validation_work={'replay_prefills':0};generation.validate_state(state,data,teacher,s,validation_work);checksum=ck.save(a.out/'generation.pt',state);rows=export(a.out,state)
    (a.out/'state-tree.json').write_bytes(canonical(ck.tree(state))+b'\n');(a.out/'read-audit.json').write_bytes(canonical(data.audit.events)+b'\n')
    report={'complete':state['request_index']==len(expected),'expected_requests':len(expected),'completed_requests':len(rows),'total_steps':state['total_steps'],'payload_sha256':checksum,'logical_counters':state['counters'],'physical_model_work':physical,'postrun_validation_work':validation_work,'seconds':elapsed,'read_events':len(data.audit.events),'quality_not_evaluated_here':True,'source_mode':s['selection']}
    (a.out/'summary.json').write_bytes(canonical(report)+b'\n');print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
