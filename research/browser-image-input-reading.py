"""Actual keyboard disclosure and narrow-screen checks for chapter1601."""
import argparse
import importlib.util
import json
from pathlib import Path

spec=importlib.util.spec_from_file_location('driver',Path(__file__).with_name('browser-image-input-driver.py'))
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--phase',choices=['desktop','mobile'],required=True)
    phase=parser.parse_args().phase
    def call(label,args,script=None):return d.call(phase+'_'+label,args,script,False)
    def evaluate(label,script):return call(label,['eval','--stdin'],script)
    size=(1440,1000) if phase=='desktop' else (390,844)
    call('viewport',['set','viewport',*map(str,size)]);call('reload',['reload']);call('ready',['wait','#image-input-case'])
    call('snapshot',['snapshot','-i'])
    inventory=Path('research/browser-task-state-inventory.js').read_text(encoding='utf-8')
    initial=evaluate('initial',inventory);assert initial['url'].split('#')[0]==d.URL and len(initial['answers'])==6
    evaluate('top',"window.scrollTo({top:0,behavior:'instant'});location.href")
    call('intro_shot',['screenshot',str((d.OUT/(phase+'-intro.png')).resolve())])
    answers=[]
    for i in range(6):
        before=evaluate(f'answer_{i}_focus',f"(() => {{const e=document.querySelectorAll('.vp-doc details')[{i}],s=e.querySelector('summary');s.scrollIntoView({{block:'center',behavior:'instant'}});s.focus();return {{open:e.open,focused:document.activeElement===s}};}})()")
        assert before['focused']
        if before['open']:call(f'answer_{i}_close',['press','Space'])
        call(f'answer_{i}_open',['press','Space'])
        after=evaluate(f'answer_{i}_state',f"(() => {{const e=document.querySelectorAll('.vp-doc details')[{i}];return {{open:e.open,height:e.getBoundingClientRect().height,textLength:e.textContent.length}};}})()")
        assert after['open'] and after['height']>100;answers.append(after)
    call('open_answers_snapshot',['snapshot','-i'])
    now=evaluate('opened',inventory)
    assert now['mathCount']==36 and now['displayMath']==13 and not now['badMath'] and not now['mathErrors']
    assert now['rootWidth']==now['rootScrollWidth'] and not now['overlays']
    movements=[]
    for item in now['wide']:
        i=item['index'];selector=f"document.querySelectorAll('.vp-doc table,.vp-doc pre,.vp-doc .katex-display,.vp-doc .diagram-scroll')[{i}]"
        before=evaluate(f'wide_{i}_focus',f"(() => {{const e={selector};e.scrollLeft=0;e.scrollIntoView({{block:'center',behavior:'instant'}});e.focus();return {{focused:document.activeElement===e,left:e.scrollLeft}};}})()")
        assert before['focused'];call(f'wide_{i}_right',['press','ArrowRight'])
        after=evaluate(f'wide_{i}_after',f"(() => {{const e={selector};return {{focused:document.activeElement===e,left:e.scrollLeft}};}})()")
        assert after['focused'] and after['left']>before['left']
        movements.append(dict(item=item,before=before,after=after));evaluate(f'wide_{i}_restore',selector+'.scrollLeft=0')
    for name,selector in [('interactive',"document.querySelector('.image-input')"),('formula',"document.querySelectorAll('.katex-display')[4]"),('answer',"document.querySelectorAll('.vp-doc details')[4]")]:
        evaluate(name+'_position',f"(() => {{const e={selector};e.scrollIntoView({{block:'start',behavior:'instant'}});window.scrollBy(0,-105);return true;}})()")
        call(name+'_shot',['screenshot',str((d.OUT/(phase+'-'+name+'.png')).resolve())])
    source=evaluate('lab_link',"[...document.querySelectorAll('.related-reading a')].find(a=>a.textContent==='打开配套实验源码')?.href")
    assert source=='https://github.com/DocJlm/llm-from-zero/blob/main/labs/97-image-inputs/IMPLEMENTATION.md'
    errors=call('errors',['errors']);console=call('console',['console'])
    assert not str(errors).strip() and not str(console).strip(),(errors,console)
    d.save(phase+'.json',dict(passed=True,viewport=size,answers=answers,inventory=now,keyboard_overflow=movements,lab_link=source,errors=errors,console=console))
    print(json.dumps(dict(phase=phase,passed=True,formulas=36,answers=len(answers),keyboard_wide=len(movements),rootWidth=now['rootWidth'],rootScrollWidth=now['rootScrollWidth'])))


if __name__=='__main__':main()
