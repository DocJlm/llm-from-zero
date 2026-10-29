"""Original Lab163 contract and deterministic serialization (stdlib only)."""
from pathlib import Path
import hashlib,json,sys

ROOT=Path(__file__).resolve().parent
CONTROL=['PAD','BOS','EOS','LANG','ZH','EN','START','ADD','SUB','DOUBLE','HALF','TARGET','END','TRACE','ANS','NOTE']
VOCAB=CONTROL+list('ABCD')+[f'N{i}' for i in range(64)]+[f'RESERVED_{i}' for i in range(84,128)]
IDS={v:i for i,v in enumerate(VOCAB)}
POLICIES=['correct_short','correct_note1','correct_note2','correct_long','correct_wrong_language',
          'correct_wrong_language_long','copy_target','copy_target_wrong_language','wrong_final',
          'missing_eos','repeat_card','repeat_card_long']
GROUPS={
 'mixed':['correct_short','correct_long','correct_wrong_language','correct_wrong_language_long','copy_target','wrong_final','missing_eos','repeat_card'],
 'all_correct':['correct_short','correct_long','correct_wrong_language','correct_wrong_language_long'],
 'all_wrong':['copy_target','copy_target_wrong_language','repeat_card_long'],
 'equal_reward':['correct_short','correct_note1','correct_note2']}
ARTIFACTS=['worlds.jsonl','prompts.jsonl','candidates.jsonl','groups.jsonl','metrics.json','mechanisms.json','split-manifest.json']
SOURCE_FILES=['README.md','DESIGN.md','SOURCES.md','LICENSE.md','config.json','common.py','corpus.py',
              'candidates.py','metrics.py','mechanisms.py','oracle.py','verify_saved.py','run.py','test_contracts.py']

def require_assertions():
    if not __debug__:raise SystemExit('optimized_python_not_supported')

def config():return json.loads((ROOT/'config.json').read_text('utf8'))
def encoded(obj):return (json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode('utf8')
def digest(obj):return hashlib.sha256(encoded(obj)).hexdigest()
def file_record(path):
    b=path.read_bytes();return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def write_json(path,obj):
    with path.open('xb') as f:f.write(encoded(obj))
def write_rows(path,rows):
    with path.open('xb') as f:
        for row in rows:f.write(encoded(row))
def number(n):
    if type(n) is not int or not 0<=n<=63:raise ValueError('number_out_of_range')
    return 20+n
def world_key(start,add,subtract,target):return {'start':start,'add':add,'subtract':subtract,'target':target}
def world_id(key):return hashlib.sha256((config()['selection_salt']+encoded(key).decode('utf8')).encode('utf8')).hexdigest()
def configuration_id(start,add,subtract):
    key={'start':start,'add':add,'subtract':subtract}
    return hashlib.sha256((config()['selection_salt']+'base|').encode()+encoded(key)).hexdigest()
def prompt_ids(world,locale):
    return [1,3,IDS[locale],6,number(world['start']),7,number(world['add']),8,number(world['subtract']),9,10,11,number(world['target']),12]
