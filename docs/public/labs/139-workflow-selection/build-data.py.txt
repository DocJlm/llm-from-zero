import argparse,collections
from pathlib import Path
from common import fresh,lines,save,digest,file_sha,VOCAB
from worlds import split_worlds,make_world,tasks,answer

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    out=fresh(args.output);assignment=split_worlds();splits={};all_worlds=[]
    for split in ['train','dev','test']:
        dest=out/split;dest.mkdir();world_rows=[];task_rows=[];keys=[]
        for wid,(part,kind) in sorted(assignment.items()):
            if part!=split:continue
            world=make_world(wid,kind);world_rows.append(world)
            for task in tasks(world):
                task_rows.append(task);keys.append({'task_id':task['task_id'],'answer':answer(wid,kind,task['query'])})
        lines(dest/'worlds.jsonl',world_rows);lines(dest/'tasks.jsonl',task_rows);lines(dest/'answer-keys.jsonl',keys)
        all_worlds+=world_rows
        splits[split]={'worlds':len(world_rows),'tasks':len(task_rows),'ids':[w['world_id'] for w in world_rows],
                       'strata':dict(collections.Counter(assignment[w['world_id']][1] for w in world_rows))}
    files={p.relative_to(out).as_posix():file_sha(p) for p in sorted(out.rglob('*.jsonl'))}
    save(out/'split-manifest.json',{'schema':'archive-data-v1','worlds':256,'tasks':2048,'views_per_world':4,'queries_per_view':2,'split':splits,'files':files,'vocab_sha256':digest(VOCAB),'builder_sha256':file_sha(__file__),
        'split_rule':'SHA256 order stratified missing16/conflict16/complete224,thenhalf/quarter/quarter within each stratum',
        'scope':'Independent worldinstances; four public formatting templates intentionally shared acrosssplits. Not template-OOD generalization.',
        'original_design_clarification':'Two requests perview(current/future);shared genericformats are not duplicated worldcontent. Beforemodeltraining,nomodelresults used.'})
    save(out/'vocab.json',VOCAB)
    print({'worlds':len(all_worlds),'tasks':2048,'split_worlds':{k:v['worlds'] for k,v in splits.items()}})
if __name__=='__main__':main()
