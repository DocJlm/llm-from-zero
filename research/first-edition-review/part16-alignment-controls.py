"""Replay the five input controls on the Lab99 CPU baseline (Transformers 4.57.3)."""
import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path

import numpy as np
from PIL import Image
import torch
from transformers import CLIPModel, CLIPTokenizer, SiglipModel, SiglipTokenizer

LAB = Path(__file__).resolve().parents[2] / 'labs/99-image-text-alignment'
ATOL, RTOL = 1e-5, 1e-4


def delta(actual, expected):
    diff = (actual - expected).abs()
    large = expected.abs() >= 1e-6
    return dict(max_abs=diff.max().item(),
                max_rel_over_floor=(diff[large]/expected[large].abs()).max().item() if large.any() else None,
                below_floor=int((~large).sum()), agrees=torch.allclose(actual, expected, atol=ATOL, rtol=RTOL))


@torch.inference_mode()
def controls(args):
    key = args.model
    clip = key == 'clip'
    torch.set_num_threads(1)
    spec = json.loads((LAB/'real-model-spec.json').read_bytes())['models'][key]
    for f in spec['files']:
        p = args.weights/f['name']
        with p.open('rb') as stream:
            if p.stat().st_size != f['bytes'] or file_digest(stream,'sha256').hexdigest() != f['sha256']:
                raise ValueError('Weight or metadata mismatch: '+p.name)
    model = (CLIPModel if clip else SiglipModel).from_pretrained(
        args.weights, local_files_only=True, weights_only=True, use_safetensors=not clip,
        dtype=torch.float32, attn_implementation='eager').eval()
    tok = (CLIPTokenizer if clip else SiglipTokenizer).from_pretrained(args.weights,local_files_only=True)
    run = args.baseline
    data = json.loads((LAB/'real-model-inputs/dataset.json').read_bytes())
    captions = [r['text'] for r in data['captions']]
    ids = [r['caption_id'] for r in data['captions']]
    image_ids = [r['image_id'] for r in data['images']]
    meta = json.loads((run/'score-check.json').read_bytes())
    if not meta['direct_agrees'] or ids!=meta['caption_ids'] or image_ids!=meta['image_ids']:
        raise ValueError('Expected the complete baseline in dataset order')
    args.out.mkdir(parents=True,exist_ok=False)
    length = 77 if clip else 64
    def inputs(texts, dynamic=False, mask=False):
        rows = [tok.build_inputs_with_special_tokens(tok.convert_tokens_to_ids(tok.tokenize(t))) for t in texts]
        if max(map(len,rows))>length:
            raise ValueError('Caption exceeds fixed length')
        width = max(map(len,rows)) if dynamic else length
        tensor = torch.tensor([row+[tok.pad_token_id]*(width-len(row)) for row in rows])
        result = {'input_ids':tensor}
        if clip or mask:
            result['attention_mask']=torch.tensor([[1]*len(row)+[0]*(width-len(row)) for row in rows])
        return result

    with np.load(run/'cpu-arrays.npz',allow_pickle=False) as z:
        pixels, image, text, reference = [torch.from_numpy(z[n]) for n in ['pixels','unit_image','raw_text','logits']]
        assert torch.equal(inputs(captions)['input_ids'],torch.from_numpy(z['input_ids']))
    normalize = torch.nn.functional.normalize
    def score(raw_text):
        return (image @ normalize(raw_text,dim=-1).T)*model.logit_scale.exp() + (0 if clip else model.logit_bias)
    prob = (lambda x: x.softmax(-1)) if clip else torch.sigmoid
    direct_reverse = score(model.get_text_features(**inputs(captions[::-1]))).flip(1)
    duplicated = score(model.get_text_features(**inputs(captions+[captions[0]])))
    trimmed = model.get_text_features(**inputs(captions,dynamic=True))
    overlength = 'an image of a red circle ' * 100
    try:
        inputs([overlength])
    except ValueError as e:
        rejected = str(e)
    else:
        raise AssertionError('Long caption accepted')
    first = {k:v[:1] for k,v in inputs(captions).items()}
    vis = model.vision_model(pixel_values=pixels[:1])
    txt = model.text_model(**first)
    patches = model.vision_model.embeddings.patch_embedding(pixels[:1])
    if clip:
        v_pool = model.vision_model.post_layernorm(vis.last_hidden_state[:,0,:])
        v_proj = model.visual_projection(v_pool)
        t_pool = txt.last_hidden_state[:,first['input_ids'][0].argmax(),:]
        t_proj = model.text_projection(t_pool)
    else:
        v_pool = model.vision_model.head(vis.last_hidden_state)
        v_proj = v_pool
        t_pool = model.text_model.head(txt.last_hidden_state[:,-1,:])
        t_proj = t_pool
    with np.load(run/'cpu-arrays.npz',allow_pickle=False) as z:
        image_ref = torch.from_numpy(z['raw_image'][:1])
    outlets = dict(vision_pool=delta(v_pool,vis.pooler_output),vision_vector=delta(v_proj,image_ref),
                   text_pool=delta(t_pool,txt.pooler_output),text_vector=delta(t_proj,text[:1]))
    templates = [t for c in data['captions'] for t in c['templates']]
    raw_templates = model.get_text_features(**inputs(templates))
    means = normalize(raw_templates,dim=-1).reshape(len(ids),3,-1).mean(1)
    assert (means.norm(dim=-1)>0).all()
    prototypes = normalize(means,dim=-1)
    template_scores = score(prototypes)
    def ranking(scores, names):
        return [sorted(names,key=lambda name:(-float(row[names.index(name)]),name)) for row in scores]
    ext_ids=ids+[data['candidate_controls']['duplicate_new_id']]
    dup_ranks=ranking(duplicated,ext_ids)
    # Remove duplicate concepts after ranking, keeping the best candidate for each.
    concepts={c['caption_id']:c['concept_id'] for c in data['captions']}
    concepts[ext_ids[-1]]=concepts[ids[0]]
    baseline_ranks=ranking(reference,ids)
    report = dict(model=key,revision=spec['revision'],image_ids=image_ids,caption_ids=ids,atol=ATOL,rtol=RTOL,
        baseline_logits=reference.tolist(),baseline_ranks=baseline_ranks,text_to_image_ranks=ranking(reference.T,image_ids),
        reverse=delta(direct_reverse,reference),duplicate_old=delta(duplicated[:,:-1],reference),duplicate_ids=ext_ids,
        duplicate_logits=duplicated.tolist(),duplicate_ranks=dup_ranks,
        duplicate_concepts=[list(dict.fromkeys(concepts[c] for c in row)) for row in dup_ranks],
        red_circle_probability_before=prob(reference)[:,0].tolist(),red_circle_probability_after=prob(duplicated)[:,0].tolist(),
        reverse_order_changes=sum(a!=b for a,b in zip(ranking(direct_reverse,ids),baseline_ranks)),
        duplicate_old_order_changes=sum([c for c in a if c!=ext_ids[-1]]!=b for a,b in zip(dup_ranks,baseline_ranks)),
        dynamic_length=inputs(captions,dynamic=True)['input_ids'].shape[1],dynamic_delta=delta(trimmed,text),
        overlength_error=rejected,pooling=outlets,template_texts=templates,template_logits=template_scores.tolist(),
        template_ranks=ranking(template_scores,ids),pixel_previews={})
    if not clip:
        report['fixed_length_mask_delta']=delta(model.get_text_features(**inputs(captions,mask=True)),text)
    tensors = dict(patch_projection=patches,vision_last=vis.last_hidden_state,vision_pool=v_pool,vision_projected=v_proj,
                   text_last=txt.last_hidden_state,text_pool=t_pool,text_projected=t_proj,template_vectors=raw_templates,
                   prototypes=prototypes,reverse_logits=direct_reverse)
    np.savez_compressed(args.out/'diagnostics.npz',**{k:t.numpy() for k,t in tensors.items()})
    mean = torch.tensor([0.48145466,0.4578275,0.40821073] if clip else [.5]*3)[:,None,None]
    std = torch.tensor([0.26862954,0.26130258,0.27577711] if clip else [.5]*3)[:,None,None]
    for i,image_id in enumerate(image_ids):
        rgb=((pixels[i]*std+mean).clamp(0,1)*255).round().to(torch.uint8).permute(1,2,0).numpy()
        out=args.out/(image_id+'.png')
        Image.fromarray(rgb).save(out)
        report['pixel_previews'][image_id]=sha256(out.read_bytes()).hexdigest()
    (args.out/'controls.json').write_bytes((json.dumps(report,indent=2,allow_nan=False)+'\n').encode())
    assert all(c['agrees'] for c in [report['reverse'],report['duplicate_old'],*outlets.values()])
    print(key,report['reverse']['max_abs'],report['duplicate_old']['max_abs'],report['dynamic_delta']['max_abs'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model',choices=['clip','siglip'],required=True)
    for name in ['weights','baseline','out']:
        p.add_argument('--'+name,type=Path,required=True)
    controls(p.parse_args())
