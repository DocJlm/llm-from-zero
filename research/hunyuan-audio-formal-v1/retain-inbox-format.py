from pathlib import Path
import json,hashlib,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;p=R/'research/model-source-inbox.json'
old=(D/'before/research/model-source-inbox.json').read_bytes().decode('utf8');current=p.read_bytes().decode('utf8');before=json.loads(old);after=json.loads(current)
bf=next(f for f in before['families'] if f['family']=='混元 Hunyuan');af=next(f for f in after['families'] if f['family']=='混元 Hunyuan')
start=old.rfind('{',0,old.index('"family": "混元 Hunyuan"'));_,length=json.JSONDecoder().raw_decode(old[start:]);fragment=old[start:start+length]
needle='"name": "视频与声音"';es=fragment.rfind('{',0,fragment.index(needle));_,el=json.JSONDecoder().raw_decode(fragment[es:])
entry=next(e for e in af['entries'] if e['name']=='视频与声音');oldentry=next(e for e in bf['entries'] if e['name']=='视频与声音');newentry=fragment[es:es+el]
for k,v in oldentry.items():
    if v!=entry[k]:
        token=json.dumps(v,ensure_ascii=False);assert newentry.count(token)==1,k
        newentry=newentry.replace(token,json.dumps(entry[k],ensure_ascii=False))
addition=json.dumps({k:v for k,v in entry.items() if k not in oldentry},ensure_ascii=False,indent=2)[2:-2].replace('\n','\n        ')
last_content=len(newentry.rstrip())-1
newentry=newentry[:last_content].rstrip()+',\n        '+addition+'\n        }'
assert json.loads(newentry)==entry
fragment=fragment[:es]+newentry+fragment[es+el:]
for k in ['state','next']:
    token=json.dumps(bf[k],ensure_ascii=False);assert fragment.count(token)==1
    fragment=fragment.replace(token,json.dumps(af[k],ensure_ascii=False))
last=json.dumps(bf['reading_records'][-1],ensure_ascii=False)
pattern=re.escape(last)+r'([\r\n]+)([ ]+)\]';assert len(re.findall(pattern,fragment))==1
fragment=re.sub(pattern,lambda m:last+','+m[1]+'        "reading/hunyuan-audio-formal-v1.md"'+m[1]+m[2]+']',fragment)
result=old[:start]+fragment+old[start+length:];assert json.loads(result)==after
p.write_bytes(result.encode('utf8'))
record={'passed':True,'scope':'Preserve original formatting of unrelated entries; JSON semantics identical to finalized state','path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
(D/'maintenance-update-v2.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
a=R/'research/hunyuan-audio-formal-acceptance-v1.json';x=json.loads(a.read_text('utf8'));x['final_maintenance_update']=record;x['evidence'].append({'path':(D/'maintenance-update-v2.json').relative_to(R).as_posix(),'bytes':(D/'maintenance-update-v2.json').stat().st_size,'sha256':hashlib.sha256((D/'maintenance-update-v2.json').read_bytes()).hexdigest()});a.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(record,ensure_ascii=False))
