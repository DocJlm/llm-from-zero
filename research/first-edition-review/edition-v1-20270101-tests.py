"""Small round trips and wrong-input controls for the local release reconstruction."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from io import BytesIO
import json
import unittest
from part17_reader_zip import HERE,ROOT,digest,read

cache=import_module('edition-v1-20270101-package')
old=read(cache.history.last.source.segments.RECEIPT)['build']['transport']
sha=cache.fingerprint
git=cache.git


class Cases(unittest.TestCase):
    def setUp(self):
        self.archive=cache.prepare.payload
        self.data={'a.html':'天地'.encode(),'z.json':b'{}'}
        self.objects={}
        for name in ['labs/archive-checksums.txt','notices/BOOK-LICENSE.txt']:
            spec=cache.history.PIN+':docs/public/'+name
            self.data[name]=git(ROOT,'show',spec)
            self.objects[name]=git(ROOT,'rev-parse',spec).decode().strip()
        self.files={k:(len(b),sha(b)) for k,b in self.data.items()}
        self.raw=self.data['a.html']+self.data['z.json']
        self.n={'fromGit':2,'generated':2}

    def test_replay_matches_conventional_pack(self):
        with TemporaryDirectory(dir=ROOT/'tmp') as t:
            home=Path(t)
            for k,b in self.data.items():
                path=home/k
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(b)
            plain=self.archive.pack(home,self.files,home/'one.tar.gz')
            tree=cache.PackedTree(self.files,self.objects,BytesIO(self.raw))
            rebuilt=self.archive.pack(tree,self.files,home/'two.tar.gz')
            tree.finish(self.n)
            self.assertEqual(plain,rebuilt)
            self.assertEqual(digest(home/'one.tar.gz'),digest(home/'two.tar.gz'))
            self.archive.replay(home/'two.tar.gz',self.files,rebuilt)
        self.assertFalse(home.exists())

    def test_bad_order(self):
        tree=cache.PackedTree(self.files,self.objects,BytesIO(self.raw))
        with self.assertRaises(AssertionError):
            tree/'z.json'

    def test_bad_stream(self):
        for changed in [self.raw[1:],self.raw[:-1],self.raw+b'x']:
            tree=cache.PackedTree(self.files,self.objects,BytesIO(changed))
            with self.assertRaises(AssertionError):
                for k in sorted(self.files):
                    with (tree/k).open('rb') as f:f.read()
                tree.finish(self.n)

    def test_misplaced_git_content(self):
        x,y=sorted(self.objects)
        wrong={x:self.objects[y],y:self.objects[x]}
        with self.assertRaises(AssertionError):
            list(cache.batches(self.files,wrong))

    def test_refuse_preview(self):
        with self.assertRaises(AssertionError):cache.review(old)
        self.assertEqual([len(r) for r in cache.sources(old['prepared'])],[4029,29])


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    unittest.main()
