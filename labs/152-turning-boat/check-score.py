"""Calibrate the independent scorer with explicit rule-data controls, never model scores."""
from pathlib import Path
import argparse,copy,functools
import numpy as np
from PIL import Image
from protocol import SPEC,jsonl,write_json,file_sha
from scoring import read_png,read_frames,score_clip,read_prediction
def run(data,out):
    data=Path(data).resolve();out=Path(out);out.mkdir(parents=True,exist_ok=False);checks=[];oracle_success=0;freeze_success=0;freeze_appearance=0;freeze_background=0;examples=[]
    def check(name,ok):assert bool(ok),name;checks.append(name)
    @functools.lru_cache(maxsize=None)
    def png(path):return read_png(data/path)
    selected=[]
    for split in ['train','val','test']:
        pub={r['id']:r for r in jsonl(data/'public'/f'{split}.jsonl')}
        for tr in jsonl(data/'private'/f'targets-{split}.jsonl'):
            target=np.stack([png(p) for p in tr['target_frames']]);source=png(pub[tr['id']]['source']);bg=png(tr['background_frame'])
            oracle=score_clip(target,tr,source,bg,target);freeze=score_clip(np.repeat(source[None],13,axis=0),tr,source,bg,target)
            oracle_success+=oracle['strict_success'];freeze_success+=freeze['strict_success'];freeze_appearance+=freeze['appearance_all'];freeze_background+=freeze['background_all']
            if split=='test' and len(selected)<8:selected.append((pub[tr['id']],tr,target,source,bg))
    check('all_2048_oracle_clips_pass',oracle_success==2048)
    check('all_2048_frozen_clips_fail_motion',freeze_success==0)
    check('freeze_preserves_appearance',freeze_appearance==2048)
    check('freeze_preserves_background',freeze_background==2048)
    for index,(pub,tr,target,source,bg) in enumerate(selected):
        reverse=np.concatenate([target[:1],target[:0:-1]],0);jump=np.concatenate([target[:1],np.repeat(target[-1:],12,0)],0)
        damaged=target.copy();damaged[1:,31,0]=[255,0,255]
        empty=np.repeat(bg[None],13,0);empty[0]=source
        controls={'reverse_future':reverse,'jump_to_end':jump,'background_damage':damaged,'empty_future':empty}
        rr={name:score_clip(a,tr,source,bg,target) for name,a in controls.items()}
        check(f'reversed_{index}_appearance_but_wrong_order',rr['reverse_future']['appearance_all'] and rr['reverse_future']['background_all'] and not rr['reverse_future']['turn_order'])
        check(f'jump_{index}_wrong_motion',not rr['jump_to_end']['strict_success'] and not rr['jump_to_end']['turn_order'])
        check(f'background_{index}_isolated_failure',rr['background_damage']['appearance_all'] and rr['background_damage']['turn_order'] and not rr['background_damage']['background_all'])
        check(f'empty_{index}_not_success',not rr['empty_future']['appearance_all'] and rr['empty_future']['background_all'] and not rr['empty_future']['strict_success'])
        if index==0:
            for name,array in controls.items():
                directory=out/'controls'/name;directory.mkdir(parents=True);paths=[]
                for f,a in enumerate(array):
                    p=directory/f'frame-{f:03d}.png';Image.fromarray(a).save(p);paths.append(p.relative_to(out).as_posix())
                examples.append({'kind':'scorer_control_not_model_output','name':name,'id':pub['id'],'frames':paths,'score':rr[name]})
    pub,tr,target,source,bg=selected[0]
    check('missing_array_frame_protocol_failure',not score_clip(target[:12],tr,source,bg,target)['protocol_valid'])
    check('float_array_protocol_failure',not score_clip(target.astype(float),tr,source,bg,target)['protocol_valid'])
    # Actual PNG manifest loader checks with canonical per-frame names.
    root=out/'loader-fixture';directory=root/'clips'/pub['id'];directory.mkdir(parents=True);paths=[];hashes=[]
    for f,a in enumerate(target):
        p=directory/f'frame-{f:03d}.png';Image.fromarray(a).save(p);paths.append(p.relative_to(root).as_posix());hashes.append(file_sha(p))
    record={'id':pub['id'],'frames':paths,'frame_sha256':hashes,'source_sha256':pub['source_sha256'],'condition_sha256':pub['source_sha256'],'arm':'concat'}
    check('actual_prediction_manifest_readback',np.array_equal(read_prediction(root,record,pub,'concat','correct'),target))
    for name,key,value in [('duplicate_path','frames',[paths[0]]*13),('reordered','frames',paths[::-1]),('wrong_source','source_sha256','0'*64),('wrong_condition','condition_sha256','0'*64),('wrong_digest','frame_sha256',['0'*64]*13),('wrong_arm','arm','replace')]:
        r=copy.deepcopy(record);r[key]=value
        try:read_prediction(root,r,pub,'concat','correct')
        except ValueError:check(name+'_rejected',True)
        else:raise AssertionError(name)
    missing=copy.deepcopy(record);missing['frames']=paths[:12]
    try:read_prediction(root,missing,pub,'concat','correct')
    except ValueError:check('missing_frame_record_rejected',True)
    else:raise AssertionError('missing frame')
    write_json(out/'controls.json',{'kind':'scorer_controls_not_predictions','examples':examples,'loader_record':record})
    report={'passed':True,'checks':len(checks),'check_names':checks,'oracle_clips':2048,'oracle_strict_success':oracle_success,'frozen_strict_success':freeze_success,'frozen_appearance_success':freeze_appearance,'frozen_background_success':freeze_background,'controlled_test_clips':8,'neural_model_outputs_scored':0,'quality_claim':'Only scorer calibration against original rule data; no learned video results'}
    write_json(out/'report.json',report);print({k:report[k] for k in ['passed','checks','oracle_clips','oracle_strict_success','frozen_strict_success','neural_model_outputs_scored']})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);a=p.parse_args();run(a.data,a.out)
