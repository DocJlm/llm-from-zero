/** Test the browser-facing catalog against the full authoritative catalog, with ordinary reader actions. */
const assert = require('node:assert/strict')
const fs = require('node:fs/promises')
const path = require('node:path')
const {chromium} = require(process.argv[2] || 'playwright')
const root=path.resolve(__dirname,'../..')
const base='http://127.0.0.1:4267/llm-from-zero'
async function main(){
  const catalog=JSON.parse(await fs.readFile(path.join(root,'docs/.vitepress/theme/data/catalog.json'),'utf8'))
  const byId=new Map(catalog.map(row=>[row.id,row]))
  const browser=await chromium.launch({channel:'chrome'})
  const checks=[]
  const errors=[]
  try{
    for(const width of [390,1365]){
      const ctx=await browser.newContext({viewport:{width,height:900}})
      try{
        const page=await ctx.newPage()
        page.on('pageerror',e=>errors.push(e.message))
        page.on('console',msg=>{if(['warning','error'].includes(msg.type())) errors.push(msg.text())})
        const goto=async url=>{
          await page.goto(base+url,{waitUntil:'networkidle'})
          await page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.id))
        }
        for(const [kind,dir,query] of [['model','models','Glimmer'],['lab','labs','CPU'],['paper','papers','Glimmer'],['course','course','训练']]){
          const rows=catalog.filter(r=>r.kind===kind)
          const directory=page.locator('.content-directory')
          await goto('/zh-cn/'+dir+'/')
          const filter=directory.getByRole('searchbox')
          for(const term of ['',query,'zz_no_match_181']){
            await filter.fill(term)
            const expected=rows.filter(r=>[r.title,r.description,r.family,r.part].filter(Boolean).join(' ').toLowerCase().includes(term.toLowerCase()))
            await page.waitForFunction(n=>document.querySelectorAll('.directory-group ol li').length===n,expected.length)
            const items=await directory.locator('.directory-group ol li').evaluateAll(nodes=>nodes.map(li=>({
              href:li.querySelector('a').getAttribute('href'),description:li.querySelector('p').textContent,
              hardware:li.querySelector('small')?.textContent
            })))
            const got=new Map(items.map(r=>[r.href,r]))
            for(const r of expected){
              const target=got.get('/llm-from-zero'+r.link)
              assert.ok(target,r.id)
              assert.equal(target.description,r.description||'')
              if(r.hardware) assert.equal(target.hardware,'实验条件：'+(Array.isArray(r.hardware)?r.hardware.join(' / '):r.hardware))
            }
            assert.equal(await directory.locator('[role=status]').innerText(),expected.length+' 篇')
            checks.push({width,kind,term,matches:items.length})
          }
        }
        const lesson=byId.get('course-model-parameters-training')
        await goto(lesson.link)
        const lab=page.locator('.parameter-lab')
        await lab.getByRole('button',{name:'训练一步',exact:true}).click()
        await page.waitForFunction(()=>document.querySelector('.parameter-lab .metrics strong')?.textContent==='1')
        const related=page.getByRole('navigation',{name:'相关讲解与实验'})
        for(const id of lesson.related){
          const r=byId.get(id)
          assert.equal(await related.getByRole('link',{name:r.title,exact:true}).getAttribute('href'),'/llm-from-zero'+r.link)
        }
        await page.getByRole('button',{name:'收藏本篇',exact:true}).click()
        await page.locator('.vp-doc h2').last().evaluate(n=>n.scrollIntoView({behavior:'instant'}))
        await page.waitForFunction(()=>JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname))?.scrollY>0)
        await goto('/zh-cn/reading')
        const saved=page.locator('.saved-item').getByRole('link',{name:lesson.title,exact:true})
        await saved.waitFor()
        assert.equal(await page.locator('.reading-library ol').getByRole('link',{name:lesson.title,exact:true}).count(),1)
        await saved.click()
        await page.waitForURL(base+lesson.link)
        await page.getByRole('button',{name:'已收藏',exact:true}).waitFor()
        await page.waitForFunction(()=>window.scrollY>0)
        await related.getByRole('link',{name:byId.get('lab-one-parameter').title,exact:true}).click()
        const dest=byId.get('lab-one-parameter')
        await page.waitForURL(base+dest.link)
        assert.equal(await related.getByRole('link',{name:'打开配套实验源码'}).getAttribute('href'),dest.codeLink)
        await goto('/zh-cn/reading')
        await page.getByRole('button',{name:'移除收藏：'+lesson.title,exact:true}).click()
        await page.getByText('已移除收藏。',{exact:true}).waitFor()
        await page.reload({waitUntil:'networkidle'})
        assert.equal(await page.locator('.saved-item').count(),0)
        checks.push({width,oneParameterSteps:1,related:lesson.related.length,sourceLink:dest.codeLink,
          bookmarkSaved:true,recentLink:true,progressRestored:true,removalPersisted:true})
      }finally{await ctx.close()}
    }
  }finally{await browser.close()}
  assert.deepEqual(errors,[])
  await fs.writeFile(path.join(__dirname,'reader.json'),JSON.stringify({checks,errors},null,2)+'\n')
  console.log('Verified',checks.length,'reader interactions/groups')
}
main().catch(error=>{console.error(error);process.exitCode=1})
