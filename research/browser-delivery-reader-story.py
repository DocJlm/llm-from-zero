"""Actual copy/paste, persistence, search/navigation and laboratory entrances."""
import importlib.util
import json
from pathlib import Path
import re

spec=importlib.util.spec_from_file_location('driver',Path(__file__).with_name('browser-delivery-driver.py'))
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
TITLE='把整个助手交付成一个能排错的程序'
TARGET='/15-applications/delivering-a-debuggable-assistant'
state=Path('research/browser-task-state-state-probe.js').read_text(encoding='utf-8')


def call(label,args,script=None):return d.call('story_'+label,args,script,False)
def evaluate(label,script):return call(label,['eval','--stdin'],script)
def snapshot(label):return d.snapshot('story_'+label)


def follow(label,selector,selected):
    focused=evaluate(label+'_focus',"""(() => {const s=%s;const a=[...document.querySelectorAll(%s)].find(x=>x.href===s.href&&x.textContent.trim()===s.text&&x.getBoundingClientRect().width>0);if(!a)throw Error('Observed link absent');a.scrollIntoView({block:'center',behavior:'instant'});a.focus();return document.activeElement===a;})()"""%(json.dumps(selected,ensure_ascii=False),json.dumps(selector)))
    assert focused
    call(label+'_enter',['press','Enter']);snapshot(label+'_snapshot')


def main():
    report={}
    call('viewport',['set','viewport','1440','1000'])
    call('reload',['reload']);call('diagram_ready',['wait','.diagram-scroll svg']);snapshot('initial')
    copied=evaluate('copy_focus',"""(() => {const b=[...document.querySelectorAll('.vp-doc div.language-powershell')].find(x=>x.querySelector('code').textContent.includes('$saveInput = [ordered]@{'));if(!b)throw Error('Actual save block missing');const button=b.querySelector('button.copy');button.scrollIntoView({block:'center',behavior:'instant'});button.focus();return {focused:document.activeElement===button,text:b.querySelector('code').textContent};})()""")
    assert copied['focused'];call('copy_enter',['press','Enter'])
    call('paste_tab',['tab','new','about:blank'])
    assert evaluate('paste_probe',Path('research/browser-task-state-paste-probe.js').read_text(encoding='utf-8'))['focused']
    call('native_paste',['press','Control+V'])
    pasted=call('pasted',['get','value','#tools-paste-probe']).rstrip('\r\n')
    source=Path('docs/zh-cn/course/15-applications/delivering-a-debuggable-assistant.md').read_text(encoding='utf-8')
    expected=next(b for b in re.findall(r'```powershell\n(.*?)\n```',source,re.S) if '$saveInput = [ordered]@{' in b)
    assert pasted==copied['text']==expected
    call('paste_close',['tab','close']);snapshot('after_copy')
    report['copy']=dict(chars=len(pasted),native_paste_equal_to_source=True)
    evaluate('favorite_top',"window.scrollTo({top:0,behavior:'instant'});location.href")
    assert 'button "收藏本篇"' in snapshot('before_favorite')
    call('favorite_click',['find','role','button','click','--name','收藏本篇'])
    call('favorite_reload',['reload']);call('favorite_diagram',['wait','.diagram-scroll svg'])
    assert 'button "已收藏"' in snapshot('favorite_after_reload')
    report['favorite']=evaluate('favorite_state',state)
    assert 'course-delivering-a-debuggable-assistant' in report['favorite']['favorites']
    call('favorite_remove',['find','role','button','click','--name','已收藏'])
    evaluate('bookmark_top',"window.scrollTo({top:0,behavior:'instant'});location.href")
    call('bookmark_scroll',['scroll','down','1300']);call('bookmark_settle',['wait','500'])
    before=evaluate('bookmark_before',state)
    call('bookmark_reload',['reload']);call('bookmark_diagram',['wait','.diagram-scroll svg']);call('bookmark_settle_after',['wait','500'])
    snapshot('bookmark_restored');after=evaluate('bookmark_after',state)
    assert before['scrollY']==after['scrollY']==before['bookmark']['scrollY']==after['bookmark']['scrollY']==1300
    report['bookmark']=dict(before=before,after=after)
    evaluate('search_top',"window.scrollTo({top:0,behavior:'instant'});location.href")
    snapshot('before_search');call('search_open',['find','role','button','click','--name','搜索教程'])
    snap=snapshot('search_opened');ref=re.search(r'searchbox "搜索" \[.*?ref=(e\d+)\]',snap).group(1)
    call('search_fill',['fill','@'+ref,TITLE]);call('search_ready',['wait','[role=option]'])
    snap=snapshot('search_results');matched=re.search(r'option "'+re.escape(TITLE)+r'" \[.*?ref=(e\d+)\]',snap);assert matched
    call('search_result_click',['click','@'+matched.group(1)]);snapshot('search_landed')
    report['search_url']=call('search_url',['get','url']).strip();assert report['search_url'].split('#')[0].endswith(TARGET)
    links=evaluate('footer_links',"[...document.querySelectorAll('.VPDocFooter a')].map(a=>({href:a.href,text:a.textContent.trim()}))")
    previous=next(a for a in links if a['text'].startswith('上一节') and a['href'].endswith('/untrusted-data-and-permissions'))
    follow('previous','.VPDocFooter a',previous)
    links=evaluate('return_links',"[...document.querySelectorAll('.related-reading a')].map(a=>({href:a.href,text:a.textContent.trim()}))")
    selected=next(a for a in links if a['text']==TITLE and a['href'].endswith(TARGET))
    follow('return','.related-reading a',selected)
    assert call('return_url',['get','url']).strip().endswith(TARGET)
    links=evaluate('home_links',"[...document.querySelectorAll('a')].filter(a=>a.textContent.trim()==='零基础入门大模型').map(a=>({href:a.href,text:a.textContent.trim()}))")
    selected=next(a for a in links if a['href'].endswith('/llm-from-zero/'))
    follow('home','a',selected);call('home_shot',['screenshot',str((d.OUT/'home.png').resolve())])
    assert call('home_url',['get','url']).strip().endswith('/llm-from-zero/')
    call('home_back',['back']);snapshot('home_back');assert call('home_back_url',['get','url']).strip().endswith(TARGET)
    report['previous_and_return']=True;report['home_and_back']=True
    rows=[]
    for phase,w,h in [('desktop',1440,1000),('mobile',390,844)]:
        call(phase+'_links_viewport',['set','viewport',str(w),str(h)])
        for slug,entry in [('retrieval-answer-evaluation','labs/92-rag-evaluation/README.md'),('agent-control-loop','labs/93-agent-control/README.md'),('task-state-and-memory','labs/94-task-state/IMPLEMENTATION.md'),('delivering-a-debuggable-assistant','labs/96-assistant-delivery/README.md')]:
            call(phase+'_'+slug+'_open',['open',d.URL.rsplit('/',1)[0]+'/'+slug]);snapshot(phase+'_'+slug)
            link=evaluate(phase+'_'+slug+'_source',"""(() => {const a=[...document.querySelectorAll('.related-reading a')].find(x=>x.textContent==='打开配套实验源码');if(!a)throw Error('Source link absent');a.scrollIntoView({block:'center',behavior:'instant'});a.focus();const r=a.getBoundingClientRect();return {url:location.href,href:a.href,width:r.width,height:r.height,focused:document.activeElement===a,outline:getComputedStyle(a).outlineStyle,rootWidth:document.documentElement.clientWidth,rootScrollWidth:document.documentElement.scrollWidth};})()""")
            assert link['href']=='https://github.com/DocJlm/llm-from-zero/blob/main/'+entry
            assert link['focused'] and link['width']>0 and link['height']>0 and link['rootWidth']==link['rootScrollWidth']
            rows.append(dict(phase=phase,slug=slug,**link))
            if slug in ('task-state-and-memory','delivering-a-debuggable-assistant'):
                call(phase+'_'+slug+'_shot',['screenshot',str((d.OUT/(phase+'-'+slug+'-entry.png')).resolve())])
    report['source_links']=rows
    report['errors']=call('errors',['errors']);report['console']=call('console',['console'])
    report['passed']=True;d.save('reader-story.json',report)
    print(json.dumps({k:v for k,v in report.items() if k not in ('bookmark','favorite','source_links')},ensure_ascii=False),flush=True)


if __name__=='__main__':main()
