"""Local synthetic controls for the candidate. Never execute original research programs."""
from importlib import import_module
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile
import json
import os
import unittest

from source_tool_paths import portable_python,portable_node

trial = import_module('source-profile-trial-20261214')
objects = import_module('tree-objects-20261214')
HOME = 'C:/Users/Example'
LOC = HOME+'/.cache/codex-runtimes/fixed/pdftoppm.exe'
CLI = HOME+'/AppData/Local/npm-cache/_npx/case/node_modules/@playwright/cli/playwright-cli.js'


class TestVariants(unittest.TestCase):
    def test_environment_override(self):
        source = ('"""旧工具地址"""\nfrom __future__ import annotations\n'
                  '工具 = '+repr(LOC)+'\n').encode()
        updated, roles, _ = portable_python(source,HOME)
        self.assertEqual(roles,['LLM_BOOK_PDFTOPPM'])
        env = {}
        with patch.dict(os.environ,{'LLM_BOOK_PDFTOPPM':'X:/some folder/tool'}):
            exec(updated,env)
        self.assertEqual(env['工具'],'X:/some folder/tool')

    def test_home_substitution_with_windows_newlines(self):
        code = ('# example\r\nvalue=r"'+LOC.replace('/','\\')+'"\r\n').encode()
        new,_,_ = portable_python(code,HOME)
        self.assertEqual(new.count(b'\r\n'),3)
        env = {}
        with patch.dict(os.environ,{'LLM_BOOK_PDFTOPPM':''}),patch('os.path.expanduser',return_value='Y:\\Home'):
            exec(new,env)
        self.assertEqual(env['value'],LOC.replace(HOME,'Y:/Home').replace('/','\\'))

    def test_generated_source(self):
        fragment = 'args = ["node",'+repr(CLI)+']'
        result,_,count = portable_python(('generated='+repr(fragment)).encode(),HOME)
        self.assertEqual(count,1)
        outer = {}
        exec(result,outer)
        self.assertNotIn(HOME,outer['generated'])
        inner = {}
        with patch.dict(os.environ,{'LLM_BOOK_PLAYWRIGHT_CLI':'C:/bin/test.js'}):
            exec(outer['generated'],inner)
        self.assertEqual(inner['args'],['node','C:/bin/test.js'])

    def test_node_literal(self):
        script = ("import fs from 'node:fs'\nfs.existsSync("+repr(CLI)+")").encode()
        result,_,_ = portable_node(script,HOME)
        self.assertNotIn(HOME.encode(),result)
        self.assertIn(b'process.env.LLM_BOOK_PLAYWRIGHT_CLI',result)

    def test_unknown_prefix_stops(self):
        with self.assertRaises(ValueError):
            portable_python(('path='+repr(HOME+'/other/pdftoppm.exe')).encode(),HOME)

    def test_archive_and_references(self):
        raw = (HOME+'/input').encode()
        ref = trial.prior.hexd(raw)
        buf=BytesIO()
        with ZipFile(buf,'w') as z:
            z.writestr('message.log',raw)
            z.writestr('summary.json',b'{"sha256":"'+ref+b'"}')
            z.writestr('keep.bin',b'a\0b')
        mask = trial.prior.masks(Path(HOME))
        new,counts = trial.archive(buf.getvalue(),[('message.log',)],mask)
        self.assertEqual(counts['digest_updates'],1)
        with ZipFile(BytesIO(new)) as z:
            self.assertNotIn(HOME.encode(),z.read('message.log'))
            self.assertEqual(z.read('keep.bin'),b'a\0b')
            self.assertEqual(json.loads(z.read('summary.json'))['sha256'],trial.prior.hexd(z.read('message.log')).decode())

    def test_index_separators(self):
        path = 'a b/中文\tc'.encode()
        value = objects.encode({path:('100644','c'*40)})
        self.assertEqual(value,b'100644 '+b'c'*40+b'\t'+path+b'\0')

    def test_scratch_paths_and_stored_bytes(self):
        with TemporaryDirectory() as td:
            root = Path(td).resolve()
            store = objects.Sandbox(root)
            raw = b'not a commit\n'
            f = root/'example file'
            f.write_bytes(raw)
            result = store.git('hash-object','--no-filters','-w','--stdin-paths',raw=(f.as_posix()+'\n').encode())
            key = trial.oid(raw)
            self.assertEqual(result.decode().strip(),key)
            self.assertTrue((root/'objects'/key[:2]/key[2:]).is_file())
            store.git('read-tree','--empty')
            store.git('update-index','-z','--index-info',raw=objects.encode({b'test':('100644',key)}))
            tree = store.git('write-tree').decode().strip()
            self.assertEqual(store.read_tree(tree),{b'test':('100644',key)})
            self.assertEqual(store.git('cat-file','blob',key),raw)


if __name__ == '__main__':
    unittest.main()
