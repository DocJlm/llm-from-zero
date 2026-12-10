async page => {
  const {base,work,rows,pixels}=__CONFIG__
  const model='models/smolvlm', paper='papers/smolvlm', lab='labs/smolvlm-views'
  const main=page.locator('main .vp-doc')
  const widget=page.getByRole('region',{name:'卡片计数的真实模型回答'})
  const errors=[], checks=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  const verify=(v,msg)=>{if(!v)throw Error(msg)}
  async function search(q,target){
    await page.goto(base)
    await page.getByRole('button',{name:'搜索教程'}).click()
    const box=page.locator('.VPLocalSearchBox')
    await box.locator('input[type=search]').fill(q)
    await box.locator('a.result').filter({hasText:q}).first().click()
    await page.waitForURL(base+target)
    await main.locator('#'+target.split('#')[1]).waitFor()
  }
  async function layout(width){
    await main.locator('p').first().waitFor()
    for(const size of [16,19,22]){
      const result=await page.evaluate(s=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',s+'px')
        return [document.documentElement.scrollWidth,getComputedStyle(document.querySelector('main .vp-doc p')).fontSize]
      },size)
      verify(result[0]===width && result[1]===size+'px','layout '+result)
    }
    await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
  }
  async function bookmark(){
    await page.getByRole('button',{name:'收藏本篇',exact:true}).click()
    const paragraph=main.locator('p').filter({hasText:'以 256M 为例，视觉编码器处理'}).first()
    await paragraph.evaluate(el=>{const b=el.getBoundingClientRect();window.scrollBy({top:b.top+b.height*.25-128,behavior:'instant'})})
    await page.waitForFunction(path=>{
      const v=JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+path)||'null')
      return v?.position?.heading==='positions-per-view' && v.scrollY>0
    },new URL(base+model).pathname)
    const before=(await paragraph.boundingBox()).y
    await page.goto(base+'reading',{waitUntil:'networkidle'})
    const library=page.locator('.reading-library')
    await library.locator('.saved-item').filter({hasText:'SmolVLM 怎样用小模型读一张图和一段视频'}).waitFor()
    await library.locator('ol a').filter({hasText:'SmolVLM 怎样用小模型读一张图和一段视频'}).click()
    await page.waitForURL(base+model)
    await page.waitForFunction(y=>{
      const p=[...document.querySelectorAll('main p')].find(n=>n.textContent.includes('以 256M 为例，视觉编码器处理'))
      return p && Math.abs(p.getBoundingClientRect().y-y)<35
    },before)
    await page.getByRole('button',{name:'已收藏',exact:true}).click()
    await page.getByRole('button',{name:'收藏本篇',exact:true}).waitFor()
  }
  let code
  for(const width of [320,390,1280]){
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    await search('一幅视图留下 64 还是 81',model+'#positions-per-view')
    await layout(width)
    await bookmark()
    await main.getByRole('link',{name:'原论文里的训练与显存对照'}).click()
    await page.waitForURL(base+paper+'#read-the-memory-rows')
    await layout(width)
    const shown=await main.locator('pre code').filter({hasText:'blocks = []'}).innerText()
    verify(!code || code===shown,'rendered code');code=shown
    await main.getByRole('link',{name:'真实卡片计数实验'}).click()
    await page.waitForURL(base+lab+'#view-the-input')
    await layout(width)
    for(let id=0;id<4;id++){
      await widget.getByRole('combobox').selectOption(String(id))
      const refs=rows.filter(r=>r.case===id)
      const hashes=await widget.locator('img').evaluateAll(async imgs=>Promise.all(imgs.map(async img=>{
        await img.decode()
        const canvas=document.createElement('canvas')
        canvas.width=img.naturalWidth;canvas.height=img.naturalHeight
        const ctx=canvas.getContext('2d');ctx.drawImage(img,0,0)
        const rgba=ctx.getImageData(0,0,canvas.width,canvas.height).data
        const rgb=new Uint8Array(canvas.width*canvas.height*3)
        for(let i=0,j=0;i<rgba.length;i+=4){rgb[j++]=rgba[i];rgb[j++]=rgba[i+1];rgb[j++]=rgba[i+2]}
        const h=await crypto.subtle.digest('SHA-256',rgb)
        return Array.from(new Uint8Array(h),b=>b.toString(16).padStart(2,'0')).join('')
      })))
      const names=['case-'+id+'.png',...refs.flatMap(r=>Array.from({length:r.pixels[1]},(_,j)=>'case-'+id+'-'+r.mode+'-'+j+'.png'))]
      verify(JSON.stringify(hashes)===JSON.stringify(names.map(n=>pixels[n].rgb_sha256)),'visual pixels '+id)
      for(const r of refs){
        const panel=widget.getByRole('region',{name:r.mode==='global'?'只给全景':'局部与全景'})
        const actual=await panel.locator('dd').allInnerTexts()
        verify(actual[0]===r.image_tokens+' / '+r.input_length && actual[1]===r.answer+' · '+(r.exact?'命中':'未命中'),'score '+id)
        const summary=panel.locator('summary')
        if(!(await summary.evaluate(s=>s.parentElement.open))){await summary.focus();await summary.press('Enter')}
        verify(await panel.locator('details code').innerText()===r.new_tokens.join('，'),'output token IDs')
      }
    }
    await widget.getByRole('combobox').selectOption('2')
    const bounds=await widget.boundingBox()
    await page.setViewportSize({width,height:Math.max(900,Math.ceil(bounds.height)+220)})
    await widget.evaluate(el=>window.scrollBy(0,el.getBoundingClientRect().top-144))
    await widget.screenshot({path:work+'/views-'+width+'.png'})
    await page.setViewportSize({width,height:900})
    if(width===390){
      const [f]=await Promise.all([page.waitForEvent('download'),main.getByRole('link',{name:'卡片原图、处理后的视图与生成程序'}).click()])
      verify(!await f.failure() && f.suggestedFilename()==='smolvlm-views.zip','ZIP')
      await f.saveAs(work+'/smolvlm-views.zip')
    }
    await main.getByRole('link',{name:'从小块算出 64 个位置'}).click()
    await page.waitForURL(base+model+'#positions-per-view')
    checks.push({width,models:8,images:20,bookmark_restored:true})
  }
  verify(!errors.length,JSON.stringify(errors))
  return {checks,code,errors}
}
