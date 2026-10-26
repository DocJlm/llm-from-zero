"""File identity and strict JSON parsing; no shared mechanism calculations."""
from pathlib import Path
import hashlib,json,math
ROOT=Path(__file__).resolve().parent
SOURCE_FILES=['common.py','run.py','verify_saved.py','checks_mechanisms.py','checks_disclosures.py',
              'tables-extracted-v3.json','numeric-anchors.json','expected-mechanisms.json','expected-disclosures.json',
              'README.md','DESIGN.md','SOURCES.md','LICENSE.md']
OUTPUT_FILES=['mechanisms.json','disclosures.json','mechanisms.log','disclosures.log','summary.json']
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
    data=json.loads(path.read_text('utf-8'),object_pairs_hook=pairs,parse_constant=invalid)
    def finite(value):
        if isinstance(value,float) and not math.isfinite(value):raise ValueError('nonfinite parsed JSON number')
        if isinstance(value,dict):
            for child in value.values():finite(child)
        if isinstance(value,list):
            for child in value:finite(child)
    finite(data)
    return data
def write_new(path,data):
    with path.open('x',encoding='utf-8',newline='\n') as f:
        json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
