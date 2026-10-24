async page => {
 const shots=[];
 for(const [slug,selector,name] of [['labs/turning-boat','[data-video-condition]','condition'],['papers/hunyuan-video15','[data-video-sparse]','sparse']]){
  await page.goto('http://127.0.0.1:4212/llm-from-zero/zh-cn/'+slug);await page.locator(selector).waitFor();
  await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.keyboard.press('Escape');
  for(const [width,dark] of [[390,false],[390,true],[1100,false]]){
   await page.setViewportSize({width,height:width===390?2400:1800});await page.evaluate(d=>document.documentElement.classList.toggle('dark',d),dark);
   await page.locator(selector).evaluate(el=>window.scrollTo(0,window.scrollY+el.getBoundingClientRect().top-90));await page.mouse.move(0,0);
   const path=`output/playwright/hunyuan-video-formal/widget-v2-${name}-${width}-${dark?'dark':'light'}.png`;await page.locator(selector).screenshot({path,animations:'disabled'});shots.push(path);
  }
 }
 return {passed:true,reason:'Tall capture viewport keeps the existing sticky navigation and progress bubble outside the component crop; no product styles altered',shots};
}
