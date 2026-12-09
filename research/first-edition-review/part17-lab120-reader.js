async page=>{
  const {entry,guide,width,theme,shots,work,records,paths}=__CONFIG__
  const errors=[],captures=[],files=[],states=[],packets=[]
  const eq=(a,b,k)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(k+' '+JSON.stringify([a,b]).slice(0,360))}
  page.on('pageerror',e=>errors.push(String(e)))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  const size=height=>page.setViewportSize({width,height})
  await size(900)
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  await page.goto(entry+'#release-clock',{waitUntil:'load'})
  const time=page.locator('.record-evidence[data-evidence=time]')
  const packet=page.locator('.record-evidence[data-evidence=files]')
  await time.waitFor()
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  eq(await page.locator('html').evaluate(el=>el.classList.contains('dark')),theme==='dark','theme')
  const fit=async()=>{
    const spill=await page.evaluate(()=>document.documentElement.scrollWidth)
    if(spill>width)throw Error('page width '+spill)
  }
  const shot=async(box,label)=>{
    const name=label+'-'+width+'.png'
    await size(1800)
    await box.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    await box.screenshot({path:shots+'/'+name,animations:'disabled'})
    await size(900)
    captures.push(name)
  }
  const slider=time.getByRole('slider')
  const reset=box=>box.getByRole('button',{name:'复位',exact:true}).click()
  const original=async(name,box)=>{
    const panel=page.locator('[data-record-mode='+name+']')
    await panel.locator('xpath=ancestor::details[1]/summary').click()
    await panel.waitFor()
    const result=[]
    if(name==='resources'){
      for(const id of ['unknown_end','authored_confirmed_end_170']){
        await panel.locator('select').selectOption(id)
        const raw=JSON.parse(await panel.locator('.rr-record pre').textContent()).result
        eq(raw.id,id,'old timeline')
        eq(raw.summary.per_device_class['GPU-A'].known_device_seconds,id==='unknown_end'?480:520,'old devices')
        result.push(raw.id)
      }
    }else{
      for(const id of ['unchanged','changed_file','changed_file_and_manifest'])for(const basis of ['internal_only','prior_anchor']){
        await panel.locator('select').first().selectOption(id)
        await panel.locator('select').last().selectOption(basis)
        const raw=JSON.parse(await panel.locator('.rr-record pre').textContent()).result
        eq([raw.packet.id,raw.outcome.mode],[id,basis],'old packet')
        eq(raw.outcome.accepted,id==='unchanged'||(id==='changed_file_and_manifest'&&basis==='internal_only'),'old outcome')
        result.push(raw.outcome.accepted)
      }
    }
    await fit()
    await panel.locator('xpath=ancestor::details[1]/summary').click()
    await box.waitFor()
    return result
  }
  await fit()
  for(const n of [160,170,180,150]){
    await time.locator('.ticks button').filter({hasText:String(n)}).click()
    eq(await slider.inputValue(),String(n),'preset')
  }
  for(const kind of ['last_observation','release_confirmed']){
    await time.locator('select').selectOption(kind)
    await slider.focus()
    await page.keyboard.press('Home')
    for(let n=150;n<=180;n++){
      if(n!==150)await page.keyboard.press('ArrowRight')
      const got=await time.evaluate(el=>{
        const txt=q=>el.querySelector(q).textContent.trim()
        const read=JSON.parse(txt('.evidence pre'))
        const geometry=node=>{
          const lane=node.parentElement.getBoundingClientRect(),mark=node.getBoundingClientRect()
          return [260*(mark.left-lane.left)/lane.width-20,260*(mark.right-lane.left)/lane.width-20]
        }
        return {
          number:txt('output'),complete:txt('.highlight strong'),raw:read.evidence,
          metrics:[...el.querySelectorAll('.metrics dd')].map(n=>parseInt(n.textContent)),
          open:!!el.querySelector('[data-attempt=C] .open'),
          intervals:[...el.querySelectorAll('.track:not(.merged) .lane i')].map(geometry),
          bands:[...el.querySelectorAll('.merged .lane i')].map(geometry),
          pressed:[...el.querySelectorAll('.ticks button[aria-pressed=true]')].map(x=>x.textContent),
          overflow:[...el.querySelectorAll('select,.track,button,.highlight,.metrics')].some(e=>e.scrollWidth>e.clientWidth+1),
          width:document.documentElement.scrollWidth
        }
      })
      const base=records.samples[n-150][kind]
      const known=kind==='release_confirmed'
      eq(got.number,n+' 秒','time')
      eq(got.complete,(known?'合计 ':'至少 ')+(480+2*(n-150))+' 设备秒','gpu')
      eq(got.open,!known,'endpoint')
      eq(got.raw.record,base,'record')
      eq(got.raw.kind,kind,'kind')
      eq(got.pressed,n%10?[]:[String(n)],'pressed')
      eq(got.metrics,[350+n-150,240+Math.max(n-160,0),260,Math.min(180-n,20)],'four clocks')
      if(got.width>width||got.overflow)throw Error('timeline overflow')
      function ranges(actual,expected){
        eq(actual.length,expected.length,'interval count')
        actual.forEach((r,i)=>r.forEach((v,j)=>{
          if(!Number.isFinite(v)||Math.abs(v-expected[i][j])>.12)throw Error('bar endpoint '+[v,expected[i][j]])
        }))
      }
      ranges(got.intervals,[[-20,0],[0,120],[30,90],[120,n],[100,160],[180,240]])
      ranges(got.bands,base.intervals)
      if(n===170){
        await shot(time,known?'confirmed':'observed')
        await slider.focus()
      }
      states.push([n,known])
    }
  }
  await reset(time)
  eq([await slider.inputValue(),await time.locator('select').inputValue()],['150','last_observation'],'reset time')
  const legacyTime=await original('resources',time)
  await packet.locator('.hashes summary').click()
  for(const item of records.variants){
    await packet.locator('select').selectOption(item.variant)
    const r=JSON.parse(await packet.locator('.evidence pre').textContent()).evidence
    const c=item.check
    eq(r.variant,item.variant,'case')
    eq(r.check,c,'verifier')
    eq(await packet.locator('.highlight strong').textContent(),c.accepted?'三项均通过':'未满足交付要求','verdict')
    eq(await packet.locator('.checks strong').allTextContents(),
       [c.internal_consistency,c.manifest_matches_saved,c.exact_file_set].map(ok=>ok?'是':'否'),'columns')
    eq(await packet.locator('.names code').allTextContents(),[...c.missing,...c.extra],'file set')
    eq(await packet.locator('.hashes code').allTextContents(),[c.manifest_sha256,records.anchor],'hashes')
    eq(await packet.locator('.highlight span').textContent(),'清单列出 '+item.listed+' 份文件，另有清单本身','count')
    await fit()
    if(item.variant==='substitute_name')await shot(packet,'renamed')
    packets.push(item.variant)
  }
  await reset(packet)
  eq(await packet.locator('select').inputValue(),'unaltered','reset packet')
  const legacyPackets=await original('integrity',packet)
  const follow=async(url,fragment)=>{
    await page.locator('a[href$="'+url.split('/').at(-1)+fragment+'"]').first().click()
    await page.waitForURL(url+fragment)
    await page.locator(fragment).waitFor()
    await fit()
  }
  await follow(guide,'#packet-reader')
  for(const name of paths){
    const [dl]=await Promise.all([page.waitForEvent('download'),page.locator('a[href$="/'+name+'"]').first().click()])
    eq(dl.suggestedFilename(),name,'archive')
    await dl.saveAs(work+'/'+name)
    files.push(name)
  }
  await follow(entry,'#required-files')
  await follow(guide,'#release-reader')
  await follow(entry,'#release-clock')
  return {width,theme,errors,captures,files,totalStates:states.length,packets,legacyTime,legacyPackets}
}
