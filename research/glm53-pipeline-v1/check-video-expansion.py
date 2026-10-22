"""Reproduce the observed beam-expansion failure without instantiating a model."""
from runtime import R,C
from pathlib import Path
from types import SimpleNamespace
import copy,json
import torch
from transformers.modeling_outputs import BaseModelOutputWithPooling
from transformers.models.glm5_next.modeling_glm5_next import Glm5NextForConditionalGeneration
D=Path(__file__).resolve().parent
p=json.loads((D/'real-processor.json').read_bytes())
image=next(r for r in p['rows'] if r['name']=='released-processor-image')
video=next(r for r in p['rows'] if r['name']=='released-processor-video')
cfg=SimpleNamespace(**image['special_token_ids'])
receiver=SimpleNamespace(config=cfg)
rows=[]
for name,samples,modalities in [('image-only',[image],['image']),('video-only',[video],['video']),('mixed',[image,video],['image','video'])]:
 maxlen=max(len(s['input_ids'][0]) for s in samples)
 ids=torch.tensor([[0]*(maxlen-len(s['input_ids'][0]))+s['input_ids'][0] for s in samples])
 original={}
 for modality in modalities:
  s=image if modality=='image' else video
  original[modality]=BaseModelOutputWithPooling(pooler_output=(torch.ones(s['mm_placeholder_count'],4),))
 expanded=Glm5NextForConditionalGeneration._expand_multimodal_outputs(receiver,ids,copy.deepcopy(original),expand_size=2)
 observed={m:[len(x) for x in expanded[m].pooler_output] for m in modalities}
 expected={m:[image['mm_placeholder_count'] if m=='image' else video['mm_placeholder_count']]*2 for m in modalities}
 rows.append({'case':name,'observed_feature_lengths':observed,'expected_feature_lengths':expected,
  'matches_expected':observed==expected,'raw_video_token_count':int((ids==cfg.video_token_id).sum()),
  'expanded_image_token_count':int((ids==cfg.image_token_id).sum())})
assert rows[0]['matches_expected'] and not rows[1]['matches_expected'] and not rows[2]['matches_expected']
assert rows[1]['observed_feature_lengths']['video']==[]
report={'source_method_calls':3,'model_instantiations':0,'model_forward_calls':0,'rows':rows,
 'diagnosis':'expanded video frame placeholders use image_token_id; helper counts video_token_id and does not separate spans when counting image tokens',
 'upstream_files_modified':False,'workaround_applied':False,'GPU_calls':0}
out=D/'video-expansion.json';assert not out.exists();out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
