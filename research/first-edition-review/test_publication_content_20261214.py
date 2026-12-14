"""In-memory artificial inputs only. No credentials, network, model loader or file extraction."""
from collections import Counter, defaultdict
from importlib import import_module
from io import BytesIO, StringIO
from zipfile import ZipFile
import json
import tarfile
import unittest

review = import_module('publication-content-20261214')
HOMES = review.local_paths('X:/Profiles/Sample')
EXAMPLE = b'Q'*36


def zipped(path, raw):
    buf = BytesIO()
    with ZipFile(buf, 'w') as z:
        z.writestr(path, raw)
    return buf.getvalue()


def tarred(path, raw):
    buf = BytesIO()
    with tarfile.open(fileobj=buf, mode='w:gz') as t:
        entry = tarfile.TarInfo(path)
        entry.size = len(raw)
        t.addfile(entry, BytesIO(raw))
    return buf.getvalue()


def fixture():
    obj = review.Review.__new__(review.Review)
    obj.events = StringIO()
    obj.homes = HOMES
    obj.current = {'test': ['test.zip']}
    obj.names = {'test': ['test.zip']}
    obj.expected = {}
    obj.lengths = set()
    obj.depth = 0
    for key in ('types', 'sizes', 'archives', 'alerts', 'clips'):
        setattr(obj, key, defaultdict(Counter))
    obj.audio = defaultdict(set)
    return obj


class TestReview(unittest.TestCase):
    def test_shapes(self):
        cases = {
            'private_key_header': b'-----BEGIN '+b'PRIVATE KEY-----',
            'literal_assignment': b'"API_KEY": "'+EXAMPLE+b'"',
            'provider_shape': b'ghp_'+EXAMPLE,
            'bearer_literal': b'Bearer '+EXAMPLE,
            'url_userinfo': b'https://'+b'example:'+EXAMPLE+b'@example.invalid/',
        }
        self.assertEqual(set(cases), set(review.RULES))
        for name, sample in cases.items():
            with self.subTest(name=name):
                self.assertEqual(review.scan_text(b'one\ntwo\n'+sample+b'\n'+sample, HOMES),
                                 ('utf-8', [(name, 3)]))

    def test_path_spellings(self):
        for seq in ('/', '\\', '\\\\'):
            path = seq.join(['x:', 'PROFILES', 'sample', 'scratch'])
            self.assertEqual(review.scan_text(('示例\n'+path).encode('utf-16'), HOMES),
                             ('utf-16', [('local_profile', 2)]))

    def test_skips(self):
        self.assertEqual(review.scan_text(b'abc\0x', HOMES), ('binary', []))
        self.assertEqual(review.scan_text(b'\xfe', HOMES), ('undecodable', []))
        self.assertEqual(review.scan_text(b'key = 1', HOMES), ('utf-8', []))

    def test_member_visibility_and_redaction(self):
        obj = fixture()
        inner = tarred('dir/.env', b'Bearer '+EXAMPLE)
        obj.visit('test', 'blob', zipped('more.tgz', inner))
        self.assertEqual(obj.depth, 2)
        self.assertEqual(obj.alerts['current_member'], {'name_environment':1, 'bearer_literal':1})
        self.assertNotIn(EXAMPLE.decode(), obj.events.getvalue())
        row = json.loads(obj.events.getvalue().splitlines()[1])
        self.assertEqual(row['member'], ['more.tgz','dir/.env'])
        self.assertEqual(row['line'], 1)

    def test_magic_and_history(self):
        obj = fixture()
        obj.visit('old', 'blob', zipped('data.pt', zipped('item.txt', b'X:/Profiles/Sample')))
        self.assertEqual(obj.alerts['past_only_member'], {'local_profile':1})
        self.assertEqual(obj.types['past_only_member'], {'zip':1, 'utf-8':1})

    def test_by_content(self):
        obj = fixture()
        clip = b'abc'
        obj.lengths = {len(clip)}
        obj.want = {(len(clip), review.sha256(clip).hexdigest()): 'demo'}
        obj.visit('old', 'blob', zipped('untitled', b'abd'))
        obj.visit('test', 'blob', zipped('untitled', clip))
        self.assertEqual(dict(obj.clips), {'current_member': {'demo':1}})

    def test_bad_crc(self):
        buf = zipped('data', b'abcxyz').replace(b'abcxyz', b'abcdef')
        obj = fixture()
        obj.visit('test', 'blob', buf)
        self.assertEqual(obj.alerts['current'], {'unreadable_BadZipFile':1})

    def test_limits(self):
        buf = b'text'
        for _ in range(8):
            buf = zipped('more.zip', buf)
        with self.assertRaises(AssertionError):
            fixture().visit('test', 'blob', buf)


class TestProfileCopy(unittest.TestCase):
    def setUp(self):
        self.preview = import_module('profile-rehearsal-20261214')
        self.mask = self.preview.masks(review.Path('X:/Profiles/Sample'))

    def test_reference_chain(self):
        original = b'{"path":"X:/Profiles/Sample/cache","value":123}'
        direct = self.preview.hexd(original)
        second = b'{"source":"'+direct+b'"}'
        third = b'{"member":"'+self.preview.hexd(second)+b'","count":1}'
        items = {'a.json':original, 'b.json':second, 'c.json':third, 'd.txt':b'untouched'}
        result, mapping, counts = self.preview.rewrite(items, {'a.json':direct.decode()}, self.mask)
        self.assertEqual(len(mapping), 3)
        self.assertEqual(counts['digest_updates'], 2)
        self.assertEqual(result['a.json'], b'{"path":"X:/Profiles/______/cache","value":123}')
        self.assertEqual(result['d.txt'], items['d.txt'])
        for a,b in [('a.json','b.json'), ('b.json','c.json')]:
            self.assertIn(self.preview.hexd(result[a]), result[b])
            self.assertNotIn(self.preview.hexd(items[a]), result[b])

    def test_wrong_digest(self):
        with self.assertRaises(AssertionError):
            self.preview.rewrite({'a':b'X:/Profiles/Sample'}, {'a':'0'*64}, self.mask)

    def test_unsupported_reference(self):
        data = b'X:/Profiles/Sample/bin'
        old = self.preview.hexd(data)
        with self.assertRaises(AssertionError):
            self.preview.rewrite({'a':data,'b.py':old}, {'a':old.decode()}, self.mask)

    def test_forbid_unrelated_change(self):
        with self.assertRaises(AssertionError):
            self.preview.compare(b'{"beta":1}', b'{"beta":2}', self.mask, {})


if __name__ == '__main__':
    unittest.main()
