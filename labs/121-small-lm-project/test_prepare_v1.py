from pathlib import Path
import copy,json,shutil,struct,tempfile,unittest
from prepare_v1 import BOS,EOS,PAD,analyze,decode_document,encode_document,evaluation_chunks,normalize,prepare,read_records,sha
HERE=Path(__file__).resolve().parent;INDEX=HERE/'data/author-v1/records.jsonl'

class PreparationTests(unittest.TestCase):
    def test_declared_groups_and_exact_copies_have_expected_roles(self):
        rows=read_records(INDEX);variants,canonical,audit=analyze(rows)
        self.assertEqual(len(rows),30)
        self.assertEqual({k:len(v) for k,v in variants.items()},{'retain':22,'dedup':16})
        self.assertEqual({k:len(v) for k,v in canonical.items()},{'train':16,'validation':4,'test':4})
        self.assertEqual(sorted(sorted(g['ids']) for g in audit['exact_groups']),[
            ['tea1','tea1-copy1','tea1-copy2','tea1-copy3'],['tea2','tea2-copy1','tea2-copy2','tea2-copy3']])
        self.assertFalse(audit['near_duplicate_detection']);self.assertFalse(audit['semantic_independence_proved'])
        self.assertEqual(audit['cross_split_quarantined_ids'],[])
    def test_normalization_merges_declared_variants_but_preserves_raw_identity(self):
        rows={r['id']:r for r in read_records(INDEX)}
        self.assertNotEqual(rows['tea1']['raw_sha256'],rows['tea1-copy2']['raw_sha256'])
        self.assertNotEqual(rows['tea1']['raw_sha256'],rows['tea1-copy3']['raw_sha256'])
        self.assertEqual(rows['tea1']['normalized_sha256'],rows['tea1-copy2']['normalized_sha256'])
        self.assertEqual(normalize('\r\n  Cafe\u0301\r\nx\r\n'),'  Café\nx')
        self.assertNotEqual(normalize(' a '),normalize('a'))
    def test_fixed_bytes_cover_unicode_and_literal_marker_text(self):
        for text in ['中文🙂','é','Cafe\u0301','\x00\x01','<|endoftext|>']:
            ids=encode_document(text);self.assertEqual(ids,[BOS,*text.encode('utf-8'),EOS])
            self.assertEqual(decode_document(ids),text)
            self.assertEqual(sum(v==EOS for v in ids),1)
        with self.assertRaises(ValueError):decode_document([BOS,PAD,EOS])
        with self.assertRaises(UnicodeDecodeError):decode_document([BOS,255,EOS])
    def test_evaluation_labels_cover_every_byte_and_eos_once(self):
        text='甲🙂ABCé'
        for context in [1,2,7,32]:
            chunks=evaluation_chunks(text,context)
            self.assertEqual([v for c in chunks for v in c['y']],[*text.encode('utf-8'),EOS])
            self.assertEqual(sum(c['byte_targets'] for c in chunks),len(text.encode('utf-8')))
            self.assertEqual(sum(c['eos_targets'] for c in chunks),1)
            self.assertTrue(all(len(c['x'])==len(c['y'])<=context for c in chunks))
        for context in [0,-1,True,1.5]:
            with self.assertRaises(ValueError):evaluation_chunks(text,context)
    def test_cross_split_exact_group_is_fully_quarantined(self):
        rows=read_records(INDEX);extra=copy.deepcopy(next(r for r in rows if r['id']=='tea1'))
        extra.update(id='shadow',source_group='separate-shadow',split='validation')
        variants,canonical,audit=analyze(rows+[extra])
        self.assertEqual(audit['cross_split_quarantined_ids'],['shadow','tea1','tea1-copy1','tea1-copy2','tea1-copy3'])
        self.assertEqual(len(variants['retain']),18);self.assertEqual(len(variants['dedup']),15)
        self.assertEqual(len(canonical['validation']),4)
    def test_heldout_exact_copies_do_not_inflate_evaluation_denominator(self):
        rows=read_records(INDEX);extra=copy.deepcopy(next(r for r in rows if r['id']=='map1'))
        extra['id']='map1-copy';_,canonical,_=analyze(rows+[extra])
        self.assertEqual(len(canonical['validation']),4)
        self.assertNotIn('map1-copy',[r['id'] for r in canonical['validation']])
    def test_reordered_metadata_preserves_logical_outputs_not_raw_index_hash(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);shutil.copytree(INDEX.parent,root/'source')
            index=root/'source/records.jsonl';lines=index.read_bytes().splitlines()
            a=prepare(index,root/'a');index.write_bytes(b'\n'.join(reversed(lines))+b'\n');b=prepare(index,root/'b')
            self.assertNotEqual(a['raw_index_sha256'],b['raw_index_sha256'])
            for role in ['train-retain','train-dedup','validation','test']:
                for suffix in ['.jsonl','.u16','-offsets.json']:self.assertEqual((root/'a'/(role+suffix)).read_bytes(),(root/'b'/(role+suffix)).read_bytes())
    def test_independent_stream_decode_and_output_identity(self):
        with tempfile.TemporaryDirectory() as t:
            out=Path(t)/'out';report=prepare(INDEX,out)
            for role,stats in report['statistics'].items():
                docs=[json.loads(x) for x in (out/(role+'.jsonl')).read_text(encoding='utf-8').splitlines()]
                actual=[x[0] for x in struct.iter_unpack('<H',(out/(role+'.u16')).read_bytes())]
                expected=[v for d in docs for v in [256,*d['text'].encode('utf-8'),257]]
                self.assertEqual(actual,expected);self.assertEqual(stats['stream_tokens'],len(expected))
                self.assertEqual(stats['normalized_bytes'],sum(len(d['text'].encode('utf-8')) for d in docs))
            m=json.loads((out/'manifest.json').read_bytes())
            for f in m['files']:
                b=(out/f['path']).read_bytes();self.assertEqual(len(b),f['bytes']);self.assertEqual(sha(b),f['sha256'])
    def test_bad_source_conditions_fail_before_output_creation(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            variants=['raw-change','duplicate-id','group-crossing','escape','invalid-utf8','blank-line','nan-extra','overflow-extra','duplicate-key']
            for name in variants:
                source=root/name;shutil.copytree(INDEX.parent,source);index=source/'records.jsonl'
                rows=[json.loads(x) for x in index.read_bytes().splitlines()]
                if name=='raw-change':(source/rows[0]['path']).write_bytes(b'changed')
                if name=='duplicate-id':rows[1]['id']=rows[0]['id']
                if name=='group-crossing':rows[0]['source_group']='map'
                if name=='escape':rows[0]['path']='../outside'
                if name=='invalid-utf8':
                    (source/rows[0]['path']).write_bytes(b'\xff');rows[0]['raw_sha256']=sha(b'\xff')
                content=''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows)+('\n' if name=='blank-line' else '')
                if name=='nan-extra':content=content.replace('{"id":','{"extra":NaN,"id":',1)
                if name=='overflow-extra':content=content.replace('{"id":','{"extra":1e999,"id":',1)
                if name=='duplicate-key':content=content.replace('{"id":','{"id":"duplicate","id":',1)
                index.write_text(content,encoding='utf-8')
                out=root/(name+'-output')
                with self.subTest(name=name),self.assertRaises(ValueError):prepare(index,out)
                self.assertFalse(out.exists())
    def test_empty_split_and_existing_output_are_refused(self):
        with self.assertRaisesRegex(ValueError,'each split'):
            analyze([r for r in read_records(INDEX) if r['split']!='test'])
        with tempfile.TemporaryDirectory() as t:
            out=Path(t)/'out';prepare(INDEX,out);before={p.name:p.read_bytes() for p in out.iterdir()}
            with self.assertRaisesRegex(ValueError,'already exists'):prepare(INDEX,out)
            self.assertEqual(before,{p.name:p.read_bytes() for p in out.iterdir()})

if __name__=='__main__':unittest.main(verbosity=2)
