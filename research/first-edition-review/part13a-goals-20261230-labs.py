"""Compare the four Lab23 paths with the on-page replay and run the standalone listings."""
from pathlib import Path
from tempfile import TemporaryDirectory
from importlib import import_module
from random import Random
import codecs
import json
import math
import re
import subprocess
import sys
from part11_proof import HERE,ROOT,digest,read,run,save,sha

PAGE='docs/zh-cn/course/13-inference-deployment/request-lifecycle.md'
SELF=Path(__file__).resolve()
READER=import_module('part13-reader-replay-20261230')
REPORT='labs/23-language-generation/validation/default/report.json'
HF=HERE/'part13-generation-cpu-20261230.json'


def verify_rows(d):
    names=['greedy','base','filtered','truncated']
    assert set(names)==d['sampling'].keys()
    program="""import {traceStep} from './docs/.vitepress/theme/utils/request-trace.mjs';
    const show=k=>Array.from({length:traceStep(k,1).count},(_,i)=>traceStep(k,i+1))
    console.log(JSON.stringify(Object.fromEntries(['greedy','base','filtered','truncated'].map(k=>[k,show(k)]))))"""
    actual=json.loads(subprocess.check_output(['node','--input-type=module','-e',program],cwd=ROOT))
    vocab=d['local_vocabulary']
    assert vocab==['我','学','用','AI','。','你','<EOS>']
    cases={}
    for k in names:
        trial=d['sampling'][k]
        stream=Random(trial['seed'])
        assert trial['seed']==7 and trial['prompt']==['我']
        prefix=[d['bos_context_sentinel'],'我']
        picked=[]
        steps=[]
        for i,(row,view) in enumerate(zip(trial['trace'],actual[k],strict=True)):
            assert row['step']==i and row['prefix']==prefix==view['prefix']
            assert view['step']==i+1 and view['count']==len(trial['trace'])
            raw,final=[row['probabilities'][p] for p in ('raw','final')]
            assert all(len(a)==7 for a in [raw,final,row['logits']])
            def near(a,b):return abs(a-b)<1e-12
            assert near(sum(raw),1) and near(sum(final),1)
            for j in range(7):
                assert near(raw[j],math.exp(row['logits'][j])) and near(raw[j],view['distribution'][j])
                assert near(final[j],view['selection'][j])
            u=row['uniform_draw']
            assert view['draw']==u
            if trial['greedy']:
                assert u is None and view['interval'] is None
                selected=raw.index(max(raw))
                bounds=None
            else:
                assert stream.random()==u
                selected=next(v for v in range(7) if u<sum(final[:v+1]))
                bounds=[sum(final[:selected]),sum(final[:selected+1])]
                assert all(near(x,y) for x,y in zip(bounds,view['interval'],strict=True))
            picked.append(selected)
            assert view['picked']==picked and view['selected']==row['selected_id']==selected
            assert view['token']==row['selected_token']==vocab[selected] and near(view['raw'],raw[selected])
            visible=''.join(vocab[j] for j in picked if j!=6)
            reason='遇到 EOS' if selected==6 else '用完新增预算' if i+1==trial['max_new_tokens'] else '继续'
            assert reason==view['status'] and visible==view['visible']
            assert (reason=='继续')==(i+1<len(trial['trace']))
            steps.append(dict(prefix=list(prefix),ids=list(picked),token=vocab[selected],raw=raw[selected],
                              visible=visible,status=reason,draw=u,bounds=bounds))
            prefix.append(vocab[selected])
        assert trial['generated_ids']==picked and visible==trial['new_text'] and '我'+visible==trial['full_text']
        assert trial['stop_reason']==('eos' if selected==6 else 'max_new_tokens')
        cases[k]=steps
    assert [len(x) for x in cases.values()]==[4,12,4,2]
    return cases


def run_code():
    blocks=re.findall(r'^```python\n(.*?)^```$',(ROOT/PAGE).read_text('utf8'),re.M|re.S)
    assert len(blocks)==6
    checked=read(HF)
    assert checked['page']==digest(ROOT/PAGE) and checked['driver']==digest(HF.with_suffix('.py'))
    assert checked['code']==[sha(x.encode()) for x in blocks[:4]] and checked['released']
    assert checked['stop']==[False,True,False,True]
    with TemporaryDirectory(prefix='request-trace-') as d:
        top=Path(d)
        archive,files=READER.bundle(READER.BOOK)
        file=top/REPORT
        file.parent.mkdir(parents=True)
        file.write_bytes(files[REPORT])
        trace=read(file)
        cases=verify_rows(trace)
        lines=run(top,'-S','-c',blocks[4]).splitlines()
        expect=[]
        for k in ('greedy','truncated','base'):
            trial=trace['sampling'][k]
            expect.append(f"{k} {trial['generated_ids']} {trial['new_text']} {trial['stop_reason']}")
        expect+=['greedy的逐步记录：']+[f"{x['step']} {x['prefix']} {x['selected_id']} {x['selected_token']}"
                                  for x in trace['sampling']['greedy']['trace']]
        assert lines==expect and file.read_bytes()==files[REPORT]
        decoded=run(top,'-S','-c',blocks[5]).splitlines()
        assert decoded==["''","'你'",'\ufffd'*2]
        for i in (1,2):
            dec=codecs.getincrementaldecoder('utf8')()
            raw='你'.encode()
            assert dec.decode(raw[:i])=='' and dec.decode(raw[i:],final=True)=='你'
            try:dec.decode(raw[:i],final=True)
            except UnicodeDecodeError:pass
            else:raise AssertionError('incomplete tail')
    assert not top.exists()
    save(SELF,dict(pin=READER.PIN,archive=archive,pages={PAGE:digest(ROOT/PAGE)},sources={REPORT:sha(files[REPORT])},
                   cases=cases,hf=digest(HF),listings=[sha(x.encode()) for x in blocks],lines=lines,decoded=decoded))


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    run_code()
