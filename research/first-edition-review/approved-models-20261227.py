"""Check the manual reading routes against the authored catalog and the actual staged pages."""
from collections import Counter
from importlib import import_module
from pathlib import Path
import re
import sys
from part17_reader_zip import ROOT,digest,read,write

SELF=Path(__file__).resolve()
PIN='6b86facae6bdee54e42aafbaf5b83c42a9050e67'
scope=import_module('lab-directory-20261226').qa.prior.scope
NOTE=SELF.with_suffix('.md')
PAGES=ROOT/'docs/.vitepress/theme/data/catalog.json'
GROUPS={
    'OpenAI': 'OpenAI ',
    'Claude': 'Claude',
    'Gemini': 'Gemini',
    'Gemma': 'Gemma',
    'Llama': 'Meta Llama',
    'Meta Muse': 'Meta Muse',
    'DeepSeek': 'DeepSeek',
    'Qwen': 'Qwen',
    'Kimi': 'Kimi',
    'MiMo': 'MiMo',
    'GLM': 'GLM',
    'MiniMax': 'MiniMax',
    '混元': 'Hunyuan',
    'Seed': 'Seed',
    'Mistral 与 Ministral': 'Mistral|Codestral|Magistral|Devstral',
    'Phi': 'Microsoft Phi',
    'SmolLM': 'SmolLM /',
    'SmolVLM': 'SmolVLM',
    'OLMo': 'OLMo|Ai2 OLMo',
    'Tülu': 'Ai2 Tülu',
    'Molmo': 'Ai2 Molmo',
    'Pythia': 'Pythia',
    'TinyStories': 'TinyStories',
    'Granite': 'IBM Granite',
    'Nemotron': 'NVIDIA Nemotron',
    '嵌入与重排': 'BGE',
    '偏好与奖励': 'LLM-Blender',
    '代码': 'BigCode',
    '数学': 'Qwen Math',
}


def main(work):
    site,=work.glob('pages-*')
    receipt=read(work/'build.json')
    assert receipt['source']==PIN and not receipt['uploaded'] and digest(site/'manifest.json')==receipt['manifest']
    root=site/'pages'
    articles={a['id']:a for a in read(PAGES) if a['kind']!='navigation'}
    ids={r['slug']:i for i,r in articles.items()}
    assert len(ids)==len(articles)==553
    lookup=scope.links_for(root,articles)
    direct={k:set().union(*(set(d[c]) for c in ['main','prior','related'])) for k,d in lookup.items()}
    md=NOTE.read_text('utf8')
    chosen={}
    allocation={}
    def locations(line):
        return [ids[key] for key in re.findall(r'\]\(\.\./\.\./docs/zh-cn/([^#)]+)\.md\)',line)]
    for line in md.splitlines():
        if line.startswith('| ') and '](../../docs/' in line:
            name=line.split('|')[1].strip()
            model,study,exercise=locations(line)
            assert name in GROUPS and name not in chosen and model not in allocation
            assert [articles[k]['kind'] for k in (model,study,exercise)]==['model','paper','lab']
            assert {study,exercise}<=direct[model] and {study,exercise}<=set(articles[model]['related'])
            chosen[name]=[model,study,exercise]
            allocation[model]=name
        if line.startswith('- **'):
            name=line.split('**')[1]
            assert name in chosen
            for model in locations(line):
                assert model not in allocation
                allocation[model]=name
    assert chosen.keys()==GROUPS.keys() and len(chosen)==29
    assert set(allocation)=={i for i,row in articles.items() if row['kind']=='model'} and len(allocation)==103
    sources={}
    routes=Counter()
    for model,name in allocation.items():
        page=articles[model]
        expected=next(k for k,tags in reversed(GROUPS.items()) if page['family'].startswith(tuple(tags.split('|'))))
        assert name==expected
        assert page['sourceChecked'] and page['sources']
        kinds={articles[key]['kind'] for key in direct[model]}
        assert {'lab','paper','course'}<=kinds,(model,kinds)
        for kind in kinds:
            routes[kind]+=1
        sources[model]=[name,page['sourceChecked'][:10],len(page['sources'])]
    counts=Counter(allocation.values())
    assert sum(v[2] for v in sources.values())==444
    return dict(program=digest(SELF),table=digest(NOTE),catalog=digest(PAGES),
                manifest=receipt['manifest'],private=PIN,representatives=chosen,
                sources=sources,counts=counts,modelsWithLinks=routes)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    report=main(Path(sys.argv[1]).resolve(strict=True))
    target=SELF.with_suffix('.json')
    if target.exists():
        assert read(target)==report
    else:
        write(target,report)
    print(len(report['representatives']),len(report['sources']),report['modelsWithLinks'])
