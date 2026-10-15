"""Validate new protocol evidence and resource arithmetic before its processing implementation."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
from PIL import Image,ImageChops

ROOT=Path(__file__).resolve().parents[1];LAB=ROOT/'labs/101-image-resolution';INPUT=LAB/'model-inputs-v1'
def read(path):return json.loads(path.read_text(encoding='utf-8'))
def identity(path):
    data=path.read_bytes();return dict(path=path.relative_to(ROOT).as_posix(),bytes=len(data),sha256=hashlib.sha256(data).hexdigest())


def main():
    assert not (LAB/'model_io.py').exists() and not (LAB/'score_predictions.py').exists()
    checks=[]
    def check(name,ok,detail):
        assert ok,name
        checks.append(dict(name=name,passed=True,detail=detail))
    for freeze in [LAB/'input-freeze.json',INPUT/'freeze.json']:
        for r in read(freeze)['files']:assert identity(ROOT/r['path'])==r
    check('old15_new10_frozen_files',True,'Original47-case input set unchanged; new model inputs separately frozen.')
    requests=read(INPUT/'requests.json');targets=read(INPUT/'targets.json');spec=read(INPUT/'spec.json')
    assets={a['id']:a for a in read(INPUT/'assets.json')}
    def load_image(key):
        a=assets[key];assert identity(ROOT/a['path'])==a['identity']
        return Image.open(ROOT/a['path']).convert('RGB')
    a,b,c=[load_image(k) for k in ['card-a-detail-43','card-a-detail-81','card-a-left-crop']]
    difference=ImageChops.difference(a,b).getbbox()
    check('distinct_detail_witness',difference is not None and difference[0]>=682 and difference[1]>=340
          and difference[2]<=693 and difference[3]<=347,dict(actual_difference_box=difference))
    check('identical_observed_crop',a.crop((0,0,448,448)).tobytes()==b.crop((0,0,448,448)).tobytes()==c.tobytes(),
          'Same provided pixels can arise from43 or81; VALUE18 remains visible and does not determine DETAIL.')
    for r in requests:
        flatten=[x['image_id'] for m in r['messages'] if isinstance(m['content'],list)
                 for x in m['content'] if x['type']=='image']
        assert flatten==r['image_order'] and all(k in assets for k in flatten)
        assert r['messages'][-1]['role']=='user' and r['id'] in targets
        assert 'target' not in r and 'answer' not in r
    check('request_target_separation_and_image_replay',True,16)
    by_id={r['id']:r for r in requests}
    train_groups={by_id[k]['group'] for k in spec['training']['train_ids']}
    validation_groups={by_id[k]['group'] for k in spec['training']['validation_ids']}
    check('group_separation',not train_groups&validation_groups,
          dict(train=sorted(train_groups),validation=sorted(validation_groups),diagnostics_excluded=True))
    check('history_arithmetic_and_order',targets['H02']['answer']==str(43-18)
          and by_id['H03']['image_order']==['card-a'] and by_id['H04']['image_order']==['card-a','card-a'],
          'History images retained; repeat occurrence is distinct from another asset.')
    check('negative_and_score_case_counts',len(read(INPUT/'negative-cases.json'))==9
          and len(read(INPUT/'score-reference.json'))==13,'Authored rejection and scoring references, not model predictions.')
    cfg=read(ROOT/'.references/multimodal-resolution/qwen2-vl-code-v1/model/config.json')
    index=read(ROOT/'.references/multimodal-resolution/qwen2-vl-code-v1/model/model.safetensors.index.json')
    d=cfg['hidden_size'];heads=cfg['num_attention_heads'];kv=cfg['num_key_value_heads'];head=d//heads;m=cfg['intermediate_size']
    attention=(d*d+d)+2*(d*kv*head+kv*head)+d*d
    text_layer=attention+3*d*m+2*d
    text=cfg['vocab_size']*d+cfg['num_hidden_layers']*text_layer+d
    v=cfg['vision_config'];vd=v['embed_dim'];vm=vd*v['mlp_ratio'];merged=vd*4
    patch=3*v['temporal_patch_size']*v['patch_size']**2*vd
    vision_block=(3*vd*vd+3*vd)+(vd*vd+vd)+(vd*vm+vm)+(vm*vd+vd)+4*vd
    merger=2*vd+(merged*merged+merged)+(merged*d+d)
    vision_without_merger=patch+v['depth']*vision_block
    total=text+vision_without_merger+merger
    check('parameter_arithmetic',text==1543714304 and vision_without_merger==631183360
          and merger==34087936 and total==2208985600,
          dict(text=text,vision_without_merger=vision_without_merger,merger=merger,total=total))
    check('index_payload_consistency',total*2==index['metadata']['total_size'],
          dict(calculated_two_byte_payload=total*2,declared_tensor_payload=index['metadata']['total_size'],
               limitation='Configuration/layer arithmetic agrees with metadata; weight tensors not read.'))
    kv_per_token=2*cfg['num_hidden_layers']*kv*head*2
    resource=dict(created_utc=datetime.now(timezone.utc).isoformat(),parameters=dict(text=text,
        vision_without_merger=vision_without_merger,merger=merger,total=total),
        intermediate=dict(text_layer=text_layer,vision_block=vision_block,patch_embedding=patch),
        storage_bytes=dict(all_bf16=total*2,all_fp32=total*4,merger_fp32_weights=merger*4,
            merger_extra_fp32_grad_and_two_adam_moments=merger*12,all_fp32_weight_grad_two_moments=total*16),
        kv_bytes=dict(per_token_batch1_fp16=kv_per_token,sequence2048_batch1=kv_per_token*2048,
                      sequence32768_batch1=kv_per_token*32768),
        formula='2*K/V*layers*KV_heads*head_dim*sequence_length*batch*element_bytes',
        not_included=['activations','attention workspace','temporary tensors','allocator reserved memory','loading peak','optimizer extra implementation buffers'],
        scope='Arithmetic only; not measured RAM/VRAM or feasibility guarantee.',
        sources=[identity(ROOT/'.references/multimodal-resolution/qwen2-vl-code-v1/model/config.json'),
                 identity(ROOT/'.references/multimodal-resolution/qwen2-vl-code-v1/model/model.safetensors.index.json')])
    for name,value in [('resolution-resource-arithmetic-v1.json',resource),
        ('resolution-model-reference-checks-v1.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),
            status='passed',checks=checks,implementation_absent=True,input_freeze=identity(INPUT/'freeze.json'),
            generator=identity(ROOT/'research/build-resolution-model-inputs-v1.py')))]:
        path=ROOT/'research'/name;assert not path.exists()
        path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(checks=len(checks),reference=identity(ROOT/'research/resolution-model-reference-checks-v1.json'),
        resources=identity(ROOT/'research/resolution-resource-arithmetic-v1.json')),ensure_ascii=False))


if __name__=='__main__':main()
