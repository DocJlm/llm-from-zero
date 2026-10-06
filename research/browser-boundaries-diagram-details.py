"""Supplement the observed tall diagram and its mobile source with screenshots."""
import argparse
import importlib.util
from pathlib import Path

spec=importlib.util.spec_from_file_location('driver',Path(__file__).with_name('browser-boundaries-driver.py'))
driver=importlib.util.module_from_spec(spec);spec.loader.exec_module(driver)
parser=argparse.ArgumentParser();parser.add_argument('--exe',required=True);parser.add_argument('--phase',choices=['desktop','mobile'],required=True)
args=parser.parse_args()
def run(label,command,script=None):
    record,value=driver.call(args.exe,label,command,script)
    assert record['exit_code']==0
    return value
run(args.phase+'_supplement_ready',['wait','.vp-doc .diagram-scroll svg'])
if args.phase=='desktop':
    value=run('desktop_diagram_lower_position',['eval','--stdin'],"""(() => {
 const svg=document.querySelector('.vp-doc .diagram-scroll svg');
 svg.scrollIntoView({block:'start',behavior:'instant'}); window.scrollBy(0,500);
 const r=svg.getBoundingClientRect();
 return {top:r.top,bottom:r.bottom,width:r.width,height:r.height,viewport:[innerWidth,innerHeight]};
})()""")
    assert value['viewport']==[1440,1000] and value['bottom']<1000 and value['top']<0
    run('desktop_diagram_lower_screenshot',['screenshot','research/application-boundaries-desktop-diagram-lower.png'])
else:
    value=run('mobile_source_position',['eval','--stdin'],"""(() => {
 const detail=document.querySelector('.vp-doc .diagram-source');
 if(!detail.open) throw Error('Source must already have been opened with keyboard');
 detail.scrollIntoView({block:'start',behavior:'instant'}); window.scrollBy(0,-110);
 const pre=detail.querySelector('pre');
 return {open:detail.open,width:pre.clientWidth,scrollWidth:pre.scrollWidth,viewport:[innerWidth,innerHeight]};
})()""")
    assert value['open'] and value['viewport']==[390,844]
    run('mobile_source_screenshot',['screenshot','research/application-boundaries-mobile-source.png'])
