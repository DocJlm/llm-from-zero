"""Static arithmetic against declared upstream tests, without importing a model."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/vit-parameter-arithmetic-v1.json'


def counts(height,width,ph,pw,channels,hidden,mlp,layers,classes,cls=True):
    assert height%ph==width%pw==0
    patches=(height//ph)*(width//pw);length=patches+int(cls)
    block=dict(qkv_weight=3*hidden**2,qkv_bias=3*hidden,out_weight=hidden**2,out_bias=hidden,
               two_layer_norms=4*hidden,mlp_weights=2*hidden*mlp,mlp_bias=mlp+hidden)
    parts=dict(patch_projection=ph*pw*channels*hidden+hidden,class_token=hidden if cls else 0,
               position_table=length*hidden,encoder_blocks=layers*sum(block.values()),
               final_layer_norm=2*hidden,classifier=hidden*classes+classes)
    return dict(patch_count=patches,sequence_length=length,one_block=block,parts=parts,total=sum(parts.values()))


def main():
    if OUT.exists():raise RuntimeError('preserve existing arithmetic record')
    # Literal declarations from models_test.py, not execution output or rounded paper counts.
    declared=[('ViT-B_16',16,768,3072,12,86567656),('ViT-B_32',32,768,3072,12,88224232),
              ('ViT-L_16',16,1024,4096,24,304326632),('ViT-L_32',32,1024,4096,24,306535400),
              ('ViT-H_14',14,1280,5120,32,632045800)]
    rows=[]
    for name,p,d,m,l,expected in declared:
        derived=counts(224,224,p,p,3,d,m,l,1000)
        assert derived['total']==expected,(name,derived['total'],expected)
        rows.append(dict(name=name,shape=dict(H=224,W=224,C=3,P=p,D=d,M=m,depth=l,K=1000),declared=expected,derived=derived,matched=True))
    toy=counts(4,6,2,2,3,4,8,2,3);assert toy['total']==451
    variants=[]
    for h,w,p in [(224,224,16),(224,224,8),(448,448,16)]:
        derived=counts(h,w,p,p,3,768,3072,12,1000);length=derived['sequence_length']
        variants.append(dict(H=h,W=w,P=p,parameters=derived,single_fp32_scores=dict(batch=1,heads=12,elements=12*length*length,bytes=12*length*length*4)))
    sources=[]
    for path in [ROOT/'.references/multimodal-vit/primary-v1/code/vit_jax/models_test.py',ROOT/'.references/multimodal-vit/primary-v1/code/vit_jax/configs/models.py',Path(__file__)]:
        raw=path.read_bytes();sources.append(dict(path=path.relative_to(ROOT).as_posix(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
    report=dict(status='static_arithmetic_matches_five_upstream_declarations',rows=rows,toy=toy,resolution_patch_variants=variants,sources=sources,
                model_imported=False,model_instantiated=False,upstream_tests_run=False,weights_downloaded=False,
                limitations='Counts assume biases, learned absolute position table, CLS, no pre_logits, full parameters of a model initialized at the specified grid; score bytes count one materialized attention array only, not peak memory or an efficient attention kernel.')
    with OUT.open('x',encoding='utf-8') as f:json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps(dict(matched=len(rows),toy_parameters=toy['total'],variants=[dict(H=v['H'],P=v['P'],parameters=v['parameters']['total'],score_bytes=v['single_fp32_scores']['bytes']) for v in variants])))


if __name__=='__main__':main()
