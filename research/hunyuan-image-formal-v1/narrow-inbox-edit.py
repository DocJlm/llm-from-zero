from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;p=R/'research/model-source-inbox.json'
current=p.read_bytes();target=json.loads(current);raw=(D/'before/research/model-source-inbox.json').read_bytes().decode('utf8');old=json.loads(raw)
of=next(f for f in old['families'] if f['family']=='混元 Hunyuan');nf=next(f for f in target['families'] if f['family']=='混元 Hunyuan');entry=next(e for e in nf['entries'] if e['name']=='图像生成');nl='\r\n' if '\r\n' in raw else '\n'
marker=raw.index('"name": "图像生成"');start=raw.rfind('{',0,marker);prior,length=json.JSONDecoder().raw_decode(raw[start:]);assert prior==next(e for e in of['entries'] if e['name']=='图像生成')
line=raw[raw.rfind('\n',0,marker)+1:marker];indent=' '*max(0,len(line)-2);replacement=json.dumps(entry,ensure_ascii=False,indent=2).replace('\n',nl+indent);raw=raw[:start]+replacement+raw[start+length:]
for key in ['state','next']:
    a=json.dumps(of[key],ensure_ascii=False);b=json.dumps(nf[key],ensure_ascii=False);assert raw.count(a)==1;raw=raw.replace(a,b,1)
familymarker=raw.index('"family": "混元 Hunyuan"');keypos=raw.index('"reading_records":',familymarker);valuepos=raw.index('[',keypos);value,used=json.JSONDecoder().raw_decode(raw[valuepos:]);assert value==of['reading_records'];indent=' '*len(raw[raw.rfind('\n',0,keypos)+1:keypos]);replacement=json.dumps(nf['reading_records'],ensure_ascii=False,indent=2).replace('\n',nl+indent);raw=raw[:valuepos]+replacement+raw[valuepos+used:]
assert json.loads(raw)==target;p.write_bytes(raw.encode('utf8'));record={'only_family':'混元 Hunyuan','only_changed_entry':'图像生成','other_family_fields_changed':['state','next','reading_records'],'all_parsed_values_equal_to_initial_finalizer':True,'unrelated_entries_bytes_preserved':True,'before_format_narrowing_sha256':hashlib.sha256(current).hexdigest(),'after_sha256':hashlib.sha256(p.read_bytes()).hexdigest()};(D/'inbox-update.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(record)
