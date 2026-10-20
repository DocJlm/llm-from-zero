async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)}
  const capture=async(name,target)=>{
    await target.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-110,behavior:'instant'}))
    const path='output/playwright/replication1703-formal/'+name+'.png'
    await page.screenshot({path,animations:'disabled'});shots.push(path)
  }
  try{
    page.researchQA={errors:[],console:[],failedRequests:[],badResponses:[]}
    await page.setViewportSize({width:1440,height:1000})
    await page.reload();await page.waitForFunction(()=>document.querySelectorAll('.rt-matrix-scroll').length===2)
    await page.evaluate(()=>document.fonts.ready)
    const root=page.locator('[data-replication-mode="trace"]')
    await root.getByRole('combobox',{name:'数值精度',exact:true}).selectOption('float32')
    await root.getByRole('combobox',{name:'权重存储方向',exact:true}).selectOption('transposed')
    const desktop=await root.locator('.rt-matrices').evaluate(e=>({
      gridRight:e.getBoundingClientRect().right,
      boxes:[...e.querySelectorAll('.rt-matrix-scroll')].map(x=>({left:x.getBoundingClientRect().left,right:x.getBoundingClientRect().right,client:x.clientWidth,scroll:x.scrollWidth}))
    }))
    assert(desktop.boxes[1].left>desktop.boxes[0].right&&desktop.boxes.every(x=>x.scroll<=x.client+1),'desktop two readable matrices')
    checks.push({desktop});await capture('matrix-desktop-repaired',root.locator('.rt-current'))
    await page.getByRole('switch',{name:'切换为深色',exact:true}).click()
    await page.setViewportSize({width:320,height:900})
    await page.waitForFunction(()=>document.querySelector('.VPSidebar').getBoundingClientRect().right<=1)
    const labels=['初始前向','第一次 eval','第二次 eval','第一次 train','第二次 train']
    for(const dtype of ['float64','float32'])for(const storage of ['standard','transposed'])for(const merge of ['yes','no']){
      await root.getByRole('combobox',{name:'数值精度',exact:true}).selectOption(dtype)
      await root.getByRole('combobox',{name:'权重存储方向',exact:true}).selectOption(storage)
      await root.getByRole('combobox',{name:'是否允许合并',exact:true}).selectOption(merge)
      for(const label of labels){
        await root.getByRole('button',{name:new RegExp('^'+label)}).click()
        const geometry=await root.evaluate(e=>({
          client:e.clientWidth,scroll:e.scrollWidth,
          pageWidth:document.documentElement.scrollWidth,viewport:innerWidth,
          matrices:[...e.querySelectorAll('.rt-matrix-scroll')].map(m=>({
            client:m.clientWidth,scroll:m.scrollWidth,tabindex:m.getAttribute('tabindex'),
            overflow:getComputedStyle(m).overflowX,right:m.getBoundingClientRect().right,
            gridRight:m.parentElement.getBoundingClientRect().right
          }))
        }))
        assert(geometry.pageWidth<=geometry.viewport&&geometry.scroll<=geometry.client+1,'root clipping '+dtype+storage+merge+label)
        assert(geometry.matrices.length===2&&geometry.matrices.every(m=>m.right<=m.gridRight+1&&m.tabindex==='0'&&m.overflow==='auto'),'contained accessible matrices')
        checks.push({dtype,storage,merge,label,geometry})
      }
    }
    await root.getByRole('combobox',{name:'是否允许合并',exact:true}).selectOption('yes')
    await root.getByRole('button',{name:/^第一次 eval/}).click()
    assert((await root.locator('.rt-errors dd').allTextContents()).every(x=>Number(x)>0),'retained nonzero float32 errors')
    const names=['权重矩阵，窄屏可横向滚动','输出矩阵，窄屏可横向滚动']
    for(let i=0;i<names.length;i++){
      const region=root.getByRole('region',{name:names[i],exact:true})
      await region.focus();for(let n=0;n<28;n++)await region.press('ArrowRight')
      await page.waitForFunction(i=>{const e=document.querySelectorAll('.rt-matrix-scroll')[i];return e.scrollLeft>=e.scrollWidth-e.clientWidth-2},i)
      const last=await region.evaluate(e=>({
        client:e.clientWidth,scroll:e.scrollWidth,left:e.scrollLeft,
        right:e.getBoundingClientRect().right,lastCellRight:e.querySelector('tr:last-child td:last-child').getBoundingClientRect().right,
        focus:e.matches(':focus-visible'),outline:parseFloat(getComputedStyle(e).outlineWidth),
        text:e.querySelector('tr:last-child td:last-child').textContent
      }))
      assert(last.lastCellRight<=last.right+1&&last.focus&&last.outline>=2,'keyboard visible last matrix cell')
      checks.push({region:names[i],last});await capture('matrix320-'+(i?'output':'weight')+'-end',region)
    }
    await page.setViewportSize({width:390,height:844})
    const mobile=await root.evaluate(e=>({client:e.clientWidth,scroll:e.scrollWidth}))
    assert(mobile.scroll<=mobile.client+1,'390 matrices contained');checks.push({mobile390:mobile})
    await capture('matrix390-repaired',root.locator('.rt-matrices'))
    await page.setViewportSize({width:1440,height:1000})
    await page.getByRole('switch',{name:'切换为浅色',exact:true}).click()
    await root.getByRole('button',{name:'复位本例',exact:true}).click()
    const counts=await page.locator('.vp-doc').evaluate(e=>({h2:e.querySelectorAll('h2').length,math:e.querySelectorAll('.katex').length,errors:e.querySelectorAll('.katex-error').length}))
    assert(counts.h2===8&&counts.math===32&&counts.errors===0,'final page structure')
    checks.push({counts});await page.evaluate(()=>scrollTo({top:0,behavior:'instant'}))
    return {passed:Object.values(page.researchQA).every(a=>!a.length),checks,shots,diagnostics:page.researchQA}
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.researchQA}}
}
