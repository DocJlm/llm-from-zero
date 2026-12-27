async page=>{
  const {base,folder}=__CONFIG__
  const errors=[],visits=[],pictures=[]
  const expect=(ok,msg)=>{if(!ok)throw Error(JSON.stringify(msg))}
  const cases=[
    ['MAMBA-TRANSFORMER Synergy',['hunyuan-turbos']],
    ['arXiv:2604.14148v1',['seedance','seedance-audio-video','seedance-evaluation']],
    ['arXiv: 2604.14148v1',['seedance','seedance-audio-video','seedance-evaluation']],
    ['2604.14148v2',[]],
    ['2023.acl-long.792',['llm-blender']],
    ['hy3 正式发布',['hunyuan-hy3']],
    ['weizenbaum.eliza.1966.pdf',['eliza']],
    ['365153.365168',['eliza']],
    ['more autonomy',['flash-task-time']],
    ['我们第一个 Flash 模型',['flash-task-time']],
    ['finn17a.pdf',['maml']],
    ['2507.13264v1',['voxtral']]
  ]
  for(const [width,font] of [[320,22],[390,17],[768,22],[1280,17]]){
    const touch=width<500
    const ctx=await page.context().browser().newContext({
      viewport:{width,height:950},hasTouch:touch,colorScheme:font===22?'dark':'light',reducedMotion:'reduce'
    })
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(25000)
      const visit={width,font,touch,requests:[],outcomes:[]}
      let offline=false
      p.on('pageerror',e=>errors.push(e.message.slice(0,135)))
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,130))})
      p.on('request',r=>{if(offline&&/^https?:/.test(r.url()))visit.requests.push([r.method(),r.resourceType()])})
      p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
      await p.goto(base+'zh-cn/papers/',{waitUntil:'networkidle'})
      const directory=p.locator('.content-directory')
      const search=directory.getByRole('searchbox',{name:'筛选本目录'})
      const items=directory.locator('.directory-group li')
      await search.waitFor()
      await p.evaluate(n=>document.documentElement.style.setProperty('--ev-doc-font-size',n+'px'),font)
      await p.evaluate(()=>document.fonts.ready)
      const measure=async()=>directory.evaluate(el=>{
        const links=[...el.querySelectorAll('.directory-group li small a')]
        const extras=[...el.querySelectorAll('.other-reading a')]
        const bad=links.filter(a=>a.target!=='_blank'||!a.relList.contains('noopener')||!a.relList.contains('noreferrer'))
        const spill=links.filter(a=>Array.from(a.getClientRects()).some(r=>r.left<0||r.right>innerWidth+1))
        return {links:links.length,second:extras.length,bad:bad.length,offscreen:spill.length,
          missing:extras.filter(a=>!a.getAttribute('aria-label')?.includes(a.textContent.trim())).length,
          overflow:document.documentElement.scrollWidth-innerWidth}
      })
      const initial=await measure()
      expect(initial.links===184&&initial.second===32&&!initial.bad&&!initial.offscreen&&!initial.missing&&initial.overflow<=1,initial)
      visit.sizes=initial
      await ctx.setOffline(true)
      offline=true
      async function filter(q,n){
        await search.fill(q)
        await p.waitForFunction(count=>document.querySelector('.content-directory [role=status]').textContent.trim()===count+' 篇',n)
      }
      for(const [q,slugs] of cases){
        await filter(q,slugs.length)
        const found=await items.evaluateAll(els=>els.map(e=>new URL(e.querySelector('.directory-chapter').href).pathname.split('/').at(-1)))
        expect(String([...found].sort())===String([...slugs].sort()),[q,found])
        if(!found.length)expect(await directory.locator('.directory-empty').isVisible(),'empty')
        if(['365153.365168','more autonomy'].includes(q)){
          const detail=items.first().locator('.other-reading a')
          const target=await detail.getAttribute('href')
          if(q.startsWith('365'))expect(target.endsWith('/weizenbaum.eliza.1966.pdf'),target)
          else expect(target==='https://api-docs.deepseek.com/news/news261214/',target)
          await search.focus()
          await search.press('Tab')
          expect(await items.first().locator('.directory-chapter').evaluate(e=>e===document.activeElement),'chapter first')
          await p.keyboard.press('Tab')
          expect(await items.first().locator('small a').first().evaluate(e=>e===document.activeElement),'original second')
          await p.keyboard.press('Tab')
          expect(await detail.evaluate(e=>e===document.activeElement),'companion third')
          await items.first().evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
          const tag=q.startsWith('365')?'eliza':'flash'
          const file='directory-'+tag+'-'+width+'.png'
          await p.screenshot({path:folder+'/'+file,animations:'disabled'})
          pictures.push({width,file})
        }
        visit.outcomes.push({q,found})
      }
      await filter('',152)
      expect(!visit.requests.length&&JSON.stringify(await measure())===JSON.stringify(initial),visit)
      offline=false
      await ctx.setOffline(false)
      await filter('More Autonomy',1)
      const article=items.first().locator('.directory-chapter')
      if(touch)await article.tap()
      else await article.press('Enter')
      await p.waitForURL('**/papers/flash-task-time')
      await p.locator('#two-clocks').waitFor()
      const content=p.locator('main .vp-doc')
      visit.twoSources=await content.locator('a').evaluateAll(links=>{
        const urls=new Set(links.map(a=>a.href))
        return urls.has('https://www.kimi.com/news/kimi-k3-2-flash')&&urls.has('https://api-docs.deepseek.com/news/news261214/')
      })
      expect(visit.twoSources,'article originals')
      visits.push(visit)
    }finally{await ctx.close()}
  }
  return {visits,errors,pictures}
}
