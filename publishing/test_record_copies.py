"""The same checks apply to an author checkout and a reader clone. No experiment is run."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import json
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = spec_from_file_location('records', ROOT / 'scripts/verify-records.py')
v = module_from_spec(spec)
spec.loader.exec_module(v)


class RecordCopies(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (ROOT / v.TABLE).read_bytes()
        cls.index = v.table(cls.raw)
        cls.commit = v.git(ROOT, 'rev-parse', 'HEAD').decode().strip()
        cls.data = v.load(ROOT, cls.commit, cls.index)
        cls.result = v.verify(cls.index, cls.data)

    def test_scope(self):
        self.assertIn(self.result['version'], ('author', 'reader'))
        self.assertEqual(self.result['paths'], 4205)
        self.assertEqual(self.result['fields'], dict(current=12, historical=16))
        self.assertEqual(self.result['lab94']['sessions'], 250)

    def test_modified_table(self):
        with self.assertRaises(ValueError):
            v.table(self.raw + b'\n')

    def test_damage_at_fixed_length(self):
        for key in ['labs/107-video-time-evidence/results/qwen3vl-c2-retry-v1/report.json',
                    v.BASE + 'reference-v2/report.json',
                    next(k for k in self.data if k.endswith('.stdout.bin') and self.data[k])]:
            with self.subTest(key=key):
                raw = self.data[key]
                bad = bytes([raw[0] ^ 1]) + raw[1:]
                with self.assertRaises(ValueError):
                    v.verify(self.index, {**self.data, key: bad})

    def test_unlisted_file(self):
        with self.assertRaises(ValueError):
            v.verify(self.index, {**self.data, v.BASE + 'reference-v2/extra.bin': b''})

    def test_do_not_rewrite_historical_references(self):
        # Exercise field semantics separately from the outer report checksum.
        edge = next(row for row in self.index['links'] if row['fields'] == ['results_sha256'])
        key = edge['report']
        report = json.loads(self.data[key])
        report['results_sha256'] = self.index['files'][edge['path']]['reader']
        with self.assertRaises(ValueError):
            v.links(self.index, {**self.data, key: json.dumps(report).encode()}, self.result['version'])

    def test_conflicting_session_record(self):
        name = next(k for k in self.data if k.endswith('.parent.json'))
        folder = name.split('/workers/')[0]
        parent = folder + '/parent.json'
        record = json.loads(self.data[parent])
        record['workers'][0]['stdout_sha256'] = '0' * 64
        run = folder.split('/scenarios/')[0] + '/'
        artifacts = {run + x['path']: x for x in json.loads(self.data[run + 'report.json'])['artifacts']}
        with self.assertRaises(ValueError):
            v.sessions(run, artifacts, {**self.data, parent: json.dumps(record).encode()})
