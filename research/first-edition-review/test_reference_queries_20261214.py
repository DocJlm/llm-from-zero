"""Offline checks for research evidence. Only local fixtures and one frozen README are read."""
from hashlib import sha256
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import posixpath
import re
import runpy
import sys
import unittest
import urllib.parse
import urllib.request

from part17_reader_zip import ROOT

sys.path.insert(0, str(ROOT/'research'))
from reference_url_evidence import filtered_reference, url_fields

START = 'https://example.invalid/start?lang=zh'
BASE = 'https://example.invalid/fig.png'
QUERY = 'X-Amz-Signature=fixture&keep=1'
REDIRECT = BASE+'?'+QUERY


class Response:
    headers = {'Content-Type':'application/octet-stream'}
    status = 200
    url = REDIRECT

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def read(self, size):
        return b'fixture body'


def load_generator(family):
    path = ROOT/'research'/('hunyuan-'+family+'-primary-v1')/'acquire.py'
    spec = spec_from_file_location('acquire', path)
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestReferences(unittest.TestCase):
    def test_preserve(self):
        for u in [START, BASE, 'relative/a.png?raw=true#t', '../中 文.png', '?repo=a%2Fb&name=x+y']:
            self.assertEqual(url_fields(url=u), {'url':u})

    def test_partial_chart_removal(self):
        base = BASE+'?repos=x%2Fy&Sealed_Token=fixture&legend=a+b&sealed%5Ftoken=z#fig'
        rec = url_fields(target=base)
        self.assertEqual(rec['target'], BASE+'?repos=x%2Fy&legend=a+b#fig')
        self.assertTrue(rec['target_query_filtered'])
        self.assertEqual(filtered_reference(rec['target']), rec['target'])

    def test_signed_redirect(self):
        for value in ['poc_token','PoC%5FToKeN','x-AmZ-creDential','X-Goog-Signature']:
            raw = BASE+'?before=y&'+value+'=fixture&after=1'
            self.assertEqual(filtered_reference(raw), BASE)
        self.assertEqual(url_fields(final_url=REDIRECT)['final_url_query_sha256'], sha256(QUERY.encode()).hexdigest())

    def test_downloads(self):
        with patch.object(urllib.request, 'urlopen', return_value=Response()) as opened:
            for family in ('hy3','turbos'):
                with self.subTest(family=family), TemporaryDirectory() as tmp:
                    mod = load_generator(family)
                    mod.R, mod.C = Path(tmp), Path(tmp)/'ignored'
                    row = mod.fetch(('file',START))
                    self.assertEqual(row['url'], START)
                    self.assertEqual(row['final_url'], BASE)
                    self.assertEqual(row['sha256'], sha256(b'fixture body').hexdigest())
                    self.assertEqual(row['reading'], 'not_read')
                    self.assertNotIn(QUERY, json.dumps(row))
            self.assertEqual(opened.call_count, 2)

    def test_error_text(self):
        with patch.object(urllib.request, 'urlopen', side_effect=ValueError(REDIRECT)) as opened:
            for family in ('hy3','turbos'):
                with self.subTest(family=family), TemporaryDirectory() as tmp:
                    mod = load_generator(family)
                    mod.R, mod.C = Path(tmp), Path(tmp)/'ignored'
                    row = mod.fetch(('file', REDIRECT))
                    self.assertEqual(row['url'], BASE)
                    self.assertEqual(row['error'], 'ValueError')
                    self.assertNotIn(QUERY, json.dumps(row))
            self.assertEqual(opened.call_count, 2)

    def test_image_query_digest(self):
        with TemporaryDirectory() as tmp, patch.object(urllib.request, 'urlopen', return_value=Response()) as opened:
            mod = load_generator('hy3')
            mod.D = mod.R = Path(tmp)
            mod.C = mod.R/'cache'
            (mod.C/'official').mkdir(parents=True)
            for kind in ('hy3','hy3-preview'):
                path = mod.C/'official'/(kind+'-content.links.json')
                path.write_text(json.dumps([REDIRECT]*38))
            with patch.dict(sys.modules, {'acquire':mod}), patch('builtins.print'):
                runpy.run_path(str(Path(mod.__file__).with_name('acquire-images.py')))
            rows = json.loads((mod.R/'acquisition-images-v1.json').read_bytes())['sources']
            self.assertEqual(len(rows), 12)
            self.assertEqual(opened.call_count, 12)
            for row in rows:
                for key in ('url','final_url'):
                    self.assertEqual(row[key], BASE)
                    self.assertEqual(row[key+'_query_sha256'], sha256(QUERY.encode()).hexdigest())

    def test_frozen_chart_extraction(self):
        # Execute only the reference-collection loop. Do not regenerate unrelated reading ledgers.
        folder = ROOT/'research/reading'
        table = (folder/'systems-corpus-media-textual-references.jsonl').read_bytes()
        expected, = [r for r in map(json.loads, table.splitlines()) if r.get('target_query_filtered')]
        self.assertEqual(expected['repository'], 'datawhalechina/start-mllm')
        row = dict(repository=expected['repository'], path=expected['source_path'],
                   record_kind=expected['source_record_kind'])
        code = (folder/'systems-corpus-audit.py').read_text(encoding='utf-8')
        segment = code[code.index('asset_refs=[]'):code.index('supplement_roles=')]
        scope = dict(globals(), all_rows=[row], media_lookup={}, IMG={'.png'}, AV={'.mp4'})
        exec(compile(segment, 'media reference collection', 'exec'), scope)
        found = [r for r in scope['asset_refs'] if r.get('target_query_filtered')]
        self.assertTrue(found == [expected])


if __name__ == '__main__':
    unittest.main()
