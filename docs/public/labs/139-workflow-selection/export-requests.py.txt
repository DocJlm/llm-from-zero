import argparse
from pathlib import Path
from common import fresh,lines,save,digest,encoded,encode,text_units,file_sha
from data_io import verify_package,visible,answer_keys
from protocol import POLICIES,initial,advance,project,scripted_answer

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,required=True);ap.add_argument('--split',choices=['train','dev'],default='train');ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    m=verify_package(args.data);worlds,tasks=visible(args.data,args.split);keys=answer_keys(args.data,args.split);out=fresh(args.output);rows=[]
    for task in tasks:
        w=worlds[task['world_id']];s=initial(task,w,POLICIES[0])
        for _ in range(4):s=advance(s,task,w,POLICIES[0])
        view=project(task,s['messages'],POLICIES[0]);answer=scripted_answer(task['query'],view['records']);assert answer==keys[task['task_id']]
        prefix=view['tokens'];target=text_units(encoded(answer).decode())+['EOS'];ids=encode(prefix+target)
        assert len(ids)<=256 and len(target)<=64
        rows.append({'task_id':task['task_id'],'world_id':task['world_id'],'split':args.split,'input_ids':ids,'response_mask':[False]*len(prefix)+[True]*len(target),'prompt_length':len(prefix),'target_length':len(target),'answer':answer,'input_sha256':digest(ids),'actor':'original_scripted_teacher_not_model_generated'})
    lines(out/'requests.jsonl',rows)
    save(out/'manifest.json',{'split':args.split,'records':len(rows),'worlds':len(worlds),'request_sha256':file_sha(out/'requests.jsonl'),'dataset_sha256':digest(m),'maximum_length':max(len(r['input_ids']) for r in rows),'maximum_prompt':max(r['prompt_length'] for r in rows),'maximum_target':max(r['target_length'] for r in rows),'policy':'full-0_without_format_fault_forSFTtargets','test_export_supported':False,'model_forwards':0})
    print({'split':args.split,'records':len(rows),'max_length':max(len(r['input_ids']) for r in rows)})
if __name__=='__main__':main()
