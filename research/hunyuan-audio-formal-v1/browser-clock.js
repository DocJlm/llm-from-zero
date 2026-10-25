async page => {
 const assert=(ok,msg)=>{if(!ok)throw Error(msg)},base='http://127.0.0.1:4213/llm-from-zero/';
 await page.goto(base+'zh-cn/models/hunyuan-audio');const panel=page.locator('[data-audio-clock]');await panel.waitFor();
 const reference=await page.evaluate(async()=>{const r=await fetch('/llm-from-zero/labs/153-beat-preservation/interactive/clock.json');return r.json()});
 const keys={physical:'physical_seconds',endpoints:'endpoints_47_to_199',indices:'wrong_same_index'},states=[];
 for(let template=0;template<32;template++){
  await panel.getByLabel('三次触线的安排').selectOption(String(template));
  for(const [method,key] of Object.entries(keys)){
   await panel.getByLabel('画面怎样对应声音').selectOption(method);
   for(const row of reference.events.filter(r=>r.template===template)){
    await panel.locator('[data-control="frame"]').evaluate((input,value)=>{input.value=String(value);input.dispatchEvent(new Event('input',{bubbles:true}))},row.video_frame);
    await page.waitForFunction(f=>document.querySelector('[data-audio-clock] [data-value="frame"]').textContent.trim()===String(f),row.video_frame);
    const actual=await panel.evaluate(el=>({frame:Number(el.querySelector('[data-value="frame"]').textContent),index:Number(el.querySelector('[data-value="audio-index"]').textContent.match(/\d+/)[0]),delta:parseFloat(el.querySelector('[data-value="delta"]').textContent),max:parseFloat(el.querySelector('[data-value="max-error"]').textContent),image:el.querySelector('img').getAttribute('src'),alt:el.querySelector('img').alt}));
    const expectedDelta=(row.control_frames[key]/50-row.video_frame/12)*1000;
    assert(actual.index===row.control_frames[key]&&Math.abs(actual.delta-expectedDelta)<.00051&&Math.abs(actual.max-reference.methods[key].max_absolute_error_ms)<.00051,JSON.stringify({template,method,row,actual}));assert(actual.image.endsWith('/y20.png')&&actual.alt.includes('圆点触线'),'rule frame');states.push({template,method,event:row.event,...actual});
   }
  }
 }
 await panel.getByRole('button',{name:'恢复这页的起点',exact:true}).click();
 const range=panel.locator('[data-control="frame"]');await range.focus();await range.press('Home');await page.waitForFunction(()=>document.querySelector('[data-audio-clock] [data-value="frame"]').textContent.trim()==='0');await range.press('ArrowRight');await page.waitForFunction(()=>document.querySelector('[data-audio-clock] [data-value="frame"]').textContent.trim()==='1');
 await range.press('End');await page.waitForFunction(()=>document.querySelector('[data-audio-clock] [data-value="frame"]').textContent.trim()==='47');assert((await panel.locator('[data-value="audio-index"]').innerText()).includes('196'),'keyboard final frame');
 await panel.getByRole('button',{name:'跳到第2次触线',exact:true}).click();assert((await panel.locator('[data-value="frame"]').innerText()).trim()==='19','jump event');
 await panel.getByRole('button',{name:'恢复这页的起点',exact:true}).click();await page.screenshot({path:'output/playwright/hunyuan-audio-formal/clock-desktop.png'});
 return {passed:true,event_states:states.length,keyboard_range:true,event_jump:true,states};
}
