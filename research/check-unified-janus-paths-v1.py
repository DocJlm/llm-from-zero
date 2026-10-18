"""Original finite mechanisms and local asset checks; no Janus module execution."""
from pathlib import Path
from datetime import datetime, timezone
import ast
import hashlib
import json
import math
import platform
import torch
import torch.nn.functional as F
import tokenizers

R = Path(__file__).resolve().parents[1]
INPUT = R/'research/unified-janus-paths-inputs-v1.json'
SPEC = R/'research/unified-janus-paths-spec-v1.md'
OUT = R/'research/unified-janus-paths-check-v1.json'
assert not OUT.exists(), 'Never overwrite evidence'
data = json.loads(INPUT.read_text(encoding='utf8'))
torch.set_num_threads(1)
base = R/'.references/multimodal-unified/janus-original-assets'
source = R/'.references/multimodal-unified/janus-original-code'
def read(rev, name):
    return json.loads((base/rev/name).read_text(encoding='utf8'))
def identity(path):
    b=path.read_bytes()
    return dict(path=path.relative_to(R).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
rev,old,cur = [data[k] for k in ['asset_revision','earlier_revision','current_comparison_revision']]
config = read(rev,'config.json')
checks = []
def check(name, passed, evidence):
    checks.append(dict(name=name,passed=bool(passed),evidence=evidence))
report = dict(scope=data['scope'],started_at=datetime.now(timezone.utc).isoformat(),
              python=platform.python_version(),torch=torch.__version__,tokenizers=tokenizers.__version__,
              device='cpu',threads=1,model_runs=0,optimizer_calls=0,weights_downloaded=False,
              input=identity(INPUT),spec=identity(SPEC),script=identity(Path(__file__).resolve()),
              manifests=[identity(R/data[k]) for k in ['asset_manifest','source_manifest']],checks=checks)
try:
    manifest=json.loads((R/data['asset_manifest']).read_text(encoding='utf8'))
    for f in manifest['files']:
        actual=identity(R/f['path'])
        assert all(actual[k]==f[k] for k in actual)
    cfgU=config['aligner_config']['params']
    cfgG=config['gen_aligner_config']['params']
    codecfg=config['gen_vision_config']['params']
    vq_tree=ast.parse((source/'janus/models/vq_model.py').read_text(encoding='utf8'))
    modelargs=next(n for n in vq_tree.body if isinstance(n,ast.ClassDef) and n.name=='ModelArgs')
    defaults={n.target.id:ast.literal_eval(n.value) for n in modelargs.body
              if isinstance(n,ast.AnnAssign) and n.target.id in ['codebook_size','codebook_embed_dim']}
    check('assets_and_shapes',config['vision_config']['params']['image_size']//16==24
          and read(rev,'processor_config.json')['num_image_tokens']==576
          and [cfgU['input_dim'],cfgU['n_embed'],cfgG['input_dim'],cfgG['n_embed']]==[1024,2048,8,2048]
          and codecfg['image_token_size']==defaults['codebook_size']==16384
          and codecfg['n_embed']==defaults['codebook_embed_dim']==8,
          dict(asset_files_verified=len(manifest['files']),understanding=[576,1024,2048],
               generation=[16384,8,2048],grid=[24,24],four_upsamples=24*2**4,
               vq_constructor='called without config params; inspected defaults coincide'))

    tok=tokenizers.Tokenizer.from_file(str(base/rev/'tokenizer.json'))
    names=['<｜begin▁of▁sentence｜>','<｜end▁of▁sentence｜>','<｜▁pad▁｜>','<begin_of_image>','<end_of_image>']
    ids={n:tok.token_to_id(n) for n in names}
    before_size=tok.get_vocab_size()
    missing=tok.token_to_id('<image_placeholder>') is None
    added=tok.add_special_tokens(['<image_placeholder>'])
    placeholder=tok.token_to_id('<image_placeholder>')
    prompt_ids=tok.encode('User: 一个红色方块\n\nAssistant:<begin_of_image>').ids
    check('selected_tokenizer_operations',list(ids.values())==[100000,100001,100015,100016,100593]
          and missing and added==1 and placeholder==100594
          and placeholder<config['language_config']['vocab_size']
          and prompt_ids[0]==100000 and prompt_ids[-1]==100016,
          dict(special_ids=ids,original_runtime_vocab_size=before_size,added_placeholder=placeholder,
               prompt_ids=prompt_ids,image0_text_id=tok.token_to_id('<image_0>'),
               note='Local tokenizers runtime only; no full VLChatProcessor or model loading'))

    oldcfg,newcfg=read(old,'tokenizer_config.json'),read(rev,'tokenizer_config.json')
    conv_tree=ast.parse((source/'janus/utils/conversation.py').read_text(encoding='utf8'))
    templates=[]
    for n in ast.walk(conv_tree):
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='register_conv_template':
            templates += [ast.literal_eval(k.value) for k in n.args[0].keywords if k.arg=='name']
    current_template=read(cur,'processor_config.json')['sft_format']
    check('asset_revision_boundaries',oldcfg['pad_token'] is None
          and newcfg['pad_token']=='<｜▁pad▁｜>'
          and oldcfg['added_tokens_decoder']==newcfg['added_tokens_decoder']
          and read(rev,'processor_config.json')['sft_format'] in templates
          and current_template not in templates
          and not read(rev,'preprocessor_config.json')['do_normalize']
          and read(cur,'preprocessor_config.json')['do_normalize'],
          dict(old_missing_pad_falls_back_to_eos=100001,repaired_pad=100015,
               old_registered_templates=templates,current_requested_template=current_template,
               current_asset_old_source_pair='rejected by static name check; full loader not executed',
               configuration_json_equal=read(rev,'config.json')==read(cur,'config.json')))

    pixels=torch.tensor(data['pixels'],dtype=torch.float64)
    scaled=pixels/255
    normalized=(scaled-.5)/.5
    check('pixel_scaling_difference',scaled[0]==0 and scaled[-1]==1
          and normalized[0]==-1 and normalized[-1]==1 and not torch.equal(scaled,normalized),
          dict(original_scaled=scaled.tolist(),current_normalized=normalized.tolist(),
               scope='pointwise arithmetic only, not interpolation or quality comparison'))

    features=torch.tensor(data['features'],dtype=torch.float64)
    valid=torch.tensor(data['valid_sequence_mask'],dtype=torch.bool)
    invalid=torch.tensor(data['invalid_sequence_mask'],dtype=torch.bool)
    feature_mask=torch.ones((2,2),dtype=torch.bool)
    good=torch.zeros((2,4,2),dtype=torch.float64)
    good[valid]=features[feature_mask]
    bad=torch.zeros_like(good);bad[invalid]=features[feature_mask]
    per_row_guard=torch.equal(invalid.sum(-1),feature_mask.sum(-1))
    check('per_sample_mask_correspondence',valid.sum()==feature_mask.sum()==invalid.sum()
          and good[0,0,1]==0 and good[1,1,1]==1
          and bad[1,0,1]==0 and not per_row_guard,
          dict(correct_output=good.tolist(),wrong_output=bad.tolist(),
               destination_counts=invalid.sum(-1).tolist(),feature_counts=feature_mask.sum(-1).tolist(),
               invalid_pair_rejected_by_per_row_check=not per_row_guard))

    z=torch.tensor(data['z'],dtype=torch.float64,requires_grad=True)
    book=torch.tensor(data['codebook'],dtype=torch.float64)
    norm=F.normalize(z,dim=-1)
    distances=((book-norm)**2).sum(-1)
    index=distances.argmin()
    q=book[index]
    ste=norm+(q-norm).detach()
    direction=torch.tensor(data['loss_direction'],dtype=torch.float64)
    grad=torch.autograd.grad((ste*direction).sum(),z)[0]
    step=data['finite_difference_step']
    def hard_loss(values):
        v=F.normalize(values,dim=-1)
        return (book[((book-v)**2).sum(-1).argmin()]*direction).sum().item()
    finite=[]
    for i in range(2):
        delta=torch.zeros(2,dtype=torch.float64);delta[i]=step
        finite.append((hard_loss(z.detach()+delta)-hard_loss(z.detach()-delta))/(2*step))
    source_z=norm.detach().clone().requires_grad_()
    source_q=q.detach().clone().requires_grad_()
    vq=(source_q-source_z.detach()).square().mean()
    commit=data['commit_beta']*(source_q.detach()-source_z).square().mean()
    vq_grads=torch.autograd.grad(vq,[source_z,source_q],allow_unused=True)
    commit_grads=torch.autograd.grad(commit,[source_z,source_q],allow_unused=True)
    check('vq_forward_and_surrogate_gradient',index.item()==1
          and index.item()==(book@norm).argmax().item()
          and torch.equal(ste,q)
          and torch.allclose(grad,torch.tensor([-.064,.048],dtype=torch.float64),atol=1e-12,rtol=0)
          and finite==[0.,0.] and vq_grads[0] is None and commit_grads[1] is None,
          dict(chosen_code=index.item(),normalized_input=norm.detach().tolist(),
               forward_value=ste.detach().tolist(),surrogate_raw_input_gradient=grad.tolist(),
               actual_hard_argmin_finite_difference=finite,
               codebook_loss_gradient=vq_grads[1].tolist(),commit_input_gradient=commit_grads[0].tolist(),
               note='Surrogate gradient is not the derivative of the discrete nearest-code map'))

    cond=torch.tensor(data['conditional_probabilities'],dtype=torch.float64).log()
    uncond=torch.tensor(data['unconditional_probabilities'],dtype=torch.float64).log()
    guided=[torch.softmax(uncond+s*(cond-uncond),dim=-1).tolist() for s in data['guidance_scales']]
    duplicated=torch.tensor(data['chosen_codes']).repeat_interleave(2).tolist()
    check('cfg_probability_and_shared_history',abs(guided[0][0]-.5)<1e-12
          and abs(guided[1][0]-.8)<1e-12 and abs(guided[2][0]-16/17)<1e-12
          and duplicated==[7,7,3,3,9,9],
          dict(probabilities_by_scale=guided,interleaved_branch_codes=duplicated))

    def valid_codes(codes):
        if len(codes)!=576 or any(not isinstance(x,int) or not 0<=x<16384 for x in codes):
            raise ValueError('Expected exactly 576 local image codes in [0,16383]')
    valid_codes([0]*576)
    rejected=0
    for bad_codes in [[0]*575,[0]*577,[-1]+[0]*575,[16384]+[0]*575,[100017]+[0]*575]:
        try:valid_codes(bad_codes)
        except ValueError:rejected+=1
    check('code_shape_and_namespace_rejections',rejected==5,dict(accepted_length=576,rejected_cases=rejected))
    report.update(passed=all(x['passed'] for x in checks),finished_at=datetime.now(timezone.utc).isoformat())
except Exception as error:
    report.update(passed=False,error=repr(error));raise
finally:
    OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(passed=report.get('passed',False),groups=len(checks),
                         failed=[x['name'] for x in checks if not x['passed']])))
assert report['passed']
