"""Exercise the stop checker on predetermined token sequences, without an inference engine."""
import json
from pathlib import Path
from types import SimpleNamespace
import tokenizers
import re

from systems_media_evidence import COOKBOOK, Corpus, D, MAN, ROOT, digest, read, blob

STEM = Path(__file__).stem
SELF = 'datawhalechina/self-llm'
PREVIOUS = COOKBOOK + ['self-atom-bge-20261213.jsonl', 'self-chat-outputs-20261213.jsonl',
                       'self-chatglm-20261214.jsonl', 'self-deepseek-pairs-20261214.jsonl',
                       'self-v4-flash-20261214.jsonl', 'self-deepseek-ernie-20261214.jsonl',
                       'self-glm-vision-20261214-video.jsonl', 'self-glm-vision-20261214.jsonl',
                       'self-glm-throughput-20261214.jsonl', 'self-glm52-20261214.jsonl',
                       'self-gemma-masks-20261214.jsonl', 'self-gemma34-20261214.jsonl',
                       'self-hunyuan-a13b-20261214.jsonl', 'self-hunyuan3d-20261214-gif.jsonl',
                       'self-hunyuan3d-20261214.jsonl', 'self-internlm-20261214.jsonl',
                       'self-chat-history-20261214.jsonl', 'self-llama3-20261214.jsonl',
                       'self-minicpmo-20261214-video.jsonl', 'self-minicpmo-20261214.jsonl',
                       'self-minicpmo-lora-20261214.jsonl', 'self-minicpm-20261214.jsonl',
                       'self-minimax-m2-20261214.jsonl', 'self-openelm-20261214.jsonl',
                       'self-qwen-audio-20261214.jsonl', 'self-qwen7b-20261214.jsonl',
                       'self-qwen15-20261214.jsonl', 'self-qwen2vl-20261214-motion.jsonl',
                       'self-qwen2vl-20261214.jsonl']



HERE = ROOT/'.references'/STEM
FIXED = [
    ('Qwen2.5-Coder-7B-Instruct','c03e6d358207e414f1eca0bb1891e29f1db0e242',
     'v0.6.3.post1','a71ad493d99209373a650bed994fc37224995cc4'),
    ('Qwen2.5-7B-Instruct','a09a35458c702b33eeacc393d103063234e8bc28',
     'v0.6.1.post2','0c5f8fb7f5be75b690ac152df3f92e4c12fb2bd3'),
]
EXTRA = [151329,151336,151338]


def stop_logic(tag,oid):
    src=(HERE/(tag+'-stop.py')).read_bytes()
    assert blob(src)==oid
    # Run only the reviewed class. Substitute the two enum values that it writes.
    code='from __future__ import annotations\n'+src.decode().split('\n\n\n',1)[1]
    assert code.startswith('from __future__ import annotations\nclass StopChecker:')
    status=SimpleNamespace(FINISHED_STOPPED='stopped',FINISHED_LENGTH_CAPPED='limit')
    ctx=dict(SequenceStatus=status)
    exec(compile(code,tag+'-stop.py','exec'),ctx)
    checker=ctx['StopChecker'](2048,None)
    lic=(HERE/(tag+'-LICENSE')).read_bytes()
    assert b'Apache License' in lic and b'Version 2.0' in lic
    return checker,dict(tag=tag,blob=oid,sha256=digest(src),license_sha256=digest(lic),
                        url=f'https://github.com/vllm-project/vllm/blob/{tag}/vllm/engine/output_processor/stop_checker.py')


def trial(checker,tok,ids,stops,keep=False):
    config=SimpleNamespace(min_tokens=0,ignore_eos=False,stop_token_ids=stops,
                           include_stop_str_in_output=keep,stop=[],max_tokens=32)
    seq=SimpleNamespace(status='running',eos_token_id=151645,stop_reason=None,output_text='')
    seen=[]
    seq.get_output_len=lambda:len(seen)
    seq.get_last_token_id=lambda:seen[-1]
    seq.get_len=lambda:len(seen)+1
    for value in ids:
        seen.append(value)
        full=tok.decode(seen,skip_special_tokens=True)
        assert full.startswith(seq.output_text)
        chars=len(full)-len(seq.output_text)
        seq.output_text=full
        checker.maybe_stop_sequence(seq,chars,config)
        if seq.status!='running':
            break
    return dict(output=seq.output_text,consumed=len(seen),reason=seq.stop_reason,status=seq.status)


def check_version(name,rev,tag,oid):
    folder=HERE/name
    meta=read(folder/'head.json')
    assert meta['id']=='Qwen/'+name and meta['sha']==rev
    blobs={i['rfilename']:i for i in meta['siblings']}
    files={}
    for n in ['config.json','generation_config.json','tokenizer.json','tokenizer_config.json','LICENSE']:
        data=(folder/n).read_bytes()
        assert blob(data)==blobs[n]['blobId'] and len(data)==blobs[n]['size']
        files[n]=dict(sha256=digest(data),bytes=len(data),blob=blob(data),
                      url=f'https://huggingface.co/Qwen/{name}/resolve/{rev}/{n}')
    gen=read(folder/'generation_config.json')
    cfg=read(folder/'config.json')
    tok=tokenizers.Tokenizer.from_file(str(folder/'tokenizer.json'))
    assert gen['eos_token_id']==[151645,151643]
    assert cfg['eos_token_id']==tok.token_to_id(read(folder/'tokenizer_config.json')['eos_token'])==151645
    assert cfg['max_position_embeddings']==32768
    assert [cfg[k] for k in ['num_hidden_layers','num_attention_heads','num_key_value_heads']]==[28,28,4]
    checker,source=stop_logic(tag,oid)
    tests=[]
    for idx,ch in zip(EXTRA,'𝕃𝖐𝖝',strict=True):
        assert tok.decode([idx])==ch and tok.encode(ch).ids==[idx]
        ids=tok.encode('A'+ch+'B').ids
        assert ids==[32,idx,33]
        normal=trial(checker,tok,ids,gen['eos_token_id'])
        manual=trial(checker,tok,ids,EXTRA)
        keep=trial(checker,tok,ids,EXTRA,True)
        assert normal==dict(output='A'+ch+'B',consumed=3,reason=None,status='running')
        assert manual==dict(output='A',consumed=2,reason=idx,status='stopped')
        assert keep==dict(manual,output='A'+ch)
        tests.append(dict(id=idx,unicode=f'U+{ord(ch):04X}',ids=ids,configured=normal,manual=manual,keep=keep))
    end=trial(checker,tok,[32,151645,33],EXTRA)
    assert end==dict(output='A',consumed=2,reason=None,status='stopped')
    h,d,layers=cfg['hidden_size'],cfg['intermediate_size'],cfg['num_hidden_layers']
    kv=h//cfg['num_attention_heads']*cfg['num_key_value_heads']
    count=8*layers*(2*(h+h)+2*(h+kv)+3*(h+d))
    assert count==20185088
    return dict(model=name,revision=rev,files=files,checker=source,tests=tests,eos=end,trainable=count)


def saved(text):
    cells=json.loads(text)['cells']
    outputs=''.join(''.join(o.get('text',o.get('data',{}).get('text/plain',[])))
                    for c in cells for o in c.get('outputs',[]))
    code='\n'.join(''.join(c['source']) for c in cells if c['cell_type']=='code')
    assert 'trainable params: 20,185,088' in outputs and 'TrainOutput(global_step=699' in outputs
    assert 'r=8,' in code and all('"'+k+'_proj"' in code for k in ('q','k','v','o','gate','up','down'))
    return dict(interval=int(re.search(r'save_steps=(\d+)',code)[1]),
                reload=int(re.search(r"lora_path = .+checkpoint-(\d+)",code)[1]),last=699)


def main():
    c=Corpus()
    def section(family,start,ext='.md'):
        raw,=[p for repo,p in c.documents if repo==SELF and p.startswith('models/'+family+'/'+start) and p.endswith(ext)]
        return c.document(SELF,raw).decode('utf-8-sig')
    rates=[]
    for i,(family,part,tracking) in enumerate([('Qwen2.5-Coder','04-','05-'),('Qwen2.5','03-','07-')]):
        text=section(family,part)
        assert 'vllm=='+FIXED[i][2][1:] in text and 'stop_token_ids = '+str(EXTRA) in text
        assert 'stop_token_ids=stop_token_ids' in text and '**34%**' in text
        values=[float(n) for n in re.findall(r'Throughput: ([\d.]+) requests/s',text)]
        assert values==[[8,5.64],[9.14,6.99]][i]
        rates.append(dict(model=family,printed_rps=values,relative_gain_percent=round((values[0]/values[1]-1)*100,2)))
        train=section(family,tracking)
        assert all(s in train for s in ('[5:5000]','[:5]','step=round(state.epoch)'))
    assert len(range(5,5000))==4995
    unrun=json.loads(section('Qwen2.5-Coder','05-','.ipynb'))['cells']
    assert len(unrun)==17 and not any(t.get('outputs') for t in unrun)
    assert 'tokenizer(' in ''.join(unrun[5]['source']) and 'map(process_func' in ''.join(unrun[6]['source'])
    assert 'tokenizer = AutoTokenizer' in ''.join(unrun[8]['source'])
    assert not any(re.search(r'^\s*tokenizer\s*=', ''.join(t['source']),re.M) for t in unrun[:8])
    logs=[saved(section('Qwen2.5-Coder','Qwen2.5-Coder','.ipynb')),saved(section('Qwen2.5','05-','.ipynb'))]
    assert [(l['interval'],l['reload']) for l in logs]==[(10,690),(100,10)]
    results=[check_version(*item) for item in FIXED]
    assert results[0]['files']['tokenizer.json']['sha256']==results[1]['files']['tokenizer.json']['sha256']
    assert results[0]['tests']==results[1]['tests']
    report=c.review(STEM+'.jsonl',PREVIOUS)
    assert len(report['images'])==24 and sum(len(t['locations']) for t in report['images'])==25
    assert report['progress']['paths']==715 and report['progress']['outside']==1391
    assert report['progress']['by_repository'][SELF]==260
    report.update(script=digest(Path(__file__).read_bytes()),tokenizers=tokenizers.__version__,
                  versions=results,recorded_training=logs,rates=rates)
    (MAN/(STEM+'.json')).write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    print(rates,logs,report['progress']['outside'])


if __name__=='__main__':
    main()
