import fs from 'node:fs'
import assert from 'node:assert/strict'
import crypto from 'node:crypto'
import path from 'node:path'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import {katex} from '@mdit/plugin-katex'
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs'
import {collectPages} from '../docs/.vitepress/content.mjs'
const out='research/research-reporting-formal-static-v1.json'
assert.ok(!fs.existsSync(out))
const pages=collectPages(),byId=new Map(pages.map(p=>[p.id,p]))
assert.equal(pages.length,273);assert.equal(byId.size,pages.length)
const renderer=new MarkdownIt({html:true}).use(katex,{throwOnError:true,trust:false,transformer:checkMathOutput})
const results=[]
for(const file of ['docs/zh-cn/course/17-independent-research/writing-research-reports.md','docs/zh-cn/labs/research-reporting.md']){
  const raw=fs.readFileSync(file),{data,content}=matter(raw.toString('utf8')),tokens=renderer.parse(content,{}),html=renderer.render(content)
  for(const p of data.prerequisites)assert.equal(p.link,byId.get(p.id)?.link)
  for(const id of data.related)assert.ok(byId.has(id),id)
  const links=[]
  const visit=list=>{for(const t of list){if(t.type==='link_open')links.push(t.attrGet('href'));if(t.children)visit(t.children)}}
  visit(tokens)
  for(const url of links){
    if(url.startsWith('/labs/'))assert.ok(fs.existsSync('docs/public'+url),url)
    else if(url.startsWith('/zh-cn/'))assert.ok(pages.some(p=>p.link===url),url)
    else if(!/^https?:|^#/.test(url))assert.ok(fs.existsSync(path.resolve(path.dirname(file),url.split('#')[0])),url)
  }
  results.push({path:file,sha256:crypto.createHash('sha256').update(raw).digest('hex'),bytes:raw.length,
    h2:tokens.filter(t=>t.type==='heading_open'&&t.tag==='h2').length,answers:(html.match(/<details>/g)||[]).length,
    math:(html.match(/class="katex"/g)||[]).length,components:(content.match(/<ResearchReportingLab /g)||[]).length,
    downloads:links.filter(l=>l.startsWith('/labs/')).length})
}
assert.deepEqual(results.map(r=>r.h2),[8,7]);assert.equal(results[0].answers,6)
assert.equal(results[0].components,2);assert.equal(results[0].math,6);assert.equal(results[1].downloads,6)
const assets=JSON.parse(fs.readFileSync('research/research-reporting-formal-v1/downloads.json'))
for(const a of assets){const b=fs.readFileSync('docs/public'+a.site);assert.equal(b.length,a.bytes);assert.equal(crypto.createHash('sha256').update(b).digest('hex'),a.sha256)}
const result={passed:true,pages:results,formal_content:266,navigation:7,download_assets_verified:assets.length,
  scope:'formal source metadata/Markdown/math/links and exact final static assets; production/browser checks separate'}
fs.writeFileSync(out,JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(result))
