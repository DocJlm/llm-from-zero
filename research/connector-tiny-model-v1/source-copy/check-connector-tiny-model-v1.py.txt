"""Actual fixed HF code, random tiny CPU weights; no pretrained quality/GPU claims."""
from __future__ import annotations
from datetime import datetime, timezone
import hashlib
import importlib.metadata as metadata
import json
import os
from pathlib import Path
import shutil

os.environ["HF_HUB_OFFLINE"]="1"
os.environ["TRANSFORMERS_OFFLINE"]="1"
import numpy as np
import torch
from torch.nn import functional as F
from transformers import CLIPVisionConfig,LlamaConfig,LlavaConfig,LlavaForConditionalGeneration

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"research/connector-tiny-model-v1"


def ident(p,base=ROOT):
    b=p.read_bytes()
    return dict(path=p.relative_to(base).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def save(p,v):
    with p.open("x",encoding="utf-8",newline="\n") as f:
        f.write(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+"\n")


def main():
    assert not OUT.exists()
    OUT.mkdir();(OUT/"source-copy").mkdir()
    shutil.copyfile(__file__,OUT/"source-copy/check-connector-tiny-model-v1.py.txt")
    checks=[];observations={}
    def check(name,condition,**details):
        checks.append(dict(name=name,passed=bool(condition),**details))
        if not condition:raise AssertionError(name)
    def same(name,a,b,atol=1e-6,rtol=1e-5):
        check(name,torch.allclose(a,b,atol=atol,rtol=rtol),
              max_absolute_error=float((a-b).abs().max().detach()),atol=atol,rtol=rtol)
    try:
        torch.set_num_threads(1);torch.manual_seed(1604)
        vision=CLIPVisionConfig(hidden_size=16,intermediate_size=32,num_hidden_layers=2,
                               num_attention_heads=4,image_size=16,patch_size=4,attention_dropout=0.0)
        language=LlamaConfig(vocab_size=64,hidden_size=16,intermediate_size=32,num_hidden_layers=2,
                              num_attention_heads=4,num_key_value_heads=4,max_position_embeddings=128,
                              bos_token_id=1,eos_token_id=2,pad_token_id=61,attention_dropout=0.0,
                              tie_word_embeddings=False)
        config=LlavaConfig(vision_config=vision.to_dict(),text_config=language.to_dict(),
                           image_token_index=60,image_seq_length=16,pad_token_id=61,
                           vision_feature_layer=-2,vision_feature_select_strategy="default",
                           projector_hidden_act="gelu",tie_word_embeddings=False)
        config._attn_implementation="eager"
        config.text_config._attn_implementation="eager"
        config.vision_config._attn_implementation="eager"
        model=LlavaForConditionalGeneration(config).float().cpu().eval()
        initial={k:v.detach().clone() for k,v in model.state_dict().items()}
        save(OUT/"config.json",model.config.to_dict())
        np.savez_compressed(OUT/"initial-parameters.npz",**{k:v.numpy() for k,v in initial.items()})
        ids=torch.tensor([[1]+[60]*16+[10,11,12,2,61],[1]+[60]*16+[13,14,15,16,2]])
        attention=ids.ne(61).long()
        labels=torch.full_like(ids,-100)
        labels[0,19:21]=ids[0,19:21];labels[1,19:22]=ids[1,19:22]
        pixels=torch.linspace(-1,1,2*3*16*16).reshape(2,3,16,16)
        np.savez_compressed(OUT/"inputs.npz",input_ids=ids.numpy(),attention_mask=attention.numpy(),
                            labels=labels.numpy(),pixel_values=pixels.numpy())
        batch=dict(input_ids=ids,attention_mask=attention,pixel_values=pixels,labels=labels,use_cache=False)
        with torch.no_grad():
            actual=model(**batch)
            features=model.model.vision_tower(pixels,output_hidden_states=True).hidden_states[-2][:,1:]
            projected=model.model.multi_modal_projector(features)
            embed=model.get_input_embeddings()(ids).clone()
            replaced=embed.masked_scatter((ids==60).unsqueeze(-1).expand_as(embed),projected)
            hidden=model.model.language_model(inputs_embeds=replaced,attention_mask=attention,use_cache=False).last_hidden_state
            manual_logits=model.lm_head(hidden)
            manual_loss=F.cross_entropy(actual.logits[:,:-1].reshape(-1,64),labels[:,1:].reshape(-1),ignore_index=-100)
        check("patch shape excludes CLS",tuple(features.shape)==(2,16,16))
        check("projector preserves patch count",tuple(projected.shape)==(2,16,16))
        check("five unshifted targets",int((labels[:,1:]!=-100).sum())==5)
        same("manual embedding replacement logits",actual.logits,manual_logits)
        same("one shift causal loss",actual.loss,manual_loss)
        np.savez_compressed(OUT/"forward.npz",vision_features=features.numpy(),projected=projected.numpy(),
                            replaced=replaced.numpy(),logits=actual.logits.numpy(),loss=actual.loss.numpy())

        model.requires_grad_(False);model.model.multi_modal_projector.requires_grad_(True)
        trainable=[(n,p) for n,p in model.named_parameters() if p.requires_grad]
        check("exactly four projector tensors trainable",len(trainable)==4 and all("multi_modal_projector" in n for n,p in trainable))
        captured=[]
        def retain(module,args,output):
            output.retain_grad();captured.append(output)
        hook=model.model.multi_modal_projector.register_forward_hook(retain)
        model.zero_grad(set_to_none=True);loss=model(**batch).loss;loss.backward();hook.remove()
        baseline={n:p.grad.detach().clone() for n,p in trainable}
        check("frozen language model still passes input gradient",captured[0].grad is not None and float(captured[0].grad.norm())>0,
              gradient_norm=float(captured[0].grad.norm()))
        for n,p in trainable:
            check(n+" finite nonzero gradient",p.grad is not None and bool(torch.isfinite(p.grad).all()) and float(p.grad.norm())>0,
                  norm=float(p.grad.norm()))
        check("frozen weights have no grads",all(p.grad is None for p in model.parameters() if not p.requires_grad))
        np.savez_compressed(OUT/"projector-gradients.npz",**{n:g.numpy() for n,g in baseline.items()})

        # Simulated sequential ranks test normalization algebra, not actual DDP collectives.
        correct=[];incorrect=[]
        for rank in range(2):
            one={k:v[rank:rank+1] if isinstance(v,torch.Tensor) else v for k,v in batch.items()}
            local_n=int((one['labels'][:,1:]!=-100).sum())
            for target in [correct,incorrect]:
                model.zero_grad(set_to_none=True)
                local_loss=model(**one).loss
                scaled=local_loss*local_n*2/5 if target is correct else local_loss
                scaled.backward()
                target.append({n:p.grad.detach().clone() for n,p in trainable})
        max_wrong=0.0
        for n,p in trainable:
            same(n+" two-rank token-weighted gradient",(correct[0][n]+correct[1][n])/2,baseline[n])
            max_wrong=max(max_wrong,float(((incorrect[0][n]+incorrect[1][n])/2-baseline[n]).abs().max()))
        check("averaging local means differs on2vs3targets",max_wrong>1e-8,max_absolute_error=max_wrong)

        model.zero_grad(set_to_none=True)
        model.train();model.model.vision_tower.eval()
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant":False})
        model(**batch).loss.backward()
        for n,p in trainable:
            same(n+" nonreentrant checkpoint gradient",p.grad,baseline[n])
        model.gradient_checkpointing_disable();model.eval()
        optimizer=torch.optim.SGD([p for n,p in trainable],lr=0.1,momentum=0,weight_decay=0)
        optimizer.step()
        changed=[n for n,p in model.state_dict().items() if not torch.equal(p,initial[n])]
        check("one step changes projector only",bool(changed) and all("multi_modal_projector" in n for n in changed),changed=changed)
        np.savez_compressed(OUT/"after-sgd-projector.npz",**{n:p.detach().numpy() for n,p in trainable})
        model.zero_grad(set_to_none=True)
        with torch.no_grad():bad_loss=model(**batch).loss
        check("no_grad loss has no graph",not bad_loss.requires_grad)
        try:
            bad_loss.backward()
        except RuntimeError as exc:
            observations["no_grad_backward_error"]=str(exc)
        else:
            raise AssertionError("no_grad unexpectedly backpropagated")
        check("no_grad did not create gradients",all(p.grad is None for p in model.parameters()))

        # Restore initial weights before cache/generation comparisons.
        model.load_state_dict(initial);model.eval()
        single_ids=ids[:1,:21];single_mask=torch.ones_like(single_ids)
        with torch.no_grad():
            prefill=model(input_ids=single_ids,attention_mask=single_mask,pixel_values=pixels[:1],use_cache=True)
            next_id=prefill.logits[:,-1].argmax(-1,keepdim=True)
            continued=torch.cat([single_ids,next_id],dim=1)
            cached=model(input_ids=next_id,attention_mask=torch.ones_like(continued),
                         past_key_values=prefill.past_key_values,cache_position=torch.tensor([21]),use_cache=True)
            uncached=model(input_ids=continued,attention_mask=torch.ones_like(continued),pixel_values=pixels[:1],use_cache=False)
        same("cached next logits equal full recomputation",cached.logits[:,-1],uncached.logits[:,-1])
        calls=[]
        hook=model.model.vision_tower.register_forward_hook(lambda m,a,o:calls.append(1))
        with torch.no_grad():
            generated=model.generate(input_ids=single_ids,attention_mask=single_mask,pixel_values=pixels[:1],
                                      max_new_tokens=2,min_new_tokens=2,do_sample=False,num_beams=1,
                                      use_cache=True,pad_token_id=61,eos_token_id=2)
        hook.remove()
        check("generation retains full input prefix",torch.equal(generated[:,:21],single_ids))
        check("generation adds requested two symbols",generated.shape[1]==23)
        check("vision executes once during cached generation",len(calls)==1,vision_forward_calls=len(calls))
        observations["random_generated_ids"]=generated.tolist()
        observations["continuation_ids"]=generated[:,21:].tolist()
        save(OUT/"report.json",dict(created_utc=datetime.now(timezone.utc).isoformat(),
             status="tiny_random_HF_CPU_contract_passed_not_pretrained_inference_or_DDP_execution",
             checks=checks,check_count=len(checks),passed=True,observations=observations,
             seed=1604,dtype="float32; upstream norm/softmax float32 paths retained",threads=1,
             environment={n:metadata.version(n) for n in ['torch','transformers','numpy','safetensors']},
             source=ident(Path(__file__)),parameter_count=sum(p.numel() for p in model.parameters()),
             trainable_parameter_count=sum(p.numel() for n,p in trainable),
             scope="real fixed HF CLIP/Llama/MLP forward, CE, freeze/gradient/checkpoint/cache contract on random tiny model",
             distributed_scope="two sequential local rank losses; no process group or communication",
             pretrained_models_executed=0,random_tiny_models_executed=1,weights_downloaded=False,gpu_or_api_used=False))
    except Exception as exc:
        save(OUT/"error.json",dict(type=type(exc).__name__,message=str(exc),checks=checks,observations=observations))
        raise
    finally:
        save(OUT/"manifest.json",dict(files=[ident(p,OUT) for p in sorted(OUT.rglob('*')) if p.is_file()]))
    print(json.dumps(dict(report=ident(OUT/'report.json'),checks=len(checks),passed=True)))


if __name__=="__main__":
    main()
