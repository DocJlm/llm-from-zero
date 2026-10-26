"""File identity and strict JSON parsing; no shared mechanism calculations."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent
SOURCE_FILES=['common.py','run.py','verify_saved.py','checks_primary.py','checks_support.py',
              'fixtures-primary.json','fixtures-support.json','expected-primary.json','expected-support.json',
              'README.md','DESIGN.md','SOURCES.md','LICENSE.md']
OUTPUT_FILES=['primary.json','support.json','primary.log','support.log','summary.json']
def identity(path):
    raw=path.read_bytes();return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def load(path):
    def pairs(items):
        result={}
        for key,value in items:
            if key in result:raise ValueError('duplicate JSON key: '+key)
            result[key]=value
        return result
    def invalid(value):raise ValueError('nonfinite JSON number: '+value)
    return json.loads(path.read_text('utf-8'),object_pairs_hook=pairs,parse_constant=invalid)
def write_new(path,data):
    with path.open('x',encoding='utf-8',newline='\n') as f:
        json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
