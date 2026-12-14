"""Check the traces behind two public execution summaries. No model weights are read here."""
from collections import Counter
from importlib import import_module
from pathlib import Path
import json
import sys

from part17_reader_zip import ROOT,HERE,digest,read,write

portable=import_module('reader-144-145-20261215')
runners=[import_module(f'reader-{n}-commands-20261215') for n in (144,145)]
audit=import_module('source-trial-review-20261214')
fetch=import_module('lab94-output-links-20261214').get_bytes


def original_copies(dest):
    prior=read(HERE/'source-trial-review-20261214.json')
    bound=read(dest/'bound.json')
    assert bound==prior['projection'] and digest(dest/'private-ledger.json')==prior['private_ledger_digest']
    ledger=read(dest/'private-ledger.json')
    store=audit.stage(dest,bound)
    mask=audit.trial.prior.masks(Path(audit.source.profile()))
    records={}
    for folder,(_,_,_,_,path,original) in portable.PINS.items():
        key='research/'+path
        info=ledger[key]
        assert info['original_sha256']==original
        raw=(ROOT/key).read_bytes()
        a,b=[store.git('rev-parse',v+':'+key).decode().strip() for v in (bound['revision'],bound['tree'])]
        old=fetch(store,[a,b])
        assert old[a]==raw and old[a]!=old[b] and len(old[b])==info['bytes']
        assert audit.trial.sha256(old[b]).hexdigest()==info['candidate_sha256']
        count=audit.trial.prior.compare(old[a],old[b],mask,{})
        assert count>0
        left,right=json.loads(old[a]),json.loads(old[b])
        fields=[k for k in left if left[k]!=right[k]]
        for k in fields:
            assert k in ('external_directory','retained_directory','commands')
            if k=='commands':
                for p,q in zip(left[k],right[k],strict=True):
                    assert p['command'][1:]==q['command'][1:]
                    assert all(p[x]==q[x] for x in p if x!='command')
        records[folder]=dict(record=key,original=original,copy=info['candidate_sha256'],
                             changed_fields=fields,positions=count)
    return dict(source=bound['revision'],trial_tree=bound['tree'],records=records)


def equal_files(a,b):
    assert a.read_bytes()==b.read_bytes(),(a.name,b.name)
    return digest(a)


def proof_models(directory,public):
    states=[]
    for row in public['recreated_training_states']:
        folder=directory/('my-'+row['stage'].lower()+'3')
        t=read(folder/'training.json')
        assert t['stage']==row['stage'] and t['optimizer_updates']==row['updates']==3
        assert t['context']['device']=='cpu' and t['context']['cuda_device_count']==0
        assert not t['full_design_budget_reached']
        if row['stage'] in ('G','V','F'):
            assert t['peak_cuda_bytes'] is None
        assert t['checkpoint_payload_sha256']==row['payload_sha256']
        assert digest(folder/'checkpoint.pt')==row['checkpoint_file_sha256']
        states.append(t['stage'])
    assert states==['G','V','F','PATCH','RANK']
    for row in public['byte_identical_outputs']:
        path=Path(row['original']).relative_to('labs/144-proof-population')
        assert row['sha256']==equal_files(directory/row['external'],directory/path)
    assert len(public['byte_identical_outputs'])==9
    saved=read(directory/'my-paused/checkpoint.json')['payload']
    full=read(directory/'my-full/checkpoint.json')['payload']
    assert saved['requests']==full['requests'][:36] and saved['phase']=='paused'
    assert sum(len(t['archive']) for t in saved['tasks'])==12
    assert all(t['selected'] is None for t in saved['tasks'])
    for kind in ('resumed','replay'):
        equal_files(directory/'my-full/checkpoint.json',directory/('my-'+kind)/'checkpoint.json')
    replay=read(directory/'my-replay/replay.json')
    assert replay['model_calls_executed']==0 and replay['requests']==len(full['requests'])==66
    usage,roles=Counter(),Counter()
    for event in full['requests']:
        usage.update(event['usage'])
        roles[event['request']['role']]+=1
    assert roles==dict(generate=8,verify=32,rank=18,patch=4,rewrite=4)
    assert usage==dict(input_tokens=33580,output_tokens=867,transformer_input_tokens=196058)
    ranking=sum(r['usage']['output_tokens'] for r in full['requests'] if r['request']['role']=='rank')
    assert ranking==108 and full['spent_tokens']==usage['input_tokens']+usage['output_tokens']==34447
    assessment=read(directory/'my-evaluation/results.json')
    invalid,accepted,errors=0,0,0
    for task,truth in zip(full['tasks'],assessment['results'],strict=True):
        assert task['problem_id']==truth['problem_id'] and task['selected']==truth['selected']
        assert len(task['archive'])==len(truth['candidate_truth'])==8
        assert {e['id'] for e in task['archive']}==truth['candidate_truth'].keys()
        for c in task['archive']:
            ok=truth['candidate_truth'][c['id']]['accepted']
            selected_by_judge=c['fitness']==1
            invalid+=not ok
            accepted+=selected_by_judge
            errors+=selected_by_judge and not ok
    assert invalid==assessment['invalid_candidates']==16 and accepted==errors==0
    assert assessment['false_accept']==assessment['judge_accepted_after_structural_gate']==0
    assert assessment['false_positive_rate']==0 and assessment['false_discovery_rate'] is None
    return dict(stages=states,updates_each=3,exact_files=9,paused_requests=36,additional_requests=30,
                roles=roles,tokens=usage,rank_tokens=ranking,invalid=invalid,accepted=accepted,
                false_discovery_rate=None,replay_model_calls=0)

def outcomes(a,b,names):
    for item in names:
        equal_files(a/item,b/item)
    return len(names)


def reader_144(work,summary):
    pairs={'my-data':'data-v2','my-data-check':'data-check-v1','my-reference':'reference-v1',
           'my-saved-replay':'neural/online-replay-v2','my-core-check':'core-check-v2',
           'my-search':'search-small-v1','my-rule-evaluation':'evaluation-v1'}
    counts={}
    for key,ref in pairs.items():
        paths=[p.name for p in (work/key).iterdir() if p.is_file()]
        counts[key]=outcomes(work/key,work/ref,paths)
    assert sum(counts.values())==17
    fixed=read(work/'my-rule-evaluation/results.json')
    assert [fixed[k] for k in ('problems','candidates','valid_candidates','judge_accepted','false_accept')]==[4,18,7,11,4]
    return dict(rules_false_accept=fixed['false_accept'],other_matching_files=counts,
                models=proof_models(work,summary))


def reader_145(work,summary):
    run=work/'my-run'
    pairs={'data-v2':'data-v2','data-check':'data-check-v2','routing':'routing-check-v1','reference':'reference-check-v1',
           'estimate':'estimate-v1','cache':'cache-check-v2','model':'model-check-v1','score':'score-v2',
           'frozen-score':'score-v2','recovery':'recovery-check-v1'}
    counts={}
    for key,ref in pairs.items():
        files=[p.name for p in (run/key).iterdir() if p.suffix in ('.json','.jsonl')]
        assert files
        counts[key]=outcomes(run/key,work/ref,files)
    increments,steps,generation=[],[],[]
    for name in ('full','paused','resumed'):
        train='train-'+name+'-v2'
        generate='generate-'+name+'-v2'
        a,b=[read(d/train/'summary.json') for d in (run,work)]
        increments.append(a['optimizer_updates_this_invocation'])
        steps.append(a['step'])
        assert a['parameters']==summary['parameter_count']==550880
        for s in (a,b):
            assert s.pop('elapsed_seconds')>0
        assert a==b
        counts[train]=outcomes(run/train,work/train,['metrics.jsonl'])
        counts[generate]=outcomes(run/generate,work/generate,['samples.json','summary.json'])
        g=read(run/generate/'summary.json')
        generation.append([g['forward_calls_this_invocation'],g['generated_tokens_cumulative']])
    assert generation==[[44,44],[4,4],[40,44]]
    assert increments==[6,2,4] and steps==[6,2,6]
    assert max(steps)==summary['longest_training_updates']
    logs=[(run/('train-'+k+'-v2/metrics.jsonl')).read_bytes() for k in ('full','paused','resumed')]
    assert logs[0]==logs[1]+logs[2] and len(logs[0].splitlines())==6
    diff=read(run/'recovery/results.json')
    for key in ('training_full_payload_exact','training_metrics_exact','generation_full_payload_exact','generation_samples_bytes_exact'):
        assert diff[key] is True
    assert summary['training_payload_exact'] and summary['generation_payload_exact']
    assert diff['guarded_generation_reads']==['MANIFEST.json','public-problems.jsonl']
    assert len({r['case'] for r in diff['semantic_and_checksum_rejections']})==26
    samples=read(run/'generate-full-v2/samples.json')['rows']
    score=read(run/'score/results.json')
    assert len(samples)==len(score['rows'])==score['requests']==summary['final_requests']==6
    assert len({s['id'] for s in samples})==6 and score['all_failures_in_denominator']
    for saved,marked in zip(samples,score['rows'],strict=True):
        assert saved['id']==marked['id'] and saved['task']==marked['task']
        assert saved['output_tokens']==len(saved['tokens'])
        assert saved['cache']['length']==saved['input_tokens']+saved['output_tokens']-1
        assert marked['correct'] is False and marked['parsed'] is False
    tokens=sum(len(s['tokens']) for s in samples)
    assert tokens==summary['final_output_tokens']==44
    assert score['correct']==score['parsed']==summary['correct']==summary['parseable']==0
    source=ROOT/'research/expert-cache-lab-v1/execution-summary.json'
    ledger=read(source)
    totals={k:sum(r[k] for r in ledger['rows']) for k in ('root_forwards','backwards','updates')}
    assert totals==summary['totals_including_failures']==ledger['totals_including_failed_and_superseded_runs']
    extra={r['run']:r['updates'] for r in ledger['rows'] if r['updates'] and r['run'] not in
           ('train-full-v2','train-paused-v2','train-resumed-v2')}
    assert extra=={'train-full-v1':3,'recovery-check-v1/isolated-training':1,'portable-training':1}
    assert sum(increments)+sum(extra.values())==totals['updates']==17
    return dict(matching_files=counts,train_final_steps=steps,train_new_steps=increments,
                generation_calls_and_tokens=generation,training_equal_except_seconds=True,
                malformed_refused=26,tokens=tokens,correct=0,parsed=0,requests=6,
                old_work_totals=totals,old_additional_updates=extra,old_source=digest(source))


def verify(root,dest):
    trace=read(root/'run.json')
    assert trace['runner']==digest(Path(portable.__file__))
    projection=original_copies(dest)
    results={}
    for runner in runners:
        lab=runner.ID
        number=lab.split('-')[0]
        folder=root/f'reader-{number}-guide-20261215'
        cmd=read(folder/'commands.json')
        assert cmd['script']==digest(Path(runner.__file__)) and cmd['input']==runner.PROGRAM
        assert cmd['calls']==[dict(dest=c.split('--out ')[1].split()[0],exit=0) for c in runner.blocks()]
        public,items,entries,src=portable.verify_public(lab)
        assert cmd['unchanged']==len(items)+1
        summary=read(public/'execution-summary-v1.json')
        old=src['commands']
        actual=trace['runs'][lab]
        assert len(old)==len(actual)==10
        for row,(label,args,bare,status) in zip(actual,portable.commands(lab,src),strict=True):
            assert row==dict(label=label,args=args,exit=status,without_site_packages=bare,
                             overwrite_preserved=6 if label=='overwrite' else None)
        if number=='144':
            assert summary['commands']==[dict(label=r['label'],exit_code=r['exit']) for r in actual]
            assert summary['archive_sha256']==portable.PINS[lab][3] and summary['members_verified']==121
            assert summary['source_record']==projection['records'][lab]['record']
            assert all(summary[k]==src[k] for k in ['recreated_training_states','byte_identical_outputs','commands_succeeded'])
            result=reader_144(folder/lab,summary)
            outside=proof_models(root/lab,summary)
            assert result['models']==outside
        else:
            assert summary['portable_commands']==[{k:r[k] for k in ('label','expected','exit_code','neural_imports_blocked')} for r in old]
            assert src['package_members_verified']==62 and summary['same_byte_outputs']==len(src['same_byte_outputs'])==11
            for row in src['same_byte_outputs']:
                assert equal_files(root/lab/row['source'],root/lab/row['external'])==row['sha256']
            train=read(root/lab/'outside-train/summary.json')
            expected=src['training_summary']
            for record in (train,expected):
                assert record.pop('elapsed_seconds')>0
            assert train==expected and train['optimizer_updates_this_invocation']==1
            assert read(root/lab/'outside-generate/summary.json')==src['generation_summary']
            assert read(root/lab/'outside-live-score/results.json')==src['live_score']
            result=reader_145(folder/lab,summary)
            outside=dict(identical_files=11,updates=1,training_equal_except_seconds=True,overwrite_preserved=6,
                         requests=src['live_score']['requests'],output_tokens=src['generation_summary']['generated_tokens_cumulative'])
        results[lab]=dict(lesson=digest(runner.PAGE),summary=digest(public/'execution-summary-v1.json'),
                          zip=portable.PINS[lab][3],table_lines=len(entries),portable=outside,lesson_replay=cmd,results=result)
    write(Path(__file__).with_suffix('.json'),dict(validator=digest(Path(__file__)),
          replay=trace,results=results,projection=projection))
    print([(k,r['table_lines'],len(r['lesson_replay']['calls'])) for k,r in results.items()])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    verify(*(Path(s).resolve(strict=True) for s in sys.argv[1:]))
