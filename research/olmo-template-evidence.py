"""Render the fixed, fully-read template locally; no weights, tokenization or generation."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from jinja2 import Environment, StrictUndefined
from transformers import GenerationConfig

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():parser.error('output exists')
    manifest=json.loads((ROOT/'research/manifests/olmo-model-cards-supplement.json').read_text(encoding='utf8'))
    for row in manifest['sources']:
        assert sha256((ROOT/row['path']).read_bytes()).hexdigest()==row['sha256']
    base=ROOT/'.references/olmo-family/model-cards'
    template=Environment(undefined=StrictUndefined).from_string((base/'Olmo-3-32B-Think/chat_template.jinja').read_text(encoding='utf8'))
    cases={
        'default_system':([{'role':'user','content':'二加三是多少？'}],True),
        'explicit_system':([{'role':'system','content':'请给出简短答案。'},{'role':'user','content':'二加三是多少？'}],True),
        'complete_answer':([{'role':'user','content':'二加三是多少？'},{'role':'assistant','content':'<think>做一次加法。</think>五。'}],False),
        'tool_result_protocol':([{'role':'assistant','function_calls':'[{"name":"add","arguments":[2,3]}]'},
                                 {'role':'environment','content':'5'}],True),
    }
    rendered={name:template.render(messages=messages,add_generation_prompt=generate,eos_token='<|endoftext|>')
              for name,(messages,generate) in cases.items()}
    assert rendered['default_system'].endswith('<|im_start|>assistant\n<think>')
    assert 'You do not currently' not in rendered['default_system']
    assert 'You do not currently' in rendered['explicit_system']
    assert rendered['complete_answer'].endswith('五。<|endoftext|>')
    assert '五。<|im_end|>' not in rendered['complete_answer']
    assert '<|im_start|>environment\n5<|im_end|>' in rendered['tool_result_protocol']
    settings={}
    for model in ['Olmo-3-32B-Think','Olmo-3.1-32B-Think']:
        raw=json.loads((base/model/'generation_config.json').read_text(encoding='utf8'))
        config=GenerationConfig.from_dict(raw)
        settings[model]={key:getattr(config,key) for key in ['do_sample','temperature','top_p','max_new_tokens','use_cache']}
    assert settings['Olmo-3-32B-Think']['do_sample'] is False
    assert settings['Olmo-3.1-32B-Think']['do_sample'] is True
    result=dict(scope='Jinja text rendering plus GenerationConfig.from_dict only; no tokenizer, weights, inference or tool execution',
                source_files_verified=6,rendered=rendered,generation_settings=settings,
                note='GenerationConfig defaults use_cache=True here despite both model configs use_cache=False; no full model loading precedence claim.')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open('x',encoding='utf8') as out:json.dump(result,out,ensure_ascii=False,indent=2)
    print(json.dumps(dict(passed=True,cases=len(rendered),generation_settings=settings)))


if __name__=='__main__':main()
