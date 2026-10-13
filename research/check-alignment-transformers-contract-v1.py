"""Tiny random CPU encoders: check interfaces, never pretrained quality."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'research/alignment-transformers-contract-v1'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(name, obj):
    with (OUT/name).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(obj, stream, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write('\n')


def main():
    OUT.mkdir(exist_ok=False)
    (OUT/'source.py.txt').write_bytes(Path(__file__).read_bytes())
    os.environ['HF_HUB_OFFLINE'] = '1'
    checks = []
    report = dict(status='running', scope='two tiny randomly initialized CPU encoders; no downloaded model, tokenizer, processor or training', checks=checks)
    try:
        import numpy as np
        import torch
        import transformers
        from safetensors.torch import save_file
        from transformers import CLIPConfig, CLIPModel, SiglipConfig, SiglipModel
        assert transformers.__version__ == '4.57.3'
        source_manifest = json.loads((ROOT/'research/manifests/multimodal-alignment-transformers-v1.json').read_text(encoding='utf-8'))
        for record in source_manifest['files']:
            live = ROOT/'.venv-dense/Lib/site-packages/transformers'/record['name']
            assert sha(live) == record['installed']['sha256']
        torch.set_num_threads(1)
        torch.manual_seed(1603)
        vision = dict(hidden_size=8, intermediate_size=16, num_hidden_layers=2, num_attention_heads=2,
                      image_size=8, patch_size=4, attention_dropout=0.0)
        text = dict(hidden_size=8, intermediate_size=16, num_hidden_layers=2, num_attention_heads=2,
                    vocab_size=40, max_position_embeddings=8, attention_dropout=0.0)
        clip_config = CLIPConfig(text_config={**text, 'bos_token_id':30, 'eos_token_id':2, 'pad_token_id':31},
                                 vision_config=vision, projection_dim=8)
        sig_config = SiglipConfig(text_config={**text, 'bos_token_id':0, 'eos_token_id':1, 'pad_token_id':1},
                                 vision_config=vision)
        for config in [clip_config, sig_config]:
            config._attn_implementation = 'eager'
            config.text_config._attn_implementation = 'eager'
            config.vision_config._attn_implementation = 'eager'
        models = {'clip':CLIPModel(clip_config).eval(), 'siglip':SiglipModel(sig_config).eval()}
        initialization = {name:dict(logit_scale=float(m.logit_scale.detach().item()),
                                   logit_bias=float(m.logit_bias.detach().item()) if name=='siglip' else None)
                          for name,m in models.items()}
        with torch.no_grad():
            for model in models.values():
                model.logit_scale.fill_(float(np.log(3)))
            models['siglip'].logit_bias.fill_(-1.0)
        pixels = torch.linspace(-1, 1, 2*3*8*8).reshape(2,3,8,8)
        ids = {'clip':torch.tensor([[30,5,7,31,31,31,31,31],[30,9,31,31,31,31,31,31]]),
               'siglip':torch.tensor([[5,7,1,1,1,1,1,1],[9,1,1,1,1,1,1,1]])}
        clip_mask = torch.tensor([[1,1,1,1,0,0,0,0],[1,1,1,0,0,0,0,0]])
        save('inputs.json',dict(seed=1603, image=pixels.tolist(), token_ids={k:v.tolist() for k,v in ids.items()},
                               clip_attention_mask=clip_mask.tolist(), purpose='authored tensor/token IDs; no vocabulary interpretation'))
        tensors = {}
        def check(name, condition, details=None):
            checks.append(dict(name=name, passed=bool(condition), details=details))
            if not condition:
                raise AssertionError(name)
        def near(name, actual, expected):
            delta=float((actual-expected).abs().max())
            check(name, torch.allclose(actual,expected,atol=1e-5,rtol=1e-5),dict(max_absolute_error=delta,atol=1e-5,rtol=1e-5))
        def different(name, actual, expected):
            delta=float((actual-expected).abs().max())
            check(name, delta>1e-6,dict(max_absolute_difference=delta,minimum_observable_difference=1e-6))
        def rejects(name, call, error_types):
            try:
                call()
            except error_types as exc:
                check(name, True,dict(type=type(exc).__name__,message=str(exc)))
            else:
                check(name,False)
        with torch.inference_mode():
            for name, model in models.items():
                kwargs = {'attention_mask':clip_mask} if name=='clip' else {}
                captured={}
                def capture(module, args, output):
                    captured['attention']=output[1].detach().clone()
                handle=model.text_model.encoder.layers[0].self_attn.register_forward_hook(capture)
                try:
                    out=model(input_ids=ids[name],pixel_values=pixels,return_loss=True,output_attentions=True,**kwargs)
                finally:
                    handle.remove()
                raw_i=model.get_image_features(pixels)
                raw_t=model.get_text_features(ids[name],**kwargs)
                normal_i=raw_i/raw_i.norm(dim=-1,keepdim=True)
                normal_t=raw_t/raw_t.norm(dim=-1,keepdim=True)
                near(name+' forward normalized image',out.image_embeds,normal_i)
                near(name+' forward normalized text',out.text_embeds,normal_t)
                expected_logits=model.logit_scale.exp()*(normal_i@normal_t.T)
                if name=='siglip':expected_logits+=model.logit_bias
                near(name+' scaled logits',out.logits_per_image,expected_logits)
                near(name+' transpose logits',out.logits_per_text,out.logits_per_image.T)
                logits=out.logits_per_image
                if name=='clip':
                    label=torch.arange(2)
                    expected_loss=(torch.nn.functional.cross_entropy(logits,label)+torch.nn.functional.cross_entropy(logits.T,label))/2
                else:
                    labels=2*torch.eye(2)-1
                    expected_loss=torch.nn.functional.softplus(-labels*logits).sum()/2
                near(name+' built-in loss contract',out.loss,expected_loss)
                attention=captured['attention']
                near(name+' attention row sum',attention.sum(-1),torch.ones_like(attention.sum(-1)))
                if name=='clip':
                    check('CLIP upper causal attention zero',torch.count_nonzero(torch.triu(attention,diagonal=1))==0)
                    near('CLIP compatibility argmax EOS pooling',out.text_model_output.pooler_output,
                         out.text_model_output.last_hidden_state[torch.arange(2),ids[name].argmax(-1)])
                    near('CLIP CLS post-LN pooling',out.vision_model_output.pooler_output,
                         model.vision_model.post_layernorm(out.vision_model_output.last_hidden_state[:,0]))
                else:
                    check('SigLIP upper attention nonzero',float(torch.triu(attention,diagonal=1).abs().max())>1e-6)
                    near('SigLIP last-position text head',out.text_model_output.pooler_output,
                         model.text_model.head(out.text_model_output.last_hidden_state[:,-1]))
                    near('SigLIP learned-probe vision pooling',out.vision_model_output.pooler_output,
                         model.vision_model.head(out.vision_model_output.last_hidden_state))
                duplicated=torch.cat([ids[name],ids[name][:1]],dim=0)
                rect_kwargs={'attention_mask':torch.cat([clip_mask,clip_mask[:1]],dim=0)} if name=='clip' else {}
                rect=model(input_ids=duplicated,pixel_values=pixels,return_loss=False,**rect_kwargs)
                check(name+' rectangular score shape',tuple(rect.logits_per_image.shape)==(2,3))
                near(name+' candidate-independent old logits',rect.logits_per_image[:,:2],out.logits_per_image)
                near(name+' duplicate text embeddings',rect.text_embeds[0],rect.text_embeds[2])
                if name=='clip':
                    different('CLIP duplicate changes candidate softmax',rect.logits_per_image.softmax(-1)[:,:2],out.logits_per_image.softmax(-1))
                else:
                    near('SigLIP duplicate preserves old sigmoid',rect.logits_per_image.sigmoid()[:,:2],out.logits_per_image.sigmoid())
                rejects(name+' rectangular built-in loss rejected',
                        lambda:model(input_ids=duplicated,pixel_values=pixels,return_loss=True,**rect_kwargs),
                        (IndexError,RuntimeError))
                tall=torch.cat([pixels,pixels[:,:,:4,:]],dim=2)
                encoded=model.vision_model(tall,interpolate_pos_encoding=True)
                check(name+' interpolated rectangular sequence',tuple(encoded.last_hidden_state.shape)==(2,7 if name=='clip' else 6,8))
                rejects(name+' text beyond position table',lambda:model.get_text_features(torch.cat([ids[name],ids[name][:,:1]],dim=1)),ValueError)
                for key,value in dict(raw_image=raw_i,raw_text=raw_t,normalized_image=out.image_embeds,normalized_text=out.text_embeds,
                                      logits=out.logits_per_image,text_hidden=out.text_model_output.last_hidden_state,
                                      vision_hidden=out.vision_model_output.last_hidden_state,attention=attention,
                                      image_pool=out.vision_model_output.pooler_output,text_pool=out.text_model_output.pooler_output,
                                      rectangular_logits=rect.logits_per_image).items():
                    tensors[name+'/'+key]=value.cpu().tolist()
            clip,sig=models['clip'],models['siglip']
            full_clip=clip.text_model(ids['clip'])
            altered=ids['clip'].clone();altered[:,6]=8
            near('CLIP future token cannot affect earlier EOS',clip.text_model(altered).pooler_output,full_clip.pooler_output)
            near('CLIP removing trailing EOS pads preserves pool',clip.text_model(ids['clip'][:,:4]).pooler_output,full_clip.pooler_output)
            clip.text_model.eos_token_id=31
            near('CLIP explicit EOS branch agrees on ordinary inputs',clip.text_model(ids['clip']).pooler_output,full_clip.pooler_output)
            added=ids['clip'].clone();added[:,1]=35
            explicit=clip.text_model(added)
            near('CLIP explicit EOS survives higher token ID',explicit.pooler_output,
                 explicit.last_hidden_state[torch.arange(2),(added==31).int().argmax(-1)])
            clip.text_model.eos_token_id=2
            legacy=clip.text_model(added)
            near('CLIP legacy branch selects higher added ID',legacy.pooler_output,
                 legacy.last_hidden_state[torch.arange(2),added.argmax(-1)])
            different('CLIP added-ID branch difference',legacy.pooler_output,explicit.pooler_output)
            base_sig=sig.text_model(ids['siglip'])
            altered=ids['siglip'].clone();altered[:,6]=8
            changed=sig.text_model(altered)
            different('SigLIP future token changes first-position representation',changed.last_hidden_state[:,0],base_sig.last_hidden_state[:,0])
            different('SigLIP dynamic length changes pool',sig.text_model(ids['siglip'][:,:3]).pooler_output,base_sig.pooler_output)
            sig_mask=torch.tensor([[1,1,1,0,0,0,0,0],[1,1,0,0,0,0,0,0]])
            different('SigLIP adding padding mask changes baseline',sig.text_model(ids['siglip'],attention_mask=sig_mask).pooler_output,base_sig.pooler_output)
            extra_row=torch.cat([pixels,torch.full((2,3,1,8),0.123)],dim=2)
            rejects('CLIP rejects nonstandard size without interpolation',lambda:clip.get_image_features(extra_row),ValueError)
            near('SigLIP same-grid extra border silently discarded',sig.get_image_features(extra_row),sig.get_image_features(pixels))
            tensors['controls/siglip_short_pool']=sig.text_model(ids['siglip'][:,:3]).pooler_output.tolist()
            tensors['controls/siglip_masked_pool']=sig.text_model(ids['siglip'],attention_mask=sig_mask).pooler_output.tolist()
            tensors['controls/clip_added_legacy_pool']=legacy.pooler_output.tolist()
            tensors['controls/clip_added_explicit_pool']=explicit.pooler_output.tolist()
        save('tensors.json',tensors)
        configs={}
        for name,model in models.items():
            save_file({k:v.detach().cpu().contiguous() for k,v in model.state_dict().items()},str(OUT/(name+'-random.safetensors')))
            configs[name]=dict(config=model.config.to_dict(),parameters=sum(p.numel() for p in model.parameters()),
                               backend=model.text_model.encoder.layers[0].self_attn.config._attn_implementation,
                               initial_scalars=initialization[name],probe_scalars=dict(scale=3.0,bias=-1.0 if name=='siglip' else None))
        save('configs.json',configs)
        report.update(status='passed',created_utc=datetime.now(timezone.utc).isoformat(),seed=1603,checks_count=len(checks),
                      models={k:{'parameters':v['parameters'],'backend':v['backend']} for k,v in configs.items()},
                      environment=dict(python=sys.version,torch=torch.__version__,transformers=transformers.__version__,numpy=np.__version__),
                      verified_installed_source_files=len(source_manifest['files']),trained=False,pretrained_weights_downloaded=False,
                      tokenizer_or_processor_executed=False,gpu_used=False)
    except Exception as exc:
        report.update(status='failed',error=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
    save('report.json',report)
    save('manifest.json',dict(files=[dict(path=p.name,bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(OUT.iterdir()) if p.is_file()]))
    print(json.dumps({k:report.get(k) for k in ['status','checks_count','models','error','message']},ensure_ascii=False))
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':
    raise SystemExit(main())
