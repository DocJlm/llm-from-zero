"""Check Qwen handoffs, notebook values, prompt path and parameter arithmetic."""
import json
from pathlib import Path
import ast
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
                       'self-qwen-audio-20261214.jsonl']



HERE = ROOT/'.references'/STEM
REV = '93a65d34827a3cc269b727e67004743b723e2f83'


def primary():
    head = read(HERE/'head.json')
    assert head['sha']==REV and head['id']=='Qwen/Qwen-7B-Chat'
    table = {r['rfilename']:r for r in head['siblings']}
    files = {}
    for n in ['config.json','generation_config.json','modeling_qwen.py','tokenization_qwen.py','qwen.tiktoken','LICENSE']:
        b = (HERE/n).read_bytes()
        assert len(b)==table[n]['size'] and blob(b)==table[n]['blobId']
        files[n]=dict(sha256=digest(b), bytes=len(b),url=f'https://huggingface.co/Qwen/Qwen-7B-Chat/resolve/{REV}/{n}')
    code = (HERE/'modeling_qwen.py').read_text('utf-8-sig')
    assert 'outputs = self.generate(' in code and 'return super().generate(' in code
    assert 'ff_dim_in = config.intermediate_size // 2' in code
    assert 'self.c_attn = nn.Linear(config.hidden_size, 3 * self.projection_size)' in code
    config = read(HERE/'config.json')
    v,h,d,i = (config[k] for k in ['vocab_size','hidden_size','num_hidden_layers','intermediate_size'])
    assert config['no_bias'] and not config['tie_word_embeddings']
    assert h==config['num_attention_heads']*config['kv_channels']==4096
    assert (v,d,i)==(151936,32,22016)
    vocab = len((HERE/'qwen.tiktoken').read_bytes().splitlines())+3+205
    assert vocab==151851 and 'range(205)' in (HERE/'tokenization_qwen.py').read_text('utf8')
    assert read(HERE/'generation_config.json')['max_new_tokens']==512
    wide = i//2
    base = 2*v*h+h+d*(4*h*h+3*h*wide+5*h)
    lora = 8*d*(6*h+3*(wide+h))
    bottleneck = 1024
    prompt = 10*h+2*h*bottleneck+bottleneck**2+2*bottleneck+h
    assert (base,lora,prompt)==(7721324544,17891328,9484288)
    return files,dict(vocab=vocab,embedding_rows=v,base=base,rank8=lora,prompt_mlp=prompt)


def notebook(data):
    cells = json.loads(data)['cells']
    def body(i):
        return ''.join(cells[i]['source'])
    def output(i):
        return ''.join(''.join(o.get('text',o.get('data',{}).get('text/plain',[]))) for o in cells[i]['outputs'])
    assert 'vocab_size=151851' in output(5) and 'num_rows: 3729' in output(7)
    assert 'MAX_LENGTH = 384' in body(6) and '[-100]' in body(6)
    assert '<|im_end|><|im_start|>assistant' in ast.literal_eval(output(8))
    target = ast.literal_eval(output(9))
    assert target.startswith('<|im_start|>assistant\n') and target.endswith('<|im_end|>\n<|endoftext|>')
    names = output(14).splitlines()
    assert len(names)==len(set(names))==259
    selected = [name for name in names if name.endswith(('.c_attn.weight','.c_proj.weight','.w1.weight','.w2.weight'))]
    assert len(selected)==160 and sum(name.endswith('.c_proj.weight') for name in selected)==64
    assert '17,891,328' in output(18) and '7,739,215,872' in output(18)
    assert all(w in body(20) for w in ['per_device_train_batch_size=8','gradient_accumulation_steps=2','num_train_epochs=3'])
    assert 'global_step=699' in output(22) and "'epoch': 2.99" in output(22)
    html = ''.join(cells[22]['outputs'][1]['data']['text/html'])
    assert "value='699' max='699'" in html and 'Epoch 2/3' in html
    values = re.findall(r'<td>(.*?)</td>',html)
    assert len(values)==138
    series = [(int(x),float(y)) for x,y in zip(values[::2],values[1::2])]
    assert [i for i,v in series] == list(range(10,700,10))
    assert series[0]==(10,3.4047) and min(series,key=lambda z:z[1])==series[-1]==(690,1.5621)
    assert 'Assistant: ' in body(23) and 'model.chat(' in body(24)
    assert (3729+7)//8//2*3==699
    return dict(parameter_names=len(names),target_weights=len(selected), loss_rows=len(series),
                first=series[0],last=series[-1], progress=[699,699],epoch=2.99,
                saved_training_loss=float(re.search(r'training_loss=([0-9.]+)',output(22))[1]))


def main():
    c = Corpus()
    docs = {Path(p).name:c.document(repo,p) for repo,p in c.documents if repo==SELF and
            re.fullmatch(r'models/Qwen/0[1-7]-[^/]+\.(md|py|ipynb)',p)}
    assert len(docs)==10
    def doc(num,ext='md'):
        raw, = [v for n,v in docs.items() if n.startswith('0'+str(num)+'-') and n.endswith('.'+ext)]
        return raw.decode('utf-8-sig')
    assert 'GenerationConfig' in doc(2) and 'temperature if temperature else 0.95' in doc(2)
    assert ' 13 ' in doc(3) and 'return_source_documents=True' in doc(7)
    assert 'peft==0.4.0' in doc(4) and 'transformers==4.35.2' in doc(4)
    for i in [4,5]:
        script = doc(i,'py')
        assert script.index('model = get_peft_model(')<script.index('trainer.train()')<script.index('model.chat(')
    assert all(token in doc(5,'py') for token in ['num_virtual_tokens=10','encoder_num_layers=5',
                                                 'encoder_hidden_size=1024','PromptEncoderReparameterizationType.MLP'])
    assert '"stage": 2' in doc(6) and 'get_peft_model(' not in doc(6)
    files,counts = primary()
    saved = notebook(doc(4,'ipynb'))
    run = read(HERE/'cpu.json')
    assert run['driver']==digest((D/(STEM+'-cpu.py')).read_bytes())
    assert (run['transformers'],run['peft'],run['accelerate'])==('4.35.2','0.4.0','0.20.3')
    full,lora,prompt = run['trials']
    for t in [full,lora]:
        assert t['lengths']==[4]*4 and not t['chat_same_as_initial'] and t['max_chat_generate_difference']==0
    assert prompt['lengths']==[14,4,14,4] and prompt['chat_same_as_initial']
    assert prompt['max_chat_generate_difference']>0 and prompt['encoder_layers'].count('Linear')==3
    report = c.review(STEM+'.jsonl', PREVIOUS)
    assert [r['representative'] for r in report['images']]==list(range(582,590))
    assert report['progress']['paths']==654 and report['progress']['outside']==1452
    report.update(script=digest(Path(__file__).read_bytes()),files=files,parameter_counts=counts,
                  notebook=saved,cpu=run,cpu_sha256=digest((HERE/'cpu.json').read_bytes()))
    (MAN/(STEM+'.json')).write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    print(saved,report['progress']['by_repository'][SELF])


if __name__=='__main__':
    main()
