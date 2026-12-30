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


if __name__ == '__main__':
    main()
