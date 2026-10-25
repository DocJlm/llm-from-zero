from pathlib import Path

D = Path(__file__).resolve().parent
source = (D / 'check-package.py').read_text(encoding='utf8')
source = source.replace('scorer-package-v1', 'scorer-package-v2')
source = source.replace("D/'outside-scorer.log'", "D/'outside-scorer-v2.log'")
source = source.replace("D/'package-checks.json'", "D/'package-checks-v2.json'")
source = source.replace(
    "assert read_jsonl(outside/'results/details.jsonl')==expected_rows",
    """actual_rows=read_jsonl(outside/'results/details.jsonl')
# JSON arrays restore as lists; protocol_contract error paths use tuples in memory.
# Compare the serialized contract, preserving every key, value and row order.
expected_json_rows=json.loads(json.dumps(expected_rows,ensure_ascii=False))
assert actual_rows==expected_json_rows
differences=[i for i,(a,b) in enumerate(zip(actual_rows,expected_rows)) if a!=b]
assert differences==[6]
assert actual_rows[6]['errors']==json.loads(json.dumps(expected_rows[6]['errors']))
with (D/'package-v1-diagnosis.json').open('x',encoding='utf8',newline='\\n') as f:
    json.dump({'cause':'JSON array decodes to list, in-memory error path is tuple',
      'differing_row_indices':differences,'before_repr':repr(expected_rows[6]['errors']),
      'serialized_repr':repr(actual_rows[6]['errors']),
      'summary_unchanged':True,'correction':'compare complete JSON-normalized rows; do not weaken scorer'},f,ensure_ascii=False,indent=2)
    f.write('\\n')"""
)
with (D / 'check-package-v2.py').open('x', encoding='utf8', newline='\n') as f:
    f.write(source)
