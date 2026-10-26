async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},origin='http://127.0.0.1:4228',base=origin+'/llm-from-zero/zh-cn/',queries=[],links=[],anchors=[];
 await page.setViewportSize({width:1365,height:900});await page.context().grantPermissions(['clipboard-read','clipboard-write'],{origin});
 await page.goto(base+'course/16-multimodal/speech-generation-dialogue');await page.locator('.reading-toolbar').waitFor();
 const block=page.locator('.vp-doc div[class*="language-"]').first(),expected=await block.locator('pre code').innerText();
 await block.hover();await block.getByTitle('复制代码',{exact:true}).click();await page.waitForTimeout(200);
 const copied=(await page.evaluate(()=>navigator.clipboard.readText())).replace(/\r\n/g,'\n');assert(copied===expected||copied===expected+'\n','copy');
 await page.goto(base+'models/seed-audio');await page.locator('.reading-toolbar').waitFor();
 const waiting=page.waitForEvent('download');await page.getByRole('link',{name:'Seed声音原创伴随包',exact:true}).click();const download=await waiting;
 await download.saveAs('output/playwright/seed-audio-formal-v1/downloaded-seed-audio-v1.zip');assert(await download.failure()===null,'download');
 await page.getByRole('button',{name:'搜索教程',exact:true}).click();
 for(const [query,suffix] of [['Seed声音模型','models/seed-audio'],['Seed-TTS带读','papers/seed-tts'],['Seed-ASR带读','papers/seed-asr'],['CLASI带读','papers/clasi'],['LiveInterpret 2.0带读','papers/seed-liveinterpret'],['Seeduplex与SeedRealtime带读','papers/seed-full-duplex'],['Seed Audio带读','papers/seed-scene-audio']]){
  await page.getByRole('searchbox').fill('');await page.waitForFunction(()=>document.querySelectorAll('[role="option"]').length===0);await page.getByRole('searchbox').fill(query);
  await page.waitForFunction(suffix=>[...document.querySelectorAll('[role="option"] a')].some(a=>a.getAttribute('href')?.includes(suffix)),suffix);
  queries.push({query,options:await page.getByRole('option').getByRole('link').evaluateAll(xs=>xs.map(a=>({text:a.textContent,href:a.getAttribute('href')})))});
 }
 await page.getByRole('option').getByRole('link').filter({hasText:'Seed Audio带读'}).first().click();await page.waitForURL(/papers\/seed-scene-audio/);
 for(const [from,to] of [['models/seed-video','models/seed-audio'],['models/seed-audio','papers/seed-tts'],['papers/seed-tts','labs/reference-voice'],['papers/seed-asr','papers/clasi'],['papers/clasi','papers/seed-liveinterpret'],['papers/seed-liveinterpret','papers/seed-full-duplex'],['papers/seed-scene-audio','labs/beat-preservation']]){
  await page.goto(base+from);await page.locator('.reading-toolbar').waitFor();const href='/llm-from-zero/zh-cn/'+to;await page.locator('.vp-doc a[href="'+href+'"]').first().click();await page.waitForURL(base+to);links.push({from,to});
 }
 for(const id of ['context-speech','interpretation-commit','speech-reward']){
  await page.goto(base+'labs/reference-voice');await page.locator('.vp-doc a[href$="#'+id+'"]').click();await page.waitForURL(new RegExp('#'+id+'$'));await page.locator('#'+id).waitFor({state:'attached'});await page.waitForTimeout(700);
  const target=await page.evaluate(()=>{const e=document.getElementById(location.hash.slice(1));return {top:e.getBoundingClientRect().top,scrollY}});assert(target.top>=0&&target.top<280,JSON.stringify({id,target}));anchors.push({id,...target});
 }
 await page.setViewportSize({width:390,height:844});await page.evaluate(()=>window.scrollTo({top:0,behavior:'instant'}));
 await page.getByRole('button',{name:'mobile navigation',exact:true}).click();await page.locator('#VPNavScreen').getByRole('link',{name:'我的阅读',exact:true}).click();await page.waitForURL(base+'reading');
 const library=await page.locator('.reading-library').innerText();for(const title of ['Seed声音模型','Seed-TTS带读','Seed-ASR带读','CLASI带读','LiveInterpret 2.0带读','Seeduplex与SeedRealtime带读','Seed Audio带读'])assert(library.includes(title),'favorite '+title);
 await page.goto(base+'papers/seed-scene-audio');await page.getByRole('button',{name:'目录',exact:true}).click();await page.locator('#VPSidebarNav').waitFor();assert((await page.locator('#VPSidebarNav').innerText()).includes('Seed Audio带读'),'sidebar');
 await page.screenshot({path:'output/playwright/seed-audio-formal-v1/sidebar-390.png',animations:'disabled'});await page.keyboard.press('Escape');
 return {passed:true,search_queries:queries,crosslinks:links,anchors,favorites:7,code_copies:1,downloads:1,mobile_navigation:true,sidebar_entry:true,audit:page.__seedAudioAudit};
}
