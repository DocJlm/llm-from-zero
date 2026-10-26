from pathlib import Path
import hashlib,json,tempfile,unittest
from run import mask_case,cache_case,write_results
from verify_saved import verify

class Mechanisms(unittest.TestCase):
    def test_exact_examples(self):
        self.assertEqual(mask_case(4,'1/4','raw')['empty'],'81/256')
        self.assertEqual(mask_case(4,'uniform','clipped')['empty'],'81/640')
        self.assertEqual(mask_case(4,'uniform','nonempty')['expected'],'1441/640')
        self.assertEqual(cache_case(5,8)['total_calls'],12)
    def test_bad_inputs(self):
        for b,p,s in [(0,'1/4','raw'),(True,'1/4','raw'),(16,'1/4','raw'),(4,'0','raw'),(4,'2','raw'),(4,'1/4','unknown')]:
            with self.subTest(b=b,p=p,s=s),self.assertRaises(ValueError):mask_case(b,p,s)
        for args in [(-1,8),(65,8),(1,0),(1,3),(1.5,8),(1,True),(1,8,7),(1,8,8,0)]:
            with self.subTest(args=args),self.assertRaises(ValueError):cache_case(*args)
    def test_saved_and_refuse_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'run';write_results(out);self.assertEqual(verify(out)['cache_cases'],27)
            before=(out/'manifest.json').read_bytes()
            with self.assertRaises(FileExistsError):write_results(out)
            self.assertEqual(before,(out/'manifest.json').read_bytes())
    def test_rehashed_semantic_tampering(self):
        edits=[('mask-cases.json',lambda x:x[0].__setitem__('empty','0')),('mask-cases.json',lambda x:x[2]['position_inclusion'].__setitem__(0,'1')),('mask-cases.json',lambda x:x[0]['states'].__setitem__('00','1')),('cache-cases.json',lambda x:x[4].__setitem__('total_calls',999)),('cache-cases.json',lambda x:x[15]['events'][0].__setitem__('cache_after',999)),('cache-cases.json',lambda x:x[15]['events'][1]['tokens'].__setitem__(0,'changed prompt')),('cache-cases.json',lambda x:x[1].__setitem__('measured_time',10)),('evidence.json',lambda x:x.__setitem__('H_X',1))]
        for name,edit in edits:
            with self.subTest(file=name),tempfile.TemporaryDirectory() as td:
                out=Path(td)/'run';write_results(out);p=out/name;x=json.loads(p.read_text());edit(x);p.write_text(json.dumps(x),encoding='utf-8')
                m=out/'manifest.json';x=json.loads(m.read_text());x['files'][name]=hashlib.sha256(p.read_bytes()).hexdigest();m.write_text(json.dumps(x),encoding='utf-8')
                with self.assertRaises(AssertionError):verify(out)

if __name__=='__main__':unittest.main(verbosity=2)
