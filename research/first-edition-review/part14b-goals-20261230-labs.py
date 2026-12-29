from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/14-evaluation-reliability/interpreting-perplexity.md'
reader=import_module('part14-reader-replay-20261230')
if not __debug__:raise ValueError('Enable assertions')
archive,files=reader.bundle()
page=(ROOT/PAGE).read_text('utf8')
f23='labs/23-language-generation/validation/default/report.json'
root54='labs/54-small-sft/outputs/comparison-v2/'
f54=root54+'report.json'
choice=root54+'selection-before-heldout.json'
used=[f23,f54,choice]
small,large,select=[json.loads(files[k]) for k in used]

import math
from part11_proof import listings
import torch

torch.set_num_threads(1)
assert torch.__version__.startswith('2.8.0')
(scope,example),=listings(PAGE,1)
assert example['output']==['[0.693147, 4.158883] 1.213008','[0.693147, 4.158883] 2.426015']
x,ids,one,w,ce=[scope[k] for k in ('x','ids','one_hot','w','cross_entropy')]
assert x.device.type=='cpu'
log2=math.log(2)
checks={}
for multiplier in (1,2):
    for tag,y,den in [('index',ids,4*multiplier),('probability',one,2)]:
        parts=ce(x,y,weight=w*multiplier,reduction='none')
        total=ce(x,y,weight=w*multiplier,reduction='sum').item()
        mean=ce(x,y,weight=w*multiplier).item()
        assert math.isclose(total,7*log2*multiplier) and math.isclose(mean,total/den) and math.isclose(parts.sum().item(),total)
        checks[f'{tag}-{multiplier}']=dict(total=total,denominator=den,mean=mean)
assert math.isclose(ce(x,ids).item(),1.5*log2)
assert math.isclose(ce(x,ids,ignore_index=1,weight=w).item(),log2)
assert math.isclose(ce(x[1:],ids[1:],label_smoothing=.2).item(),-.9*math.log(.25)-.1*math.log(.75))
assert F(90+30,100)==F(6,5) and F(135+20,100)==F(31,20)
assert F(1+3,2)>F(3+4,4)

cases={}
stats={}
for key,branch in {**small['windows'],**{k:small[k] for k in ('no_bos','with_eos')}}.items():
    seq=branch['sequence']
    stat=branch['stats']
    rows=branch['rows']
    indices=[r['position'] for r in rows]
    assert indices==branch['scored_positions']==sorted(set(indices))
    assert len(indices)==stat['valid_tokens']
    total=math.fsum(r['nll'] for r in rows)
    assert math.isclose(stat['nll_sum'],total)
    assert math.isclose(stat['mean_nll'],total/len(rows))
    assert math.isclose(stat['perplexity'],math.exp(total/len(rows)))
    text=''.join(k for k in seq if k not in ['<BOS>','<EOS>'])
    assert len(text.encode())==22 and text=='我学AI。你用AI。'
    if key in ['stride_1','stride_3']:
        assert stat['utf8_bytes']==22 and math.isclose(stat['bits_per_byte'],total/(22*log2))
    else:assert not {'utf8_bytes','bits_per_byte'}&stat.keys()
    stats[key]=stat
    if not key.startswith('stride'):continue
    assert branch['window_size']==4 and branch['use_bos'] and not branch['include_eos']
    stride=branch['stride']
    for pos in range(1,9):
        loc=next(v for v in branch['windows'] if v['begin']<=pos<v['end'])
        hits=[v for v in branch['windows'] if pos in v['targets']]
        start=loc['begin']
        if hits:
            assert hits==[loc] and start==loc['context_starts'][str(pos)]
            r,=[r for r in rows if r['position']==pos]
            assert r['context']==seq[start:pos] and r['target']==seq[pos]
            context='、'.join(r['context']).replace('<BOS>','BOS')
            nll=f"{r['nll']:.6f}"
        else:
            assert pos in branch['missing_text_positions'] and start==pos
            context='无前一格'
            nll='漏计'
        cases[f'{stride}-{pos}']=dict(target=seq[pos],context=context,loss=nll,targets=len(rows),ppl=f"{stat['perplexity']:.6f}",
            bpb=f"{stat['bits_per_byte']:.6f}" if 'bits_per_byte' in stat else '不报告')
assert [k for k,v in cases.items() if v['loss']=='漏计']==['4-4','4-8']
assert [cases[k]['loss'] for k in ['1-4','3-4','1-8','3-8']]==['0.105361']+['0.916291']*3

assert sha(files[choice])==large['selection_file_sha256']
assert not large['evaluation_history']['v2_is_first_blind_heldout']
assert large['config']['model']['context']==32 and large['vocabulary_size']==325
assert large['config']['generation']['stop_id']==285
assert large['config']['evaluation']['scheduled_steps']==list(range(0,241,20))
summary={}
for key,step,bad in [('selected_full_sequence',100,5),('selected_assistant_only',40,0)]:
    assert large['selected_steps'][key]==select['models'][key]['step']==step
    test=large['new_task'][key]['test']
    n,g=test['assistant_NLL'],test['generation']
    assert n['targets']==n['content_targets']+n['eot_targets']==45 and n['content_targets']==33
    assert math.isclose(n['content_nll_sum']+n['eot_nll_sum'],n['nll_sum'])
    assert math.isclose(n['nll_sum']/45,n['mean_nll']) and math.isclose(math.exp(n['mean_nll']),n['perplexity'])
    records=g['records']
    assert len(records)==g['answer_turns']==g['EOT_stop_count']==12 and len({v['knowledge_group'] for v in records})==4
    assert all(r['gold_history_context'] and r['stopped_on_EOT'] and r['new_token_ids'][-1]==285 for r in records)
    for name in ['raw_string_exact_match','UNK_normalized_token_exact_match']:assert not any(r[name] for r in records)
    assert sum(r['invalid_protocol_or_UNK_content'] for r in records)==g['invalid_protocol_or_UNK_count']==bad
    count=[r['reference_mapped_ids'][:-1].count(1) for r in records]
    assert sum(count)==n['unknown_targets']==7 and count.count(0)==large['coverage']['test']['fully_encodable_answers']==6
    assert sum(len(v['reference_original_string']) for v in records)==33
    if key=='selected_full_sequence':
        row,=[r for r in records if r['conversation']=='absolute_value-two_turn' and r['message_index']==3]
        assert row['reference_original_string']=='零。' and row['reference_mapped_ids']==[276,5,285]
        assert row['new_token_ids']==[285] and row['decoded_content']=='' and not row['invalid_protocol_or_UNK_content']
    summary[key]=n
full,assistant=summary.values()
assert full['nll_sum']<assistant['nll_sum'] and full['content_nll_sum']>assistant['content_nll_sum']
extras=dict(torch=torch.__version__,example=example,checks=checks,stats=stats,summary=summary)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},pin=reader.PIN,archive=archive,
               sources={k:sha(files[k]) for k in used},cases=cases,**extras))
