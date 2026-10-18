async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)},root=m=>page.locator(`[data-video-generation-mode="${m}"]`);
  const capture=async name=>{const path=`output/playwright/video-generation1616-formal/${name}.png`;await page.screenshot({path});shots.push(path)};
  try{
    await capture('desktop-top');
    const defaults={};
    for(const mode of ['joint','clocks','cost','condition','latent','denominator']){
      const raw=root(mode).locator('details.raw');await raw.locator('summary').click();
      defaults[mode]=JSON.parse(await raw.locator('pre').innerText()).result;
      await raw.locator('summary').click();
    }
    assert(defaults.joint.valid_probability===.125&&defaults.latent.output_frames===49&&defaults.denominator.subject_score===.375,'integrated defaults');checks.push({defaults});
    const ids=await page.evaluate(()=>{const a=[...document.querySelectorAll('[id]')].map(e=>e.id);return {count:a.length,unique:new Set(a).size,unlabelled:[...document.querySelectorAll('.vg-lab input,.vg-lab select')].filter(e=>!e.labels?.length).length}});
    assert(ids.count===ids.unique&&ids.unlabelled===0,'global ids/labels');checks.push({ids});
    await root('joint').getByRole('combobox',{name:'偏移怎样抽取',exact:true}).selectOption('shared');
    assert((await root('joint').innerText()).includes('100%'),'hydrated interaction');
    const slider=root('joint').getByRole('slider',{name:/偏移\+1的概率/});await slider.focus();await slider.press('ArrowRight');
    assert(await slider.inputValue()==='0.55','keyboard state update');
    const focus=await slider.evaluate(e=>({visible:e.matches(':focus-visible'),width:getComputedStyle(e).outlineWidth}));assert(focus.visible,'keyboard visible focus');checks.push({hydratedInteraction:true,keyboardFocus:focus});
    await root('joint').getByRole('button',{name:'复位本例',exact:true}).click();
    await page.setViewportSize({width:1440,height:1200});
    await root('joint').evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-100,behavior:'instant'}));await capture('desktop-joint');
    const layouts=[];
    for(const [width,height,dark] of [[390,1100,false],[320,1100,true]]){
      await page.setViewportSize({width,height});
      await page.evaluate(d=>document.documentElement.classList.toggle('dark',d),dark);
      const layout=await page.evaluate(()=>({viewport:innerWidth,width:document.documentElement.scrollWidth,widgets:[...document.querySelectorAll('.vg-lab')].map(e=>({mode:e.dataset.videoGenerationMode,left:e.getBoundingClientRect().left,right:e.getBoundingClientRect().right})),mathErrors:document.querySelectorAll('.katex-error').length}));
      assert(layout.width<=width&&layout.mathErrors===0,'mobile root/math');assert(layout.widgets.every(e=>e.left>=0&&e.right<=width+1),'widget bounds');layouts.push({...layout,dark});
      await root(width===390?'joint':'cost').evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-110,behavior:'instant'}));await capture(width===390?'mobile390-joint':'mobile320-dark-cost');
    }
    checks.push({layouts});
    const answers=page.getByText('展开完整解答',{exact:true});assert(await answers.count()===6,'six answers');for(const a of await answers.all())await a.click();
    const math=await page.locator('.vp-doc details:not(.raw)').evaluateAll(es=>({open:es.filter(e=>e.open).length,math:es.reduce((n,e)=>n+e.querySelectorAll('.katex').length,0),errors:es.reduce((n,e)=>n+e.querySelectorAll('.katex-error').length,0)}));
    assert(math.open===6&&math.math===98&&math.errors===0,'all solutions render');checks.push({solutions:math});
    await page.locator('.vp-doc details:not(.raw)').last().evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-110,behavior:'instant'}));await capture('mobile320-dark-answer6');
    for(const a of await answers.all())await a.click();
    await page.evaluate(()=>document.documentElement.classList.remove('dark'));await page.setViewportSize({width:1440,height:1000});await page.evaluate(()=>scrollTo({top:0,behavior:'instant'}));
    assert(Object.values(page.videoFormalQA).every(a=>!a.length),'diagnostics');return {passed:true,checks,shots,diagnostics:page.videoFormalQA};
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.videoFormalQA}}
}
