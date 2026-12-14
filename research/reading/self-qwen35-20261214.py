"""Exercise Qwen3.5 preprocessing and detect truncation with a deterministic CPU tokenizer."""
import json
from pathlib import Path
import ast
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
                       'self-qwen2vl-20261214.jsonl', 'self-qwen25-20261214.jsonl',
                       'self-qwen2-20261214.jsonl','self-qwen3vl-20261214-motion.jsonl',
                       'self-qwen3vl-20261214.jsonl']



HERE = ROOT/'.references'/STEM
REV = '851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a'
REPO = 'Qwen/Qwen3.5-4B'


def primary():
    head = read(HERE/'head.json')
    assert head['sha']==REV and head['id']==REPO
    table = {r['rfilename']:r for r in head['siblings']}
    files = {}
    for n in ['config.json','chat_template.jinja','tokenizer.json','tokenizer_config.json','LICENSE']:
        raw = (HERE/n).read_bytes()
        assert len(raw)==table[n]['size']
        if 'lfs' in table[n]:
            assert digest(raw)==table[n]['lfs']['sha256']
        else:
            assert blob(raw)==table[n]['blobId']
        files[n]=dict(sha256=digest(raw),git_object=table[n]['blobId'],bytes=len(raw),
                      url=f'https://huggingface.co/{REPO}/resolve/{REV}/{n}')
    tok = tokenizers.Tokenizer.from_file(str(HERE/'tokenizer.json'))
    cfg=read(HERE/'config.json')['text_config']
    assert cfg['layer_types']==(['linear_attention']*3+['full_attention'])*8
    assert files['chat_template.jinja']['sha256']=='a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715'
    assert files['tokenizer.json']['sha256']=='5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42'
    template=ImmutableSandboxedEnvironment(trim_blocks=True,lstrip_blocks=True).from_string(
        (HERE/'chat_template.jinja').read_text('utf8'))
    return files,tok,template


def check(code,tok,template):
    # Reviewed notebook cell only. Use a stand-in for the template call, no SDK or model.
    class Template:
        def apply_chat_template(self,messages,*,tokenize,add_generation_prompt,enable_thinking,return_dict):
            assert tokenize and not enable_thinking and not return_dict
            s=template.render(messages=messages,add_generation_prompt=add_generation_prompt,
                              enable_thinking=enable_thinking)
            ids=tok.encode(s,add_special_tokens=False).ids
            trace.append(ids)
            return ids
    assert digest(code.encode())=='26e8094dec2938df564795b58b385ad66f9d5bfde5f70703efb6f67659ecd42c'
    def make(replace):
        tree=ast.parse(code)
        if replace:
            sys,=[v for v in tree.body[0].body if isinstance(v,ast.Assign) and v.targets[0].id=='SYS']
            sys.value.value='只报书架号。'
        ctx={'__builtins__':{'len':len},'tokenizer':Template()}
        exec(compile(tree,'reviewed-cell-10','exec'),ctx)
        return ctx['process_func']
    original,fixture=make(False),make(True)
    def run(user,reply,process=fixture):
        trace.clear()
        row=process(dict(instruction=user,input='',output=reply))
        prompt,full=trace
        n=len(prompt)
        tail=full[n:]
        labels=row['labels']
        assert labels==([-100]*n+tail)[:1024]
        assert row['attention_mask']==[1]*len(labels)
        actual=[v for v in labels if v!=-100]
        return dict(prompt=n,full=len(full),prefix_matches=full[:n]==prompt,
                    recomposed_matches=row['input_ids']==full[:1024],supervised=actual,
                    retained_end=248046 in actual,nonignored=len(actual),
                    prefix_sha256=digest(json.dumps(prompt).encode()),full_sha256=digest(json.dumps(full).encode()))
    trace=[]
    q='雨伞在哪？'
    tests=dict(original=run(q,'甲12',original),plain=run(q,'甲12'),empty=run(q,''),
               spaces=run(q,'  甲12  '),literal=run(q,'旧标记</think>甲12'))
    assert tests['plain']==tests['spaces']
    assert tests['plain']['prompt']==25
    assert tests['empty']['supervised']==[248046,198]
    assert not tests['literal']['prefix_matches'] and not tests['literal']['recomposed_matches']
    target=[96927,16,17,248046,198]
    assert tests['original']['supervised']==tests['plain']['supervised']==target
    for n in range(997,1004):
        item=run('书'*n,'甲12')
        assert item['prefix_matches'] and item['recomposed_matches'] and item['prompt']==n+22
        assert item['supervised']==target[:max(0,1024-(n+22))]
        tests[str(n)]=item
    return tests


def main():
    c=Corpus()
    def doc(num,ext='.md'):
        p,=[p for repo,p in c.documents if repo==SELF and p.startswith(f'models/Qwen3.5/0{num}-') and p.endswith(ext)]
        return c.document(SELF,p).decode('utf-8-sig')
    assert all(s in doc(1) for s in ('--max-model-len 4096','6.3 tokens/s','235,706 tokens','286.39 s'))
    assert all(s in doc(2) for s in ('--context-length 4096','87.62','86.93'))
    cells=json.loads(doc(3,'.ipynb'))['cells']
    assert len(cells)==29 and not any(t.get('outputs') for t in cells)
    code=''.join(cells[10]['source'])
    assert code in doc(3) and 'checkpoint-702' in ''.join(cells[26]['source'])
    files,tok,template=primary()
    tests=check(code,tok,template)
    report=c.review(STEM+'.jsonl',PREVIOUS)
    assert [v['representative'] for v in report['images']]==[761,762,763,764]
    assert report['progress']['paths']==791 and report['progress']['outside']==1315
    assert report['progress']['by_repository'][SELF]==184
    report.update(script=digest(Path(__file__).read_bytes()),files=files,revision=REV,model=REPO,
                  tokenizers=tokenizers.__version__,jinja=jinja2.__version__,tests=tests)
    (MAN/(STEM+'.json')).write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    print(tests['original'],[tests[str(i)]['nonignored'] for i in range(997,1004)],report['progress']['outside'])


if __name__=='__main__':
    main()
