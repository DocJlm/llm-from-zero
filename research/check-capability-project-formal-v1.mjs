import fs from 'node:fs'
import assert from 'node:assert/strict'
import crypto from 'node:crypto'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import {katex} from '@mdit/plugin-katex'
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs'
import {collectPages} from '../docs/.vitepress/content.mjs'
const out='research/capability-project-formal-static-v1.json'
assert.ok(!fs.existsSync(out))
const candidate=fs.readFileSync('research/reading/capability-project-course-candidate.md','utf8')
const path='docs/zh-cn/course/17-independent-research/capability-improvement-project.md',text=fs.readFileSync(path,'utf8')
assert.equal(text.replace(/<CapabilityProjectLab mode="(?:outcomes|retention)" \/>\n\n/g,''),candidate)
const pages=collectPages(),byId=new Map(pages.map(p=>[p.id,p]))
assert.equal(pages.length,269);assert.equal(byId.size,pages.length)
const md=new MarkdownIt({html:true}).use(katex,{throwOnError:true,trust:false,transformer:checkMathOutput})
const summaries=[]
for(const p of [path,'docs/zh-cn/labs/capability-project.md']){
  const raw=fs.readFileSync(p),{data,content}=matter(raw.toString('utf8')),html=md.render(content),tokens=md.parse(content,{})
  for(const x of data.prerequisites)assert.equal(x.link,byId.get(x.id).link)
  for(const id of data.related)assert.ok(byId.has(id),id)
  const downloads=[...content.matchAll(/\]\((\/labs\/[^)]+)\)/g)].map(m=>m[1])
  for(const url of downloads)assert.ok(fs.existsSync('docs/public'+url),url)
  const n=tag=>tokens.filter(t=>t.type==='heading_open'&&t.tag===tag).length
  summaries.push({path:p,sha256:crypto.createHash('sha256').update(raw).digest('hex'),bytes:raw.length,h2:n('h2'),h3:n('h3'),
    math:(html.match(/class="katex"/g)??[]).length,answers:(html.match(/<details>/g)??[]).length,
    codeBlocks:tokens.filter(t=>t.type==='fence').length,downloads:downloads.length})
}
assert.deepEqual(summaries.map(s=>s.h2),[8,7]);assert.equal(summaries[0].h3,36)
assert.equal(summaries[0].math,62);assert.equal(summaries[0].answers,6)
assert.equal(summaries[1].downloads,6);assert.equal(summaries[1].codeBlocks,5)
const output={passed:true,scope:'formal Markdown, exact candidate body plus two components, metadata and download existence; build/browser separate',
  formal_content:262,navigation:7,pages:summaries}
fs.writeFileSync(out,JSON.stringify(output,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(output,null,2))
