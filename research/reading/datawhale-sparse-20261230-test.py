"""Synthetic file states only. No edits to Git or the historical evidence."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import Mock

audit = import_module('datawhale-sparse-20261230')
BODY = b'{"probe":1}\n'
OID = audit.scope.B.blob(BODY)


class InputChecks(TestCase):
    def test_skip(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)/'not-on-disk.json'
            self.assertEqual(audit.tracked(p,BODY,'S',OID), (BODY,True))
            self.assertFalse(p.exists())
            for flag,oid in [('H',OID), ('S','0'*40), ('?',OID)]:
                with self.assertRaises(ValueError):
                    audit.tracked(p,BODY,flag,oid)

    def test_changed_and_staged(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)/'present.json'
            p.write_bytes(BODY)
            self.assertEqual(audit.tracked(p,BODY,'H',OID), (BODY,False))
            with self.assertRaises(ValueError):
                audit.tracked(p,BODY,'H','0'*40)
            p.write_bytes(BODY.replace(b'1',b'2'))
            for flag in ('H','S'):
                with self.assertRaises(ValueError):
                    audit.tracked(p,BODY,flag,OID)

    def test_supplement_keeps_the_upstream_version_and_path(self):
        key='datawhalechina/diy-llm'
        path='coursework/assignment3-scaling/tokenizer.json'
        for repo,pin,file in [(key,'0'*40,path),('other/repo',audit.DIY,path),(key,audit.DIY,'tokenizer.json')]:
            self.assertIsNone(audit.companion(repo,pin,file))

    def test_link(self):
        p = Mock(spec=Path)
        p.is_symlink.return_value = True
        p.name = 'link.json'
        with self.assertRaises(ValueError):
            audit.tracked(p,BODY,'S',OID)
        p.read_bytes.assert_not_called()


class FollowupChecks(TestCase):
    follow = import_module('datawhale-followups-20261230')
    entry = dict(repository='owner/source',commit='c'*40,path='book/a.md',
                 sha256=audit.scope.B.sha(BODY),blob_sha=OID,bytes=len(BODY))
    key = ('owner/source','book/a.md')

    def test_composite_identity(self):
        args=({self.key:self.entry},{self.key[0]:self.entry['commit']})
        self.assertEqual(self.follow.verify_record(self.entry,*args),self.key)
        for field in self.entry:
            with self.subTest(field),self.assertRaises(ValueError):
                self.follow.verify_record(dict(self.entry,**{field:0}),*args)

    def test_moved_or_regraded_record(self):
        note=dict(self.entry,status='partial')
        item=dict(self.entry,location='line 1')
        for change in ({},{'status':'full_text_read'},{'path':'other'}):
            raw=audit.json.dumps({**note,**change}).encode()
            item['followup_sha256']=audit.scope.B.sha(raw)
            if change:
                with self.assertRaises(ValueError):
                    self.follow.verify_media(item,raw)
            else:
                self.assertIsNone(self.follow.verify_media(item,raw))
                with self.assertRaises(ValueError):
                    self.follow.verify_media(dict(item,location='line 0'),raw)
                with self.assertRaises(ValueError):
                    self.follow.verify_media(item,raw+b' ')

    def test_sources_require_identical_copies(self):
        with TemporaryDirectory() as tmp:
            roots=[Path(tmp).resolve()/s for s in ('a','b')]
            records={self.key:{'source':self.entry}}
            def check():
                return self.follow.verify_sources(records,roots,audit.scope.B.blob)
            with self.assertRaises(FileNotFoundError):
                check()
            for root in roots:
                dest=root.joinpath(*self.key)
                dest.parent.mkdir(parents=True)
                dest.write_bytes(BODY)
            self.assertEqual(check(),dict(paths=1,copies=2,bytes=len(BODY)))
            dest.write_bytes(BODY.replace(b'1',b'2'))
            with self.assertRaises(ValueError):
                check()


if __name__ == '__main__':
    main()
