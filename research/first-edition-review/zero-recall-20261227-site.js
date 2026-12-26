async page=>{
  const {base,folder,examples,cases,targets}=__CFG__
  const visits=[],pictures=[],errors=[]
  const ok=(x,note)=>{if(!x)throw Error(JSON.stringify(note))}
  for(const [width,size] of [[320,22],[390,17],[768,22],[1280,17]]){
    const ctx=await page.context().browser().newContext({viewport:{width,height:1000},reducedMotion:'reduce',colorScheme:size===22?'dark':'light'})
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(22000)
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push([m.text().slice(0,180),m.location()?.url?.slice(-98)])})
      p.on('pageerror',e=>errors.push(e.message.slice(0,150)))
      p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().slice(-120)])})
      const ready=async()=>{
        await p.waitForFunction(n=>getComputedStyle(document.querySelector('main .vp-doc p')).fontSize===n+'px',size)
        await p.evaluate(()=>document.fonts.ready.then(()=>true))
      }
      const shoot=async (el,name)=>{
        const file=name+'-'+width+'.png'
        const height=(await el.boundingBox()).height
        if(height>830)await p.setViewportSize({width,height:Math.ceil(height)+310})
        await el.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
        await p.waitForTimeout(320)
        await el.screenshot({path:folder+'/'+file,animations:'disabled'})
        pictures.push({file,width})
        if(height>830)await p.setViewportSize({width,height:1000})
      }
      const [[early,[zero]],[middle,[end]],[advanced,[panelId,scriptId]]]=Object.entries(targets)
      const route=(file,id)=>base+file+'#'+id
      const positions=[]
      const arrive=async(file,id)=>{
        await p.waitForURL(route(file,id))
        const title=p.locator('main #'+id)
        await title.waitFor()
        await ready()
        await p.waitForTimeout(680)
        const y=(await title.boundingBox()).y
        ok(y>=42&&y<=410,{id,width,y})
        positions.push(y)
      }
      const hashes=async id=>p.locator('main #'+id).evaluate(async node=>{
        const values=[]
        let el=node.nextElementSibling
        while(el&&!/^H[1-4]$/.test(el.tagName)){
          const blocks=[...el.querySelectorAll('pre code')].filter(c=>c.closest('.language-python'))
          for(const c of blocks){
            const code=c.textContent.replace(/\r\n/g,'\n').replace(/\n$/,'')
            const arr=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(code))
            values.push(Array.from(new Uint8Array(arr),b=>b.toString(16).padStart(2,'0')).join(''))
          }
          el=el.nextElementSibling
        }
        return values
      })
      let snippets=0
      const checkCode=async id=>{
        const observed=await hashes(id)
        ok(JSON.stringify(observed)===JSON.stringify(examples[id]),{width,id,observed,expected:examples[id]})
        snippets+=observed.length
      }
      await p.goto(route(early,zero))
      const settings=p.getByRole('button',{name:'阅读设置',exact:true})
      await settings.waitFor()
      if(size===22){
        await settings.click()
        await p.getByRole('slider',{name:/字号/}).press('End')
        await settings.click()
      }
      await ready()
      await checkCode(zero)
      const q=p.locator('main summary').filter({hasText:'原来那行代码会显示什么'})
      await q.press('Space')
      const jump=q.locator('..').locator('a[href$="#'+panelId+'"]')
      await jump.press('Enter')
      await arrive(advanced,panelId)
      const panel=p.getByRole('region',{name:'零分和空值怎样影响宏平均召回率'})
      const keys=panel.getByRole('checkbox')
      const rules=panel.getByRole('group',{name:'计入规则'}).getByRole('button')
      const modes=['defined','truth','zero','text']
      ok(await keys.count()===4&&await rules.count()===4,'controls')
      let states=0,maxOverflow=0
      let last=15
      const examine=async(mask,policy)=>{
        const actual=await panel.evaluate(el=>{
          const $=css=>el.querySelector(css)
          const rows=Array.from(el.querySelectorAll('.item'))
          const overflow=Math.max(document.documentElement.scrollWidth-innerWidth,
            ...[el,...el.querySelectorAll('.item,.reason,.answer,.rules button,.formula,.result')].map(n=>n.scrollWidth-n.clientWidth))
          return {
            checked:rows.reduce((v,node,i)=>v+(node.querySelector('input').checked?(1<<i):0),0),
            enabled:rows.filter(r=>['计入','补零计入'].includes(r.querySelector('.reason').innerText)).map(r=>r.querySelector('input').getAttribute('aria-label')),
            current:Array.from(el.querySelectorAll('.rules button')).map(b=>b.getAttribute('aria-pressed')),
            mean:$('.answer').innerText,formula:$('.formula')?.innerText||null,
            count:Number($('.result b').innerText),overflow,
            wrong:rows.filter(r=>r.querySelector('.warn')).map(r=>r.querySelector('input').getAttribute('aria-label'))
          }
        })
        const expected=cases.find(r=>r.mask===mask&&r.policy===policy)
        const errIds=policy==='truth'&&(mask&8)?['H04']:policy==='zero'&&(mask&4)?['H03']:[]
        const exactTerms=expected.included.map(id=>({H01:'2/3',H02:'1',H03:'0',H04:'0'}[id]))
        const formula=expected.mean===null?null:'('+exactTerms.join(' + ')+') ÷ '+exactTerms.length+' = '+expected.mean
        ok(actual.checked===mask&&actual.current.every((v,i)=>v===String(policy===modes[i]))&&
           actual.enabled.join('/')===expected.included.join('/')&&actual.wrong.join('/')===errIds.join('/')&&
           actual.count===expected.included.length&&actual.formula===formula&&
           actual.mean==='宏平均 '+(expected.mean??'无定义')&&actual.overflow<=1,{width,actual,expected,formula})
        maxOverflow=Math.max(actual.overflow,maxOverflow)
      }
      await examine(15,'defined')
      for(let n=0;n<16;n++){
        const next=15^(n^(n>>1))
        for(let bit=0;bit<4;bit++)if((last^next)&(1<<bit))await keys.nth(bit).press('Space')
        for(const [idx,policy] of modes.entries()){
          await rules.nth(idx).press(idx%2===0?'Enter':'Space')
          await examine(next,policy)
          states++
          if(next===15&&(idx===0||idx===1))await shoot(panel,idx?'truth':'defined')
        }
        last=next
      }
      await panel.getByRole('button',{name:'恢复四题'}).press('Enter')
      await examine(15,'defined')
      await p.locator('main a[href="#'+scriptId+'"]').filter({hasText:'直接从'}).press('Enter')
      await arrive(advanced,scriptId)
      await checkCode(scriptId)
      await p.locator('main a[href$="#'+zero+'"]').filter({hasText:'零分和未填'}).press('Enter')
      await arrive(early,zero)
      await p.goto(route(middle,end))
      await ready()
      await checkCode(end)
      const lastQ=p.locator('main summary').filter({hasText:'严格检查就够了吗'})
      await lastQ.press('Enter')
      ok((await lastQ.locator('..').innerText()).includes('EOS'),'target answer')
      ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'sequence overflow')
      visits.push({width,size,states,snippets,maxOverflow,positions,reset:true})
    }finally{await ctx.close()}
  }
  return {visits,pictures,errors}
}
