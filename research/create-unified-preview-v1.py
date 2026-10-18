"""Create a local six-widget and worked-answer fixture, never a public page."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]


def main():
    folder=ROOT/'tmp/unified-multimodal-preview';report=ROOT/'research/unified-local-preview-v1.json'
    assert not folder.exists() and not report.exists()
    config="""import { katex } from '@mdit/plugin-katex'
import { checkMathOutput } from '../../../docs/.vitepress/math-output.mjs'
export default {title:'统一多模态 · 本地交互',base:'/',appearance:true,head:[['link',{rel:'icon',href:'data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22/%3E'}]],themeConfig:{outline:false},markdown:{config(md){md.use(katex,{throwOnError:true,trust:false,transformer:checkMathOutput})}},vite:{plugins:[{name:'local-favicon-response',configureServer(server){server.middlewares.use((req,res,next)=>{if(req.url==='/favicon.ico'){res.statusCode=204;res.end()}else next()})}}],server:{strictPort:true,fs:{allow:['D:/零基础入门大模型']}}}}
"""
    theme="""import DefaultTheme from 'vitepress/theme'
import UnifiedMultimodalLab from '../../../../docs/.vitepress/theme/components/UnifiedMultimodalLab.vue'
import '../../../../docs/.vitepress/theme/style.css'
import 'katex/dist/katex.min.css'
export default {extends:DefaultTheme,enhanceApp({app}){app.component('UnifiedMultimodalLab',UnifiedMultimodalLab)}}
"""
    candidate=(ROOT/'research/reading/multimodal-unified-course-candidate.md').read_text(encoding='utf8')
    content='---\nlayout: doc\n---\n# 沿着图文的表示、计算与评价走一遍\n\n六个解析交互与六道完整题解的本地检查页。这里不运行模型。\n\n'
    content+='\n\n'.join(f'## {i+1}. {mode}\n\n<UnifiedMultimodalLab mode="{mode}" />' for i,mode in enumerate(['representation','vocabulary','attention','sampling','reduction','evaluation']))+'\n\n'
    content+=candidate[candidate.index('## 9 六道题'):]
    rows=[]
    for name,source in {'.vitepress/config.mjs':config,'.vitepress/theme/index.js':theme,'index.md':content}.items():
        p=folder/name;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('x',encoding='utf8',newline='\n') as f:f.write(source)
        data=p.read_bytes();rows.append(dict(path=p.relative_to(ROOT).as_posix(),source=source,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
    (ROOT/'output/playwright/unified1617').mkdir(parents=True,exist_ok=True)
    with report.open('x',encoding='utf8',newline='\n') as f:f.write(json.dumps(dict(scope='private local fixture only',files=rows,formal1617=False,public_release=False),ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(fixture=str(folder),files=len(rows)),ensure_ascii=False))


if __name__=='__main__':main()
