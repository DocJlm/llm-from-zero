from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/small-lm-project-formal-v1';OUT.mkdir(exist_ok=False)
TARGET=ROOT/'docs/.vitepress/theme/data/small-lm-project-examples.json'
assert not TARGET.exists()
def read(p):return json.loads((ROOT/p).read_bytes())
def identity(p):
    b=(ROOT/p).read_bytes()
    return {'path':p,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
sources=[]
def source(p):
    sources.append(identity(p));return read(p)
author=source('labs/121-small-lm-project/results/data-stage-v2/prepared/report.json')
author_audit=source('labs/121-small-lm-project/results/data-stage-v2/independent-audit.json')
public=source('research/small-lm-project-public-intake-v1/study-material.json')
public_audit=source('research/small-lm-project-public-intake-v1/independent-public.json')
stop=source('research/small-lm-project-public-intake-v1/research-stop-check.json')
plan=source('labs/121-small-lm-project/generation-plan-v1.json')
generation_audit=source('labs/121-small-lm-project/results/generation-v1/audit.json')
assert author_audit['passed'] and public_audit['passed'] and stop['passed'] and generation_audit['passed']
assert public['effect_comparison_enabled'] is False and public['arms_identical_token_streams'] is True
assert author['statistics']==author_audit['statistics'] and public['statistics']==public_audit['statistics']
materials=[
    {'id':'author','title':'原创工程材料','raw_records':30,'statistics':author['statistics'],
     'exact_groups':author['audit']['exact_groups'],'cross_split_quarantined_ids':author['audit']['cross_split_quarantined_ids'],
     'copies_removed':6,'arms_identical':False,'independent_reconstruction_passed':True,
     'prepared_manifest_sha256':author_audit['manifest_sha256'],
     'scope':'作者写过全部短文，test只是工程角色；训练流有差别，不构成去重效果估计。',
     'decision':'两训练流有差别，已用于CPU工程检查','test_role':'工程test'},
    {'id':'public','title':'固定公开子集','raw_records':22000,'statistics':public['statistics'],
     'exact_groups':[],'cross_split_quarantined_ids':[],
     'copies_removed':0,'arms_identical':True,'independent_reconstruction_passed':True,
     'prepared_manifest_sha256':public['prepared_manifest_sha256'],
     'scope':'原train前20,000篇与原valid前2,000篇；前缀选择有顺序偏差，近重复和生成来源关系仍未知。',
     'decision':'两训练流相同，去重效果比较未启动','test_role':'确认材料（未评分）'}
]
samples=[]
for condition in ['retain','dedup']:
    summary=source('labs/121-small-lm-project/results/generation-v1/'+condition+'/generation.json')
    assert summary['plan_sha256']==identity('labs/121-small-lm-project/generation-plan-v1.json')['sha256']
    for prompt in plan['prompts']:
        p='labs/121-small-lm-project/results/generation-v1/'+condition+'/'+prompt['id']+'.json'
        row=source(p)
        bin_path=p.removesuffix('.json')+'.bin'
        sources.append(identity(bin_path))
        raw=(ROOT/bin_path).read_bytes()
        assert row['raw_hex']==raw.hex() and hashlib.sha256(raw).hexdigest()==row['raw_sha256']
        assert len(row['trace'])==len(row['sampled_ids'])==32 and len(raw)==32
        assert not row['utf8']['valid_utf8']
        sample={k:row[k] for k in ['id','original_prompt','normalized_prompt','prompt_bytes','sampling_seed','temperature',
                                  'max_new_tokens','model_context','sampled_ids','generated_byte_count','raw_hex','raw_sha256','stop_reason']}
        sample.update(condition=condition,checkpoint_sha256=summary['checkpoint_sha256'],
                      utf8={'valid_utf8':row['utf8']['valid_utf8'],'decode_error':row['utf8']['decode_error']},
                      trace=[{k:v for k,v in t.items() if k!='first_step_unrestricted_logits'} for t in row['trace']])
        samples.append(sample)
data={'schema':'small-lm-project-ui-v1','scope':'projection of saved results only; no browser inference or quality scoring',
      'materials':materials,'samples':samples,'prompt_order':[p['id'] for p in plan['prompts']],
      'source_projection_omissions':['first-step full logit vectors','replacement-preview control characters','host paths and environment fields'],
      'sources':sources}
TARGET.write_bytes((json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode())
record={'sources':sources,'ui':identity(TARGET.relative_to(ROOT).as_posix()),'samples':8,'steps':256,
        'material_states':2,'full_output_utf8_valid_count':0,'model_executed':False}
with (OUT/'ui-provenance.json').open('x',encoding='utf-8') as f:json.dump(record,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'ui_bytes':TARGET.stat().st_size,'sources':len(sources),'samples':8,'steps':256}))
