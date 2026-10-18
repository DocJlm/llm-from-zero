"""Finite execute/lifecycle check using a substitute object, never a Janus model."""
from pathlib import Path
from types import SimpleNamespace
import argparse
import hashlib
import json
import traceback
import numpy as np
import torch
import c_runtime_v1 as old
import c_runtime_v2 as fixed
import c_plan_eval_v1 as planlib
import data_eval_v1 as material


class Substitute:
    mode='ok'
    def __init__(self,*args):
        self.torch=torch
        self.environment={'substitute':True,'validated_complete_model_environment':False}
        self.loading_info={'substitute':True,'real_model_loaded':False}
        self.calls=0

    def q(self,job,image):
        self.calls+=1
        assert (image is None)==(job['condition']=='no_image')
        if image is not None:assert image.size==(384,384)
        if self.calls==1 and self.mode=='error':raise RuntimeError('synthetic ordinary failure')
        if self.calls==1 and self.mode=='oom':raise torch.cuda.OutOfMemoryError('simulated OOM, no GPU allocation')
        return {'raw_answer':'green','answer_token_ids':[7],'substitute':True}

    def g(self,job):
        return np.zeros((3,384,384),dtype=np.float32),{'image_code_ids':[0]*576,'image_code_count':576,'substitute':True}

    def codec(self,image):
        return np.array(image,dtype=np.float32).transpose(2,0,1)/127.5-1,{'substitute':True,'path':'synthetic passthrough, not VQ'}


def run(plan,output):
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    args=SimpleNamespace(plan=Path(plan),stage='preflight',rank=0,world_size=1,job_id=None,
                         source_dir='unused-substitute',model_dir='unused-substitute',device='cpu',dtype='float32')
    identities=[material.identity(p) for p in [__file__,old.__file__,fixed.__file__,planlib.__file__,
                       planlib.HERE/'C_RUNTIME_ADDENDUM_V2.md']]
    jobs=[j for j in planlib.load_plan(plan) if j['stage']=='preflight']
    assert len(jobs)==6 and jobs[0]['task']=='Q'
    original_old=old.JanusLocal;original_fixed=fixed.JanusLocal
    outcomes=[]
    try:
        old.JanusLocal=Substitute;fixed.JanusLocal=Substitute
        d=output/'v1-reproduction';d.mkdir()
        try:old.execute(args,d)
        except NameError as error:
            assert "hashlib" in str(error)
            material.dump(d/'failure.json',{'expected_failure':True,'error':str(error),'traceback':traceback.format_exc()})
        else:raise AssertionError('expected v1 undefined hashlib was not reproduced')
        assert (d/'runtime.json').is_file() and not (d/'records.jsonl').exists()
        outcomes.append({'case':'v1_reproduction','passed':True,'expected_error':'NameError: hashlib'})
        for mode in ['ok','error','oom']:
            Substitute.mode=mode;d=output/('v2-'+mode);d.mkdir()
            fixed.execute(args,d)
            records=material.read_lines(d/'records.jsonl')
            completion=json.loads((d/'completion.json').read_text(encoding='utf-8'))
            expected_count=1 if mode=='oom' else 6
            assert len(records)==completion['attempted']==expected_count
            assert completion['remaining_unattempted']==6-expected_count
            assert completion['all_assigned_attempted']==(mode!='oom')
            assert records[0]['status']==('ok' if mode=='ok' else 'error')
            assert sum(r['status']=='error' for r in records)==(mode!='ok')
            for row in records:
                directory=d/hashlib.sha256(row['job_id'].encode()).hexdigest()
                assert json.loads((directory/'record.json').read_text(encoding='utf-8'))==row
                assert row['peak_cuda_allocated'] is None and row['peak_cuda_reserved'] is None
                if row.get('image_file'):
                    assert planlib.digest(d/row['image_file'])==row['image_file_sha256']
                    assert planlib.digest(d/row['raw_file'])==row['raw_sha256']
                    assert np.load(d/row['raw_file']).shape==(3,384,384)
                    assert (d/row['thumbnail_file']).is_file()
                if 'image_code_ids' in row:assert len(row['image_code_ids'])==576
            scored=planlib.evaluate(plan,[d],'preflight')
            assert scored['expected_requests']==6 and scored['records_received']==expected_count
            assert sum(r['status']=='missing' for r in scored['rows'])==6-expected_count
            material.dump(d/'evaluation.json',scored)
            outcomes.append({'case':'v2_'+mode,'passed':True,'attempted':expected_count,
                             'remaining':6-expected_count,'expected_denominator':6})
    finally:
        old.JanusLocal=original_old;fixed.JanusLocal=original_fixed
    assert 'janus' not in __import__('sys').modules
    report={'passed':True,'specification':'C_RUNTIME_ADDENDUM_V2.md','cases':outcomes,
            'source_identities':identities,'scope':'real execute and record/evaluate path with substitute object only',
            'original_seven_groups_rerun':False,'Janus_imported':False,'pretrained_model_runs':0,
            'weights_downloaded':0,'optimizer_calls':0,'GPU_used':False,'actual_OOM':False,
            'historical_candidate_environment_installed':False}
    material.dump(output/'report.json',report)
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--plan',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);args=p.parse_args();run(args.plan,args.output)
