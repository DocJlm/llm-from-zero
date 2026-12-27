"""Reconcile two existing lessons and thirteen manual source observations. Never execute upstream files."""
from fractions import Fraction
from hashlib import sha1,sha256
import json
from pathlib import Path
import re
import sys

import torch

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
NOTES=SELF.with_suffix('.jsonl')
MANIFEST=ROOT/'research/manifests/datawhalechina--easy-vibe.json'
REPO='datawhalechina/easy-vibe'
DIR=ROOT/'.references'/REPO
PIN='130e9b75b28b524e8cc74e615fd9733a4e2b330d'


def sha(p):return sha256(p.read_bytes()).hexdigest()


def read_all():
    meta=json.loads(MANIFEST.read_bytes())
    assert meta['repository']==REPO and meta['commit']==PIN
    files={r['path']:r for r in meta['files']}
    def retrieve(path):
        row=files[path]
        body=(DIR/path).read_bytes()
        assert len(body)==row['bytes'] and sha1(b'blob '+str(len(body)).encode()+b'\0'+body).hexdigest()==row['blob_sha']
        return body.decode('utf8')
    notes=[json.loads(line) for line in NOTES.read_text('utf8').splitlines()]
    assert len(notes)==len({n['path'] for n in notes})==13
    texts={}
    for entry in notes:
        name=entry['path']
        text=retrieve(name)
        assert entry['repository']==REPO and entry['commit']==PIN and entry['status']=='full_text_read'
        assert entry['blob_sha']==files[name]['blob_sha'] and entry['bytes']==files[name]['bytes']
        assert entry['sha256']==sha(DIR/name) and f"第 1 至 {len(text.splitlines())} 行" in entry['read_scope']
        for key in ['knowledge_points','writing_observations','technical_caveats']:
            assert len(entry[key])==1 and entry[key][0].strip()
        texts[Path(name).name]=text
    used={}
    old=SELF.with_name('easy-vibe-root.jsonl')
    original=[json.loads(l) for l in old.read_text('utf8').splitlines()]
    for i in (3,4):
        row=original[i-1]
        assert row['repository']==REPO and row['commit']==PIN and row['status']=='full_text_read'
        path=row['path']
        page=retrieve(path)
        calls=[(m[1]+'.vue',j) for j,line in enumerate(page.splitlines(),1)
               for m in re.finditer(r'<([A-Z]\w+)\s*/>',line)]
        assert len(calls)=={3:8,4:3}[i]
        for src,j in calls:
            assert src in texts
            used.setdefault(src,[]).append([path,j])
    assert len(used)==10 and len(used['TransformerArchitectureDemo.vue'])==2
    router='docs/.vitepress/theme/composables/useI18n.js'
    note=SELF.with_name('application-boundaries-datawhale-records.jsonl')
    lookup=json.loads(note.read_text('utf8').splitlines()[11])
    assert lookup['path']==router and lookup['commit']==PIN and lookup['status']=='full_text_read'
    assert len(retrieve(router).splitlines())==49
    weights=[Fraction(x) for x in re.findall(r'\bw: ([0-9.]+)',texts['SelfAttentionDemo.vue'])]
    assert len(weights)==7 and sum(weights)==1 and sum(weights[5:])==Fraction(1,20)
    assert len(re.findall(r'\bid: \d,',texts['MultiHeadAttentionDemo.vue']))==8
    assert texts['TransformerArchitectureDemo.vue'].count('class="norm-box"')==5
    details=[]
    for n in ['zh-cn.js','en.js']:
        keys=re.findall(r"^\s*key: '([^']+)'",texts[n],re.M)
        examples=re.findall(r"^\s*code: '([^']+)'",texts[n],re.M)
        assert len(keys)==11 and len(examples)==6
        details.append((keys,examples))
    assert details[0]==details[1]
    neuron=texts['NeuronDemo.vue']
    pairs=re.findall(r'\bvalue: (-?[\d.]+), weight: (-?[\d.]+)',neuron)
    bias=Fraction(re.search(r'const bias = ref\(([-\d.]+)\)',neuron)[1])
    z=sum(Fraction(x)*Fraction(w) for x,w in pairs)+bias
    assert len(pairs)==3 and z==Fraction(-21,100)
    return dict(notes=sha(NOTES),prior=sha(old),localeRecord=sha(note),manifest=sha(MANIFEST),
                count=len(notes),bytes=sum(n['bytes'] for n in notes),lines=sum(len(v.splitlines()) for v in texts.values()),
                calls=used,layerKeys=details[0][0][:6],architectureKeys=details[0][0][6:],
                sameCodeStrings=len(details[0][1]),rightOfFocus=str(sum(weights[5:])),defaultSum=str(z))


def local_test():
    # Synthetic values. Compare the book's list implementation and the installed CPU operator.
    sys.path.insert(0,str(ROOT/'labs/25-attention'))
    import attention
    assert Path(attention.__file__).resolve()==ROOT/'labs/25-attention/attention.py'
    torch.set_num_threads(1)
    q=[[0.,0.]]*3
    k=[[1.,0.],[0.,1.],[1.,1.]]
    outcomes=[]
    for values in ([2.,8.,-1.],[2.,8.,11.]):
        v=[[x] for x in values]
        for causal in (True,False):
            result=attention.attend(q,k,v,causal=causal)
            args=[torch.tensor(x,dtype=torch.float64,device='cpu')[None,None] for x in (q,k,v)]
            y=torch.nn.functional.scaled_dot_product_attention(*args,is_causal=causal,dropout_p=0.)
            expect=[sum(values[:j+1])/(j+1) for j in range(3)] if causal else [sum(values)/3]*3
            errors=[abs(a-b) for row in (y.flatten().tolist(),[r[0] for r in result['output']])
                    for a,b in zip(row,expect,strict=True)]
            assert max(errors)<1e-12
            assert all(result['allowed'][i][i] for i in range(3))
            outcomes.append(dict(causal=causal,values=values,expected=expect,actual=y.flatten().tolist(),
                                 book=result['output'],allowed=result['allowed'],maxAbsError=max(errors)))
    assert outcomes[0]['expected']==[2,5,3] and outcomes[2]['expected']==[2,5,7]
    assert outcomes[1]['expected']==[3]*3 and outcomes[3]['expected']==[7]*3
    # A valid constructor and one missing a required input dimension.
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(46)
        with torch.inference_mode():
            x=torch.zeros(2,3,4)
            try:
                torch.nn.LSTM(hidden_size=5,num_layers=2)
            except TypeError as e:
                assert 'input_size' in str(e)
            else:raise AssertionError('missing input width accepted')
            layer=torch.nn.LSTM(4,5,num_layers=2,batch_first=True)
            output,(h,c)=layer(x)
            assert list(output.shape)==[2,3,5] and list(h.shape)==list(c.shape)==[2,2,5]
            mh=torch.nn.MultiheadAttention(embed_dim=4,num_heads=2,batch_first=True)
            out,weights=mh(x,x,x,average_attn_weights=False)
            assert out.shape==x.shape and list(weights.shape)==[2,2,3,3]
    return dict(torch=torch.__version__,type='CPU',source=sha(Path(attention.__file__)),
                checks=outcomes,missingInputRejected=True,lstm=[list(t.shape) for t in (output,h,c)],
                heads=list(weights.shape),networkTrained=False)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Use assertions')
    report=dict(driver=sha(SELF),upstreamExecuted=False,readings=read_all(),example=local_test())
    print(report['readings']['count'],report['readings']['lines'],report['example']['torch'])
    result=SELF.with_suffix('.json')
    if result.exists():assert report==json.loads(result.read_bytes())
    else:
        with result.open('x',encoding='utf8') as f:
            json.dump(report,f,ensure_ascii=False,indent=2)
            f.write('\n')
