"""Behavior tests and explicit negative inputs, no training or model calls."""
import copy,tempfile,unittest
from pathlib import Path
from common import ROOT,VOCAB,TOKEN_ID,canonical,decode,read_json
from corpus import generate_worlds,cases_for_world
from rules import InputError,parse,replay,predict_all,answer_parts,score
from oracle import inspect,OracleError
from verify_saved import check_world,check_case,check_prediction,same

class Contracts(unittest.TestCase):
    def test_vocabulary_bijection(self):
        self.assertEqual(len(set(VOCAB)),128)
        self.assertEqual([TOKEN_ID[x] for x in VOCAB],list(range(128)))
        self.assertEqual([TOKEN_ID[x] for x in ['BOS','SET','CANCEL','ASK','ANS','REF','END','UNKNOWN','NONE','NOTE']],[1,3,4,5,6,7,8,9,10,11])
    def test_revoke_and_backfill(self):
        ids=[1,3,18,25,94,8,3,18,27,90,8,4,18,27,8,5,18,8]
        self.assertEqual(predict_all(ids)['replay'],[6,94,7,25,2])
        self.assertEqual(inspect(ids)['truth'],[6,94,7,25,2])
        older=ids[:-3]+[3,18,24,95,8]+ids[-3:]
        self.assertEqual(inspect(older)['truth'],[6,94,7,25,2])
        self.assertNotEqual(predict_all(older)['last_arrival'],inspect(older)['truth'])
    def test_unknown_and_reference(self):
        ids=[1,3,16,24,88,8,4,16,24,8,5,16,8]
        preds=predict_all(ids);self.assertEqual(preds['replay'],[6,9,7,10,2])
        self.assertEqual(score(preds['right_value_last_reference'],preds['replay']),dict(format_valid=False,value_correct=True,reference_correct=False,exact=False,errors=['format','reference']))
        self.assertFalse(score([6,88,7,25,2],[6,88,7,24,2])['exact'])
    def test_source_and_query_isolation(self):
        cfg=read_json(ROOT/'config.json');cfg.update(worlds=8,split_worlds={'train':6,'dev':1,'test':1})
        worlds,a=generate_worlds(cfg);again,b=generate_worlds(cfg);self.assertEqual(worlds,again);self.assertEqual(a,b)
        views={};questions={}
        for w in worlds:
            check_world(w)
            for c in cases_for_world(w,cfg):
                r=check_case(c,w);self.assertEqual(predict_all(c['input_ids'])['replay'],r['truth'])
                questions.setdefault((w['world_id'],c['entity']),[]).append(c['answer_ids'])
                self.assertNotIn(w['world_id'],canonical(c['input_ids']))
                if c['view']=='V3':self.assertFalse(c['train_eligible'])
        self.assertTrue(all(len(x)==4 and all(t==x[0] for t in x) for x in questions.values()))
    def test_negative_input_codes(self):
        fixtures={
          'missing_BOS':[3,16,24,88,8,5,16,8],
          'event_kind':[1,12,5,16,8],
          'event_length':[1,3,16,24,88,5,16,8],
          'note_truncated':[1,11,88,5,16,8],
          'entity_range':[1,3,24,24,88,8,5,16,8],
          'revision_range':[1,3,16,88,88,8,5,16,8],
          'value_range':[1,3,16,24,96,8,5,16,8],
          'query_shape':[1,3,16,24,88,8,5,16],
          'duplicate_SET':[1,3,16,24,88,8,3,16,24,89,8,5,16,8],
          'duplicate_CANCEL':[1,3,16,24,88,8,4,16,24,8,4,16,24,8,5,16,8],
          'CANCEL_missing':[1,4,16,24,8,5,16,8],
          'CANCEL_before_SET':[1,4,16,24,8,3,16,24,88,8,5,16,8],
          'token_type':[1,True,5,16,8],
        }
        for code,tokens in fixtures.items():
            with self.subTest(code=code):
                with self.assertRaisesRegex(InputError,'^'+code+'$'):predict_all(tokens)
                with self.assertRaises(OracleError):inspect(tokens)
        for bad,code in [([6,88,0,24,2],'answer_markers'),([6,9,7,24,2],'answer_UNKNOWN_relation'),([6,88,7,10,2],'answer_UNKNOWN_relation'),([6,88,7,24],'answer_shape')]:
            with self.assertRaisesRegex(InputError,'^'+code+'$'):answer_parts(bad)
        with self.assertRaisesRegex(ValueError,'duplicate_json_key'):decode('{"a":1,"a":2}')
        with self.assertRaisesRegex(ValueError,'nonfinite_json'):decode('{"x":NaN}')
    def test_semantic_mutations(self):
        cfg=read_json(ROOT/'config.json');cfg.update(worlds=1,split_worlds={'train':1,'dev':0,'test':0})
        w=generate_worlds(cfg)[0][0];c=next(cases_for_world(w,cfg));r=check_case(c,w)
        for field,value in [('answer_ids',[6,9,7,10,2]),('split','test'),('train_eligible',False),('entity',7),('view','V3')]:
            mutant=copy.deepcopy(c);mutant[field]=value
            if value==c[field]:continue
            with self.subTest(field=field):
                with self.assertRaises(OracleError):check_case(mutant,w)
        mutant=copy.deepcopy(c);mutant['slices']['all_cancelled']=not c['slices']['all_cancelled']
        with self.assertRaisesRegex(OracleError,'slice_truth'):check_case(mutant,w)
        a=predict_all(c['input_ids'])['replay'];row={'case_id':c['case_id'],'rule':'replay','answer_ids':a,**score(a,c['answer_ids'])}
        check_prediction(row,c,r);row['exact']=0
        with self.assertRaisesRegex(OracleError,'prediction_semantics'):check_prediction(row,c,r)
    def test_metric_types_not_equal_by_boolean_coercion(self):
        with self.assertRaises(OracleError):same({'count':0},{'count':False},'type_mismatch')
    def test_note_contract_and_other_entity(self):
        tokens=[1,3,16,24,91,8,5,16,8];truth=inspect(tokens)['truth']
        self.assertEqual(inspect(tokens[:-3]+[11,95,88,8,3,17,87,95,8]+tokens[-3:])['truth'],truth)
    def test_new_output_guard(self):
        from run import run
        with tempfile.TemporaryDirectory() as d:
            marker=Path(d)/'keep.txt';marker.write_text('keep')
            with self.assertRaises(FileExistsError):run(d)
            self.assertEqual(marker.read_text(),'keep')
if __name__=='__main__':unittest.main(verbosity=2)
