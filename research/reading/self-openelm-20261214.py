"""Check OpenELM widths, reported LoRA counts, schedule and tied-output control."""
import json
from pathlib import Path
import math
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
                       'self-minimax-m2-20261214.jsonl']



HERE = ROOT/'.references'/STEM
HF = 'apple/OpenELM-3B-Instruct'
REV = '8288250ae190b81ed7ad515ea661e880b9cde2ba'


def inputs():
    head = read(HERE/'head.json')
    assert head['sha'] == REV and head['id'] == HF
    meta = {t['rfilename']:t for t in head['siblings']}
    mirror = {t['Path']:t for t in read(HERE/'mirror'/'tree.json')['Data']['Files']}
    files = {}
    for name in ['config.json','configuration_openelm.py','modeling_openelm.py','model.safetensors.index.json',
                 'README.md','LICENSE','generation_config.json']:
        raw = (HERE/name).read_bytes()
        assert len(raw) == meta[name]['size'] and blob(raw)==meta[name]['blobId']
        info = dict(sha256=digest(raw), bytes=len(raw), url=f'https://huggingface.co/{HF}/resolve/{REV}/{name}')
        if name in ('config.json','configuration_openelm.py','modeling_openelm.py','model.safetensors.index.json'):
            assert info['sha256']==mirror[name]['Sha256'] and len(raw)==mirror[name]['Size']
            info['modelscope'] = mirror[name]['Revision']
        files[name] = info
    model = (HERE/'modeling_openelm.py').read_text('utf8')
    assert 'inputs_embeds = self.token_embeddings(input_ids)' in model
    assert 'hidden_states, weight=self.transformer.token_embeddings.weight' in model
    assert 'shift_labels = labels[..., 1:]' in model
    return files


def shapes(probe):
    cfg = read(HERE/'config.json')
    h,r,d = cfg['model_dim'],32,cfg['head_dim']
    assert cfg['normalize_qk_projections'] and cfg['ffn_with_glu'] and cfg['share_input_output_layers']
    base = cfg['vocab_size']*h+h
    train = r*(cfg['vocab_size']+h)
    splits = []
    records = probe['counts']['shapes']
    assert len(records) == cfg['num_transformer_layers'] == 36
    for i,(q,k,f) in enumerate(records):
        assert q==d*cfg['num_query_heads'][i] and k==d*cfg['num_kv_heads'][i]
        assert f%256==0 and abs(f-cfg['ffn_multipliers'][i]*h)<=128
        base += h*(2*q+2*k+3*f) + 2*h + 2*d
        cost = r*(4*h+2*q+2*k+3*f)
        train += cost
        splits.append(cost)
    assert probe['counts'] == dict(shapes=records,base=base,total=base+train,trainable=train,trainable_tensors=290)
    assert (base,train)==(3036647424,45883392)
    return dict(per_layer=splits, embeddings=r*(cfg['vocab_size']+h), kv_bytes_per_token_bf16=4*sum(k for q,k,f in records))


def saved(nb):
    cells = json.loads(nb)['cells']
    def source(i):
        return ''.join(cells[i]['source'])
    def output(i):
        return ''.join(''.join(o.get('data',{}).get('text/plain',o.get('text',[]))) for o in cells[i]['outputs'])
    assert "['en_instruction']" in source(1) and '<sep>' in source(1) and 'MAX_LENGTH = 384' in source(1)
    assert 'os.listdir(' in source(2) and 'num_rows: 52002' in output(2)
    for name in ['token_embeddings','qkv_proj','out_proj','proj_1','proj_2']:
        assert name in source(3) and name in output(4)
    assert 'r=32' in source(3) and 'lora_alpha=32' in source(3) and 'lora_dropout=0.1' in source(3)
    assert '45,883,392' in output(5) and '3,082,530,816' in output(5)
    assert all(t in source(6) for t in ['num_train_epochs=0.87','per_device_train_batch_size=8',
                                       'gradient_accumulation_steps=4','save_steps=600'])
    assert source(8).strip()=='trainer.train()' and cells[8]['execution_count'] is None and not cells[8]['outputs']
    per_epoch = math.ceil(52002/8)//4
    assert math.ceil(.87*per_epoch)==1414
    return dict(saved_rows=52002, planned_single_process=1414, updates_per_full_epoch=per_epoch,
                training_output_saved=False)


def main():
    c = Corpus()
    docs = {Path(p).name:c.document(repo,p) for repo,p in c.documents
            if repo==SELF and p.startswith('models/OpenELM/') and p.endswith(('.md','.ipynb'))}
    assert len(docs)==4
    api, = [b.decode('utf-8-sig') for name,b in docs.items() if name.startswith('01-')]
    article, = [b.decode('utf-8-sig') for name,b in docs.items() if name.startswith('02-') and name.endswith('.md')]
    assert 'max_length=384' in api and 'tokenizer.decode(generated_ids[0]' in api
    assert 'checkpoint-1200' in article and 'peft==0.11.1' in article and 'transformers==4.42.4' in article
    nb, = [b for name,b in docs.items() if name.endswith('.ipynb')]
    probe = read(HERE/'cpu.json')
    assert probe['driver']==digest((D/(STEM+'-cpu.py')).read_bytes())
    assert (probe['peft'],probe['transformers'],probe['accelerate'])==('0.11.1','4.42.4','0.33.0')
    a,b = probe['experiments']
    assert a['reload_equal'] and b['reload_equal'] and a['target']=='token_embeddings' and b['target']=='proj_1'
    assert max(a['merge_max_delta'][:2]) < 2e-6 < a['merge_max_delta'][2] and max(b['merge_max_delta'])<2e-6
    result = c.review(STEM+'.jsonl',PREVIOUS)
    assert [t['representative'] for t in result['images']]==[575,576]
    assert result['progress']['paths']==643 and result['progress']['outside']==1463
    result.update(script=digest(Path(__file__).read_bytes()), files=inputs(), notebook=saved(nb),
                  control=probe, cpu_sha256=digest((HERE/'cpu.json').read_bytes()), formula=shapes(probe))
    (MAN/(STEM+'.json')).write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    print(result['formula'], result['progress']['by_repository'][SELF])


if __name__=='__main__':
    main()
