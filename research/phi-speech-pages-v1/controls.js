async page => {
  await page.goto('http://127.0.0.1:4267/llm-from-zero/zh-cn/labs/audio-frame-ledger')
  await page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.id))
  const root=page.getByRole('region',{name:'声学帧实验'})
  const source=root.getByRole('combobox',{name:'输入材料'})
  const slider=root.getByRole('slider')
  const out=[]
  async function sample(id) {
    const texts=async()=>[await slider.inputValue(),await root.locator('.frame-range').innerText()]
    const positions=[await texts()]
    if (await slider.isEnabled()) {
      await slider.press('ArrowRight')
      positions.push(await texts())
    }
    await root.getByRole('button',{name:'查看最后一组'}).click()
    positions.push(await texts())
    const item={id,positions,samples:await root.locator('.frame-samples').innerText(),
      totals:await root.locator('.frame-totals').innerText(),max:await slider.getAttribute('max')}
    if (id.startsWith('speech-')) {
      const audio=root.locator('audio')
      await page.waitForFunction(()=>document.querySelector('.frame-ledger audio')?.readyState>=1)
      await root.getByRole('button',{name:'将播放器移到组首'}).click()
      const timing=await audio.evaluate(a=>({time:a.currentTime,duration:a.duration}))
      await audio.evaluate(async a=>{a.muted=true; a.currentTime=0; await a.play()})
      await page.waitForFunction(()=>document.querySelector('.frame-ledger audio').currentTime>=.15)
      await audio.evaluate(a=>a.pause())
      const asset=await audio.evaluate(async a=>{
        const response=await fetch(a.currentSrc)
        const raw=await response.arrayBuffer()
        const h=await crypto.subtle.digest('SHA-256',raw)
        return {status:response.status,bytes:raw.byteLength,sha256:Array.from(new Uint8Array(h),x=>x.toString(16).padStart(2,'0')).join('')}
      })
      await root.locator('summary').click()
      const script=await root.locator('details p').innerText()
      await root.locator('summary').click()
      const wave=await root.locator('.frame-wave i').evaluateAll(nodes=>nodes.map(e=>[parseFloat(e.style.height),e.classList.contains('selected')]))
      Object.assign(item,{asset,timing,script,wave})
    }
    out.push(item)
  }
  for (const id of ['speech-main','speech-correction']) {
    await source.selectOption(id)
    await sample(id)
  }
  await source.selectOption('length')
  for(const rate of [8000,16000]) {
    await root.getByRole('combobox',{name:'采样率'}).selectOption(String(rate))
    for(const id of ['first','before','after','second']) {
      await root.getByRole('combobox',{name:'输入长度'}).selectOption(id)
      await sample(rate+'-'+id)
    }
  }
  return out
}
