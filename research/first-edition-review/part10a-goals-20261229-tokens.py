"""Run the 1002 examples in page order, using exact tokenizer files. No model weights."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from hashlib import sha256
from importlib import import_module
from io import BytesIO,StringIO
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
PAGE=ROOT/'docs/zh-cn/course/10-finetuning/chat-templates-and-labels.md'
EARLIER='e6b12415a3bf1467e0106a6d641e4e0235577757'
OUT=SELF.with_suffix('.json')
READ=ROOT/'research/reading'
PYTHIA='de3e4e2d6cbb3b1a51f90fe153ea51fcd8c7c852'


def sha(data):
    return sha256(data).hexdigest()


def prepare(tmp):
    sys.path.insert(0,str(READ))
    src=import_module('smollm-switches-20261227-inputs')
    snapshot=(READ/'smollm-switches-20261227-trial.json').read_bytes()
    assert sha(snapshot)=='5083a4f7075a0fc3e3d4ab3562d3d541763b4c2bd656fbcfda756be562877e8b'
    previous=json.loads(snapshot)
    assert previous['loader']==sha(Path(src.__file__).read_bytes()) and previous['wheel']==src.PIN
    original=SELF.with_name('part10-listings.json').read_bytes()
    assert sha(original)=='797f717e1fbfe87e99d5ba3a562c875559b25790490892338b6655de22fb680f'
    book=json.loads(original)
    rev=book['tokenizer_revision']
    local=ROOT/'.references/huggingface/Qwen/qwen3-initial/Qwen3-0.6B'/rev
    cache=tmp/'hub'
    q=cache/'models--Qwen--Qwen3-0.6B/snapshots'/rev
    q.mkdir(parents=True)
    hashes={}
    for name,digest in book['tokenizer_files'].items():
        b=(local/name).read_bytes()
        assert sha(b)==digest
        hashes['Qwen/'+name]=digest
        (q/name).write_bytes(b)
    folder=cache/'models--HuggingFaceTB--SmolLM3-3B/snapshots'/src.VERSIONS['later'][1]
    folder.mkdir(parents=True)
    templates={}
    def get(key):
        if key=='wheel':
            data=src.get(src.PACKAGE+src.WHEEL,11993498)
            assert sha(data)==src.PIN
            with ZipFile(BytesIO(data)) as z:
                assert all((tmp/'libs'/s).resolve().is_relative_to(tmp/'libs') for s in z.namelist())
                z.extractall(tmp/'libs')
            return key,src.PIN
        period,name=key.split('/')
        repo,version=src.VERSIONS[period]
        url=src.URL+repo+'/resolve/'+version+'/'+name
        data=src.get(url,previous['sources'][period]['inventory'][name]['bytes'])
        assert sha(data)==previous['received'][key]
        if name=='chat_template.jinja':
            templates[url]=data
        if period=='later':
            (folder/name).write_bytes(data)
        return key,sha(data)
    keys=[key for key in previous['received'] if key.startswith('later/') or key=='early/chat_template.jinja']
    with ThreadPoolExecutor(max_workers=3) as pool:
        hashes.update(pool.map(get,['wheel',*keys]))
    os.environ.update(HF_HUB_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',HF_HOME=str(tmp),HF_HUB_CACHE=str(cache),
                      TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
    sys.path.insert(0,str(tmp/'libs'))
    return templates,hashes


def check(tmp,templates,hashes):
    import tokenizers,transformers
    assert Path(transformers.__file__).is_relative_to(tmp/'libs')
    assert transformers.__version__=='4.57.6' and tokenizers.__version__=='0.22.1'
    codes=re.findall(r'^```python\n(.*?)^```',PAGE.read_text('utf8'),re.M|re.S)
    assert len(codes)==9
    records=[]
    scope={}
    def fetch(url,timeout):
        assert timeout==30
        return BytesIO(templates[url])
    for i,s in enumerate(codes):
        output=StringIO()
        with patch('urllib.request.urlopen',fetch) if i==7 else redirect_stdout(sys.stdout),redirect_stdout(output):
            exec(compile(s,'1002-'+str(i),'exec'),scope)
        records.append(dict(index=i,source=sha(s.encode()),stdout=output.getvalue().splitlines()))
        if i==0:
            assert scope['ids']==[2,3,6,5,4,7,5,3,8,5,4,9,5]
        if i==1:
            assert [i for i,y in enumerate(scope['labels']) if y!=-100]==[5,6,11,12]
        if i==2:
            assert output.getvalue().splitlines()==['4 4 -> 7','5 7 -> 5','10 4 -> 9','11 9 -> 5']
        if i==3:
            assert scope['labels'].tolist()==[-100]*5+[7]+[-100]*7
        if i==4:
            assert scope['labels']==[-100]*5+[7,5]+[-100]*6
    tokenizer=scope['tokenizer']
    assert (tokenizer.eos_token_id,tokenizer.pad_token_id)==(151645,151643)
    assert scope['encoded']['assistant_masks']==[0]*26
    ids=scope['encoded']['input_ids']
    before=scope['prefix_ids']
    assert ids[:len(before)]==before
    assert tokenizer.decode(ids[len(before):])=='梯度指向函数增长最快的方向。<|im_end|>\n'
    assert scope['old_targets']==list(range(17,27)) and scope['new_targets']==[24,25,26]
    assert scope['old_ids']==scope['new_ids'] and len(scope['new_ids'])==27
    original=subprocess.check_output(['git','show',EARLIER+':'+PAGE.relative_to(ROOT).as_posix()],cwd=ROOT)
    examples=re.findall(r'^```python\n(.*?)^```',original.decode(),re.M|re.S)
    prior={}
    with patch('urllib.request.urlopen',fetch),redirect_stdout(StringIO()):
        for block in examples[5:]:
            exec(compile(block,'1002-before','exec'),prior)
    assert prior['encoded']['input_ids']==ids
    wrong=tokenizer.encode(prior['prompt'],add_special_tokens=False)
    mismatch=next(i for i,(x,y) in enumerate(zip(wrong,ids)) if x!=y)
    assert '解释梯度。' not in prior['prompt'] and '/system_override' in prior['prompt']
    p=ROOT/'.references/starter-pythia-replay/hub/models--EleutherAI--pythia-70m/snapshots'/PYTHIA/'tokenizer.json'
    hashes['pythia']=sha(p.read_bytes())
    assert hashes['pythia']=='c24618a1b3e6a38167beff1c72cffd126c3a66254347304b50547d12c5f25624'
    tok=tokenizers.Tokenizer.from_file(str(p))
    board=ROOT/'docs/.vitepress/theme/data/answer-boundaries.json'
    cells=json.loads(board.read_bytes())
    assert len(cells)==7
    for r in cells:
        for key,t in [('before',r['prefix']),('answer_ids',r['answer']),('together',r['prefix']+r['answer'])]:
            assert r[key]==tok.encode(t,add_special_tokens=False).ids
        assert [tok.decode([n]) for n in r['together']]==r['decoded']
    return dict(page=sha(PAGE.read_bytes()),driver=sha(SELF.read_bytes()),python=sys.version.split()[0],
                inputs=hashes,transformers=transformers.__version__,tokenizers=tokenizers.__version__,
                blocks=records,original=sha(original),before=wrong,mismatch=mismatch,prefix=before,full=ids,
                oldTargets=scope['old_targets'],newTargets=scope['new_targets'],boundaries=sha(board.read_bytes()))


if __name__=='__main__':
    if not __debug__:
        raise ValueError('enable assertions')
    with TemporaryDirectory(prefix='chat10-') as raw:
        tmp=Path(raw).resolve()
        inputs=prepare(tmp)
        result=check(tmp,*inputs)
    assert not tmp.exists()
    result['released']=True
    print('old prefix',result['before'],'mismatch',result['mismatch'],'new prefix',result['prefix'],'full',result['full'])
    if '--record' in sys.argv:
        with OUT.open('x',encoding='utf8',newline='\n') as f:
            f.write(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    assert result==json.loads(OUT.read_bytes())
