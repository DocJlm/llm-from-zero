from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/14-evaluation-reliability/testing-robustness.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')
import sys,tokenizers,jinja2
from jinja2.sandbox import ImmutableSandboxedEnvironment
from tokenizers import Tokenizer

manifest=HERE/'part13-conversion.json'
m=read(manifest)['source_manifest']
assert m['repo_id']=='Qwen/Qwen3-0.6B' and m['revision']=='c1899de289a04d12100db370d81485cdf75e47ca'
root=Path(sys.argv[1])
ids={}
for name in ['tokenizer.json','tokenizer_config.json']:
    record,=[f for f in m['files'] if f['file']==name]
    assert (root/name).stat().st_size==record['bytes'] and digest(root/name)==record['sha256']
    ids[name]=record['sha256']
assert tokenizers.__version__=='0.22.1' and jinja2.__version__=='3.1.6'
tok=Tokenizer.from_file(str(root/'tokenizer.json'))
assert tok.truncation is None and tok.padding is None
template=ImmutableSandboxedEnvironment(trim_blocks=True,lstrip_blocks=True).from_string(read(root/'tokenizer_config.json')['chat_template'])
part=page.split('### 5.1')[1].split('### 5.3')[0]
blocks=re.findall(r'^\x60{3}text\n(.*?)\n\x60{3}$',part,re.M|re.S)
assert len(blocks)==8
cards=dict(zip(['C01','D1','D2','D3','D4'],blocks[:5],strict=True))
system,begin,end=blocks[5:]
cases={}
for pos in range(1,6):
    order=['D1','D2','D3','D4']
    order.insert(pos-1,'C01')
    user='\n\n'.join([begin,*[cards[k] for k in order],end])
    messages=[dict(role='system',content=system),dict(role='user',content=user)]
    assert user.count(cards['C01'])==1
    for thinking in [False,True]:
        text=template.render(messages=messages,tools=None,add_generation_prompt=True,enable_thinking=thinking)
        opening='<|im_start|>system\n'+system+'<|im_end|>\n<|im_start|>user\n'
        prefix=opening+user+'<|im_end|>\n<|im_start|>assistant\n'
        assert text==prefix+('' if thinking else '<think>\n\n</think>\n\n')
        result=tok.encode(text,add_special_tokens=False)
        assert tok.decode(result.ids,skip_special_tokens=False)==text
        key=cards['C01']
        s=text.index(key)
        e=s+len(key)
        indices=[i for i,(l,r) in enumerate(result.offsets) if l<e and r>s]
        a,b=indices[0],indices[-1]+1
        assert indices==list(range(a,b))
        left,right=result.offsets[a][0],result.offsets[b-1][1]
        assert left<=s<e<=right
        assert tok.decode(result.ids[a:b],skip_special_tokens=False)==text[left:right]
        assert left==s and text[e:right]=='\n\n' and result.offsets[b-1][0]<e
        question=text.index('问题：依据卡片C01')
        q=next(i for i,(l,r) in enumerate(result.offsets) if l<=question<r)
        assert q>320
        cases[f'{pos}-{int(thinking)}']=dict(question=q,order=order,user=len(user),chars=len(text),utf8=len(text.encode()),n=len(result.ids),
            start=a,end=b,s=s,e=e,extra=[text[left:s],text[e:right]],input=sha(text.encode()),
            tokens=sha(json.dumps(result.ids,separators=(',',':')).encode()))

assert all(row['user']==599 and row['end']-row['start']==49 for row in cases.values())
assert [cases[f'{i}-0']['start'] for i in range(1,6)]==[56,121,175,235,290]
clips={}
for k,r in cases.items():
    assert (r['chars'],r['utf8'],r['n'])==((709,1628,385) if k.endswith('-0') else (690,1609,381))
    assert r['s']==cases[k[0]+'-0']['s'] and r['start']==cases[k[0]+'-0']['start']
    for length in (104,224,320,r['n']):
        kept=len(set(range(r['start'],r['end']))&set(range(length)))
        clips[f'{k}-{length}']=[kept,'完整' if kept==49 else '只剩一部分' if kept else '没有读到',
                              '完整' if length==r['n'] else '没有读到']
assert clips['3-0-224']==[49,'完整','没有读到'] and clips['1-0-104'][0]==48
# Fixed gradient first. Only one step, so changing the learning rate changes the endpoint linearly.
for g in [-4,0,4]:
    step=lambda eta:5-eta*g
    assert step(F(1,10))-step(F(1,4))==F(3,20)*g
assert [step(eta) for eta in [F(1,4),F(1,10),F(-1,4)]]==[4,F(23,5),6]
paired=[(1,1),(1,0),(0,1),(0,0)]
assert sum(y-x for x,y in paired)==0 and sum(y for x,y in paired if x)==1
assert '| P05 | 有效 | 未提供，未知 | 生成失败' in page and '| P06 | 无效 |' in page
assert [re.findall('C01|D[1-4]',line) for line in page.splitlines() if line.startswith('| POS-')][:3]==[cases[f'{i}-0']['order'] for i in [1,3,5]]
extras=dict(model=m['repo_id'],revision=m['revision'],manifest=digest(manifest),resources=ids,
            tokenizers=tokenizers.__version__,jinja2=jinja2.__version__,scores=clips)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
