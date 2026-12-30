// Focused render. Use a complete set of public files in an isolated working directory.
import { build } from 'vitepress'
import { readFileSync, writeFileSync, existsSync, mkdirSync, readdirSync, copyFileSync } from 'node:fs'
import { resolve, relative, join, dirname, sep } from 'node:path'
import { createHash } from 'node:crypto'
import assert from 'node:assert/strict'
import { waitForSitemap } from '../../scripts/stage-pages.mjs'
const hash=data=>createHash('sha256').update(data).digest('hex')
const src=resolve('docs')
const out=resolve(process.argv[2])
assert.ok(!existsSync(out))
const pages=[
  'zh-cn/resources/index.md',
  'zh-cn/course/15-applications/delivering-a-debuggable-assistant.md',
  'zh-cn/labs/multimodal-evidence-assistant.md'
]
const checked=new Set()
await build(src,{
  outDir:out,copyPublicDir:false,
  onAfterConfigResolve(cfg){
    assert.equal(cfg.site.base,'/llm-from-zero/')
    const rest=new Set(cfg.pages.filter(p=>!pages.includes(p)))
    const catalog=JSON.parse(readFileSync(join(src,'.vitepress/theme/data/catalog.json')))
    assert.equal(catalog.length,560)
    assert.deepEqual([...cfg.pages].sort(),['index.md',...catalog.map(p=>'zh-cn/'+p.slug+'.md')].sort())
    cfg.pages=cfg.pages.filter(p=>pages.includes(p))
    assert.deepEqual([...cfg.pages].sort(),[...pages].sort())
    cfg.ignoreDeadLinks=[(url,file)=>{
      const target=decodeURIComponent(url)
      const dest=resolve(target.startsWith('/')?src:dirname(file),target.replace(/^\//,''))
      const key=relative(src,dest).split(sep).join('/')+'.md'
      if(!rest.has(key)||!existsSync(join(src,key)))return false
      checked.add(key)
      return true
    }]
  }
})
await waitForSitemap(join(out,'sitemap.xml'))
const text=p=>readFileSync(join(out,p),'utf8')
const apps=JSON.parse(readFileSync(join(src,'.vitepress/application-versions.json'))).filter(r=>r.browserMember)
const linked=['notices/browser-MIT.txt','notices/experiment-packages.txt','favicon.svg',...apps.map(r=>r.path)]
const copies={}
for (const path of linked) {
  const file=join(out,path)
  mkdirSync(dirname(file),{recursive:true})
  assert.ok(!existsSync(file))
  copyFileSync(join(src,'public',path),file)
  copies[path]=hash(readFileSync(file))
}
const html={}
for(const name of pages){
  const source=text(name.replace(/\.md$/,'.html'))
  assert.ok(source.includes('browser-MIT.txt'))
  if(name===pages[0]) assert.ok(source.includes('/llm-from-zero/notices/browser-MIT.txt'))
  else assert.ok(source.includes('/llm-from-zero/'+apps[name===pages[1]?0:1].path))
  html[name]=hash(source)
}
assert.equal(copies['notices/browser-MIT.txt'],'77f820ed65c57e67c3a030d4852b9cc093ad647301ed8eb65e0a0f3f7cbab151')
for (const r of apps) assert.equal(copies[r.path],r.current)
const scripts=readdirSync(join(out,'assets'),{recursive:true}).filter(n=>n.endsWith('.js'))
const matches=scripts.filter(n=>text('assets/'+n).includes('link[rel="modulepreload"]'))
const note={html,copies,scripts:scripts.length,preloadMatches:matches,otherTargets:checked.size,
  driver:hash(readFileSync(new URL(import.meta.url))),completeSite:false,uploaded:false}
writeFileSync(join(out,'../render.json'),JSON.stringify(note,null,2)+'\n',{flag:'wx'})
console.log(note)
