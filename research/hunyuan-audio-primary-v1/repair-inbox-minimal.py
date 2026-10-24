from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;p=R/'research/model-source-inbox.json'
old=(D/'before/research/model-source-inbox.json').read_bytes().decode('utf8');desired=json.loads(p.read_text(encoding='utf8'))
family=next(x for x in desired['families'] if x['family']=='混元 Hunyuan');entry=next(x for x in family['entries'] if x['name']=='视频与声音')
entry['next']='按hunyuan-audio-primary-v1/adoption-next.md核必要音频源码，再原创音画时间/选择性修改完整实验和正式页，继续全部既定范围。'
start=old.rfind('{',0,old.index('"name": "视频与声音"'));old_entry,length=json.JSONDecoder().raw_decode(old[start:]);end=start+length
lines=json.dumps(entry,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+'\r\n'+'\r\n'.join('        '+line for line in lines[1:])
new=old[:start]+replacement+old[end:]
fs=new.rfind('{',0,new.index('"family": "混元 Hunyuan"'));_,flen=json.JSONDecoder().raw_decode(new[fs:]);familytext=new[fs:fs+flen]
before_family=next(x for x in json.loads(old)['families'] if x['family']=='混元 Hunyuan')
for key in ['state','next','last_checked']:
    needle=json.dumps(key)+': '+json.dumps(before_family[key],ensure_ascii=False)
    value=json.dumps(key)+': '+json.dumps(family[key],ensure_ascii=False)
    assert familytext.count(needle)==1,key;familytext=familytext.replace(needle,value)
needle='        "reading/hunyuan-video-formal-v1.md"\r\n'
assert familytext.count(needle)==1
extra=['reading/hunyuan-audio-primary-v1.md','reading/hunyuan-foley-v1-pages.jsonl','reading/hunyuan-auk-v1-pages.jsonl']
familytext=familytext.replace(needle,needle[:-2]+',\r\n'+',\r\n'.join('        '+json.dumps(x) for x in extra)+'\r\n')
new=new[:fs]+familytext+new[fs+flen:];assert json.loads(new)==desired
p.write_bytes(new.encode('utf8'))
with (D/'maintenance-update-v3.json').open('x',encoding='utf8') as f:json.dump({'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'repair':'reconstruct from original exact bytes; change video/audio object and Hunyuan state/next/date/reading additions only; preserve all unrelated formatting','semantic_expected_equal':True},f,ensure_ascii=False,indent=2);f.write('\n')
print('minimal inbox reconstruction and semantic comparison passed')
