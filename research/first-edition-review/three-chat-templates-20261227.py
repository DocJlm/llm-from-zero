"""Compare message rendering and character ranges. No tokenizer, weights, API or generation."""
from datetime import date,timedelta
from hashlib import sha256
from importlib import import_module,metadata
import json
from pathlib import Path
from transformers.utils import chat_template_utils as render
from part17_reader_zip import HERE,read,write,digest

SELF=Path(__file__).resolve()
TEXTS=import_module('model-texts-20261227')
REPORT=TEXTS.SELF.with_suffix('.json')
MESSAGES=[dict(role='user',content='乘二，3'),dict(role='assistant',content='6'),
          dict(role='user',content='加一'),dict(role='assistant',content='7')]
SYSTEM=dict(role='system',content='只答数字')
DATES=['2024-03-01','2025-03-01','2025-01-01','2100-03-01','2000-03-01']
EFFORTS=['none','high']


def source(i,side,name):
    info=read(REPORT)['pairs'][str(i)+'/'+name][side]
    f=TEXTS.CACHE/str(i)/side/name
    raw=f.read_bytes() if f.exists() else TEXTS.download(info['url'],info['size'])
    assert sha256(raw).hexdigest()==info['sha256']
    return raw.decode('utf8')


def trial(i,side):
    template=source(i,side,'chat_template.jinja')
    cfg=json.loads(source(i,side,'tokenizer_config.json'))
    assert (cfg['bos_token'],cfg['eos_token'])==('<s>','</s>')
    assert ('response_template' in cfg)==(side=='later')
    explicit={}
    inputs=[]
    def run(use_system,effort,day):
        today=date.fromisoformat(day)
        yesterday=(today-timedelta(days=1)).isoformat()
        content=([SYSTEM] if use_system else [])+MESSAGES
        (text,),(spans,)=render.render_jinja_template([content],chat_template=template,
                  return_assistant_tokens_mask=True,bos_token=cfg['bos_token'],eos_token=cfg['eos_token'],
                  strftime_now=today.strftime,reasoning_effort=effort)
        markers=[text.count(s) for s in ('{today}','{yesterday}',day,yesterday)]
        assert markers==([0,0,0,0] if use_system else [1,1,0,0] if side=='old' else [0,0,1,1])
        assert [text[a:b] for a,b in spans]==(['6</s>','7</s>'] if side=='later' else [])
        setting='"reasoning_effort": "'+effort+'"'
        assert text.count(setting)==(0 if i==8 else 1)
        inputs.append(dict(explicit=use_system,effort=effort,day=day,characters=len(text),
                     hash=sha256(text.encode()).hexdigest(),dateCounts=markers,spans=[list(s) for s in spans]))
        return text
    for effort in EFFORTS:
        explicit[effort]=run(True,effort,DATES[0])
    assert (explicit['none']==explicit['high'])==(i==8)
    defaults=[run(False,'none',day) for day in DATES]
    assert len(set(defaults))==(1 if side=='old' else len(DATES))
    return inputs,explicit,defaults


def main():
    assert metadata.version('transformers')=='4.57.3'
    records=read(TEXTS.LIST)['records']
    items=[]
    for i in (8,9,10):
        a,b=[trial(i,side) for side in ('old','later')]
        assert a[1]==b[1]
        for before,after,day in zip(a[2],b[2],DATES,strict=True):
            prev=(date.fromisoformat(day)-timedelta(days=1)).isoformat()
            assert before.replace('{today}',day).replace('{yesterday}',prev)==after
        entry=dict(repo=records[i]['repo'],original=records[i]['old'],revised=records[i]['later'],
                   settingChangesPrompt=a[1]['none']!=a[1]['high'],old=a[0],later=b[0])
        print(entry['repo'],entry['settingChangesPrompt'],entry['later'][0]['spans'])
        items.append(entry)
    record=dict(program=digest(SELF),inputs=digest(REPORT),directory=digest(TEXTS.LIST),
                versions={s:metadata.version(s) for s in ('transformers','jinja2')},
                render=digest(Path(render.__file__)),dateCountsOrder=['literalToday','literalYesterday','today','yesterday'],
                total=sum(len(x['old'])+len(x['later']) for x in items),messages=MESSAGES,system=SYSTEM,
                positions='unicode character offsets, start inclusive, end exclusive',
                tokenized=False,modelLoaded=False,records=items)
    out=SELF.with_suffix('.json')
    if not out.exists():write(out,record)
    assert read(out)==record


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    main()
