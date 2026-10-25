import ast
import copy
import itertools
import json
import tempfile
import unittest
from pathlib import Path
from counter_io import *
from generate_data import step,reference,trace_ids,answer_ids,generate,held_out,interventions,SPLITS
from independent_score import TRANSITIONS,expected,audit_events,score,score_one
from budget_controller import run_producer
from scripted_controls import oracle_producer,sequence_producer,policies

def task(ops=None):
    return {'id':'example','version':VERSION,'initial':[2,4],'operations':ops or ['ADD0_3','SWAP','SUM0'],'registers':['A','B']}

def emitted(names,p=None,stop='eos'):
    p=p or policy();events=[{'seq':i,'kind':'generated','token_id':TOKEN_ID[n]} for i,n in enumerate(names)]
    return audit_events(events,p,stop)

class CounterTests(unittest.TestCase):
    def test_600_transitions_and_all_triples(self):
        for state in range(100):
            for op in OPS:self.assertEqual(step([state//10,state%10],op),list(divmod(TRANSITIONS[op][state],10)))
            for ops in itertools.product(OPS,repeat=3):
                t=task(list(ops));t['initial']=list(divmod(state,10));self.assertEqual(reference(t)['final'],expected(t)['final'])

    def test_example(self):
        self.assertEqual(reference(task())['final'],[9,5,4]);self.assertEqual(expected(task())['final'],[9,5,4])

    def test_all_transition_columns_are_permutations(self):
        for values in TRANSITIONS.values():self.assertEqual(sorted(values),list(range(100)))

    def test_public_schema_rejects_bad_types(self):
        for mutate in [lambda t:t.update(initial=[True,4]),lambda t:t.update(operations=['EXEC']),lambda t:t.update(answer=[9,5,4]),lambda t:t.update(registers=['A','A']),lambda t:t.update(initial=[10,0]),lambda t:t.update(operations=[])]:
            t=task();mutate(t)
            with self.assertRaises(ValueError):validate_task(t)
        for value in [True,False,None,'16',-1,257,1.5]:
            with self.assertRaises(ValueError):policy('S',value)
        for value in [True,-1,257,1.5]:
            with self.assertRaises(ValueError):policy('H',max_new_tokens=value)
        with self.assertRaises(ValueError):policy('U',16)

    def test_id_and_alias_hash_boundaries(self):
        a=task();b=copy.deepcopy(a);b['id']='other';self.assertEqual(input_hash(a),input_hash(b))
        b['registers']=['X','Y'];self.assertEqual(family_hash(a),family_hash(b));self.assertNotEqual(input_hash(a),input_hash(b))
        b['initial'][0]+=1;self.assertNotEqual(family_hash(a),family_hash(b))

    def test_input_no_truth_or_id(self):
        a=task();b=copy.deepcopy(a);b['id']='different';p=policy('S',16)
        self.assertEqual(encode_input(a,p),encode_input(b,p));self.assertEqual(len(TOKENS),38)
        self.assertTrue(all(type(n) is int for n in encode_input(a,p)))
        self.assertEqual(encode_input(a,policy('S',0))[-2:],prefill_ids(policy('S',0)))
        with self.assertRaises(ValueError):token_names([True])

    def test_trace_and_direct_reference(self):
        for style in ['trace','direct']:
            out=run_producer(task(),policy(),oracle_producer(task(),style),'analytic_reference');result=score_one(task(),out,out['policy'])
            self.assertTrue(result['success']);self.assertEqual(result['trace_complete'],True if style=='trace' else None)

    def test_wrong_trace_correct_answer_separate(self):
        ids=trace_ids(reference(task()));ids[2]=TOKEN_ID['0']
        result=score_one(task(),run_producer(task(),policy(),sequence_producer(ids)))
        self.assertTrue(result['success']);self.assertFalse(result['trace_prefix_consistent'])

    def test_wrong_each_answer_digit(self):
        for i in range(1,4):
            ids=answer_ids(reference(task()));ids[i]=TOKEN_ID[str((int(TOKENS[ids[i]])+1)%10)]
            result=score_one(task(),run_producer(task(),policy(),sequence_producer(ids)))
            self.assertTrue(result['format_ok']);self.assertFalse(result['success'])

    def test_reflection_meter_independent(self):
        for claimed,err in [('5',0),('2',-3)]:
            names=['THINK','STATE','5','4','SEP','REFLECT',claimed,'ENDREFLECT','ENDTHINK','ANSWER','9','5','4','EOS']
            result=emitted(names);self.assertTrue(result['format_ok']);self.assertEqual(result['self_reports'][0]['error'],err)
            self.assertEqual(result['counts']['thinking_tokens'],9);self.assertEqual(result['counts']['reflection_tokens'],3)
        self.assertIsNone(emitted(['ANSWER','9','5','4','EOS'])['self_report_max_abs_error'])

    def test_reflection_format(self):
        for digits in [[],['0','1'],['1','2','3','4']]:
            self.assertFalse(emitted(['THINK','REFLECT',*digits,'ENDREFLECT','ENDTHINK','ANSWER','9','5','4','EOS'])['format_ok'])

    def test_prefill_zero_is_not_generated(self):
        p=policy('S',0);out=run_producer(task(),p,oracle_producer(task()));audit=score_one(task(),out,out['policy'])['audit']
        self.assertTrue(audit['format_ok']);self.assertEqual(audit['counts']['prefill_tokens'],2);self.assertEqual(audit['counts']['generated_tokens'],5);self.assertEqual(audit['counts']['thinking_tokens'],0)

    def test_forced_zero_is_not_generated(self):
        p=policy('F',0);out=run_producer(task(),p,oracle_producer(task()));audit=score_one(task(),out,out['policy'])['audit']
        self.assertTrue(audit['format_ok']);self.assertEqual(audit['counts']['forced_tokens'],1);self.assertEqual(audit['counts']['generated_tokens'],4)
        self.assertNotIn('logprob',out['events'][0])

    def test_forced_mid_state_keeps_fragment(self):
        p=policy('F',3);out=run_producer(task(),p,oracle_producer(task()));result=score_one(task(),out,out['policy'])
        self.assertTrue(result['success']);self.assertTrue(result['audit']['trace_fragment']);self.assertEqual(result['audit']['counts']['thinking_tokens'],3)

    def test_forced_mid_reflection(self):
        scripted=token_ids(['THINK','STATE','5','4','SEP','REFLECT','5'])
        truth=reference(task());answer=answer_ids(truth)[1:]
        def producer(prefix):
            if TOKEN_ID['ANSWER'] in prefix:return answer[len(prefix)-prefix.index(TOKEN_ID['ANSWER'])-1]
            return scripted[len(prefix)]
        out=run_producer(task(),policy('F',7),producer);audit=score_one(task(),out,out['policy'])['audit']
        self.assertTrue(audit['format_ok']);self.assertEqual(audit['reflection_fragments'],1);self.assertEqual(audit['self_reports'],[])

    def test_soft_budget_overrun_not_hidden(self):
        result=score_one(task(),run_producer(task(),policy('S',2),oracle_producer(task())),policy('S',2))
        self.assertTrue(result['success']);self.assertTrue(result['audit']['thinking_budget_exceeded'])

    def test_caps_zero_and_eos_boundary(self):
        calls=[]
        def never(prefix):calls.append(prefix);return TOKEN_ID['EOS']
        for p in [policy('H',max_new_tokens=0),policy('F',0,0),policy('S',0,0)]:
            out=run_producer(task(),p,never);self.assertEqual(out['stop_reason'],'max_new_tokens');self.assertFalse(score_one(task(),out,out['policy'])['success'])
        self.assertEqual(calls,[])
        out=run_producer(task(),policy('H',max_new_tokens=5),oracle_producer(task(),'direct'))
        self.assertEqual(out['stop_reason'],'eos');self.assertTrue(score_one(task(),out,out['policy'])['success'])

    def test_total_cap_includes_answer_and_eos(self):
        out=run_producer(task(),policy('H',max_new_tokens=4),oracle_producer(task(),'direct'));r=score_one(task(),out,out['policy'])
        self.assertFalse(r['success']);self.assertTrue(r['answer_correct']);self.assertEqual(r['audit']['counts']['generated_tokens'],4)

    def test_unauthorized_force_and_probability(self):
        out=run_producer(task(),policy(),oracle_producer(task(),'direct'))
        out['events'][0]['kind']='forced';self.assertFalse(score_one(task(),out,out['policy'])['format_ok'])
        out=run_producer(task(),policy('F',0),oracle_producer(task()));out['events'][0]['logprob']=None
        self.assertFalse(score_one(task(),out,out['policy'])['format_ok'])

    def test_forced_policy_cannot_omit_controller(self):
        names=['THINK','STATE','5','4','SEP','ENDTHINK','ANSWER','9','5','4','EOS']
        audit=emitted(names,policy('F',2));self.assertFalse(audit['format_ok']);self.assertIn('missing_forced_transition',audit['errors'])

    def test_repeated_markers_suffix_and_unclosed(self):
        for names in [['THINK','THINK','ENDTHINK','ANSWER','9','5','4','EOS'],['THINK','ANSWER','9','5','4','EOS'],['ANSWER','9','5','4','EOS','EOS'],['ANSWER','9','5','ANSWER','4','EOS']]:
            self.assertFalse(emitted(names)['format_ok'])

    def test_schema_and_cost_invalid_event(self):
        out=run_producer(task(),policy(),oracle_producer(task(),'direct'))
        out['events'][1]['token_id']=999;result=score_one(task(),out,out['policy'])
        self.assertFalse(result['success']);self.assertEqual(result['audit']['counts']['generated_tokens'],5)
        out=run_producer(task(),policy(),oracle_producer(task(),'direct'));out['events'][2]['seq']=9
        self.assertFalse(score_one(task(),out,out['policy'])['success'])

    def test_error_timeout_missing_denominator(self):
        a=task();b=copy.deepcopy(a);b['id']='b'
        response=run_producer(a,policy(),oracle_producer(a,'direct'));r=score([a,b],[response])
        self.assertEqual((r['successes'],r['denominator'],r['missing']),(1,2,1));self.assertEqual(r['success_rate'],.5)
        response['stop_reason']='timeout';self.assertFalse(score_one(a,response)['success'])
        def broken(prefix):raise RuntimeError('synthetic interruption')
        r=score_one(a,run_producer(a,policy(),broken));self.assertFalse(r['success']);self.assertEqual(r['audit']['counts']['generated_tokens'],0)

    def test_unknown_duplicate_stale_identity(self):
        a=task();response=run_producer(a,policy(),oracle_producer(a,'direct'))
        for rows in [[response,response],[response,{'id':'unknown'}],[None,response]]:
            result=score([a],rows);self.assertFalse(result['submission_valid']);self.assertIsNone(result['success_rate'])
        response['input_hash']='wrong';self.assertFalse(score_one(a,response)['success'])
        with self.assertRaises(ValueError):score([a,a],[])
        with self.assertRaises(ValueError):score([],[])

    def test_json_rejections(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'bad.jsonl'
            for text in ['{"id":1,"id":2}\n','{"number":NaN}\n','\n']:
                p.write_text(text,encoding='utf8')
                with self.assertRaises(ValueError):read_jsonl(p)

    def test_independent_import_boundary(self):
        source=ast.parse(Path(__file__).with_name('independent_score.py').read_text(encoding='utf8'))
        imports=[x.module for x in ast.walk(source) if isinstance(x,ast.ImportFrom)]
        self.assertEqual(imports,['counter_io'])
        driver=Path(__file__).with_name('budget_controller.py').read_text(encoding='utf8');self.assertNotIn('independent_score',driver)

    def test_uniform_digit_baselines_exact(self):
        target=expected(task())['final']
        self.assertEqual(sum(list(x)==target for x in itertools.product(range(10),repeat=3)),1)
        self.assertEqual(sum([a,b,(a+3*b)%10]==target for a in range(10) for b in range(10)),1)

    def test_requested_policy_cannot_be_relabelled(self):
        requested=policy('S',16)
        response=run_producer(task(),requested,oracle_producer(task()))
        self.assertTrue(score_one(task(),response,requested)['success'])
        self.assertFalse(score_one(task(),response)['success'])  # Default request is U, never inferred from output.
        for forged in [policy('U'),policy('S',64),policy('S',16,256)]:
            altered=copy.deepcopy(response);altered['policy']=forged
            checked=score([task()],[altered],requested)
            self.assertEqual(checked['successes'],0)
            self.assertEqual(checked['details'][0]['error'],'requested policy mismatch')
            self.assertEqual(checked['expected_policy'],requested)

    def test_13_policy_definitions(self):
        ps=policies();self.assertEqual(len(ps),13)
        self.assertEqual(ps['U']['max_new_tokens'],128);self.assertEqual(ps['H-16']['max_new_tokens'],16);self.assertIsNone(ps['H-16']['thinking_budget'])

if __name__=='__main__':unittest.main(verbosity=2)
