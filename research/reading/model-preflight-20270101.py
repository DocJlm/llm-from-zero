"""Compare eight primary artifacts with the exact versions used by five model lessons."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
from math import sqrt
import json
import sys
import re
SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
OUT=ROOT/'research/manifests'/SELF.with_suffix('.json').name

from urllib.request import Request,urlopen
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse
model=ROOT/'docs/zh-cn/models'
pages=['mimo-v2-5-6','deepseek-shared-history','gpt6-factuality','claude-repairs','kimi-k3']
def page(slug):return (model/(slug+'.md')).read_text('utf8')
def urls():
    config=r'https://huggingface.co/(?:XiaomiMiMo/MiMo-V2\.6-[A-Za-z0-9-]+|deepseek-ai/DeepSeek-V4\.1-Flash-1214)/blob/[a-f0-9]{40}/config.json'
    a,b,c,d,_=map(page,pages)
    values=list(dict.fromkeys(re.findall(config,a+b)))
    assert len(values)==6
    for p in [c,d]:
        values.append(re.search(r'https://(?:deploymentsafety\.openai\.com|assets\.claude\.com)/[a-z0-9/-]+\.pdf',p)[0])
    assert len(values)==8
    return values
def get(url):
    with urlopen(Request(url.replace('/blob/','/raw/'),headers={'User-Agent':'Mozilla/5.0'}),timeout=48) as r:
        assert r.status==200 and urlparse(r.geturl()).hostname==urlparse(url).hostname
        data=r.read(42_000_000)
        assert len(data)<42_000_000
        return data

def evidence(url):
    raw=get(url)
    result=dict(link=url,bytes=len(raw),sha256=sha256(raw).hexdigest())
    if url.endswith('.pdf'):
        assert raw.startswith(b'%PDF-') and b'%%EOF' in raw[-1024:]
        return result
    data=json.loads(raw)
    if 'hybrid_layer_pattern' in data:
        pattern=data['hybrid_layer_pattern']
        assert len(pattern)==data['num_hidden_layers'] and set(pattern)=={0,1}
        result.update(width=data['hidden_size'],layers=len(pattern),window=sum(pattern),other=pattern.count(0))
        return result
    d=data['text_config']
    result.update(width=d['hidden_size'],layers=d['num_hidden_layers'])
    if d['model_type']=='qwen3_5_text':
        assert len(d['layer_types'])==result['layers']
        result.update(types=dict(Counter(d['layer_types'])))
    else:
        assert d['model_type']=='deepseek_v41_text'
        stored=d['kv_source_layer_ids']
        selected=d['index_source_layer_ids']
        ratios=d['compress_ratios']
        assert len(ratios)==d['num_hidden_layers']+d['num_nextn_predict_layers']
        result.update(kv=stored,index=selected,ratios=[ratios[i] for i in stored],
                      head=d['head_dim'],indexHead=d['index_head_dim'],capacity=d['max_position_embeddings'])
    return result


def lesson_checks():
    a,b,c,d,e=map(page,pages)
    assert all(token in a for token in ('48 层，宽 4,096，39 层滑窗','70 层，宽 6,144，60 层滑窗','24 层线性注意力和 8 层完整注意力'))
    assert all(token in b for token in ('第 2、8、14、20 层','第 24、28、32、36 层','2,136 字节','890 MiB'))
    assert all(token in c for token in ('3.4%','3.5%','4.3%','2.1%','2.5%'))
    assert all(token in d for token in ('69.2%','73.0%','68.8%','67.9%'))
    assert all(token in e for token in ('2026 年 12 月 25 日','100 万词元','K3.1 Pro 负责规划和审查'))
    return {p:sha256((model/(p+'.md')).read_bytes()).hexdigest() for p in pages}


def checks(data):
    assert data['lessons']==lesson_checks() and data['program']==sha256(SELF.read_bytes()).hexdigest()
    files=data['files']
    assert [r['link'] for r in files]==urls() and len({r['link'] for r in files})==8
    for i,stats in [(0,(48,4096,39)),(2,(70,6144,60))]:
        a,b=files[i:i+2]
        assert a['sha256']==b['sha256'] and a['bytes']==b['bytes']
        assert stats==(a['layers'],a['width'],a['window'])==(b['layers'],b['width'],b['window'])
    assert files[4]['types']==dict(linear_attention=24,full_attention=8)
    assert (files[4]['layers'],files[4]['width'])==(32,4096)
    k=files[5]
    assert k['kv']==[2,8,14,20] and k['ratios']==[2,2,2,1] and k['index']==k['kv']+[24,28,32,36]
    assert k['layers']==40 and k['width']==5120 and k['capacity']==1<<20
    # The two packing conventions below are the ones in the lesson, not runtime measurements.
    entry=k['head']//2+k['head']//16+k['indexHead']//2+k['indexHead']//32
    assert entry==356
    for n in [*range(4097),k['capacity']-1,k['capacity']]:
        by_layer=entry*sum(n//r for r in k['ratios'])
        assert by_layer==890*n-534*(n%2)
    assert [z['sha256'] for z in files[6:]]==[
        '42562edbe2cb3a90550ac051fdf20c9e5c63d50d01b350b315efe836b2a42136',
        '50da45ba20630f31cea1fb4860826e09deb7573fe7503f0b6537f0a16b38ec49']
    assert [round(100*sqrt(p*(1-p)/660),1) for p in [.730,.679]]==[1.7,1.8]
    assert data['modelsRun']==0
    print('5 lesson digests, 8 artifacts, 4099 cache lengths, 2 standard errors')


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    if sys.argv[1:]==['--live']:
        with ThreadPoolExecutor(3) as pool:
            files=list(pool.map(evidence,urls()))
        result=dict(program=sha256(SELF.read_bytes()).hexdigest(),lessons=lesson_checks(),files=files,modelsRun=0)
        checks(result)
        if not OUT.exists():
            with OUT.open('x',encoding='utf8',newline='\n') as f:
                json.dump(result,f,ensure_ascii=False,indent=2)
                f.write('\n')
        assert result==json.loads(OUT.read_bytes())
    else:
        assert not sys.argv[1:]
        checks(json.loads(OUT.read_bytes()))
