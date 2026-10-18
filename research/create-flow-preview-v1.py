"""Create a private local widget fixture; no formal page or deployment."""
from pathlib import Path
import json
import hashlib

ROOT=Path(__file__).resolve().parents[1]
folder=ROOT/'tmp/flow-preview'
report=ROOT/'research/flow-local-preview-v1.json'
assert not report.exists()
config="""export default {title:'Flow Matching · 本地交互',base:'/',appearance:true,head:[['link',{rel:'icon',href:'data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22/%3E'}]],themeConfig:{outline:false},vite:{plugins:[{name:'local-favicon-response',configureServer(server){server.middlewares.use((req,res,next)=>{if(req.url==='/favicon.ico'){res.statusCode=204;res.end()}else next()})}}],server:{strictPort:true,fs:{allow:['D:/零基础入门大模型']}}}}
"""
theme="""import DefaultTheme from 'vitepress/theme'
import FlowMatchingLab from '../../../../docs/.vitepress/theme/components/FlowMatchingLab.vue'
import '../../../../docs/.vitepress/theme/style.css'
export default {extends:DefaultTheme,enhanceApp({app}){app.component('FlowMatchingLab',FlowMatchingLab)}}
"""
content='---\nlayout: doc\n---\n# 把路径与误差放到同一张纸上\n\nFlow Matching六个解析交互的本地检查页。\n\n'
content+='\n\n'.join(f'## {i+1}. {mode}\n\n<FlowMatchingLab mode="{mode}" />' for i,mode in enumerate(['path','average','convert','coupling','solver','denominator']))+'\n'
sources={'.vitepress/config.mjs':config,'.vitepress/theme/index.js':theme,'index.md':content}
rows=[]
for path,source in sources.items():
    p=folder/path;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf8',newline='\n') as f:f.write(source)
    b=p.read_bytes();rows.append({'path':p.relative_to(ROOT).as_posix(),'source':source,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
(ROOT/'output/playwright/flow1615').mkdir(parents=True,exist_ok=True)
report.write_text(json.dumps({'scope':'local six-widget fixture, not formal chapter or public site','files':rows,
                              'initial_setup_failure':'9459f3 PowerShell ParserError before fixture creation; replaced fragile inline quoting by saved Python source'},ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps({'fixture':str(folder),'files':len(rows)},ensure_ascii=False))
