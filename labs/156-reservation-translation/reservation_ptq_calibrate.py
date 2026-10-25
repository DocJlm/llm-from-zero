"""Clip-factor selection on a predeclared training subset, never validation/test truth."""
from pathlib import Path
import hashlib,json,shutil,time
import torch
from reservation_io import Vocabulary,read_jsonl
from reservation_infer import inputs_tensor,pad
from reservation_fusion_io import encode_fusion
from reservation_candidates import align_candidates
from reservation_backend import load_backend
from reservation_quant_pack import write_pack
from reservation_quant_read import load_quantized

CLIPS=(1.0,0.99,0.95)
def file_hash(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def save(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
@torch.no_grad()
def calibration_logits(model,vocab,inputs,targets,candidates,batch_size=2):
    model.eval();output=[]
    for start in range(0,len(inputs),batch_size):
        rows=inputs[start:start+batch_size]
        source=inputs_tensor(rows,vocab) if candidates is None else pad(encode_fusion(rows,candidates[start:start+batch_size],vocab,model.config['input_limit']))
        y=pad([vocab.encode(text,128,bos=True) for text in targets[start:start+batch_size]])
        logits=model(source,y[:,:-1]);valid=y[:,1:].ne(0)
        output.append(logits[valid].cpu().clone())
    return torch.cat(output,dim=0)

def calibrate(model_path,kind,data,out,candidate_path=None,rows=8,group_size=64,threads=2):
    started=time.perf_counter();data=Path(data);out=Path(out)
    if kind not in {'base','fusion'} or type(rows) is not int or rows<1 or threads<1:raise ValueError('invalid calibration configuration')
    torch.set_num_threads(threads);torch.use_deterministic_algorithms(True)
    train_inputs=read_jsonl(data/'train/inputs.jsonl');train_targets=read_jsonl(data/'train/targets.jsonl')
    by={(t['id'],t['instruction_lang']):t['reference'] for t in train_targets};keys=[(r['id'],r['instruction_lang']) for r in train_inputs]
    if len(set(keys))!=len(keys) or len(by)!=len(train_targets) or set(keys)!=set(by) or rows>len(keys):raise ValueError('calibration training identity/size mismatch')
    if (kind=='fusion')!=(candidate_path is not None):raise ValueError('calibration candidate/backend mismatch')
    candidates=align_candidates(train_inputs,read_jsonl(candidate_path)) if candidate_path else None
    if candidates and any(c['origin']!='neural' for c in candidates):raise ValueError('calibration uses registered neural training candidates only')
    inputs=train_inputs[:rows];targets=[by[k] for k in keys[:rows]];candidates=candidates[:rows] if candidates else None
    model,vocab,bundle,_=load_backend(model_path,kind)
    signature=bundle['training_signature']
    for rel in ['train/inputs.jsonl','train/targets.jsonl']:
        if signature['files'][rel]!=file_hash(data/rel):raise ValueError('calibration data is not the model training split')
    if kind=='fusion' and signature['candidates']['train']!=file_hash(candidate_path):raise ValueError('calibration candidates differ from fusion training candidates')
    out.mkdir(parents=True,exist_ok=False)
    contract={'policy':'first registered training rows, fixed before evaluation','rows':rows,'identities':[{'id':k[0],'instruction_lang':k[1]} for k in keys[:rows]],
              'training_input_sha256':file_hash(data/'train/inputs.jsonl'),'training_targets_sha256':file_hash(data/'train/targets.jsonl'),
              'training_candidates_sha256':file_hash(candidate_path) if candidate_path else None,'clip_candidates':list(CLIPS),
              'criterion':'minimum FP32-logit MSE over valid teacher-forced training target positions and full vocabulary; ties favor larger clip',
              'batch_size':2,'threads':threads,'test_or_validation_used':False,'model_sha256':file_hash(model_path)}
    save(out/'calibration-contract.json',contract);reference=calibration_logits(model,vocab,inputs,targets,candidates)
    baseline_calls=dict(model.calls);trials=[];selected={}
    for bits in [4,8]:
        folder=out/f'int{bits}';folder.mkdir()
        for clip in CLIPS:
            path=folder/f'clip-{round(clip*100):03d}.qpack';tick=time.perf_counter();packed=write_pack(model_path,path,bits,group_size,clip,contract)
            restored,restored_vocab,decoded,storage=load_quantized(path)
            actual=calibration_logits(restored,restored_vocab,inputs,targets,candidates)
            if actual.shape!=reference.shape:raise ValueError('calibration logit shape changed')
            mse=float((actual.double()-reference.double()).square().mean())
            if not torch.isfinite(torch.tensor(mse)):raise ValueError('nonfinite calibration error')
            trial={'bits':bits,'clip_factor':clip,'calibration_logit_mse':mse,'pack':packed,'readback_storage':storage,'model_calls':dict(restored.calls),'seconds':time.perf_counter()-tick}
            trials.append(trial);print(json.dumps({'kind':kind,'bits':bits,'clip':clip,'logit_mse':mse}),flush=True)
        best=min([t for t in trials if t['bits']==bits],key=lambda t:(t['calibration_logit_mse'],-t['clip_factor']))
        shutil.copyfile(best['pack']['path'],folder/'selected.qpack');selected[str(bits)]={'clip_factor':best['clip_factor'],'calibration_logit_mse':best['calibration_logit_mse'],
                    'path':str(folder/'selected.qpack'),'sha256':file_hash(folder/'selected.qpack'),'storage':best['readback_storage'],'weight_error':best['pack']['weight_error']}
    report={'kind':kind,'contract':contract,'baseline_model_calls':baseline_calls,'valid_reference_positions':reference.shape[0],'vocabulary_size':reference.shape[1],
            'trials':trials,'selected':selected,'seconds':time.perf_counter()-started,'neural_backward_calls':0,'updates':0,'native_low_bit_execution':False}
    save(out/'calibration-results.json',report);return report
