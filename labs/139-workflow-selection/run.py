"""Scripted control experiment. Development selection is saved before test scores are read."""
import argparse,collections,time
from pathlib import Path
from common import fresh,save,lines,load,digest,file_sha
from data_io import verify_package,visible,answer_keys
from protocol import POLICIES,run,score

def evaluate(data,split,policy):
    worlds,tasks=visible(data,split);keys=answer_keys(data,split);rows=[]
    for t in tasks:
        start=time.perf_counter();s=run(t,worlds[t['world_id']],policy);elapsed=time.perf_counter()-start
        raw=s['attempts'][-1]['raw'];metrics=score(raw,keys[t['task_id']])
        rows.append({'task_id':t['task_id'],'world_id':t['world_id'],'query':t['query'],'view':t['view'],'policy':policy['id'],'raw':raw,'scores':metrics,'counts':s['counts'],'attempts':len(s['attempts']),'input_units_last_attempt':s['attempts'][-1]['prompt_units'],'visible_pairs':s['attempts'][-1]['visible_pairs'],
                     'state_sha256':digest(s),'scripted_total_seconds':elapsed})
    groups=collections.defaultdict(list)
    for r in rows:groups[r['world_id']].append(r)
    per_world={wid:all(x['scores']['all'] for x in group) for wid,group in groups.items()}
    summary={'policy':policy['id'],'tasks':len(rows),'worlds':len(groups),'all_correct_worlds':sum(per_world.values()),'world_rate':sum(per_world.values())/len(groups),'task_rates':{k:sum(r['scores'][k] for r in rows)/len(rows) for k in ['contract','value','evidence','revision','all']},'counts':{k:sum(r['counts'][k] for r in rows) for k in ['tool_calls','rounds','output_units']},'scripted_total_seconds':sum(r['scripted_total_seconds'] for r in rows),'per_world':per_world}
    return rows,summary
def choose(results):return min(results,key=lambda r:(-r['all_correct_worlds'],r['counts']['output_units'],r['policy']))['policy']
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--include-invalid-test-selection',action='store_true');args=ap.parse_args()
    manifest=verify_package(args.data);out=fresh(args.output)
    # Hash verification reads test bytes but does not parse/use test answers or scores.
    registry={'schema':'workflow-experiment-v1','actor':'scripted_visible_evidence_oracle_with_deterministic_format_fault_NOT_model','policies':POLICIES,'selection_rule':'maxallcorrectworlds,minoutputunits,lexicalpolicyID','dataset':digest(manifest),'fixed_baseline':'full-0','model_seeds':None,'model_runs':0,'before_development_scoring':True,'script_sources':{p.name:file_sha(p) for p in Path(__file__).parent.glob('*.py')}}
    save(out/'preregistration.json',registry);events=[{'order':0,'event':'preregistration_saved','sha256':file_sha(out/'preregistration.json')}]
    dev=[]
    for p in POLICIES:
        rows,summary=evaluate(args.data,'dev',p);lines(out/('dev-'+p['id']+'.jsonl'),rows);dev.append(summary)
    save(out/'development.json',dev);selected=choose(dev)
    selection={'selected_policy':selected,'development_sha256':file_sha(out/'development.json'),'preregistration_sha256':file_sha(out/'preregistration.json'),'test_scores_used':False}
    save(out/'selection-before-test.json',selection);selection_sha=file_sha(out/'selection-before-test.json')
    events.append({'order':1,'event':'development_selection_sealed','sha256':selection_sha})
    assert load(out/'selection-before-test.json')==selection
    valid=[];test_cache={}
    for pid in dict.fromkeys(['full-0',selected]):
        assert file_sha(out/'selection-before-test.json')==selection_sha
        events.append({'order':len(events),'event':'test_answers_opened_for_preselected_policy','policy':pid,'selection_sha':selection_sha})
        p=next(x for x in POLICIES if x['id']==pid);rows,summary=evaluate(args.data,'test',p);test_cache[pid]=(rows,summary);lines(out/('test-'+pid+'.jsonl'),rows);valid.append(summary)
    save(out/'test-valid.json',valid)
    invalid=None
    if args.include_invalid_test_selection:
        all_test=[]
        for p in POLICIES:
            if p['id'] in test_cache:rows,summary=test_cache[p['id']]
            else:
                rows,summary=evaluate(args.data,'test',p);lines(out/('INVALID-test-'+p['id']+'.jsonl'),rows)
            all_test.append(summary)
        invalid={'status':'INVALID_TEST_ESTIMATE_selection_uses_test_scores','selected':choose(all_test),'not_used_for_valid_selection':True,'scores':all_test}
        save(out/'INVALID-test-selected.json',invalid);events.append({'order':len(events),'event':'invalid_diagnostic_after_valid_results','valid_selection_sha_unchanged':file_sha(out/'selection-before-test.json')==selection_sha})
    save(out/'events.json',events)
    save(out/'results.json',{'passed':True,'actor':registry['actor'],'selected':selected,'valid_test':valid,'invalid_diagnostic_present':bool(invalid),'selection_sha256':selection_sha,'model_forwards':0,'model_training_steps':0,'scope':'Local scripted controls only;walltime isPython workflow overhead,not LLMspeed. All4views×2queries counted once perworld forprimaryscore.'})
    print({'passed':True,'selected':selected,'development_world_rates':{r['policy']:r['world_rate'] for r in dev},'test_world_rates':{r['policy']:r['world_rate'] for r in valid},'model_forwards':0})
if __name__=='__main__':main()
