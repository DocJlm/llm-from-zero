from pathlib import Path
import argparse,base64,hashlib,json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('name');p.add_argument('--viewed',action='store_true');a=p.parse_args();assert re.fullmatch('[a-z0-9-]+',a.name)
raw=base64.b64decode((R/'tmp/ocr-formal-v1'/(a.name+'.b64')).read_bytes());assert raw.startswith(b'\x89PNG\r\n\x1a\n')
target=D/'browser-v1'/(a.name+'.png')
with target.open('xb') as f:f.write(raw)
row={'name':a.name,'path':target.relative_to(R).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'viewed_inline':a.viewed,'native_screenshot_pixels_unchanged':True}
with (D/'browser-v1/screenshot-events.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps(row,ensure_ascii=False)+'\n')
print(row)
