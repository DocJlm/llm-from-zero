"""Verify visible saved arrays through actual select/click/keyboard events."""
import importlib.util
import json
from pathlib import Path
import re

spec=importlib.util.spec_from_file_location('driver',Path(__file__).with_name('browser-image-input-driver.py'))
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
data=json.loads(Path('docs/.vitepress/theme/data/image-input-examples.json').read_bytes())
STATE="""(() => ({caseId:document.querySelector('#image-input-case').value,caption:document.querySelector('.stage-caption').textContent,values:document.querySelector('.channel-values').textContent,tensor:document.querySelector('.tensor-values')?.textContent??null,detail:document.querySelector('.pixel-detail').textContent,coordinate:document.querySelector('.coordinate').textContent,pressed:[...document.querySelectorAll('.pixel[aria-pressed=true]')].map(e=>e.getAttribute('aria-label')),pixels:[...document.querySelectorAll('.pixel')].map(e=>e.getAttribute('aria-label')),rootWidth:document.documentElement.clientWidth,rootScrollWidth:document.documentElement.scrollWidth}))()"""


def call(label,args,script=None):return d.call('interaction_'+label,args,script,False)
def evaluate(label,script):return call(label,['eval','--stdin'],script)
def snap(label):return call(label,['snapshot','-s','.image-input'])


def click_stage(label, index, snapshot):
    text=f"{index+1} "+['解码','方向','颜色与透明度','裁剪','缩放与边框'][index]
    found=re.search(r'button "'+re.escape(text)+r'" \[.*?ref=(e\d+)\]',snapshot)
    assert found,('stage missing from current snapshot',text)
    focused=evaluate(label+'_focus',f"(() => {{const e=document.querySelectorAll('.stage-list button')[{index}];e.scrollIntoView({{block:'center',behavior:'instant'}});e.focus();return {{focused:document.activeElement===e,text:e.textContent}};}})()")
    assert focused['focused'] and focused['text']==text.replace(' ','',1)
    call(label,['press','Enter'])
    caption=evaluate(label+'_postcondition',"document.querySelector('.stage-caption strong').textContent")
    assert caption==['解码','方向','颜色与透明度','裁剪','缩放与边框'][index]


def values(value):return value if isinstance(value,list) else [value]


def validate(state,example,stage,x=0,y=0):
    expected=stage['samples'][y][x]
    assert json.loads(state['values'])==values(expected),(state,expected)
    assert state['caseId']==example['id']
    assert f"宽 {stage['size'][0]} × 高 {stage['size'][1]}" in state['caption']
    assert len(state['pressed'])==1 and state['coordinate']==f'({x}, {y})'
    labels=[f"像素 x={xx} y={yy}，值 "+', '.join(map(str,values(pixel))) for yy,row in enumerate(stage['samples']) for xx,pixel in enumerate(row)]
    assert state['pixels']==labels
    assert state['rootWidth']==state['rootScrollWidth']
    if stage['stage']=='geometry':
        numbers=json.loads(state['tensor']);wanted=[c[y][x] for c in example['tensor']['values']]
        assert len(numbers)==3 and all(abs(a-b)<=0.00000051 for a,b in zip(numbers,wanted))
    else:assert state['tensor'] is None


def main():
    call('viewport',['set','viewport','1440','1000'])
    call('reload',['reload']);call('ready',['wait','#image-input-case']);snap('initial')
    rows=[]
    for example in data['examples']:
        key=example['id'];call(key+'_select',['select','#image-input-case',key]);current_snapshot=snap(key+'_selected')
        # All five stages for the orientation/crop, Alpha and palette examples.
        indices=range(5) if key in ['G02','A01','C02'] else [4]
        for index in indices:
            click_stage(f'{key}_{index}_stage',index,current_snapshot)
            current_snapshot=snap(f'{key}_{index}_changed')
            x,y=(3,1) if key=='G09' and index==4 else (0,0)
            selector=f'.pixel[aria-label^="像素 x={x} y={y}，"]'
            focused=evaluate(f'{key}_{index}_pixel_focus',f"(() => {{const e=document.querySelector({json.dumps(selector,ensure_ascii=False)});e.scrollIntoView({{block:'center',behavior:'instant'}});e.focus();return document.activeElement===e;}})()")
            assert focused;call(f'{key}_{index}_pixel',['press','Space'])
            state=evaluate(f'{key}_{index}_state',STATE);validate(state,example,example['stages'][index],x,y)
            rows.append(dict(case_id=key,stage=example['stages'][index]['stage'],selected=[x,y],state=state))
    call('mobile_viewport',['set','viewport','390','844'])
    call('mobile_select',['select','#image-input-case','G08']);current_snapshot=snap('mobile_selected')
    click_stage('mobile_geometry',4,current_snapshot);snap('mobile_geometry_ready')
    before=evaluate('mobile_grid_focus',"(() => {const e=document.querySelector('.grid-scroll');e.scrollIntoView({block:'center',behavior:'instant'});e.scrollLeft=0;e.focus();return {focused:document.activeElement===e,width:e.clientWidth,scrollWidth:e.scrollWidth,left:e.scrollLeft};})()")
    assert before['focused'] and before['scrollWidth']>before['width']
    call('mobile_grid_right',['press','ArrowRight'])
    after=evaluate('mobile_grid_moved',"(() => {const e=document.querySelector('.grid-scroll');return {focused:document.activeElement===e,left:e.scrollLeft,rootWidth:document.documentElement.clientWidth,rootScrollWidth:document.documentElement.scrollWidth};})()")
    assert after['focused'] and after['left']>0 and after['rootWidth']==after['rootScrollWidth']
    focused=evaluate('mobile_pixel_focus',"(() => {const e=document.querySelector('.pixel[aria-label^=\"像素 x=7 y=6，\"]');e.focus();return {focused:document.activeElement===e,outline:getComputedStyle(e).outlineStyle};})()")
    assert focused['focused'];call('mobile_pixel_keyboard',['press','Space'])
    selected=evaluate('mobile_pixel_selected',STATE)
    ex=next(x for x in data['examples'] if x['id']=='G08');validate(selected,ex,ex['stages'][4],7,6)
    evaluate('mobile_capture_position',"document.querySelector('.inspection').scrollIntoView({block:'start',behavior:'instant'});window.scrollBy(0,-100);true")
    call('mobile_capture',['screenshot',str((d.OUT/'mobile-grid-keyboard.png').resolve())])
    call('case_reset',['select','#image-input-case','G10']);snap('after_case_reset')
    reset=evaluate('reset_values',STATE)
    ex=next(x for x in data['examples'] if x['id']=='G10');validate(reset,ex,ex['stages'][0])
    # Check an actual pointer click after explicitly bringing the target into view.
    selector='.pixel[aria-label^="像素 x=1 y=1，"]'
    evaluate('pointer_target_position',f"document.querySelector({json.dumps(selector,ensure_ascii=False)}).scrollIntoView({{block:'center',behavior:'instant'}});true")
    call('pointer_click',['click',selector])
    pointer=evaluate('pointer_postcondition',STATE);validate(pointer,ex,ex['stages'][0],1,1)
    # Restore desktop for the separate reader-flow checks.
    call('desktop_restore',['set','viewport','1440','1000'])
    call('all_controls',['snapshot','-i'])
    errors=call('errors',['errors']);console=call('console',['console'])
    assert not str(errors).strip() and not str(console).strip()
    d.save('interaction.json',dict(passed=True,case_count=len(data['examples']),stage_checks=len(rows),rows=rows,mobile_grid=dict(before=before,after=after,focused=focused,selected=selected),case_change_reset=reset,pointer_click=pointer,errors=errors,console=console,
                                  helper_recovery='Initial semantic locator did not match concatenated DOM name; subsequent ref click returned success without state change. Preserved call logs; now keyboard actions assert actual focus and postcondition. A separate visible-target pointer click is checked.'))
    print(json.dumps(dict(passed=True,cases=len(data['examples']),stage_checks=len(rows),mobile_grid_keyboard=True,case_change_reset=True)))


if __name__=='__main__':main()
