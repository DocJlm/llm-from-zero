from copy import deepcopy
from functools import lru_cache
from itertools import product
import unittest
from common import VERSION,INTERVALS,TOKEN_ID,public_hash,world_hash,family_hash,validate_public,validate_policy
from environment import Session,run_reference
from strategies import support,minimax
from independent_score import compatible_worlds,label,support as oracle_support,score_one,evaluate

def fixture():
    row={'id':'case','version':VERSION,'boxes':[{'name':'A','interval':[1,1],'marked':False},{'name':'B','interval':[2,2],'marked':False},{'name':'C','interval':[0,2],'marked':False}],'total_limit':4,'marked_minimum':0}
    world={'id':'case','values':[1,2,2]}
    return row,world
def policy(**kwargs):return {'strategy':'minimax','thought_mode':'none','query_budget':6,'total_token_budget':256,'thinking_token_budget':0,**kwargs}
def ids(*words):return [TOKEN_ID[x]for x in words]
@lru_cache(maxsize=None)
def brute_tree(worlds,labels):
    if all(labels)or not any(labels):return (0,None)
    choices=[]
    for i in range(len(worlds[0])):
        values=sorted({w[i]for w in worlds})
        if len(values)<2:continue
        depths=[]
        for value in values:
            rows=[(w,l)for w,l in zip(worlds,labels)if w[i]==value]
            depths.append(brute_tree(tuple(x[0]for x in rows),tuple(x[1]for x in rows))[0])
        choices.append((1+max(depths),i))
    return min(choices)

class BeliefTests(unittest.TestCase):
    def test_all_two_box_support_and_decision_trees(self):
        count=0
        for intervals,marked,T,K in product(product(INTERVALS,repeat=2),product([False,True],repeat=2),range(5),range(5)):
            row={'id':'enum','version':VERSION,'boxes':[{'name':str(i),'interval':list(x),'marked':marked[i]}for i,x in enumerate(intervals)],'total_limit':T,'marked_minimum':K}
            worlds=compatible_worlds(row);labels=tuple(label(row,w)for w in worlds)
            self.assertEqual(support(intervals,marked,T,K),oracle_support(row,worlds))
            self.assertEqual(minimax(intervals,marked,T,K),brute_tree(worlds,labels));count+=1
        self.assertEqual(count,3600)
    def test_positive_reference_and_query_cost(self):
        row,world=fixture();p=policy();r=run_reference(row,world,p);s=score_one(row,world,r,p)
        self.assertTrue(s['verified_success']);self.assertEqual(s['charged_queries'],1);self.assertEqual(s['script_tokens'],6)
        self.assertEqual(r['accounting']['neural_generated_tokens'],0)
    def test_guessed_correct_not_supported(self):
        row,world=fixture();world['values'][2]=1;p=policy(strategy='guess');s=score_one(row,world,run_reference(row,world,p),p)
        self.assertTrue(s['truth_correct']);self.assertFalse(s['evidence_sufficient']);self.assertFalse(s['verified_success'])
    def test_zero_query_unknown_in_denominator(self):
        row,world=fixture();p=policy(query_budget=0);r=run_reference(row,world,p);s=evaluate([row],[world],[r],p)
        self.assertEqual((s['denominator'],s['verified_successes'],s['rows'][0]['answer']),(1,0,'UNKNOWN'))
    def test_query_budget_block_does_not_reveal(self):
        row,world=fixture();p=policy(query_budget=0);session=Session(row,world,p);session.submit(ids('OPEN','I2','EOS'))
        r=session.response();self.assertFalse(any(e['kind']=='observation'for e in r['events']))
        self.assertEqual(r['accounting']['charged_queries'],0);self.assertEqual(r['accounting']['query_budget_rejections'],1)
        self.assertTrue(score_one(row,world,r,p)['budget_compliant'])
    def test_repeated_open_is_charged_without_value(self):
        row,world=fixture();p=policy();session=Session(row,world,p)
        session.submit(ids('OPEN','I2','EOS'));session.submit(ids('OPEN','I2','EOS'));session.submit(ids('ANSWER','FAIL','EOS'))
        r=session.response();observations=[e for e in r['events']if e['kind']=='observation']
        self.assertEqual(observations[-1]['result'],{'ok':False,'error':'repeated_index','index':2})
        self.assertEqual(r['accounting']['charged_queries'],2);self.assertTrue(score_one(row,world,r,p)['verified_success'])
    def test_invalid_index_and_invalid_action_charge(self):
        row,world=fixture();p=policy();session=Session(row,world,p)
        session.submit(ids('OPEN','I5','EOS'));session.submit(ids('ANSWER','N3','EOS'));session.submit(ids('ANSWER','UNKNOWN','EOS'))
        r=session.response();self.assertEqual(r['accounting']['charged_queries'],2);self.assertEqual(r['accounting']['state_version'],0)
        self.assertTrue(score_one(row,world,r,p)['format_complete'])
    def test_token_cap_before_EOS_no_tool_dispatch(self):
        row,world=fixture();p=policy(total_token_budget=2);r=run_reference(row,world,p);s=score_one(row,world,r,p)
        self.assertEqual(r['stop_reason'],'total_token_budget');self.assertEqual(s['charged_queries'],0);self.assertFalse(s['format_complete'])
        self.assertFalse(any(e['kind']=='observation'for e in r['events']))
    def test_missing_EOS_is_incomplete(self):
        row,world=fixture();p=policy();session=Session(row,world,p);session.submit(ids('ANSWER','FAIL'));r=session.response()
        self.assertEqual(r['stop_reason'],'incomplete_action');self.assertFalse(score_one(row,world,r,p)['verified_success'])
    def test_thinking_and_total_caps(self):
        row,world=fixture()
        for tb in [0,1,6,7,13,14,16,32,64]:
            for total in [0,1,2,3,9,10,19,20,256]:
                p=policy(thought_mode='bounds',thinking_token_budget=tb,total_token_budget=total)
                r=run_reference(row,world,p);s=score_one(row,world,r,p)
                self.assertTrue(s['budget_compliant'],(tb,total,s));self.assertLessEqual(s['thinking_script_tokens'],tb)
                self.assertLessEqual(s['script_tokens'],total)
        p=policy(thought_mode='bounds',thinking_token_budget=16);s=score_one(row,world,run_reference(row,world,p),p)
        self.assertTrue(s['verified_success']);self.assertEqual(s['thinking_script_tokens'],14)
    def test_wrong_bounds_do_not_get_verified_credit(self):
        row,world=fixture();p=policy(thought_mode='bounds',thinking_token_budget=32)
        r=run_reference(row,world,p)
        token=next(e for e in r['events']if e['kind']=='token'and e['token_id']==TOKEN_ID['N3']);token['token_id']=TOKEN_ID['N4']
        s=score_one(row,world,r,p);self.assertTrue(s['truth_correct']);self.assertFalse(s['thought_consistent']);self.assertFalse(s['verified_success'])
    def test_same_visible_input_opposite_worlds(self):
        row,world=fixture();other=deepcopy(world);other['values'][2]=0;p=policy()
        a=run_reference(row,world,p);b=run_reference(row,other,p)
        self.assertEqual(a['events'][:4],b['events'][:4]);self.assertNotEqual(a['world_hash'],b['world_hash'])
    def test_id_rename_preserves_events_and_scores(self):
        row,world=fixture();p=policy();r=run_reference(row,world,p)
        row['id']=world['id']=r['id']='renamed'
        self.assertTrue(score_one(row,world,r,p)['verified_success'])
        self.assertEqual(run_reference(row,world,p)['events'],r['events'])
    def test_family_ignores_names_and_permutation(self):
        row,world=fixture();other=deepcopy(row);other['boxes']=list(reversed(other['boxes']))
        for i,b in enumerate(other['boxes']):b['name']='renamed'+str(i)
        self.assertEqual(family_hash(row),family_hash(other));self.assertNotEqual(public_hash(row),public_hash(other))
    def test_untrusted_policy_does_not_define_request(self):
        row,world=fixture();p=policy(query_budget=1);r=run_reference(row,world,p)
        r['policy']['query_budget']=True
        self.assertFalse(score_one(row,world,r,p)['condition_match'])
    def test_event_forgery_rejected(self):
        row,world=fixture();p=policy();original=run_reference(row,world,p)
        mutations=[]
        a=deepcopy(original);next(e for e in a['events']if e['kind']=='observation')['result']['value']=0;mutations.append(a)
        a=deepcopy(original);a['events'][0]['view']['hidden_world']=[1,2,2];mutations.append(a)
        a=deepcopy(original);a['events'][1]['source']='model_generated';mutations.append(a)
        a=deepcopy(original);a['events'][1]['logprob']=-.1;mutations.append(a)
        a=deepcopy(original);a['events'][0]['seq']=False;mutations.append(a)
        a=deepcopy(original);a['accounting']['charged_queries']=True;mutations.append(a)
        a=deepcopy(original);a['world_hash']='0'*64;mutations.append(a)
        a=deepcopy(original);a['events'].append(deepcopy(a['events'][-1]));mutations.append(a)
        for r in mutations:self.assertFalse(score_one(row,world,r,p)['verified_success'])
    def test_missing_duplicate_unknown_response_ids(self):
        row,world=fixture();p=policy();r=run_reference(row,world,p)
        missing=evaluate([row],[world],[],p)
        self.assertEqual(missing['verified_rate'],0);self.assertIsNone(missing['script_tokens']);self.assertEqual(missing['known_script_tokens'],0)
        duplicate=evaluate([row],[world],[r,r],p);self.assertFalse(duplicate['valid_submission']);self.assertIsNone(duplicate['verified_rate'])
        r['id']='unknown';unknown=evaluate([row],[world],[r],p);self.assertFalse(unknown['valid_submission'])
    def test_reopen_finished_rejected(self):
        row,world=fixture();session=Session(row,world,policy());session.submit(ids('ANSWER','UNKNOWN','EOS'))
        before=deepcopy(session.events)
        with self.assertRaises(ValueError):session.submit(ids('OPEN','I2','EOS'))
        self.assertEqual(session.events,before)
    def test_input_contract_rejects_hidden_fields_and_boolean_numbers(self):
        row,_=fixture();row['world']=[1,2,2]
        with self.assertRaises(ValueError):validate_public(row)
        row,_=fixture();row['boxes'][0]['interval']=[True,True]
        with self.assertRaises(ValueError):validate_public(row)
        with self.assertRaises(ValueError):validate_policy(policy(query_budget=True))

if __name__=='__main__':unittest.main(verbosity=2)
