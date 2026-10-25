import copy,json,tempfile,unittest
from pathlib import Path
from counter_io import VERSION,policy,input_hash,read_jsonl,write_jsonl
from queue_control import Flow
from prefix_queue import requests,save_checkpoint,load_checkpoint,Lease
from run_layer import grid,summaries,aggregate_seeds,prepare

HERE=Path(__file__).resolve().parent
def task(identity='t'):return {'id':identity,'version':VERSION,'initial':[2,4],'operations':['ADD0_3','SWAP','SUM0'],'registers':['A','B']}
def req(t=None,p=None):return {'request_id':'r','task':t or task(),'policy':p or policy()}
def registry(t):return {'id':t['id'],'input_hash':input_hash(t),'split':'test','length':len(t['operations'])}

class RunTests(unittest.TestCase):
    def test_all_208_real_control_prefixes_replay(self):
        n=0
        for p in (HERE/'neural-outputs/core-v1').glob('*.responses.jsonl'):
            for response in read_jsonl(p):
                f=Flow(response['policy'],response['events']);self.assertEqual(f.terminal(),response['stop_reason']);n+=1
                generated=[i+1 for i,e in enumerate(response['events']) if e['kind']=='generated']
                for end in generated[:3]:Flow(response['policy'],response['events'][:end])
        self.assertEqual(n,208)
    def test_prefill_and_forced_boundaries(self):
        from counter_io import TOKEN_ID as T
        self.assertEqual(len(Flow(policy('S',0)).events),2)
        f=Flow(policy('F',0));self.assertEqual(f.forced_next(),[T['ANSWER']])
        self.assertEqual(Flow(policy('F',0,0)).forced_next(),[])
        f=Flow(policy('F',2));f.append('generated',T['THINK'],-1.);f.append('generated',T['STATE'],-1.)
        self.assertEqual(f.forced_next(),[T['ENDTHINK'],T['ANSWER']])
    def test_fake_forced_and_suffix_rejected(self):
        from counter_io import TOKEN_ID as T
        with self.assertRaises(ValueError):Flow(policy(),[{'seq':0,'kind':'forced','token_id':T['ANSWER']}])
        with self.assertRaises(ValueError):Flow(policy('F',0),[{'seq':0,'kind':'forced','token_id':T['ANSWER']}])
        events=[{'seq':0,'kind':'generated','token_id':T['EOS'],'logprob':-1.},{'seq':1,'kind':'generated','token_id':T['EOS'],'logprob':-1.}]
        with self.assertRaises(ValueError):Flow(policy(),events)
    def test_probability_and_sequence_rejected(self):
        from counter_io import TOKEN_ID as T
        for lp in [None,True,float('nan'),1.]:
            with self.assertRaises(ValueError):Flow(policy(),[{'seq':0,'kind':'generated','token_id':T['ANSWER'],'logprob':lp}])
        with self.assertRaises(ValueError):Flow(policy(),[{'seq':3,'kind':'generated','token_id':T['ANSWER'],'logprob':-1.}])
    def test_request_ids_and_input_binding(self):
        with tempfile.TemporaryDirectory(prefix='counter-request-test-') as temp:
            p=Path(temp)/'requests.jsonl';a=req()
            for index,rows in enumerate([[a,a],[a,{**a,'request_id':'second'}],[a,{**a,'request_id':'second','task':{**task(),'initial':[1,1]},'policy':policy('S',16)}]]):
                path=p.with_name(str(index)+'.jsonl');write_jsonl(path,rows)
                with self.assertRaises(ValueError):requests(path)
            write_jsonl(p,[a,{**a,'request_id':'second','policy':policy('S',16)}]);self.assertEqual(len(requests(p)),2)
    def test_checkpoint_integrity(self):
        with tempfile.TemporaryDirectory(prefix='counter-checkpoint-test-') as temp:
            p=Path(temp)/'s.json';save_checkpoint(p,{'a':1});self.assertEqual(load_checkpoint(p),{'a':1})
            data=json.loads(p.read_text());data['payload']['a']=2;p.write_text(json.dumps(data))
            with self.assertRaises(ValueError):load_checkpoint(p)
    def test_OS_lease(self):
        with tempfile.TemporaryDirectory(prefix='counter-run-lock-') as temp:
            with Lease(Path(temp)/'lock'):
                with self.assertRaises(RuntimeError):
                    with Lease(Path(temp)/'lock'):pass
    def test_missing_and_unknown_reports(self):
        t=task();r=req(t);result=summaries([r],[],[registry(t)],[])
        self.assertEqual(result['missing_responses'],1);self.assertEqual(result['groups'][0]['denominator'],1);self.assertEqual(result['groups'][0]['success_rate'],0)
        result=summaries([r],[{'request_id':'outside','response':{}}],[registry(t)],[])
        self.assertFalse(result['submission_valid']);self.assertTrue(all(x['success_rate'] is None for x in result['groups']))
    def test_duplicate_response_report(self):
        t=task();r=req(t);records=[{'request_id':'r','response':None}]*2
        result=summaries([r],records,[registry(t)],[]);self.assertFalse(result['submission_valid']);self.assertEqual(result['duplicate_request_ids'],['r'])
    def test_incomplete_pairs_are_not_unchanged_answers(self):
        a,b=task('a'),task('b');p=policy('S',64);rs=[{'request_id':'S-64::'+t['id'],'task':t,'policy':p} for t in [a,b]]
        pairs=[{'pair_id':'pair','a':'a','b':'b','policy_a':p,'policy_b':p,'kind':'rename','expected_final_change':False}]
        result=summaries(rs,[],[registry(a),registry(b)],pairs);pair=result['pairs'][0]
        self.assertIsNone(pair['observed_answer_change']);self.assertFalse(pair['both_complete']);self.assertFalse(pair['both_correct'])
    def test_full_mean_missing_seed_null(self):
        a={'seed':17,'profile':'full','completed_steps':2000,'total_steps':2000,'plan_signature':'p','results':{'U/test':{'successes':1,'denominator':2}}}
        self.assertIsNone(aggregate_seeds([17,29,43],[a],'p')['mean_success_rate'])
        self.assertFalse(aggregate_seeds([17,29,43],[],'p')['full_comparison_complete'])
        complete=[{**a,'seed':s} for s in [17,29,43]];self.assertEqual(aggregate_seeds([17,29,43],complete,'p')['mean_success_rate'],{'U/test':.5})
    def test_diagnostic_or_duplicate_seed_rejected(self):
        a={'seed':17,'profile':'full','completed_steps':2000,'total_steps':2000,'plan_signature':'p','results':{'U/test':{'successes':0,'denominator':16}}}
        for change in [{'profile':'diagnostic'},{'completed_steps':12},{'plan_signature':'other'},{'seed':99},{'results':{'U/test':{'successes':0,'denominator':0}}}]:
            with self.assertRaises(ValueError):aggregate_seeds([17,29,43],[{**a,**change}],'p')
        with self.assertRaises(ValueError):aggregate_seeds([17,29,43],[a,a],'p')
    def test_prepare_complete_matrix(self):
        with tempfile.TemporaryDirectory(prefix='counter-plan-test-') as temp:
            rs=prepare(HERE/'data-v1','full',Path(temp)/'full');self.assertEqual(len(rs),7072)
            self.assertEqual(len({r['task']['id'] for r in rs}),544);self.assertEqual(len({json.dumps(r['policy'],sort_keys=True) for r in rs}),13)

if __name__=='__main__':unittest.main(verbosity=2)
