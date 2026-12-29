"""Read the real step-9 pending batch; enumerate hypothetical stopping costs without training."""
from collections import Counter
from contextlib import chdir
from importlib import import_module
from pathlib import Path
import math
import sys
from part11_proof import ROOT,COURSE,digest,listings,read,save

SELF=Path(__file__).resolve()
PAGE=COURSE+'small-reward-training.md'
replay=import_module('part11-replay-65-20261229')


def stops(history):
    out=[]
    for done in range(25):
        past=history[:done]
        sampled={r['outer'] for r in past}
        complete={r['outer'] for r in past if r['inner']==2}
        pending=sampled-complete
        assert len(pending)<=1
        future=history[done:]
        fresh=sum(len(r['prompt_ids'])*4 for r in future if r['inner']==1)
        out.append([done,len(complete),next(iter(pending),0),4*len(sampled),len(future),fresh])
    assert out[9]==[9,4,5,20,15,112]
    return out


def draws(data,report,vocabulary):
    examples={r['id']:r for r in data['examples']}
    groups={g['id']:g['split'] for g in data['groups']}
    assert len(examples)==90 and len(groups)==30
    assert all(groups[r['knowledge_group']]==r['split'] for r in examples.values())
    assert Counter(groups.values())==dict(train=18,validation=6,test=6)
    train=[r for r in examples.values() if r['split']=='train']
    assert sum(r['input_length'] for r in train)==522 and sum(r['assistant_targets'] for r in train)==108
    total=nonzero=mixed=0
    invalid=[]
    history=report['history']
    assert len(report['rollouts'])==12 and len(history)==24
    for j,batch in enumerate(report['rollouts']):
        first,second=history[2*j:2*j+2]
        assert first['rollout_digest']==second['rollout_digest']
        assert first['model_before']==batch['actor_hash'] and first['model_after']==second['model_before']
        assert batch['reference_hash']==report['reference_hash']
        assert batch['mask']==[[True,True,False]]*16 and batch['lengths']==[2]*16
        predicted=[]
        for k,(tokens,name) in enumerate(zip(batch['tokens'],batch['sample_ids'],strict=True)):
            assert tokens[1:]==[2] and name==batch['prompt_ids'][k//4]
            answer=vocabulary[tokens[0]]
            valid=answer in ('Y','N')
            if not valid:invalid.append([j+1,k+1,answer])
            correct=valid and answer==examples[name]['answer']
            expected='correct' if correct else ('wrong_content' if valid else 'terminated_format_invalid')
            assert batch['grades'][k]['status']==expected
            predicted.append(int(correct))
        assert predicted==batch['rewards']
        total+=sum(predicted)
        for i in range(4):
            r=predicted[4*i:4*i+4]
            mean=sum(r)/4
            assert mean==batch['means'][i]
            a=[v-mean for v in r]
            assert a==batch['advantages'][4*i:4*i+4]
            nonzero+=sum(v!=0 for v in a)
            mixed+=int(0<mean<1)
        for i,event in enumerate([first,second]):
            assert event['update']==2*j+i+1 and (event['inner'],event['outer'])==(i+1,j+1)
            assert event['valid_actions']==32 and event['fixed_denominator']==48
            assert event['parameter_changed'] and event['strictly_clipped_fraction']==0
            assert event['model_before']!=event['model_after']
    assert (total,mixed,nonzero)==(102,29,116)
    assert max(e['old_logprob_max_error'] for e in history[::2])<1e-12
    first=history[0]
    assert abs(first['loss'])<1e-15 and first['weighted_reference_kl']==0
    assert round(first['gradient_norm_before_clip'],9)==0.020503697
    assert invalid==[[2,4,'3'],[5,13,'3'],[5,16,'+'],[7,6,'<bos>'],[9,3,'6']]
    fifth=report['rollouts'][4]
    assert examples[fifth['prompt_ids'][-1]]['prompt']=='4+1=5?'
    assert [vocabulary[t[0]] for t in fifth['tokens'][-4:]]==['3','Y','Y','+']
    assert fifth['advantages'][-4:]==[-.5,.5,.5,-.5]
    return dict(invalid=invalid,correct=total,nonzero=nonzero,mixed=mixed,gradient=first['gradient_norm_before_clip'],
                ratios=[min(e['ratio_min'] for e in history),max(e['ratio_max'] for e in history)])


def validation(main,final):
    rows=[]
    for v in main['evaluations']:
        eq=v['validation_equation']
        counts=[eq[k] for k in 'NTFC']
        assert counts==[16,16,16,6] and v['validation_copy']['C']==0
        retained=v['retained_train_copy']
        assert retained['C']==2 and ''.join(r['symbols'][0] for r in retained['records'])=='511555'
        terms=[r for r in v['validation_nll']['records'] if r['task']=='equation']
        means=[math.fsum(r[k] for r in terms)/16 for k in ('content_nll','eos_nll')]
        loss=v['validation_nll']['summary']['equation']['mean_nll']
        assert len(terms)==16 and math.isclose(sum(means)/2,loss,abs_tol=1e-14,rel_tol=0)
        rows.append([v['outer'],eq['C'],loss,*means])
    best=min(rows,key=lambda row:(-row[1],row[2],row[0]))
    assert best[0]==final['selection']['selected_outer']==0 and len(final['test'])==1
    assert [round(row[2],6) for row in rows]==[.668708,.670659,.692831,.715190]
    test=final['test'][0]
    correct=Counter()
    for r in test['equation']['records']:
        correct[r['knowledge_group']]+=int(r['gold']==r['symbols'][0])
    assert list(correct.values())==[2,0,2,2] and test['copy']['C']==0
    return rows


def check():
    path=replay.SELF.with_suffix('.json')
    prior=read(path)
    assert prior['released'] and prior['driver']==digest(replay.SELF)
    with replay.unpack() as (top,archive,sources),chdir(top):
        assert archive==prior['archive'] and sources==prior['sources']
        main=read(top/replay.REF/'main/report.json')
        final=read(top/replay.REF/'checks/final-report.json')
        assert prior['matched']['main']=={k:replay.key(v) for k,v in main.items() if k!='execution'}
        assert prior['test']==replay.key(final['test']) and prior['total']==final['total_counts']
        (scope,listing),=listings(PAGE,1)
        sys.path.pop(0)
        s=scope['state']
        assert sum(t.numel() for t in scope['actor'].parameters())==27392
        assert s['pending']['indices']==s['rl_stream']['order'][16:20]==main['rollouts'][4]['indices']
        assert s['completed_rl_updates']==9 and s['completed_outer']==4 and s['inner_completed']==1
        assert s['rl_stream']['cursor']==20 and int(scope['mask'].sum())==32
        assert list(scope['current'].shape)==[16,3,22] and list(scope['adv'].shape)==[16,1]
        result=dict(archive=archive,sources=sources,pages={PAGE:digest(ROOT/PAGE)},listings=[listing],
                    replay=digest(path),cases=stops(main['history']),validation=validation(main,final),
                    signals=draws(read(top/replay.LAB/'data.json'),main,read(top/replay.LAB/'config.json')['vocabulary']))
    assert not top.exists()
    return result


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    save(SELF,check())
