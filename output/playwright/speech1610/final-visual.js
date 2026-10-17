async page => {
  const checks=[],shots=[],w=m=>page.locator('[data-generation-mode="'+m+'"]');
  const assert=(ok,msg)=>{if(!ok)throw Error(msg)};
  const read=async m=>JSON.parse(await w(m).locator('.raw-record pre').textContent());
  const settle=async()=>page.waitForTimeout(80);
  const capture=async(mode,name,target=null,bottom=false)=>{
    const el=target??w(mode);await el.evaluate(e=>e.scrollIntoView({block:'start',behavior:'instant'}));
    let offset=-110;if(bottom)offset+=Math.max(0,(await w(mode).boundingBox()).height-(page.viewportSize().height-210));
    await page.evaluate(y=>window.scrollBy(0,y),offset);await settle();
    const path='output/playwright/speech1610/'+name+'.png';await page.screenshot({path,fullPage:false});
    shots.push({path,mode,viewport:page.viewportSize()});
  };
  async function layout(label){
    const result=await page.evaluate(()=>({width:innerWidth,root:document.documentElement.scrollWidth,
      math:document.querySelectorAll('.vp-doc .katex').length,display:document.querySelectorAll('.vp-doc .katex-display').length,
      invisibleMath:[...document.querySelectorAll('.vp-doc .katex')].filter(e=>!e.getBoundingClientRect().width||!e.getBoundingClientRect().height).length,
      widgets:[...document.querySelectorAll('.generation-lab')].map(e=>({mode:e.dataset.generationMode,client:e.clientWidth,scroll:e.scrollWidth})),
      compactTables:[...document.querySelectorAll('.codec-table,.rating-table,.training-table,.history-table')].map(e=>({class:e.className,container:e.parentElement.clientWidth,scroll:e.parentElement.scrollWidth}))}));
    assert(result.root===result.width&&result.math===476&&result.display===106&&!result.invisibleMath,'layout '+label);
    assert(result.widgets.every(x=>x.scroll<=x.client+1)&&result.compactTables.every(x=>x.scroll<=x.container+1),'compact tables '+label);
    checks.push({layout:label,...result});
  }
  try{
    await page.evaluate(()=>document.fonts.ready);
    const answers=page.locator('.vp-doc summary').filter({hasText:/^展开完整解答$/});assert(await answers.count()===6,'six answers');
    for(let i=0;i<6;i++)await answers.nth(i).click();
    assert(await w('playback').locator('h3').textContent()==='声音准备好了，为什么还没播完？','updated title');
    await layout('final desktop1440x1000');
    await w('codec').getByLabel('生成顺序').selectOption('ramp');
    await w('codec').getByRole('button',{name:'选择原坐标3,2，编号0',exact:true}).click();await settle();
    const changed=(await read('codec')).computed;assert(changed.target.value===0&&changed.history.length===11&&changed.missing.length===3,'compact cell interaction');
    checks.push({codecZero:changed.target,missing:changed.missing});
    await w('codec').getByRole('button',{name:'选择原坐标1,1，编号2',exact:true}).click();
    await w('codec').getByLabel('生成顺序').selectOption('one');
    await capture('codec','final-desktop-codec-top');await capture('codec','final-desktop-codec-bottom',null,true);
    await page.getByRole('switch',{name:'切换为深色',exact:true}).click();await capture('codec','final-desktop-codec-dark');
    await page.getByRole('switch',{name:'切换为浅色',exact:true}).click();
    await w('playback').getByLabel('场景').selectOption('P09');await settle();
    assert((await read('playback')).saved.actual[0].last_valid_end_ms===130,'short tail preserved');
    await capture('playback','final-desktop-playback-tail');await capture('playback','final-desktop-playback-tail-bottom',null,true);
    await w('playback').getByLabel('场景').selectOption('P01');
    await w('training').getByLabel('检查哪一层').selectOption('denominator');await settle();
    assert((await read('training')).computed.pooled===3.5,'rank view');
    await capture('training','final-desktop-denominator');
    await w('training').getByLabel('检查哪一层').selectOption('labels');
    await page.setViewportSize({width:390,height:844});await layout('final mobile390x844');
    const svg=await w('condition').locator('svg').evaluate(e=>({box:e.getBoundingClientRect().toJSON(),
      texts:[...e.querySelectorAll('text')].map(x=>({text:x.textContent,box:x.getBoundingClientRect().toJSON()}))}));
    assert(svg.texts.every(x=>x.box.height>=11&&x.box.left>=svg.box.left-1&&x.box.right<=svg.box.right+1),'mobile SVG text');
    checks.push({mobileSVG:svg});
    await capture('condition','final-mobile-condition');
    await capture('history','final-mobile-history',w('history').locator('.scroll-table'));
    await capture('duration','final-mobile-duration-table',w('duration').locator('.scroll-help'));
    await capture('codec','final-mobile-codec-tables',w('codec').locator('.two-column'));
    await capture('codec','final-mobile-codec-bottom',null,true);
    await capture('quality','final-mobile-quality');
    await w('training').getByRole('checkbox').check();await settle();
    await layout('final mobile shifted-labels');
    await capture('training','final-mobile-training-top');await capture('training','final-mobile-training-bottom',null,true);
    await w('training').getByRole('checkbox').uncheck();
    for(const mode of ['duration','playback','cancel']){
      const table=w(mode).locator('.scroll-table').first();
      assert(await table.evaluate(e=>e.scrollWidth>e.clientWidth),'wide table remains intentional');
      await table.focus();await table.press('ArrowRight');await page.waitForTimeout(150);
      const moved=await table.evaluate(e=>e.scrollLeft);assert(moved>0,'wide table keyboard '+mode);
      checks.push({finalTableScroll:mode,moved});
    }
    page.speechQA.checks.push(...checks);page.speechQA.screenshots.push(...shots);
    return{passed:true,checks,screenshots:shots,diagnostics:{errors:page.speechQA.errors,warnings:page.speechQA.warnings,badResponses:page.speechQA.badResponses}};
  }catch(error){page.speechQA.checks.push(...checks);page.speechQA.screenshots.push(...shots);return{passed:false,error:String(error),checks,screenshots:shots}}
}
