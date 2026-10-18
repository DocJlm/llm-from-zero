"""Integrate reviewed1615 without changing candidate body or publishing anything."""
from pathlib import Path
import hashlib
import json
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]
parent='497e1564198260df21adeaf08d161a8ac0dfe2f1'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()==parent
candidate='research/reading/multimodal-flow-course-candidate.md'
formal='docs/zh-cn/course/16-multimodal/flow-matching.md'
previous='docs/zh-cn/course/16-multimodal/diffusion-transformer.md'
output='research/flow-formal-integration-v1.json'
assert not (ROOT/formal).exists() and not (ROOT/output).exists()
source=(ROOT/candidate).read_bytes()
review=json.loads((ROOT/'research/reading/multimodal-flow-author-review-full-v1.json').read_text('utf8'))
assert hashlib.sha256(source).hexdigest()==review['candidate']['sha256']
pattern='^> 制作状态：[^\r\n]*\r?\n\r?\n'.encode()
assert len(re.findall(pattern,source,flags=re.M))==1
body=re.sub(pattern,b'',source,count=1,flags=re.M)
with (ROOT/formal).open('xb') as f:f.write(body)
old=(ROOT/previous).read_bytes();anchor=b'related:\n'
assert old.count(anchor)==1 and b'course-flow-matching' not in old
new=old.replace(anchor,anchor+b'  - course-flow-matching\n',1)
(ROOT/previous).write_bytes(new)
def identity(path,b):return {'path':path,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
record={'parent':parent,'scope':'formal page integration only; local build/browser verification still required; no public release',
        'candidate':identity(candidate,source),'formal':identity(formal,body),
        'previous_before':identity(previous,old),'previous_after':identity(previous,new),
        'body_change':'remove exactly one maintenance blockquote; all remaining reviewed bytes equal',
        'navigation':'ContentDirectory/buildSidebar/pager derive from metadata; previous article gets one related ID',
        'published':False}
(ROOT/output).write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps(record,ensure_ascii=False))
