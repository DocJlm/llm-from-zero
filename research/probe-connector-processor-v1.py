"""Exercise only fixed local tokenizer/image processor; never instantiate a VLM."""
from datetime import datetime,timezone
import hashlib
import importlib.metadata as metadata
import json
import os
from pathlib import Path
import shutil

os.environ['HF_HUB_OFFLINE']='1'
os.environ['TRANSFORMERS_OFFLINE']='1'
os.environ['HF_HUB_DISABLE_TELEMETRY']='1'
import numpy as np
from PIL import Image
from transformers import CLIPImageProcessor,LlamaTokenizerFast,LlavaProcessor,LlavaConfig

ROOT=Path(__file__).resolve().parents[1]
MODEL=ROOT/'.references/multimodal-connector/model-intake-v1/model'
OUT=ROOT/'research/connector-processor-probe-v1'
INPUTS=ROOT/'labs/99-image-text-alignment/real-model-inputs/images'


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def identity(path,base=ROOT):
    b=path.read_bytes();return dict(path=path.relative_to(base).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf-8',newline='\n') as f:f.write(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def main():
    assert not OUT.exists() and not list(MODEL.glob('*.safetensors'))
    intake=read(ROOT/'research/manifests/multimodal-connector-model-intake-v1.json')
    for entry in intake['files']:assert identity(ROOT/entry['identity']['path'])==entry['identity']
    OUT.mkdir();(OUT/'inputs').mkdir();(OUT/'source-copy').mkdir()
    shutil.copyfile(__file__,OUT/'source-copy/probe-connector-processor-v1.py.txt')
    images={}
    for key,name in [('square','red_circle_center.png'),('landscape','red_circle_left_landscape.png'),('blue','blue_square_center.png')]:
        p=INPUTS/name;shutil.copyfile(p,OUT/'inputs'/name)
        with Image.open(p) as im:images[key]=im.convert('RGB')
    tokenizer=LlamaTokenizerFast.from_pretrained(str(MODEL),local_files_only=True)
    image_processor=CLIPImageProcessor.from_pretrained(str(MODEL),local_files_only=True)
    pc=read(MODEL/'processor_config.json');template=(MODEL/'chat_template.jinja').read_text(encoding='utf-8')
    processor=LlavaProcessor(image_processor=image_processor,tokenizer=tokenizer,chat_template=template,
                            **{k:v for k,v in pc.items() if k!='processor_class'})
    config=LlavaConfig.from_dict(read(MODEL/'config.json'))
    background=tuple(int(x*255) for x in image_processor.image_mean)
    source=images['landscape'];side=max(source.size);padded=Image.new('RGB',(side,side),background)
    padded.paste(source,((side-source.width)//2,(side-source.height)//2));padded.save(OUT/'inputs/landscape-author-pad.png')
    cases=[('square','USER: <image>\nName the color and shape. ASSISTANT:',images['square'],{}),
           ('landscape_native','USER: <image>\nName the color and shape. ASSISTANT:',images['landscape'],{}),
           ('landscape_author_pad','USER: <image>\nName the color and shape. ASSISTANT:',padded,{}),
           ('two_images','USER: <image>\n<image>\nCompare their colors. ASSISTANT:',[images['square'],images['blue']],{}),
           ('text_only','USER: Say hello. ASSISTANT:',None,{}),
           ('missing_image','USER: <image>\nName the color. ASSISTANT:',None,{}),
           ('extra_image','USER: <image>\nName the color. ASSISTANT:',[images['square'],images['blue']],{}),
           ('truncated_image','USER: <image>\nName the color. ASSISTANT:',images['square'],dict(truncation=True,max_length=32))]
    records=[];pixels={}
    for name,prompt,im,kwargs in cases:
        record=dict(case_id=name,prompt=prompt,kwargs=kwargs)
        try:
            batch=processor(text=prompt,images=im,return_tensors='np',**kwargs)
            ids=batch['input_ids'][0].tolist();mask=batch['attention_mask'][0].tolist();px=batch.get('pixel_values')
            if px is not None:
                pixels[name]=px;np.savez_compressed(OUT/f'{name}-pixels.npz',pixel_values=px)
            record.update(status='returned',input_ids=ids,attention_mask=mask,
                          image_token_positions=[i for i,v in enumerate(ids) if v==processor.image_token_id],
                          image_token_count=ids.count(processor.image_token_id),pixel_shape=None if px is None else list(px.shape),
                          pixel_dtype=None if px is None else str(px.dtype),
                          pixel_sha256=None if px is None else hashlib.sha256(px.tobytes()).hexdigest())
        except Exception as exc:record.update(status='raised',error_type=type(exc).__name__,error=str(exc))
        records.append(record);save(OUT/f'{name}.json',record)
    mask_records=[]
    for count in [0,1,2]:
        chosen=[] if count==0 else [images['square']] if count==1 else [images['square'],images['blue']]
        answer='A red circle.'
        user_content=[{'type':'image','image':im} for im in chosen]+[{'type':'text','text':'Name the color and shape.'}]
        messages=[dict(role='user',content=user_content),dict(role='assistant',content=[dict(type='text',text=answer)])]
        rendered=processor.apply_chat_template(messages,tokenize=False,add_generation_prompt=False)
        assert rendered.count(answer)==1 and rendered.endswith(answer+' ')
        expanded=rendered.replace('<image>','<image>'*576) if count else rendered
        start=expanded.index(answer);end=start+len(answer)+1
        independent=tokenizer(expanded,return_offsets_mapping=True,add_special_tokens=True,truncation=False)
        # Explicit target policy: every token whose character interval intersects the assistant content including its final space.
        wanted=[int(b>start and a<end) for a,b in independent['offset_mapping']]
        item=dict(image_count=count,rendered=rendered,expanded=expanded,assistant_char_span=[start,end],
                  independent_input_ids=independent['input_ids'],independent_offsets=independent['offset_mapping'],
                  expected_assistant_mask=wanted,
                  expected_selected_text=tokenizer.decode([v for v,m in zip(independent['input_ids'],wanted) if m],skip_special_tokens=False))
        try:
            batch=processor.apply_chat_template(messages,tokenize=True,return_dict=True,return_tensors='np',return_assistant_tokens_mask=True,add_generation_prompt=False)
            ids=batch['input_ids'][0].tolist();actual=batch['assistant_masks'][0].tolist()
            item.update(status='returned',input_ids=ids,assistant_mask=actual,
                        ids_equal_to_expanded_reference=ids==independent['input_ids'],
                        assistant_mask_matches_expanded_reference=actual==wanted,
                        selected_image_tokens=sum(m for v,m in zip(ids,actual) if v==processor.image_token_id),
                        actual_selected_text=tokenizer.decode([v for v,m in zip(ids,actual) if m],skip_special_tokens=False))
        except Exception as exc:item.update(status='raised',error_type=type(exc).__name__,error=str(exc))
        mask_records.append(item);save(OUT/f'assistant-mask-{count}-images.json',item)
    by={r['case_id']:r for r in records}
    checks={
      'one_image_has_576_tokens':by['square'].get('image_token_count')==576,
      'two_images_have_1152_tokens':by['two_images'].get('image_token_count')==1152,
      'pixels_are_336_bchw':by['square'].get('pixel_shape')==[1,3,336,336],
      'image_id_32000':processor.image_token_id==32000,
      'pad_id_32001':tokenizer.pad_token_id==32001,
      'text_only_has_no_image_tokens':by['text_only'].get('image_token_count')==0,
      'truncated_image_is_rejected':by['truncated_image']['status']=='raised',
      'pad_and_native_geometry_differ':not np.array_equal(pixels['landscape_native'],pixels['landscape_author_pad']),
      'all_returned_mask_ids_match_expansion':all(r.get('ids_equal_to_expanded_reference',False) for r in mask_records),
    }
    report=dict(created_utc=datetime.now(timezone.utc).isoformat(),status='processor_probe_observations_not_model_quality',
                repository=intake['repository'],revision=intake['revision'],source=identity(Path(__file__)),
                metadata_manifest=identity(ROOT/'research/manifests/multimodal-connector-model-intake-v1.json'),
                dependencies={p:metadata.version(p) for p in ['transformers','torch','tokenizers','Pillow','numpy','jinja2']},
                classes=dict(tokenizer=type(tokenizer).__name__,image_processor=type(image_processor).__name__,processor=type(processor).__name__),
                vocabulary=dict(base=tokenizer.vocab_size,including_added=len(tokenizer),model_rows=config.text_config.vocab_size),
                text_config=dict(hidden_size=config.text_config.hidden_size,layers=config.text_config.num_hidden_layers,
                                 heads=config.text_config.num_attention_heads,kv_heads=config.text_config.num_key_value_heads,
                                 max_position_embeddings=config.text_config.max_position_embeddings),
                pixel_policy=dict(native='shortest edge336 then center crop336',author_pad_rgb=list(background),author_pad_square=side),
                processor_cases=[{k:v for k,v in r.items() if k not in ['input_ids','attention_mask','image_token_positions']} for r in records],
                assistant_mask_observations=[{k:v for k,v in r.items() if k not in ['rendered','expanded','independent_input_ids','independent_offsets','expected_assistant_mask','input_ids','assistant_mask']} for r in mask_records],
                checks=checks,all_basic_checks_passed=all(checks.values()),
                pretrained_model_constructed=False,weights_downloaded=False,api_or_gpu_used=False,
                remaining='Use findings to define an explicit validated label policy and full real-model protocol; do not infer quality or author-runtime equivalence')
    save(OUT/'report.json',report)
    save(OUT/'manifest.json',dict(files=[identity(p,OUT) for p in sorted(OUT.rglob('*')) if p.is_file()]))
    print(json.dumps(dict(checks=checks,assistant_masks=report['assistant_mask_observations'],vocabulary=report['vocabulary'],text_config=report['text_config'],report=identity(OUT/'report.json')),ensure_ascii=False))
    assert all(checks.values())


if __name__=='__main__':main()
