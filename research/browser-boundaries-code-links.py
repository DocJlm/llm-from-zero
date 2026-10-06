"""Inspect the final footer repair on file, directory and no-code pages."""
import importlib.util
import argparse
from pathlib import Path
import json
import hashlib

spec=importlib.util.spec_from_file_location('driver',Path(__file__).with_name('browser-boundaries-driver.py'))
driver=importlib.util.module_from_spec(spec);spec.loader.exec_module(driver)
parser=argparse.ArgumentParser();parser.add_argument('--exe',required=True);args=parser.parse_args()
catalog=json.loads(Path('docs/.vitepress/theme/data/catalog.json').read_bytes())
by_id={x['id']:x for x in catalog}
root='http://127.0.0.1:4295/llm-from-zero'
rows=[]
def run(label,command,script=None):
    rec,value=driver.call(args.exe,'final_code_'+label,command,script)
    assert rec['exit_code']==0 and not rec['stderr']
    return value
for phase,width,height,page_id in [
    ('desktop',1440,1000,'course-untrusted-data-and-permissions'),
    ('no_code',1440,1000,'course-task-state-and-memory'),
    ('directory',1440,1000,'lab-olmo-rl'),
    ('mobile',390,844,'course-untrusted-data-and-permissions')
]:
    page=by_id[page_id]
    run(phase+'_viewport',['set','viewport',str(width),str(height)])
    run(phase+'_open',['open',root+page['link']])
    run(phase+'_ready',['wait','--load','networkidle'])
    run(phase+'_snapshot',['snapshot','-i'])
    state=run(phase+'_links',['eval','--stdin'],"""(() => {
 const links=[...document.querySelectorAll('.related-reading a')].filter(a=>a.textContent.trim()==='打开配套实验源码');
 if(links[0]) {links[0].scrollIntoView({block:'center',behavior:'instant'});links[0].focus();}
 return {url:location.href,title:document.title,viewport:[innerWidth,innerHeight],
   rootWidth:document.documentElement.clientWidth,rootScrollWidth:document.documentElement.scrollWidth,
   links:links.map(a=>({href:a.href,text:a.textContent.trim(),focused:document.activeElement===a,
     width:a.getBoundingClientRect().width,height:a.getBoundingClientRect().height})),
   formulas:document.querySelectorAll('.vp-doc .katex').length,
   mathErrors:document.querySelectorAll('.vp-doc .katex-error').length,
   overlays:!!document.querySelector('vite-error-overlay,.vite-error-overlay')};
})()""")
    assert state['url']==root+page['link'] and state['viewport']==[width,height]
    assert state['rootWidth']==state['rootScrollWidth'] and not state['mathErrors'] and not state['overlays']
    if page.get('codeLink'):
        assert len(state['links'])==1
        link=state['links'][0]
        assert link['href']==page['codeLink'] and link['focused'] and link['width']>0 and link['height']>0
    else:
        assert not state['links']
    if page_id=='course-untrusted-data-and-permissions':
        assert state['formulas']==69
        run(phase+'_screenshot',['screenshot',f'research/application-boundaries-{phase}-code-link.png'])
    assert not run(phase+'_errors',['errors'])
    assert not run(phase+'_console',['console'])
    rows.append({'phase':phase,'id':page_id,'expected_code_link':page.get('codeLink'),'actual':state})
report={'status':'passed','scope':'Final build: desktop/mobile1513 file link,1512 no-code and OLMo directory link; browser href/visibility/focus/route/root size and errors. GitHub navigation/authentication not tested.','rows':rows}
out=Path('research/application-boundaries-code-links-browser.json')
with out.open('xb') as f:f.write((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'status':'passed','page_viewports':len(rows)}))
