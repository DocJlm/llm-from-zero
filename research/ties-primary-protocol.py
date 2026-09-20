"""Recheck tiny scalar report identity and output behavior, without model training."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/'research/ties-primary-arithmetic.py'
SAVED=ROOT/'research/reading/ties-primary-arithmetic.json'

def main():
    original=SAVED.read_bytes()
    expected=json.loads(original)
    with tempfile.TemporaryDirectory(prefix='ties-primary-') as directory:
        result=subprocess.run([sys.executable,'-B','-X','utf8',str(SCRIPT)],cwd=directory,
                              capture_output=True,text=True,encoding='utf-8',check=True)
        assert not result.stderr, result.stderr
        assert json.loads(result.stdout)==expected
        assert not list(Path(directory).iterdir())
        rejected=subprocess.run([sys.executable,'-B','-X','utf8',str(SCRIPT),'--output',str(SAVED)],
                                cwd=directory,capture_output=True,text=True,encoding='utf-8')
        assert rejected.returncode != 0 and 'refuse to overwrite' in rejected.stderr
        assert SAVED.read_bytes()==original
    report={'foreign_cwd_full_json_equal':True,'default_writes_no_files_to_cwd':True,
            'refuses_existing_output_without_change':True,'arithmetic_checks':expected['count'],
            'saved_report_sha256':hashlib.sha256(original).hexdigest(),
            'script_sha256':hashlib.sha256(SCRIPT.read_bytes()).hexdigest()}
    with (ROOT/'research/reading/ties-primary-protocol.json').open('x',encoding='utf-8') as f:
        json.dump(report,f,indent=2);f.write('\n')
    print(json.dumps(report))

if __name__=='__main__': main()
