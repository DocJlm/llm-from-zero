"""Correct v1 trailing-template-space leakage; preserve v1 as a counterexample."""
from bisect import bisect_left
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import shutil

os.environ['HF_HUB_OFFLINE']='1'
os.environ['TRANSFORMERS_OFFLINE']='1'
os.environ['HF_HUB_DISABLE_TELEMETRY']='1'
import numpy as np
from transformers import LlamaTokenizerFast
from transformers.utils.chat_template_utils import render_jinja_template

ROOT=Path(__file__).resolve().parents[1]
MODEL=ROOT/'.references/multimodal-connector/model-intake-v1/model'
PROBE=ROOT/'research/connector-processor-probe-v1'
OUT=ROOT/'research/connector-assistant-labels-v2'


def read(p):return json.loads(p.read_text(encoding='utf-8'))
def identity(p,base=ROOT):
    b=p.read_bytes();return dict(path=p.relative_to(base).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf-8',newline='\n') as f:f.write(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def main():
    assert not OUT.exists() and not list(MODEL.glob('*.safetensors'))
    OUT.mkdir();(OUT/'source-copy').mkdir();shutil.copyfile(__file__,OUT/'source-copy/verify-connector-assistant-labels-v2.py.txt')
    tokenizer=LlamaTokenizerFast.from_pretrained(str(MODEL),local_files_only=True)
    template=(MODEL/'chat_template.jinja').read_text(encoding='utf-8');image_token='<image>';image_id=32000;pad_id=32001
    records=[];checks=[];diagnostics=[]
    def check(name,condition):
        checks.append(dict(name=name,passed=bool(condition)));assert condition,name
    cases=[]
    for n in [0,1,2]:
        for eos in [False,True]:cases.append(dict(id=f'images{n}-eos{int(eos)}',n=n,answers=['A red circle.'],eos=eos))
    cases.append(dict(id='chinese',n=1,answers=['红色圆形。'],eos=True))
    cases.append(dict(id='two-rounds',n=1,answers=['A red circle.','It has a circular outline.'],eos=False))
    for case in cases:
        n=case['n'];answers=case['answers']
        contents=[dict(type='image') for _ in range(n)]+[dict(type='text',text='Name the color and shape.')]
        messages=[dict(role='user',content=contents),dict(role='assistant',content=[dict(type='text',text=answers[0])])]
        for answer in answers[1:]:
            messages.extend([dict(role='user',content=[dict(type='text',text='Describe the outline.')]),dict(role='assistant',content=[dict(type='text',text=answer)])])
        prompts,indices=render_jinja_template(conversations=[messages],chat_template=template,return_assistant_tokens_mask=True,add_generation_prompt=False,**tokenizer.special_tokens_map)
        prompt=prompts[0];spans=indices[0]
        check(case['id']+'/one span per assistant',len(spans)==len(answers))
        def expanded_boundary(position):return position+prompt.count(image_token,0,position)*(576-1)*len(image_token)
        assert all(prompt[b-1]==' ' for a,b in spans), 'fixed template must append exactly one known space'
        corrected=[[expanded_boundary(a),expanded_boundary(b-1)] for a,b in spans]
        expanded=prompt.replace(image_token,image_token*576)
        independently_located=[]
        for answer in answers:
            assert expanded.count(answer)==1
            p=expanded.index(answer);independently_located.append([p,p+len(answer)])
        check(case['id']+'/mapped spans match explicit answer text',corrected==independently_located)
        if case['eos']:
            stop_start=len(expanded);expanded+=tokenizer.eos_token;corrected.append([stop_start,len(expanded)])
        encoding=tokenizer(expanded,add_special_tokens=True,return_offsets_mapping=True,truncation=False)
        ids=encoding['input_ids'];offsets=encoding['offset_mapping']
        selected=[int(end>start and any(end>a and start<b for a,b in corrected) and tid not in [image_id,pad_id,tokenizer.bos_token_id]) for tid,(start,end) in zip(ids,offsets)]
        labels=[tid if choose else -100 for tid,choose in zip(ids,selected)]
        check(case['id']+'/image count',ids.count(image_id)==n*576)
        check(case['id']+'/nonempty targets',sum(selected)>0)
        check(case['id']+'/visual positions ignored',all(l==-100 for tid,l in zip(ids,labels) if tid==image_id))
        check(case['id']+'/bos ignored',labels[0]==-100 and ids[0]==tokenizer.bos_token_id)
        check(case['id']+'/within language context',len(ids)<=4096)
        check(case['id']+'/explicit eos policy',sum(tid==tokenizer.eos_token_id and l!=-100 for tid,l in zip(ids,labels))==int(case['eos']))
        if len(answers)==1 and answers[0]=='A red circle.' and not case['eos']:
            original=read(PROBE/f'assistant-mask-{n}-images.json')
            check(case['id']+'/ids match actual processor probe',ids==original['input_ids'])
            check(case['id']+'/no assistant image tokens',not any(s for tid,s in zip(ids,selected) if tid==image_id))
            starts=[a for a,b in offsets]
            raw_a=spans[0][0];mapped_a=corrected[0][0]
            raw_pos=bisect_left(starts,raw_a);mapped_pos=bisect_left(starts,mapped_a)
            diagnostics.append(dict(image_count=n,raw_generation_span=spans[0],expanded_generation_span=corrected[0],
                  processor_actual_nonzero_targets=sum(original['assistant_mask']),
                  raw_bisect_candidate=[raw_pos,offsets[raw_pos]],
                  raw_candidate_covers_start=offsets[raw_pos][0]<=raw_a<offsets[raw_pos][1],
                  mapped_bisect_candidate=[mapped_pos,offsets[mapped_pos]],
                  mapped_candidate_covers_start=offsets[mapped_pos][0]<=mapped_a<offsets[mapped_pos][1],
                  first_overlapping_token=next([i,offset,ids[i]] for i,offset in enumerate(offsets) if offset[1]>mapped_a and offset[0]<corrected[0][1])))
        per_span_text=[]
        for span,answer in zip(corrected,answers):
            chosen=[tid for tid,(a,b) in zip(ids,offsets) if b>a and b>span[0] and a<span[1] and tid not in [image_id,pad_id,tokenizer.bos_token_id]]
            text=tokenizer.decode(chosen,skip_special_tokens=False)
            per_span_text.append(text)
            check(case['id']+'/span decodes only answer '+str(len(per_span_text)),text.strip()==answer)
        outside=[]
        for choose,(a,b) in zip(selected,offsets):
            if choose:
                outside.extend(expanded[p] for p in range(a,b) if not any(lo<=p<hi for lo,hi in corrected))
        check(case['id']+'/no nonwhitespace outside answer or EOS spans',not ''.join(outside).strip())
        record=dict(per_span_selected_text=per_span_text,case=case,messages=messages,prompt=prompt,raw_generation_spans=spans,expanded=expanded,
                    assistant_spans_after_expansion=corrected,input_ids=ids,offset_mapping=offsets,
                    assistant_mask=selected,labels=labels,target_count=sum(selected),
                    selected_text=tokenizer.decode([tid for tid,s in zip(ids,selected) if s],skip_special_tokens=False),
                    next_token_targets=[dict(logit_position=i-1,target_position=i,target_id=tid) for i,tid in enumerate(labels) if tid!=-100])
        save(OUT/(case['id']+'.json'),record);records.append(record)
    # Training right-padding contract is explicit and different from default left padding used for inference.
    maxlen=max(len(r['input_ids']) for r in records);batch_ids=[];batch_labels=[];batch_attention=[]
    for r in records:
        k=maxlen-len(r['input_ids']);batch_ids.append(r['input_ids']+[pad_id]*k);batch_labels.append(r['labels']+[-100]*k);batch_attention.append([1]*len(r['input_ids'])+[0]*k)
    arr_ids=np.asarray(batch_ids,dtype=np.int64);arr_labels=np.asarray(batch_labels,dtype=np.int64);arr_attention=np.asarray(batch_attention,dtype=np.int64)
    check('batch pad ignored',bool(np.all(arr_labels[arr_attention==0]==-100)))
    check('batch target counts preserved',[int(x) for x in (arr_labels!=-100).sum(axis=1)]==[r['target_count'] for r in records])
    check('batch image positions ignored',bool(np.all(arr_labels[arr_ids==image_id]==-100)))
    np.savez_compressed(OUT/'training-batch.npz',input_ids=arr_ids,labels=arr_labels,attention_mask=arr_attention)
    save(OUT/'report.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),status='corrected_content_span_label_policy_checked_not_model_training',previous_provisional_record=identity(ROOT/'research/connector-assistant-labels-v1/report.json'),
         source=identity(Path(__file__)),processor_probe=identity(PROBE/'report.json'),template=identity(MODEL/'chat_template.jinja'),
         cases=[dict(id=r['case']['id'],input_length=len(r['input_ids']),target_count=r['target_count'],selected_text=r['selected_text']) for r in records],
         checks=checks,check_count=len(checks),passed=all(c['passed'] for c in checks),
         observed_builtin_mask_failures=diagnostics,training_batch_shape=list(arr_ids.shape),
         label_policy='exclude the one trailing space inserted by this fixed template from each tracked generation span; map content boundaries through visual expansion; select overlapping intervals; reject selected nonwhitespace outside answer/EOS spans; ignore image/pad/BOS; explicit EOS only; shift only inside model loss',
         boundary_note='A selected token may include adjacent whitespace, but never role letters. V1 included the template trailing space, selecting US from the next USER role in its two-round case; V1 is preserved as a failed provisional policy, despite its narrower73 checks passing.',
         protocol_scope='fixed local template/tokenizer; bounded text+image messages; full pretrained inference/training and GPU runs pending',
         upstream_library_modified=False,pretrained_models_executed=0,weights_downloaded=False,api_or_gpu_used=False))
    save(OUT/'manifest.json',dict(files=[identity(p,OUT) for p in sorted(OUT.rglob('*')) if p.is_file()]))
    print(json.dumps(dict(report=identity(OUT/'report.json'),cases=len(records),checks=len(checks),passed=True,diagnostics=diagnostics),ensure_ascii=False))


if __name__=='__main__':main()
