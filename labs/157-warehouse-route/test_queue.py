from pathlib import Path
import copy,json,tempfile,unittest
from event_simulation import simulate,filter_groups
from prefix_queue import Lease,QueueBusy,policies,run_queue,validate_state
from neural_state import load_state,save_state
from route_io import read_jsonl
from run_plan import create_plan,verify_plan
from run_report import seed_summary,report

HERE=Path(__file__).resolve().parent
class QueueControls(unittest.TestCase):
    def test_virtual_fast_release_keeps_slow_denominator(self):
        items=[{'id':str(i),'duration':d} for i,d in enumerate([2,2,10,10])]
        early=simulate(items,4,.5);all_=simulate(items,4,1.)
        self.assertEqual(early['first_release_time'],2);self.assertEqual(all_['first_release_time'],10)
        self.assertEqual(early['final_completion_time'],all_['final_completion_time'])
        self.assertEqual(early['retained_final_denominator'],4);self.assertEqual(early['pending_at_boundary'],2)
        self.assertEqual(early['released_mean_duration'],2);self.assertEqual(early['all_mean_duration'],6)
    def test_virtual_queue_and_ties(self):
        items=[{'id':str(i),'duration':2} for i in range(4)]
        s=simulate(items,2,.25);self.assertEqual(s['released_at_boundary'],2);self.assertEqual(s['final_completion_time'],4)
        with self.assertRaises(ValueError):simulate([items[0],items[0]],2,.5)
        with self.assertRaises(ValueError):simulate(items,0,.5)
    def test_filter_const_positive_negative_and_missing(self):
        groups=[]
        for name,rewards,tokens in [('zero',[0]*4,[1,2,3,4]),('one',[1]*4,[4]*4),('mixed',[0,1,0,1],[1]*4),('partial',[0,1],[2,2])]:
            groups.append({'id':name,'rows':[{'sample_id':str(i),'strict_reward':r,'training_reward':r,'generated_tokens':n,'status':'ok'} for i,(r,n) in enumerate(zip(rewards,tokens))]})
        result=filter_groups(groups,4);self.assertEqual(result['all_generated_tokens'],34)
        self.assertEqual(result['retained_groups'],1);self.assertEqual(result['retained_tokens'],4)
        self.assertEqual(result['filtered_or_failed_tokens'],30)
    def test_filter_criterion_changes_eligible_distribution(self):
        rows=[{'sample_id':str(i),'strict_reward':0,'training_reward':i%2,'generated_tokens':2,'status':'ok'} for i in range(4)]
        self.assertEqual(filter_groups([{'id':'g','rows':rows}],4,'strict_reward')['retained_groups'],0)
        self.assertEqual(filter_groups([{'id':'g','rows':rows}],4,'training_reward')['retained_groups'],1)
        rows[1]['sample_id']='0'
        with self.assertRaises(ValueError):filter_groups([{'id':'g','rows':rows}],4)
    def test_global_token_denominator_including_rank_average(self):
        sums=[10.,32.];lengths=[5,8];global_mean=sum(sums)/sum(lengths)
        ddp_scaled=[2*x/sum(lengths) for x in sums]
        self.assertAlmostEqual(sum(ddp_scaled)/2,global_mean)
        self.assertNotAlmostEqual(sum(x/n for x,n in zip(sums,lengths))/2,global_mean)
    def test_plan_is_complete_and_rejects_source_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan=create_plan(Path(tmp)/'plan.json');self.assertTrue(verify_plan(plan));self.assertEqual(plan['total_commands'],147)
            self.assertFalse(plan['training_executed']);plan['sources']['run_plan.py']='0'*64
            with self.assertRaises(ValueError):verify_plan(plan)
    def test_os_lease_contention_and_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'lease'
            with Lease(path):
                with self.assertRaises(QueueBusy):
                    with Lease(path):pass
            with Lease(path):pass
    def test_zero_event_checkpoint_and_rejection_contracts(self):
        manifest=HERE/'queue-policies-v1/manifest.json';inputs=HERE/'data-v1/diagnostic/test/inputs.jsonl'
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'queue';report=run_queue(manifest,inputs,out,max_events=0)
            self.assertEqual(report['new_events'],0);self.assertEqual(report['models_loaded'],[])
            state=load_state(out/'state.pt');tasks=read_jsonl(inputs);m,known=policies(manifest)
            for kind in ['cursor','id','signature','status','generated_tokens']:
                changed=copy.deepcopy(state)
                if kind=='cursor':changed['cursor']=len(tasks)
                elif kind=='id':changed['rows'][0]['id']='wrong'
                elif kind=='signature':changed['signature']['inputs_sha256']='wrong'
                elif kind=='status':changed['rows'][0]['status']='stop'
                else:changed['cost']['generated_tokens']=1
                with self.subTest(kind=kind),self.assertRaises(ValueError):validate_state(changed,tasks,state['signature'],known)
            self.assertEqual(len(read_jsonl(out/'responses.jsonl')),len(tasks))
    def test_diagnostic_seed_is_not_completed_full_seed(self):
        entries=[{'seed':17,'profile':'diagnostic','step':12,'total_steps':12,'full_budget_matches_plan':False,'success_rate':0.}]
        summary=seed_summary(entries);self.assertEqual(summary['full_missing_seeds'],[17,29,43]);self.assertIsNone(summary['full_mean_success_rate'])
        with self.assertRaises(ValueError):seed_summary(entries*2)
    def test_complete_seed_summary_fixture(self):
        entries=[{'seed':s,'profile':'full','step':500,'total_steps':500,'full_budget_matches_plan':True,'success_rate':r} for s,r in [(17,.1),(29,.2),(43,.3)]]
        self.assertAlmostEqual(seed_summary(entries)['full_mean_success_rate'],.2)
    def test_report_missing_outputs_keep_all_slices(self):
        tasks=read_jsonl(HERE/'data-v1/diagnostic/test/inputs.jsonl');r=report(tasks,[],{t['id']:'test' for t in tasks})
        self.assertEqual(r['overall']['denominator'],8);self.assertEqual(r['overall']['successes'],0)
        for axis in ['split','nodes','budget']:self.assertEqual(sum(s['denominator'] for s in r['slices'] if s['axis']==axis),8)

if __name__=='__main__':unittest.main(verbosity=2)
