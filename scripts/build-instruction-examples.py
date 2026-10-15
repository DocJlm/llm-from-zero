"""Publish selected original Lab102 assets and recorded arrays; no model execution."""
from pathlib import Path
import hashlib
import json
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/102-multimodal-instruction'
PUBLIC=ROOT/'docs/public/labs/102-instruction'
OUTPUT=ROOT/'docs/.vitepress/theme/data/instruction-examples.json'
used={}


def identity(path):
    raw=path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path):
    used[path.relative_to(ROOT).as_posix()]=identity(path)
    return json.loads(path.read_text(encoding='utf-8'))


def npz(path):
    used[path.relative_to(ROOT).as_posix()]=identity(path)
    with np.load(path,allow_pickle=False) as z:return {k:z[k].copy() for k in z.files}


def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def main():
    frozen=read(LAB/'inputs-v1/freeze.json')
    for expected in frozen['files']+frozen['authoring_files']+[frozen['author_review']]:
        assert identity(ROOT/expected['path'])==expected,expected['path']
    assets={r['id']:r for r in read(LAB/'inputs-v1/assets.json')};annotations=read(LAB/'inputs-v1/annotations.json')
    record_path=LAB/'inputs-v1/records.jsonl';used[record_path.relative_to(ROOT).as_posix()]=identity(record_path)
    records={r['id']:r for r in [json.loads(x) for x in record_path.read_text(encoding='utf-8').splitlines()]}
    images={};PUBLIC.mkdir(parents=True,exist_ok=True)
    for key in ['G01-P1','G03-P1-A','G03-P1-B','G03-CROP']:
        asset=assets[key];source=LAB/'inputs-v1'/asset['path'];target=PUBLIC/(key+'.png')
        raw=source.read_bytes();assert hashlib.sha256(raw).hexdigest()==asset['identity']['sha256']
        target.write_bytes(raw);used[source.relative_to(ROOT).as_posix()]=identity(source)
        images[key]=dict(url='/labs/102-instruction/'+target.name,**asset['identity'])
    evidence=[]
    for key in ['G01-R1','G01-R2','G03-R5']:
        r=records[key];asset=r['image_order'][0]
        evidence.append(dict(id=key,label={'G01-R1':'同图问VALUE','G01-R2':'同图问DETAIL','G03-R5':'裁剪里没有VALUE'}[key],
            image=asset,question=r['messages'][-2]['content'][-1]['text'],answer=r['messages'][-1]['content'],evidence=r['evidence'][-1],
            witnesses=[dict(id=k,hidden_value=next(f['value'] for f in annotations[k]['fields'] if f['row']==1 and f['column']=='VALUE')) for k in ['G03-P1-A','G03-P1-B']] if key=='G03-R5' else [],identity=assets[asset]['identity']))
    labels={};enc=LAB/'results/model-inputs-v3'
    for key in ['G01-R3','G01-R1','T01-R1']:
        meta=read(enc/'solo'/key/'trace.json');a=npz(enc/'solo'/key/'arrays.npz')
        labels[key]=dict(id=key,input_ids=a['input_ids'][0].tolist(),labels={p:a['labels_'+p][0].tolist() for p in ['last_assistant','all_assistant']},
            spans=meta['assistant_spans'],images=meta['images'],targets=meta['targets'],length=meta['input_tokens'])
    batch={}
    keys=['T01-R1','G01-R3','G02-R4']
    for side in ['left','right']:
        a=npz(LAB/'results/tiny-model-v1'/('sft-input-'+side+'.npz'));rows=[];cursor=grid_cursor=0
        for row,key in enumerate(keys):
            meta=read(enc/'solo'/key/'trace.json');valid=np.flatnonzero(a['attention_mask'][row]);n=sum(x['patch_interval'][1]-x['patch_interval'][0] for x in meta['images']);g=len(meta['images'])
            target_positions=np.flatnonzero(a['labels'][row]!=-100).tolist()
            rows.append(dict(id=key,row=row,valid_interval=[int(valid[0]),int(valid[-1])+1],padding=int(a['input_ids'].shape[1]-len(valid)),
                input_tokens=len(valid),targets=len(target_positions),target_positions=target_positions,images=meta['image_order'],
                patch_interval=[cursor,cursor+n],grid_interval=[grid_cursor,grid_cursor+g]))
            cursor+=n;grid_cursor+=g
        assert cursor==len(a['pixel_values']) and grid_cursor==len(a['image_grid_thw'])
        batch[side]=dict(shape=list(a['input_ids'].shape),rows=rows,targets=sum(r['targets'] for r in rows),patches=cursor,
            scope='Actual retained tiny SFT batch selected from audited processor rows; only intervals shown, not remapped vocabulary IDs.')
    pref_path=LAB/'inputs-v1/preferences.jsonl';used[pref_path.relative_to(ROOT).as_posix()]=identity(pref_path)
    preference_original={r['id']:r for r in [json.loads(x) for x in pref_path.read_text(encoding='utf-8').splitlines()]}
    preferences={}
    for key in ['P01','P02','P03','P04','P05','S02','S04','S05','S07']:
        folder=enc/('preferences' if key.startswith('P') else 'span-cases')/key
        branches={}
        for name in ['chosen','rejected']:
            meta=read(folder/name/'trace.json');a=npz(folder/name/'arrays.npz');span=meta['assistant_spans'][-1];mapping=meta['preference_mapping']
            tokens=[dict(position=t['position'],id=t['id'],source_text=t['source_text'],original_codepoints=t['original_codepoints'],weight=float(a['preference_weights'][0,t['position']])) for t in span['answer_tokens']]
            end=span['end_exclusive']-1;tokens.append(dict(position=end,id=int(a['input_ids'][0,end]),source_text='<|im_end|>',original_codepoints=[],weight=float(a['preference_weights'][0,end])))
            branches[name]=dict(raw_answer=span['raw_answer'],nfc_answer=span['nfc_answer'],origins=span['normalization_origins'],tokens=tokens,
                changed_codepoints=mapping['changed_codepoints'],target_count=meta['targets']['last_assistant'],weight_sum=mapping['effective_weight_sum'],mode=meta['feedback_mode'])
        original=preference_original.get(key)
        preferences[key]=dict(id=key,label={'P01':'错字段81改18','P02':'错页码1改2','P03':'信息不足的完整回答偏好','P04':'数值相同，格式不同','P05':'两个位置的数字互换（dev）','S02':'组合重音与NFC','S04':'纯插入','S05':'纯删除','S07':'一个token跨过修改处'}[key],
            question=original['question'] if original else '作者字符映射算例，不是视觉训练偏好',split=original['planned_split'] if original else 'mechanism',branches=branches,
            image_order=original['image_occurrences'] if original else [])
    scored=read(LAB/'results/evaluation-v1/scoring-case-results.json')
    scoring_targets={t['id']:t for t in read(LAB/'results/evaluation-v1/targets.json')['targets']}
    scoring={}
    for c in scored['cases']:
        key=c['score']['id'];target=scoring_targets[key]
        question=''.join(i['text'] for i in records[key]['messages'][-2]['content'] if i['type']=='text')
        scoring[c['id']]=dict(id=c['id'],expected=c['expected'],score=c['score'],
            target=dict(id=key,question=question,fields=target['expected_fields'],answer=target['expected_answer']))
    aggregate=read(LAB/'results/evaluation-v1/aggregate-scores.json')
    data=dict(scope='Lab102 recorded CPU/processor/scoring evidence; graph and mixture are authored arithmetic, no model in browser.',
        images=images,evidence=evidence,labels=labels,batch=batch,preferences=preferences,scoring=scoring,aggregate=aggregate['summary'],
        graph=dict(nodes=[dict(id='A',label='A原图',split='train'),dict(id='Ac',label='A裁剪',split='train'),dict(id='Ar',label='A重编码',split='train'),dict(id='B',label='B原图',split='dev'),dict(id='C',label='C原图',split='test')],fixed_edges=[['A','Ac'],['A','Ar']],optional_edge=['A','B'],kind='authored graph'),
        mixture=dict(short_targets=2,long_targets=6,short_mean_loss=1,long_mean_loss=3,kind='authored arithmetic'),
        sources=list(used.values()))
    write(OUTPUT,data)
    write(ROOT/'research/instruction-interactive-data-v1.json',dict(output=identity(OUTPUT),assets=[identity(p) for p in sorted(PUBLIC.glob('*.png'))],sources=list(used.values()),
        checks=dict(frozen_inputs_unchanged=True,byte_preserving_asset_copy=True,label_records=3,batch_sides=2,preference_cases=9,scoring_cases=32),
        scope='Deterministic extraction from saved results, not rerunning experiments or accepting browser behavior.'))
    print(json.dumps(dict(output=identity(OUTPUT),sources=len(used),images=len(images),labels=len(labels),preferences=len(preferences),scoring=len(scoring)),ensure_ascii=False))


if __name__=='__main__':main()
