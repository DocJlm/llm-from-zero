import fs from 'node:fs';import assert from 'node:assert/strict';import matter from 'gray-matter';import { createMarkdownRenderer } from 'vitepress'
const md=await createMarkdownRenderer(process.cwd()+'/docs'),rows=[]
for(const slug of ['models/seed-oss','papers/seed-oss','labs/two-counter']){
 const text=fs.readFileSync('docs/zh-cn/'+slug+'.md','utf8')
 for(const m of text.matchAll(/\]\((\/zh-cn\/[^)]+#[^)]+)\)/g)){
  const [path,anchor]=m[1].split('#'),target=matter(fs.readFileSync('docs'+path+'.md','utf8')).content,env={path:'docs'+path+'.md'}
  const html=md.render(target,env);assert.ok(html.includes('id="'+anchor+'"'),m[1]);rows.push({from:slug,target:m[1]})
 }
}
fs.writeFileSync('research/seed-oss-formal-v1/anchor-check.json',JSON.stringify({passed:true,rows},null,2)+'\n');console.log({passed:true,cross_page_anchors:rows.length})
