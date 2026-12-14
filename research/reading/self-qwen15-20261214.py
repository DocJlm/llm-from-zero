"""Reconcile frozen tutorial outputs and count the plaintext benchmark prompt on CPU."""
import json
from pathlib import Path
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
                       'self-qwen-audio-20261214.jsonl', 'self-qwen7b-20261214.jsonl']



HERE = ROOT/'.references'/STEM
REV = '5f4f5e69ac7f1d508f8369e977de208b4803444b'
REPO = 'Qwen/Qwen1.5-7B-Chat'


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
    config = read(HERE/'tokenizer_config.json')
    ids = {k:tok.token_to_id(config[k+'_token']) for k in ('pad','eos')}
    assert ids=={'pad':151643,'eos':151645}
    gen = read(HERE/'generation_config.json')
    assert gen['pad_token_id']==ids['pad'] and gen['eos_token_id']==[ids['eos'],ids['pad']]
    assert read(HERE/'config.json')['eos_token_id']==ids['eos']
    return files,tok,ids


def benchmark(md,script,tok):
    for option,value in [('input-len',64),('output-len',128),('num-prompts',25)]:
        assert re.findall('--'+option+r'\s+(\d+)',md)==[str(value)]*2
    assert 'prompt = "hi" * (args.input_len - 1)' in script
    assert '(prompt, args.input_len, args.output_len)' in script
    assert 'total_num_tokens = sum(prompt_len + output_len' in script
    vllm = script.split('def run_vllm(')[1].split('def run_hf(')[0]
    hf = script.split('def run_hf(')[1].split('def run_mii(')[0]
    assert vllm.index('llm._add_request(')<vllm.index('time.perf_counter()')<vllm.index('llm._run_engine(')
    assert hf.index('time.perf_counter()')<hf.index('tokenizer(batch')<hf.index('llm.generate(')<hf.index('tokenizer.batch_decode(')
    assert 'ignore_eos=True' in vllm and 'max_new_tokens=max_output_len' in hf
    prompt = 'hi'*(64-1)
    ids = tok.encode(prompt).ids
    assert ids==[6023]*63==tok.encode(prompt,add_special_tokens=False).ids
    assert tok.decode(ids)==prompt
    return dict(tokenizers=tokenizers.__version__,text_sha256=digest(prompt.encode()),tokens=len(ids),
                unique_ids=sorted(set(ids)),requests=25,declared_input=64*25,encoded_input=len(ids)*25,
                planned_output=128*25,declared_total=(64+128)*25,observed_generated_tokens=None)


def notebook(nb,other):
    def saved(cells):
        return [c['outputs'] for c in cells if c.get('outputs')]
    assert saved(nb)==saved(other) and len(saved(nb))==12
    def text(i):
        return ''.join(''.join(o.get('text',o.get('data',{}).get('text/plain',[]))) for o in nb[i]['outputs'])
    def code(i):
        return ''.join(nb[i]['source'])
    assert "eos_token': '<|endoftext|>'" in text(5) and "pad_token': '<|endoftext|>'" in text(5)
    assert 'response["input_ids"] + [tokenizer.pad_token_id]' in code(6)
    assert 'labels = labels[:MAX_LENGTH]' in code(6) and 'MAX_LENGTH = 384' in code(6)
    assert '<|endoftext|>' in text(8) and '<|endoftext|>' in text(9)
    assert 'num_rows: 3729' in text(7) and 'r=8,' in code(15)
    assert 'output_dir="./output/Qwen1.5"' in code(19)
    assert 'callbacks=[swanlab_callback]' in code(22)
    assert 'checkpoint-100 already exists' in text(23)
    html = ''.join(''.join(o.get('data',{}).get('text/html',[])) for o in nb[23]['outputs'])
    assert '134/699' in html
    cfg = read(HERE/'config.json')
    h,d,n=(cfg[k] for k in ('hidden_size','intermediate_size','num_hidden_layers'))
    assert (h,d,n)==(4096,11008,32) and cfg['num_attention_heads']==cfg['num_key_value_heads']
    matrices = re.findall(r'\((\w+_proj)\): Linear\(in_features=(\d+), out_features=(\d+)',text(11))
    assert len(matrices)==7 and all('"'+name+'"' in code(15) for name,_,_ in matrices)
    counts={name:8*n*(int(a)+int(b)) for name,a,b in matrices}
    assert sum(counts.values())==8*n*(4*2*h+3*(h+d))==19_988_480
    assert 'trainable params: 19,988,480' in text(17)
    return dict(identical_output_groups=len(saved(nb)),rows=3729,progress=[134,699],
                image_603_transcription=[605,750],lora=counts,trainable=sum(counts.values()))


def main():
    assert __debug__
    c = Corpus()
    docs = {Path(p).name:c.document(repo,p).decode('utf-8-sig') for repo,p in c.documents
            if repo==SELF and p.startswith('models/Qwen1.5/') and p.endswith(('.md','.py','.ipynb'))}
    assert len(docs)==11
    def doc(num,ext='md'):
        raw, = [v for n,v in docs.items() if n.startswith('0'+str(num)+'-') and n.endswith('.'+ext)]
        return raw
    assert 'self.model.generate(model_inputs.input_ids,max_new_tokens=512)' in doc(2)
    for i in (3,5):
        assert 'Qwen1.5 Chatbot' in doc(i) and 'max_length = st.slider(' in doc(i)
        assert 'model.generate(model_inputs.input_ids, max_new_tokens=512)' in doc(i)
    assert 'images/Qwen2-Web2.png' in doc(3) and 'Qwen1.5-7B-Chat-GPTQ-Int4' in doc(5)
    assert 'callbacks=[swanlab_callback]' in doc(8) and 'output_dir="./output/DeepSeek"' in doc(8)
    files,tok,ids = primary()
    cpu = benchmark(doc(7),docs['benchmark_throughput.py'],tok)
    notes = notebook(json.loads(doc(8,'ipynb'))['cells'],json.loads(docs['Qwen1.5-7B-Chat Lora.ipynb'])['cells'])
    report = c.review(STEM+'.jsonl',PREVIOUS)
    assert [r['representative'] for r in report['images']]==[592,593,595,598,600,601,603,604,605]
    assert report['progress']['paths']==663 and report['progress']['outside']==1443
    report.update(script=digest(Path(__file__).read_bytes()),files=files,token_ids=ids,notebook=notes,cpu=cpu)
    (MAN/(STEM+'.json')).write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    print(cpu,report['progress']['by_repository'][SELF])


if __name__=='__main__':
    main()
