from pathlib import Path
import copy,json,shutil,tempfile,unittest
from record_packet_v1 import build_packet,digest,encoded,inspect_spec,loads,resource_summary,safe_path,verify_packet
HERE=Path(__file__).resolve().parent

class RecordTests(unittest.TestCase):
    def resources(self):return loads((HERE/'author-resources-v1.json').read_bytes())
    def spec(self):return loads((HERE/'record-spec-v1.json').read_bytes())
    def packet(self,root):return build_packet(HERE/'record-spec-v1.json',HERE/'author-resources-v1.json',root/'packet')
    def test_authored_accounting_separates_metrics_and_device_classes(self):
        r=resource_summary(self.resources())
        self.assertEqual(r['per_device_class'],{
            'CPU-slot':{'known_device_seconds':80,'complete_for_observed_segments':True},
            'GPU-A':{'known_device_seconds':480,'complete_for_observed_segments':False},
            'GPU-B':{'known_device_seconds':60,'complete_for_observed_segments':True}})
        self.assertEqual(r['observed_union'],{'intervals':[[-20,160],[180,240]],'seconds':240})
        self.assertEqual(r['observed_envelope_seconds'],260)
        self.assertEqual(r['sum_segment_observed_seconds'],350)
        self.assertEqual(r['uncovered_within_observed_envelope_seconds'],20)
        self.assertFalse(r['total_complete']);self.assertIsNone(r['money']);self.assertIsNone(r['energy'])
    def test_failed_and_unknown_costs_are_retained_not_zero_filled(self):
        r=resource_summary(self.resources())
        by_id={d['id']:d for d in r['segments']}
        self.assertEqual(by_id['b-allocation']['known_device_seconds'],60)
        self.assertEqual(by_id['c-allocation']['known_device_seconds'],60)
        self.assertTrue(by_id['c-allocation']['is_lower_bound'])
        self.assertEqual(r['unknown_end_segments'],['c-allocation'])
        self.assertEqual(r['planned_segments'],['planned-allocation'])
        self.assertEqual(by_id['c-next-allocation']['known_device_seconds'],120)
    def test_order_is_not_identity_and_plans_have_no_observed_envelope(self):
        data=self.resources();expected=resource_summary(data)
        data['segments'].reverse();r=resource_summary(data)
        for key in ['per_device_class','observed_union','observed_envelope_seconds','sum_segment_observed_seconds']:self.assertEqual(r[key],expected[key])
        data['segments']=[x for x in data['segments'] if x['status']=='planned']
        r=resource_summary(data);self.assertIsNone(r['observed_envelope_seconds']);self.assertEqual(r['per_device_class'],{})
    def test_later_known_end_completes_cost_without_erasing_resume_relation(self):
        data=self.resources();data['segments'][3].update(status='failed',end=170,last_observed=None)
        result=resource_summary(data)
        self.assertEqual(result['per_device_class']['GPU-A'],{'known_device_seconds':520,'complete_for_observed_segments':True})
        self.assertEqual(result['observed_union']['seconds'],250)
        self.assertEqual(result['uncovered_within_observed_envelope_seconds'],10)
        self.assertTrue(result['total_complete'])
        self.assertEqual(data['segments'][5]['resumes_attempt'],'C')
    def test_duplicate_wrong_clock_invalid_count_and_times_are_refused(self):
        variants=[]
        d=self.resources();d['segments'].append(copy.deepcopy(d['segments'][0]));variants.append(d)
        d=self.resources();d['clock']='unrelated_process_clocks';variants.append(d)
        for count in [True,0,-1,1.5]:
            d=self.resources();d['segments'][0]['devices']=count;variants.append(d)
        d=self.resources();d['segments'][1]['end']=-1;variants.append(d)
        d=self.resources();d['segments'][3]['last_observed']=None;variants.append(d)
        d=self.resources();d['segments'][-1]['start']=0;variants.append(d)
        d=self.resources();d['segments'][5]['resumes_attempt']='missing';variants.append(d)
        d=self.resources();d['segments'][5]['start']=140;variants.append(d)
        for d in variants:
            with self.subTest(data=d),self.assertRaises(ValueError):resource_summary(d)
    def test_lineage_is_bound_to_actual_archived_file_bytes(self):
        blobs,report=inspect_spec(self.spec(),HERE)
        self.assertEqual(len(blobs),3);self.assertFalse(report['archived_program_rerun'])
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);shutil.copytree(HERE/'archived-evidence',root/'archived-evidence')
            original=self.spec();result=next(x for x in original['artifacts'] if x['id']=='result')
            p=root/result['path'];data=loads(p.read_bytes());data['sources']['input_sha256']='0'*64
            p.write_bytes(encoded(data));result.update(bytes=p.stat().st_size,sha256=digest(p.read_bytes()))
            with self.assertRaisesRegex(ValueError,'lineage'):inspect_spec(original,root)
    def test_packet_roundtrip_independent_copy_and_existing_output_refusal(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);built=self.packet(root);packet=root/'packet';before={p.relative_to(packet).as_posix():p.read_bytes() for p in packet.rglob('*') if p.is_file()}
            self.assertFalse(built['external_anchor_supplied']);self.assertEqual(built['files_checked'],8)
            shutil.copytree(packet,root/'reader');v=verify_packet(root/'reader',built['manifest_sha256'])
            self.assertTrue(v['external_anchor_supplied'])
            with self.assertRaisesRegex(ValueError,'already exists'):self.packet(root)
            self.assertEqual(before,{p.relative_to(packet).as_posix():p.read_bytes() for p in packet.rglob('*') if p.is_file()})
    def test_tamper_missing_and_extra_files_fail_without_changing_original(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);self.packet(root);packet=root/'packet'
            for name in ['tamper','missing','extra']:
                p=root/name;shutil.copytree(packet,p)
                if name=='tamper':(p/'inspection.json').write_bytes(b'{}')
                if name=='missing':(p/'inspection.json').unlink()
                if name=='extra':(p/'unlisted.txt').write_text('extra')
                with self.subTest(name=name),self.assertRaises(ValueError):verify_packet(p)
            self.assertTrue(verify_packet(packet)['integrity_matches_manifest'])
    def test_rewritten_manifest_is_self_consistent_but_fails_separate_anchor(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);built=self.packet(root);p=root/'packet'
            target=p/'inspection.json';target.write_bytes(encoded({'changed':True}))
            manifest=loads((p/'manifest.json').read_bytes())
            row=next(x for x in manifest['files'] if x['path']=='inspection.json');row.update(bytes=target.stat().st_size,sha256=digest(target.read_bytes()))
            (p/'manifest.json').write_bytes(encoded(manifest))
            self.assertTrue(verify_packet(p)['integrity_matches_manifest'])
            with self.assertRaisesRegex(ValueError,'external manifest anchor'):verify_packet(p,built['manifest_sha256'])
    def test_relative_path_and_json_ambiguities_refused(self):
        with tempfile.TemporaryDirectory() as t:
            for name in ['../outside','/absolute','C:/x','a\\b','a/./b','a//b','']:
                with self.subTest(name=name),self.assertRaises(ValueError):safe_path(t,name)
        with self.assertRaises(ValueError):loads('{"x":1,"x":2}')
        with self.assertRaises(ValueError):loads('{"x":NaN}')
        with self.assertRaises(ValueError):loads('{"x":1e999}')

if __name__=='__main__':unittest.main(verbosity=2)
