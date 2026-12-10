"""Compare the displayed body bytes to the labels. No fetch, SQL or upstream JS."""
import gzip
import json
from pathlib import Path
import platform
import subprocess
import zlib
from easy_vibe_server_review import SPECS, ROOT, MANIFEST, source, sha256

# A new, isolated input. Deliberately have two properties reference the same
# object without forming a cycle. Inspect the replacer's actual argument.
PROBE = r"""
const shared={count:2}
const sample={date:new Date('2026-01-02T00:00:00Z'),keys:new Set(['one']),
              lookup:new Map([['one',1]]),left:shared,right:shared}
const args=[]
const visited=new WeakSet()
const filtered=JSON.stringify(sample,(key,v)=>{
  if(key==='date')args.push([typeof v,v instanceof Date])
  if(v && typeof v==='object'){
    if(visited.has(v))return undefined
    visited.add(v)
  }
  return v
})
console.log(JSON.stringify({engine:process.version,normal:JSON.stringify(sample),filtered,args}))
"""


def measurements(lang):
    rec, _, blocks, *_ = source('http-protocol',lang)
    path = ROOT/'.references/datawhalechina/easy-vibe'/rec['path']
    lines = path.read_text('utf8').splitlines()
    result = {}
    for role,header,body in [('request',1,2),('response',4,5)]:
        i,value = next((i,s) for i,s in blocks[header][3] if s.startswith('Content-Length:'))
        n = int(value.split(':')[1])
        start,end,label,_ = blocks[body]
        assert label=='json'
        raw = '\n'.join(lines[start:end-1]).encode()
        obj = json.loads(raw)
        compact = json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode()
        result[role] = dict(header=i,declared=n,lines=[start+1,end-1],lf_bytes=len(raw),
                            compact_bytes=len(compact),lf_sha256=sha256(raw).hexdigest())
    return result


def transport():
    topic = 'request-journey'
    paths = {}
    for lang in SPECS[topic][2]:
        _, _, fences, *_ = source(topic,lang)
        rows = fences[7][3]
        assert rows[-3][1]=='Content-Encoding: gzip'
        j, text = rows[-1]
        assert json.loads(text)['id']==123
        data = text.encode()
        paths[lang] = (j,sha256(data).hexdigest())
    assert len({v for j,v in paths.values()})==1
    packed = gzip.compress(data,compresslevel=6,mtime=0)
    assert gzip.decompress(packed)==data
    return dict(examples=paths,bytes=len(data),gzip_6_bytes=len(packed),roundtrip=True)


def serializer():
    out = json.loads(subprocess.check_output(['node','-e',PROBE]))
    original,filtered = [json.loads(out[k]) for k in ('normal','filtered')]
    assert out['args']==[['string',False]] and original['date']=='2026-01-02T00:00:00.000Z'
    assert original['keys']==original['lookup']=={}
    assert original['right']==original['left']==filtered['left'] and 'right' not in filtered
    return out


if __name__=='__main__':
    assert __debug__
    result = dict(commit=MANIFEST['commit'],runner=sha256(Path(__file__).read_bytes()).hexdigest(),
                  python=platform.python_version(),zlib=zlib.ZLIB_RUNTIME_VERSION,
                  http={l:measurements(l) for l in SPECS['http-protocol'][2]},
                  response=transport(),js=serializer(),
                  scope='静态示例中的 JSON 保留缩进，行间用 LF，末尾无换行。另一份为同字段顺序、无额外空白且不转义汉字的 UTF-8。另用单行 JSON 做 gzip 往返，运行自编 Node 反例。无网络、无基准测试，未执行上游代码。')
    print(result)
    Path(__file__).with_suffix('.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
