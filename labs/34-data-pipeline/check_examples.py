"""Meaningful standard-library checks. Temporary files only."""
import copy
import itertools
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
import pipeline as p
import oracle_review as o


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result=p.run()
        cls.config=p.read_json(p.HERE/'config.json')

    def test_01_fixed_input_hashes(self):
        frozen=p.read_json(p.HERE/'predeclared-inputs.json')['sha256']
        for path,value in frozen.items():self.assertEqual(p.digest((p.HERE/path).read_bytes()),value)

    def test_02_original_ids_and_hash_change(self):
        records=p.read_jsonl(p.DATA/'records.jsonl')
        self.assertEqual(len(records),22)
        self.assertEqual(len({x['id'] for x in records}),22)
        self.assertNotEqual(records[2]['raw_sha256'],records[3]['raw_sha256'])
        audit={x['id']:x for x in self.result['audit']}
        self.assertEqual(audit['r03']['clean_sha256'],audit['r04']['clean_sha256'])

    def test_03_strict_utf8(self):
        with self.assertRaises(UnicodeDecodeError):p.clean(b'\xff',self.config)
        self.assertEqual(next(x for x in self.result['audit'] if x['id']=='r13')['decision'],'quarantine_encoding')

    def test_04_nfc_idempotent_not_nfkc(self):
        value='  café\r\n    Ａ=１\r\n'
        once,_=p.clean(value.encode(),self.config)
        twice,_=p.clean(once.encode(),self.config)
        self.assertEqual(once,twice)
        self.assertIn('    Ａ=１',once)

    def test_05_exact_line_not_keyword_filter(self):
        text='首页 | 登录 | 帮助\n这句话解释点击订阅按钮。\n    x = 1\n'
        clean,steps=p.clean(text.encode(),self.config)
        self.assertIn('解释点击订阅',clean)
        self.assertIn('    x = 1',clean)
        self.assertEqual(sum(s['operation']=='drop_exact_line' for s in steps),1)

    def test_06_jaccard_hand_and_empty(self):
        self.assertEqual(p.shingles('甲 乙丙丁',2),{'甲乙','乙丙','丙丁'})
        self.assertEqual(p.similarity({'甲乙','乙丙'},{'乙丙','丙丁'}),(1,3,1/3))
        self.assertEqual(p.similarity(set(),set()),(0,0,0.0))
        self.assertEqual(p.shingles('甲',3),set())
        with self.assertRaises(ValueError):p.shingles('甲',0)

    def test_07_transitive_components(self):
        c=p.Components(['a','b','c','d'])
        c.join('c','b');c.join('a','b')
        self.assertEqual(c.groups(),[['a','b','c'],['d']])
        # A-B and B-C edges suffice; no A-C similarity assertion is implied.

    def test_08_exact_and_near_evidence(self):
        edges=self.result['edges']
        self.assertEqual({(x['left'],x['right']) for x in edges if x['kind']=='exact'},{('r01','r02'),('r03','r04')})
        near=[x for x in edges if x['kind']=='near']
        self.assertEqual([(x['left'],x['right']) for x in near],[('r07','r08')])
        self.assertGreaterEqual(near[0]['intersection']*100,near[0]['union']*85)

    def test_09_synthetic_known_contamination(self):
        self.assertEqual(self.result['report']['known_reference_hit_ids'],['r15'])
        for hit in self.result['overlaps']:
            self.assertTrue(hit['matching_shingles'])
            self.assertTrue(all(len(x)==8 for x in hit['matching_shingles']))

    def test_10_source_groups_never_cross_splits(self):
        seen={}
        for row in self.result['kept']:
            for group in row['source_groups']:
                self.assertIn(seen.setdefault(group,row['split']),[row['split']])
        rows={x['id']:x for x in self.result['kept']}
        self.assertEqual(rows['r17']['split'],rows['r18']['split'])

    def test_11_deterministic_repeated_result(self):
        self.assertEqual(p.run(),self.result)

    def test_12_oracle_never_opened_by_production(self):
        original=p.read_json
        def guarded(path):
            if Path(path).name=='oracle.json':raise AssertionError('oracle accessed by production')
            return original(path)
        with patch.object(p,'read_json',side_effect=guarded):self.assertEqual(p.run(),self.result)

    def test_13_honest_oracle_errors(self):
        review=o.compare(self.result,p.read_json(p.DATA/'oracle.json'))
        self.assertEqual(review['lost_required_ids'],['r08','r10'])
        self.assertEqual(review['retained_reject_ids'],['r16','r21'])
        self.assertEqual(review['duplicate_pairs']['false_positive'],[('r07','r08')])
        self.assertEqual(len(review['duplicate_pairs']['false_negative']),3)
        self.assertEqual(review['contamination']['false_negative'],['r16'])

    def test_14_bad_config_boundary(self):
        for key,value in [('ngram',True),('near_denominator',0),('normalization','NFKC'),('split_salt','')]:
            bad=copy.deepcopy(self.config);bad[key]=value
            with self.assertRaises(ValueError):p.validate_config(bad)

    def test_15_path_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):p.bounded_path(Path(tmp),'../outside')
            with self.assertRaises(ValueError):p.bounded_path(Path(tmp),str(Path(tmp).resolve()))

    def test_16_tampered_raw_and_duplicate_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            data=Path(tmp)/'data';shutil.copytree(p.DATA,data)
            raw=data/'raw/r01.bin';raw.write_bytes(raw.read_bytes()+b'x')
            with self.assertRaisesRegex(ValueError,'SHA256 mismatch'):p.run(data)
            shutil.copyfile(p.DATA/'raw/r01.bin',raw)
            rows=p.read_jsonl(data/'records.jsonl');rows[1]['id']=rows[0]['id']
            (data/'records.jsonl').write_text('\n'.join(json.dumps(x,ensure_ascii=False) for x in rows)+'\n',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'duplicate id'):p.run(data)

    def test_17_input_record_order_does_not_choose_winner(self):
        with tempfile.TemporaryDirectory() as tmp:
            data=Path(tmp)/'data';shutil.copytree(p.DATA,data)
            rows=p.read_jsonl(data/'records.jsonl')
            (data/'records.jsonl').write_text('\n'.join(json.dumps(x,ensure_ascii=False) for x in reversed(rows))+'\n',encoding='utf-8')
            changed=p.run(data)
            for key in ['audit','kept','edges','comparisons','overlaps']:self.assertEqual(changed[key],self.result[key])
            self.assertNotEqual(changed['report']['identity']['records_sha256'],self.result['report']['identity']['records_sha256'])

    def test_18_conservation_and_no_forced_split_ratio(self):
        report=self.result['report']
        self.assertEqual(sum(report['counts'].values()),22)
        self.assertEqual(sum(report['split_counts'].values()),13)
        self.assertEqual(report['split_counts'],{'train':7,'validation':6,'test':0})

    def test_19_no_output_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp)/'new';p.save(output,self.result)
            original=(output/'report.json').read_bytes()
            with self.assertRaises(FileExistsError):p.save(output,self.result)
            self.assertEqual((output/'report.json').read_bytes(),original)


if __name__=='__main__':unittest.main(verbosity=2)
