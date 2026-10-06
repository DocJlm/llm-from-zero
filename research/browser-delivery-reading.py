"""Keyboard disclosures, rendered mathematics/diagram, and bounded overflow."""
import argparse
import importlib.util
import json
from pathlib import Path

spec=importlib.util.spec_from_file_location('driver',Path(__file__).with_name('browser-delivery-driver.py'))
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--phase',choices=['desktop','mobile'],required=True)
    parser.add_argument('--resume-captures',action='store_true')
    args=parser.parse_args();phase=args.phase
    def call(label,command,script=None,emit=False):return d.call(phase+'_'+label,command,script,emit)
    def evaluate(label,script,emit=False):return call(label,['eval','--stdin'],script,emit)
    size=(1440,1000) if phase=='desktop' else (390,844)
    inventory=Path('research/browser-task-state-inventory.js').read_text(encoding='utf-8')
    if args.resume_captures:
        records=[json.loads(line) for line in (d.OUT/'calls.jsonl').read_text(encoding='utf-8').splitlines()]
        def recorded(label):
            r=next(r for r in reversed(records) if r['label']==phase+'_'+label and r['exit_code']==0)
            value=r['stdout']
            for _ in range(2):
                try:value=json.loads(value) if isinstance(value,str) else value
                except ValueError:break
            return value
        answers=[recorded(f'answer_{i}_actual') for i in range(6)]
        graph=recorded('diagram_actual');now=recorded('open_inventory')
        rows=[dict(index=o['index'],observed=o,before=recorded(f"wide_{o['index']}_focus"),after=recorded(f"wide_{o['index']}_measure")) for o in now['wide']]
        assert all(r['after']['left']>r['before']['left'] and r['after']['focused'] for r in rows)
        finish(phase,size,inventory,answers,graph,now,rows,call,evaluate)
        return
    call('viewport',['set','viewport',*map(str,size)])
    call('reload',['reload']);call('diagram_ready',['wait','.diagram-scroll svg'])
    d.snapshot(phase+'_snapshot')
    initial=evaluate('initial_inventory',inventory)
    assert initial['url'].split('#')[0]==d.URL
    assert len(initial['answers'])==6
    evaluate('intro_position',"window.scrollTo({top:0,behavior:'instant'}); location.href")
    call('intro_screenshot',['screenshot',str((d.OUT/(phase+'-intro.png')).resolve())])
    answers=[]
    for i in range(6):
        focus=evaluate(f'answer_{i}_focus',f"""(() => {{const x=document.querySelectorAll('.vp-doc details:not(.diagram-source)')[{i}];const s=x.querySelector('summary');s.scrollIntoView({{block:'center',behavior:'instant'}});s.focus();return {{open:x.open,text:s.textContent,focused:document.activeElement===s}};}})()""")
        assert focus['focused']
        if focus['open']:call(f'answer_{i}_close',['press','Space'])
        call(f'answer_{i}_open',['press','Space'])
        result=evaluate(f'answer_{i}_actual',f"""(() => {{const x=document.querySelectorAll('.vp-doc details:not(.diagram-source)')[{i}];return {{open:x.open,height:x.getBoundingClientRect().height,textLength:x.textContent.length}};}})()""")
        assert result['open'] and result['height']>100
        answers.append(result)
    d.snapshot(phase+'_answers_open_snapshot')
    graph_source=evaluate('diagram_source_focus',"""(() => {const x=document.querySelector('details.diagram-source'),s=x.querySelector('summary');s.scrollIntoView({block:'center',behavior:'instant'});s.focus();return {open:x.open,focused:document.activeElement===s};})()""")
    assert graph_source['focused']
    if not graph_source['open']:call('diagram_source_open',['press','Space'])
    graph=evaluate('diagram_actual',"""(() => {const el=document.querySelector('.diagram-scroll'),svg=el.querySelector('svg'),s=document.querySelector('details.diagram-source');return {width:svg.getBoundingClientRect().width,height:svg.getBoundingClientRect().height,nodes:[...svg.querySelectorAll('.node')].map(n=>n.textContent.trim()),source:s.querySelector('code').textContent,sourceOpen:s.open};})()""")
    assert graph['width']>0 and graph['height']>0 and len(graph['nodes'])==11 and graph['sourceOpen']
    now=evaluate('open_inventory',inventory)
    assert now['mathCount']==21 and now['displayMath']==6 and not now['badMath'] and not now['mathErrors']
    assert now['rootWidth']==now['rootScrollWidth'] and not now['overlays']
    rows=[]
    for observed in now['wide']:
        i=observed['index']
        before=evaluate(f'wide_{i}_focus',f"""(() => {{const e=document.querySelectorAll('.vp-doc table,.vp-doc pre,.vp-doc .katex-display,.vp-doc .diagram-scroll')[{i}];e.scrollLeft=0;e.scrollIntoView({{block:'center',behavior:'instant'}});e.focus();return {{focused:document.activeElement===e,left:e.scrollLeft,width:e.clientWidth,scrollWidth:e.scrollWidth,tabindex:e.getAttribute('tabindex')}};}})()""")
        assert before['focused']
        call(f'wide_{i}_arrow',['press','ArrowRight'])
        after=evaluate(f'wide_{i}_measure',f"""(() => {{const e=document.querySelectorAll('.vp-doc table,.vp-doc pre,.vp-doc .katex-display,.vp-doc .diagram-scroll')[{i}];return {{left:e.scrollLeft,focused:document.activeElement===e,outline:getComputedStyle(e).outlineStyle}};}})()""")
        rows.append(dict(index=i,observed=observed,before=before,after=after))
        assert after['left']>before['left'] and after['focused'],rows[-1]
        evaluate(f'wide_{i}_restore',f"document.querySelectorAll('.vp-doc table,.vp-doc pre,.vp-doc .katex-display,.vp-doc .diagram-scroll')[{i}].scrollLeft=0")
    finish(phase,size,inventory,answers,graph,now,rows,call,evaluate)


def finish(phase,size,inventory,answers,graph,now,rows,call,evaluate):
    # Capture actual content, not a full-page image too small to read.
    captures=[('formula',"document.querySelector('.katex-display')"),
              ('solution',"document.querySelectorAll('.vp-doc details:not(.diagram-source)')[2]"),
              ('source',"document.querySelector('.related-reading')"),
              ('diagram',"document.querySelector('.diagram-scroll')")]
    for name,selector in captures:
        if (d.OUT/(phase+'-'+name+'.png')).exists():continue
        evaluate(name+'_position',f"(() => {{const e={selector};e.scrollIntoView({{block:'start',behavior:'instant'}});window.scrollBy(0,-105);return true;}})()")
        call(name+'_screenshot',['screenshot',str((d.OUT/(phase+'-'+name+'.png')).resolve())])
    if graph['height']>size[1]-160:
        evaluate('diagram_lower_position',"(() => {const e=document.querySelector('.diagram-scroll');e.scrollIntoView({block:'end',behavior:'instant'});window.scrollBy(0,75);return true;})()")
        call('diagram_lower_screenshot',['screenshot',str((d.OUT/(phase+'-diagram-lower.png')).resolve())])
    end=evaluate('final_inventory',inventory)
    assert end['rootWidth']==end['rootScrollWidth']
    errors=call('errors',['errors']);console=call('console',['console'])
    report=dict(phase=phase,passed=True,viewport=size,answers=answers,diagram=graph,
                inventory=now,overflow_keyboard=rows,final_inventory=end,errors=errors,console=console)
    d.save(phase+'.json',report)
    print(json.dumps(dict(phase=phase,passed=True,formulas=now['mathCount'],answers=len(answers),wide=len(rows),diagram_nodes=len(graph['nodes']),rootWidth=end['rootWidth'],rootScrollWidth=end['rootScrollWidth'],errors=errors,console=console),ensure_ascii=False),flush=True)


if __name__=='__main__':main()
