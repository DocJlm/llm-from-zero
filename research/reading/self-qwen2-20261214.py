"""Round-trip the twenty visible prompt IDs from the frozen Qwen2 tutorial."""
import json
from pathlib import Path
import jinja2
from jinja2.sandbox import ImmutableSandboxedEnvironment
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
                       'self-qwen2vl-20261214.jsonl', 'self-qwen25-20261214.jsonl']



HERE = ROOT/'.references'/STEM
REV = 'f2826a00ceef68f0f2b946d945ecc0477ce4450c'
REPO = 'Qwen/Qwen2-7B-Instruct'


def primary():
    head = read(HERE/'head.json')
    assert head['sha']==REV and head['id']==REPO
    table = {r['rfilename']:r for r in head['siblings']}
    files = {}
    for n in ['config.json','generation_config.json','tokenizer.json','tokenizer_config.json','LICENSE']:
        raw = (HERE/n).read_bytes()
        assert len(raw)==table[n]['size'] and blob(raw)==table[n]['blobId']
        files[n]=dict(sha256=digest(raw),blob=blob(raw),bytes=len(raw),
                      url=f'https://huggingface.co/{REPO}/resolve/{REV}/{n}')
    tok = tokenizers.Tokenizer.from_file(str(HERE/'tokenizer.json'))
    info = read(HERE/'tokenizer_config.json')
    assert files['tokenizer_config.json']['sha256']=='be21acaf90e7f449b7282fdef7b06516a0102476e86cbc2108e18ac071f9cc9c'
    gen = read(HERE/'generation_config.json')
    cfg = read(HERE/'config.json')
    assert gen['eos_token_id']==[151645,151643] and cfg['max_position_embeddings']==32768
    assert cfg['sliding_window']==131072 and not cfg['use_sliding_window']
    original = read(MAN/'self-qwen15-20261214.json')
    for k in ('tokenizer.json','generation_config.json'):
        assert files[k]['sha256']==original['files'][k]['sha256']
    template=ImmutableSandboxedEnvironment(undefined=jinja2.StrictUndefined).from_string(info['chat_template'])
    def render(messages,begin):
        text=template.render(messages=messages,add_generation_prompt=begin)
        ids=tok.encode(text,add_special_tokens=False).ids
        assert tok.decode(ids,skip_special_tokens=False)==text
        return ids
    system=dict(role='system',content='You are a helpful assistant.')
    question=dict(role='user',content='你好')
    msg=[system,question]
    unwrapped=tok.encode('你好').ids
    assert unwrapped==[108386]
    # Transcribed from fig4-7.png before comparing to the generated sequence.
    observed=[151644,8948,198,2610,525,264,10950,17847,13,151645,198,
              151644,872,198,108386,151645,198,151644,77091,198]
    built=render(msg,True)
    assert built==observed and render([question],True)==built
    assert render([system],False)==built[:11] and render(msg,False)==built[:17]
    assert tok.decode(built[17:],skip_special_tokens=False)=='<|im_start|>assistant\n'
    assert len(built)+2028==2048
    altered=render([dict(role='system',content='A'),question],True)
    assert altered!=built and altered[-9:]==built[-9:]
    assert tok.encode('hi'*63).ids==[6023]*63
    extra={str(i):tok.decode([i]) for i in [151329,151336,151338]}
    assert list(extra.values())==list('𝕃𝖐𝖝')
    return dict(files=files,unwrapped=unwrapped,chat=observed,system=11,user=6,answer_header=3,
                changed_system=altered,extra_ids=extra,tokenizers=tokenizers.__version__,jinja=jinja2.__version__)


def main():
    c=Corpus()
    root='models/Qwen2/'
    def doc(number,ext='.md'):
        p,=[p for repo,p in c.documents if repo==SELF and p.startswith(root+f'0{number}-') and p.endswith(ext)]
        return c.document(SELF,p).decode('utf-8-sig')
    for n in (1,2):
        assert 'max_new_tokens=512' in doc(n)
    ui=doc(3)
    assert 'Qwen2-7B-Instruct' in ui.splitlines()[0]
    assert "snapshot_download('qwen/Qwen2-7B-Chat'" in ui
    assert "mode_name_or_path = '/root/autodl-tmp/qwen/Qwen2-7B-Chat'" in ui
    assert 'max_new_tokens=max_length' in ui and 'st.slider("max_length", 0, 1024, 512' in ui
    service=doc(4)
    assert 'stop_token_ids = [151329, 151336, 151338]' in service
    assert '--max-model-len=2048' in service
    assert [i for i,l in enumerate(service.splitlines(),1) if '--backend' in l and '\\  #' in l]==[406,430]
    items=[tuple(map(int,t)) for t in re.findall(
        r'"prompt_tokens": (\d+),\s*"total_tokens": (\d+),\s*"completion_tokens": (\d+)',service)]
    assert items==[(1,51,50),(20,48,28)]
    items.append((20,37,17))  # fig4-10, different request from fig4-6.
    assert all(prompt+generated==total for prompt,total,generated in items)
    rates=re.findall(r'Throughput: ([\d.]+) requests/s, ([\d.]+) tokens/s',service)
    assert rates==[('7.68','1474.75'),('5.73','1100.57')]
    bench=c.document(SELF,root+'benchmark_throughput.py')
    assert bench==c.document(SELF,'models/Qwen1.5/benchmark_throughput.py')
    assert b'prompt = "hi" * (args.input_len - 1)' in bench
    nb=json.loads(doc(5,'.ipynb'))['cells']
    code=lambda i:''.join(nb[i]['source'])
    assert 'save_steps=10,' in code(19) and 'save_steps=100,' in doc(5)
    assert 'trainer.train()' in code(21) and not nb[21]['outputs']
    assert 'checkpoint-10' in code(23) and code(23).count('"role": "user"')==2
    report=c.review(STEM+'.jsonl',PREVIOUS)
    assert len(report['images'])==32 and sum(len(t['locations']) for t in report['images'])==37
    assert report['progress']['paths']==752 and report['progress']['outside']==1354
    assert report['progress']['by_repository'][SELF]==223
    report.update(script=digest(Path(__file__).read_bytes()),cpu=primary(),benchmark_sha256=digest(bench),
                  usage=[dict(row=i,input=p,output=g,total=t) for i,(p,t,g) in zip((718,720,711),items,strict=True)],
                  reported_request_gain_percent=round((7.68/5.73-1)*100,2))
    (MAN/(STEM+'.json')).write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    print(report['usage'],report['reported_request_gain_percent'],report['progress']['outside'])


if __name__=='__main__':
    main()
