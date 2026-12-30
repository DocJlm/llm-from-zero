"""Positive and negative controls for the Lab67 S5 inventory. Never load the pickles."""
from importlib.util import module_from_spec,spec_from_file_location
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile
import unittest

ROOT=Path(__file__).resolve().parents[2]
spec=spec_from_file_location('tensor_audit',ROOT/'scripts/index-tensor-files.py')
audit=module_from_spec(spec)
spec.loader.exec_module(audit)
ZIP='docs/public/labs/training-systems/training-systems.zip'
AUTHOR='a5dd4eedb4fa078cce985f92de470db09bfdecb7'


class S5(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw=audit.git('show',AUTHOR+':'+ZIP)
        cls.zip=ZipFile(BytesIO(raw))
        cls.files=sorted(audit.TRACE_FILES)
        cls.report=audit.TRACE_ROOT+'results/reference-v1/report.json'
        cls.script=audit.TRACE_ROOT+'recover_trace.py'
        cls.asserted={name:cls.zip.read(name) for name in cls.files+[cls.report,cls.script]}

    @classmethod
    def tearDownClass(cls):
        cls.zip.close()

    def inspect(self,files,name):
        def local(cmd,ref):
            self.assertEqual(cmd,'show')
            self.assertTrue(ref.startswith('test-tree:labs/67-training-profiling/'))
            return files['training-systems/'+ref.split(':',1)[1]]
        with patch.object(audit,'git',local):
            return audit.check_reader_trace(self.zip,'test-tree',name,self.zip.read(name))

    def test_both_identical(self):
        observed={name:self.inspect(self.asserted,name) for name in self.files}
        self.assertEqual(audit.check_trace_pair(observed),[])

    def test_actual_author_and_changed_storage(self):
        for name in self.files:
            raw=self.zip.read(name)
            status=audit.check_reader_trace(self.zip,AUTHOR,name,raw)
            self.assertEqual(status,'rebound')
            out=BytesIO()
            with ZipFile(out,'w') as dest,ZipFile(BytesIO(raw)) as src:
                key=next(k for k in src.namelist() if k.startswith('archive/data/') and src.getinfo(k).file_size)
                for k in src.namelist():
                    value=src.read(k)
                    if k==key:value=bytes([value[0]^1])+value[1:]
                    dest.writestr(k,value)
            with self.assertRaises(ValueError):
                audit.check_reader_trace(self.zip,AUTHOR,name,out.getvalue())

    def test_reject_wrong_checkpoint_report_or_driver(self):
        name=self.files[0]
        for key in [name,self.report,self.script]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.inspect({**self.asserted,key:self.asserted[key]+b' '},name)
        with self.assertRaises(ValueError):
            self.inspect({**self.asserted,name:self.asserted[self.files[1]]},name)

    def test_pair_shape_and_mixed_identity(self):
        a,b=self.files
        expected=sorted(k.split('/',1)[1] for k in self.files)
        self.assertEqual(audit.check_trace_pair({a:'rebound',b:'rebound'}),expected)
        for row in [{},{a:'identical'},{a:'identical',b:'rebound'},{a:'rebound',b:'different'},
                    {a:'identical',b:'identical','unknown':'identical'}]:
            with self.subTest(length=len(row)),self.assertRaises(ValueError):
                audit.check_trace_pair(row)


if __name__=='__main__':
    unittest.main()
