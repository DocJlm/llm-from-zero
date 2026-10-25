"""Report adapter keeps legacy reports unchanged and distinguishes PTQ/F experiments."""
from pathlib import Path
import hashlib,math
from reservation_report import build_report

HERE=Path(__file__).resolve().parent
def backend_report(inputs,truth,responses,queue,pairs=None):
    report=build_report(inputs,truth,responses,queue,pairs)
    meta=report['metadata']
    if not meta or meta['queue_signature'].get('version')!='reservation-backend-queue-1':raise ValueError('report needs a backend queue')
    report['backend_report_sources']={name:hashlib.sha256((HERE/name).read_bytes()).hexdigest() for name in ['reservation_backend_report.py','backend_report_cli.py']}
    report['backend']=meta['queue_signature']['backend']
    report['candidate_sha256']=meta['queue_signature']['candidate_sha256']
    report['quantization']=meta['model']['quantization'] if meta['model'] else None
    report['scope']='fixed input denominator; PTQ decoded to FP32; source validation metadata is not a new quantized validation measurement'
    return report

def aggregate_backend_seeds(reports):
    expected=[17,29,43];available={};contract=None
    for report in reports:
        meta=report.get('metadata')
        if not meta or not meta['model']:raise ValueError('seed comparison requires a loaded model identity')
        training=meta['model']['training_signature'];signature=meta['queue_signature'];seed=training['seed'];quant=meta['model']['quantization']
        if seed not in expected or seed in available:raise ValueError('unknown or duplicate seed')
        calibration=quant.get('calibration') if quant else None
        common={'backend':signature['backend'],'mode':training['mode'],'origin':training.get('origin'),'steps':training['total_steps'],
                'architecture':training['architecture'],'training_files':training['files'],'training_sources':training['sources'],
                'vocabulary':training['vocabulary_sha256'],'training_batch':training['batch_size'],'microbatch':training['microbatch'],'learning_rate':training['learning_rate'],
                'warmup':training['warmup'],'rollout_tokens':training.get('rollout_tokens'),'diagnostic_teacher':training.get('diagnostic_teacher'),
                'input':report['input_sha256'],'truth':report['truth_sha256'],'decode_batch':signature['batch_size'],'decode_tokens':signature['max_new_tokens'],
                'scorer_sources':report['scorer_sources'],'backend_report_sources':report['backend_report_sources'],
                'bits':quant['bits'] if quant else None,'group_size':quant['group_size'] if quant else None,
                'calibration_policy':{k:calibration[k] for k in ['policy','rows','identities','training_input_sha256','training_targets_sha256','clip_candidates','criterion']} if calibration else None}
        if contract is None:contract=common
        elif common!=contract:raise ValueError('incomparable backend/quantization experiments')
        value=report['summary']['joint_rate']
        if type(value) not in (int,float) or not math.isfinite(value) or not 0<=value<=1:raise ValueError('invalid joint metric')
        available[seed]={'joint_rate':value,'selected_clip':quant['clip_factor'] if quant else None}
    missing=[s for s in expected if s not in available]
    return {'expected_seeds':expected,'available':available,'missing':missing,'complete':not missing,
            'mean_joint_rate':math.fsum(v['joint_rate'] for v in available.values())/3 if not missing else None,
            'comparison_contract':contract,'scope':'clip selection may differ by seed under the same registered calibration policy; missing seeds do not yield a complete mean'}
