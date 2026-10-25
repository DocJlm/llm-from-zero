from pathlib import Path

D=Path(__file__).resolve().parent
s=(D/'finish.py').read_text('utf8')
start=s.index('for rel in maintenance:assert')
end=s.index('p=R/maintenance[3];',start)
s=s[:start]+'''# First attempt already wrote these three correct append-only updates; verify, do not duplicate.
for rel in maintenance[:2]:
    original=(D/'before'/rel).read_bytes();idx=original.index(b'\\n')+1
    assert (R/rel).read_bytes()==original[:idx]+b'\\n'+block.encode('utf8')+original[idx:]
original=(D/'before'/maintenance[2]).read_bytes()
assert (R/maintenance[2]).read_bytes()==original+('\\n\\n## 2026-10-25：Lab156预约通知数据与独立评分\\n\\n'+block.replace('> ','')).encode('utf8')
assert (R/maintenance[3]).read_bytes()==(D/'before'/maintenance[3]).read_bytes()
'''+s[end:]
start=s.index("newline='\\r\\n'")
end=s.index("p.write_bytes(updated.encode('utf8'))",start)
s=s[:start]+'''# The historic registry deliberately contains mixed CRLF/LF blocks. Preserve them.
field_start=raw.index('翻译与专用模型');object_start=raw.rfind('{',0,field_start)
original_entry,extent=json.JSONDecoder().raw_decode(raw[object_start:])
assert original_entry['state']=='adopted_code_checked_protocol_ready_original_lab_pending'
close=object_start+extent-1
before_close=raw[:close];without_space=before_close.rstrip();tail_space=before_close[len(without_space):]
new_property=json.dumps({'original_lab_data':entry['original_lab_data']},ensure_ascii=False,indent=2).splitlines()[1:-1]
updated=without_space+',\\n'+'\\n'.join('        '+line for line in new_property)+tail_space+raw[close:]
def replace_value(text,old,new,count):
    a=json.dumps(old,ensure_ascii=False);b=json.dumps(new,ensure_ascii=False)
    assert text.count(a)==count,(old,text.count(a))
    return text.replace(a,b)
updated=replace_value(updated,original_entry['state'],entry['state'],1)
updated=replace_value(updated,old_family['state'],family['state'],1)
assert original_entry['next']==old_family['next']
updated=replace_value(updated,original_entry['next'],next_text,2)
record='        '+json.dumps('reading/hunyuan-mt-code-v1.md')
assert updated.count(record)==1
updated=updated.replace(record,record+',\\n        '+json.dumps('reading/reservation-translation-data-v1.md'),1)
assert json.loads(updated)==document
'''+s[end:]
s=s.replace("'historical_failures_retained':['data-v2.status.json exit2 after script preparation failed','package-v1.status.json exit1 tuple/list comparison']", "'historical_failures_retained':['data-v2.status.json exit2 after script preparation failed','package-v1.status.json exit1 tuple/list comparison','finish-v1.status.json exit1 mixed newline registry exact-block guard; three correct maintenance appends retained']")
with (D/'finish-v2.py').open('x',encoding='utf8',newline='\n') as f:f.write(s)
