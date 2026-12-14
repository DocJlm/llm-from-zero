"""Compare the trainer inputs, label strings and model structure of the fixed Phi-4 material."""
import ast
from collections import Counter
from importlib import import_module
import json
from pathlib import Path
import re

from systems_image_batch import ImageBatch
from systems_media_evidence import ROOT, blob, digest, read

PRIOR='895f4c7b3c8c99eef22ec3afc23f59bba4439d1d58e91f6f7ab79672adbfbd19'
helper=import_module('self-oss-phi-20261214')
torch,hf,peft=helper.torch,helper.hf,helper.peft
section=helper.section
ROOT_MODEL=ROOT/'.references'/Path(__file__).stem/'phi-4'


def src(cells,i):
    return ''.join(cells[i]['source'])


def columns(code,trainer):
    tree=ast.parse(code)
    call,=[n for n in ast.walk(ast.parse(trainer)) if isinstance(n,ast.Call) and ast.unparse(n.func)=='GRPOTrainer']
    arg,=[item.value for item in call.keywords if item.arg=='reward_funcs']
    names=[item.id for item in arg.elts]
    allowed=set(names)|{'count_xml'}
    if 'correctness_reward_func' in names:
        allowed.add('extract_xml_answer')
    selected=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in allowed]
    assert {n.name for n in selected}==allowed
    ctx={'re':re,'print':lambda *s:None}
    exec(compile(ast.Module(body=selected,type_ignores=[]),'fixed-reward-functions','exec'),ctx)
    def run(text):
        return [ctx[n](prompts=[[dict(content='2+2')]],completions=[[dict(content=text)]],answer=['4'])[0]
                for n in names]
    return names,run


def rewards(batch):
    page=batch.document(r'models/phi4/06-.*\.md')
    nb=json.loads(batch.document(r'models/phi4/06-.*\.ipynb'))['cells']
    funcs,page_score=columns(section(page,192,259),section(page,303,315))
    active,nb_score=columns(src(nb,5),src(nb,9))
    assert active==['xmlcount_reward_func'] and funcs==[
        *active,'soft_format_reward_func','strict_format_reward_func','int_reward_func','correctness_reward_func']
    built='<reasoning>\nx\n</reasoning>\n<answer>\n4\n</answer>\n'
    cases={'right':built,'wrong':built.replace('4','5'),'two_lines':built.replace('x\n','x\ny\n'),
           'inline':built.replace('\n',''),'suffix':built+'abc','missing_lf':built[:-1],
           'bare':'4','bare_wrong':'5','decimal':built.replace('4','4.0')}
    result={}
    for k,text in cases.items():
        parts=page_score(text)
        single,=nb_score(text)
        assert parts[0]==single
        result[k]=dict(input=text,notebook=single,page_parts=parts,unweighted=sum(parts))
    assert [result[k]['unweighted'] for k in cases][:4]==[3.5,1.5,3.,3.]
    assert result['right']['notebook']==result['wrong']['notebook']==.5
    assert result['suffix']['notebook']==.494
    return dict(page=funcs,notebook=active,gold='4',cases=result)


def serialized(code):
    fragment=compile(section(code,27,36),'fixed-inner-format','exec')
    report={}
    for labels in [[],['oak'],['oak','ash'],['a"b'],[r'a\nb'],['oak','oak']]:
        items=[dict(entity_text=name,entity_label='tree',start=i*10) for i,name in enumerate(labels)]
        ctx={'entities':items}
        exec(fragment,ctx)
        output=ctx['entity_sentence']
        try:
            parsed=json.loads(output)
            status='single' if parsed.get('entity_text')==labels[0] else 'changed'
        except json.JSONDecodeError:
            status='invalid'
        assert json.loads(json.dumps({'output':output}))['output']==output
        fixed=json.dumps(items)
        assert json.loads(fixed)==items
        report[str(len(report))]=dict(input=items,inside=output,parsed=status,alternative=fixed)
    assert [r['parsed'] for r in report.values()]==['invalid','single','invalid','invalid','changed','invalid']
    return report


def official():
    head=read(ROOT_MODEL/'head.json')
    assert head['id']=='microsoft/phi-4' and head['sha']=='2db69c1c3e91a05d2c64a3185acfbaf36f744e25'
    proof=dict(repo=head['id'],revision=head['sha'],license_reported=head['cardData']['license'],
               metadata=digest((ROOT_MODEL/'head.json').read_bytes()),files={})
    for f in ['config.json','generation_config.json','model.safetensors.index.json','tokenizer_config.json','LICENSE']:
        x,=[x for x in head['siblings'] if x['rfilename']==f]
        raw=(ROOT_MODEL/f).read_bytes()
        assert blob(raw)==x['blobId'] and len(raw)==x['size']
        proof['files'][f]=digest(raw)
    tokens=read(ROOT_MODEL/'tokenizer_config.json')
    cfg=read(ROOT_MODEL/'config.json')
    gen=read(ROOT_MODEL/'generation_config.json')
    ids=[100257,100265,100266,100349]
    proof['special']={i:tokens['added_tokens_decoder'][str(i)]['content'] for i in ids}
    assert cfg['eos_token_id']==100265 and gen['eos_token_id']==[100257,100265]
    assert cfg['pad_token_id']==gen['pad_token_id']==100349
    assert tokens['eos_token']==proof['special'][100265] and tokens['pad_token']==proof['special'][100349]
    assert tokens['chat_template'].count('<|im_sep|>')==4
    proof.update(generation_eos=gen['eos_token_id'],generation_pad=gen['pad_token_id'],model_eos=cfg['eos_token_id'])
    return proof


def adapters(batch,ner):
    page=batch.document(r'models/phi4/04-.*\.md')
    nb=json.loads(batch.document(r'models/phi4/04-.*\.ipynb'))['cells']
    assert r'system\n' in page and 'system<|im_sep|>' in src(nb,7) and '<|im_start|><im_sep>' in ner
    assert 'save_steps=100' in src(nb,20) and 'checkpoint-300' in src(nb,24)
    params=[helper.options(section(page,166,173)),helper.options(src(nb,16))]
    nodes=ast.parse(section(ner,140,151)).body
    vardict={x.targets[0].id:ast.literal_eval(x.value) for x in nodes[:-1]}
    ner_params={kw.arg:vardict[kw.value.id] if isinstance(kw.value,ast.Name) else ast.literal_eval(kw.value)
                for kw in nodes[-1].value.keywords if kw.arg!='task_type'}
    assert ner_params['target_modules']==params[0]['target_modules'] and ner_params['r']==64
    log=''.join(''.join(o.get('text',[])) for o in nb[18]['outputs'])
    assert '7,372,800' in log and '14,666,880,000' in log
    results={}
    for key,options in zip(['guide_if_wrapped','notebook','ner'],[*params,dict(ner_params,task_type='CAUSAL_LM')],strict=True):
        with torch.device('meta'):
            model=hf.Phi3ForCausalLM(hf.Phi3Config.from_json_file(ROOT_MODEL/'config.json'))
            assert set(model.state_dict())==set(read(ROOT_MODEL/'model.safetensors.index.json')['weight_map'])
            tuned=peft.get_peft_model(model,peft.LoraConfig(**options))
            assert all(x.is_meta for x in tuned.parameters())
            suffixes=Counter(n.split('.')[-1] for n in tuned.base_model.targeted_module_names)
            trainable,total=tuned.get_nb_trainable_parameters()
            assert sorted(suffixes.values())==[40,40]
            for name in tuned.base_model.targeted_module_names:
                layer=tuned.base_model.model.get_submodule(name)
                assert layer.get_delta_weight('default').shape==layer.get_base_layer().weight.shape
            results[key]=dict(config=options,modules=suffixes,elements=trainable,total=total)
    assert results['notebook']['total']==14666880000
    assert [r['elements'] for r in results.values()]==[10649600,7372800,85196800]
    return results


if __name__=='__main__':
    batch=ImageBatch(__file__,'self-oss-phi-20261214',PRIOR,[*range(942,956),*range(957,964),966])
    ner=batch.document(r'models/phi4/05-.*\.py')
    proof=official()
    proof.update(rewards=rewards(batch),inner_json=serialized(ner),adapters=adapters(batch,ner),
                 helper=digest(Path(helper.__file__).read_bytes()),peft_wheel=helper.SHA,device='meta',
                 torch=torch.__version__,transformers=hf.__version__,peft=peft.__version__,
                 loaded_weights=False,trained=False)
    batch.finish(proof,expected_unique=22)
